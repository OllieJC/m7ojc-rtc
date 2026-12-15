"""Measure the actual plotted artwork in millimetres, including clear regions."""

import warnings
from collections import Counter
from itertools import groupby, pairwise

from gerbonara import ExcellonFile, GerberFile
from gerbonara import graphic_primitives as gp
from gerbonara.utils import MM
from shapely import LineString, Point, Polygon, box, union_all
from shapely.affinity import rotate


def geometry(p):
    if isinstance(p, gp.Circle):
        return Point(p.x, p.y).buffer(p.r, quad_segs=64)
    if isinstance(p, gp.Line):
        line = LineString([(p.x1, p.y1), (p.x2, p.y2)])
        return line.buffer(p.width / 2, quad_segs=64)
    if isinstance(p, gp.Rectangle):
        rect = box(p.x - p.w / 2, p.y - p.h / 2, p.x + p.w / 2, p.y + p.h / 2)
        return rotate(rect, -p.rotation, use_radians=True)
    if isinstance(p, (gp.Arc, gp.ArcPoly)):
        # Gerber regions can use zero-width cut-ins around holes.
        poly = p.to_arc_poly().approximate_arcs(max_error=0.0001)
        return Polygon(poly.outline).buffer(0)
    raise ValueError(f"Unexpected primitive {p}")


def artwork(path):
    return compose(GerberFile.open(path).objects)


def compose(objects):
    shapes = (p for obj in objects for p in obj.to_primitives(MM))
    result = Polygon()
    for dark, items in groupby(shapes, lambda p: p.polarity_dark):
        area = union_all([geometry(p) for p in items], grid_size=0.000001)
        result = result.union(area) if dark else result.difference(area)
    return result


def drills(path):
    with warnings.catch_warnings():
        # KiCad emits absolute mode just after the Excellon header.
        warnings.filterwarnings(
            "ignore", ".*G90 header statement found after end of header", SyntaxWarning
        )
        hits = ExcellonFile.open(path).objects
    result = Counter()
    for hit in hits:
        [p] = hit.to_primitives(MM)
        if not isinstance(p, gp.Circle):
            raise TypeError(f"Unsupported slot in {path}")
        result[tuple(round(v, 6) for v in (p.x, p.y, 2 * p.r))] += 1
    return result


def connectivity(sides, plated, *, alternate=False, battery_free=False):
    """Link touching copper polygons through plated holes and check X2 nets."""
    from collections import defaultdict

    from shapely import get_parts

    groups = {}
    names = defaultdict(set)
    pads = {}
    copper = {}
    errors = []
    for side, (area, plot) in enumerate(sides):
        copper[side] = list(get_parts(area))
        for index in range(len(copper[side])):
            groups[side, index] = (side, index)

        for obj in GerberFile.open(plot).objects:
            if not isinstance(obj.attrs, dict) or not obj.attrs.get(".N"):
                continue
            point = Point(obj.x, obj.y) if hasattr(obj, "x") else Point(obj.x1, obj.y1)
            [index] = [i for i, p in enumerate(copper[side]) if p.covers(point)]
            names[side, index].add(obj.attrs[".N"][0])
            if ".P" in obj.attrs:
                key = ".".join(obj.attrs[".P"][:2])
                pads[key] = (point.x, point.y, obj.attrs[".N"][0])

    def root(key):
        while key != groups[key]:
            key = groups[key]
        return key

    for x, y, dia in plated:
        ring = Point(x, y).buffer(dia / 2)
        keys = []
        for side, areas in copper.items():
            [index] = [i for i, p in enumerate(areas) if p.covers(ring)]
            keys.append(root((side, index)))
        groups[keys[1]] = keys[0]

    nets = defaultdict(set)
    for key, labels in names.items():
        nets[root(key)].update(labels)
    split = [
        n
        for n, count in Counter(n for labels in nets.values() for n in labels).items()
        if count > 1
    ]
    ties = sorted(sorted(labels) for labels in nets.values() if len(labels) > 1)
    if len(pads) != 64 or sum("/GND" in labels for labels in nets.values()) != 1:
        errors.append("Review pad count and ground continuity")
    expected = ([["/D6", "/SDA"], ["/D7", "/SCL"]] if alternate
                else [["/D4", "/SDA"], ["/D5", "/SCL"]])
    if battery_free:
        expected.append(["/GND", "/NO_BAT"])
    if split or ties != expected:
        errors.append("Check copper connectivity and selector ties")
    return (
        {
            "split_nets": sorted(split),
            "joined_nets": ties,
            "ground_groups": sum("/GND" in labels for labels in nets.values()),
            "named_nets": len(set().union(*nets.values())),
            "pads": len(pads),
        },
        pads,
        errors,
    )


def check_headers(data, holes, errors):
    """Centre Seeed's seven-pin grid on the 17.8 × 21 mm XIAO body."""
    expected = {
        (ref, str(i + 1)): (round(8.9 + dx, 2), round(-10.5 + (3 - i) * 2.54, 2))
        for ref, dx in (("J1", -7.62), ("J2", 7.62))
        for i in range(7)
    }
    # The four R2.4 corners are also checked directly on Edge.Cuts.
    body = box(2.4, -22.6, 15.4, -2.4).buffer(2.4, quad_segs=256)
    gaps, rings = [], []
    if len(holes) != 36 or any(d not in (0.30, 1.0) for _, _, d in holes):
        errors.append("Check plated holes - expected only vias and full header holes")
    for layer, mask in ((".gtl", ".gts"), (".gbl", ".gbs")):
        flashes = {}
        for obj in GerberFile.open(data[layer][1]).objects:
            key = obj.attrs.get(".P", ())[:2] if isinstance(obj.attrs, dict) else ()
            if key in expected:
                flashes.setdefault(key, []).append(obj)
        for key, (x, y) in expected.items():
            pins = flashes.get(key, [])
            if len(pins) != 1:
                errors.append(f"Expected one through-hole pad for {key} on {layer}")
                continue
            pin = pins[0]
            land = compose(pins)
            x0, y0, x1, y1 = land.bounds
            size = (round(x1 - x0, 5), round(y1 - y0, 5))
            if ((pin.x, pin.y) != (x, y) or holes[x, y, 1.0] != 1
                    or size != (1.5, 1.8) or not data[mask][0].covers(land)):
                errors.append(f"Check {key} drill, pad and opening on {layer}")
            rings.append(Point(x, y).distance(land.boundary) - 0.5)
            gaps.append(land.distance(body.boundary) if body.covers(land) else 0)
        if not all(body.covers(data[ext][0]) for ext in (layer, mask)):
            errors.append(f"Check copper and mask at board edges on {layer}")
    clearance = round(min(gaps, default=0), 4)
    ring = round(min(rings, default=0), 4)
    if clearance < 0.5 or ring < 0.25:
        errors.append("Check header clearance and annular ring")
    return {"full_hole_pad_to_edge_mm": clearance, "minimum_annular_ring_mm": ring,
            "full_holes": sum(n for (_, _, d), n in holes.items() if d == 1.0),
            "castellations": sum(n for (_, _, d), n in holes.items() if d == 0.65)}


def jumper_options(data, plated, pads, errors):
    """Cut the plotted necks and add solder digitally, leaving the exports intact."""
    back, source = data[".gbl"]
    alternate = back
    for ref in ("JP4", "JP5"):
        x, y, _ = pads[f"{ref}.2"]
        cut = (x + pads[f"{ref}.3"][0]) / 2
        alternate = alternate.difference(box(cut - 0.06, y - 0.2, cut + 0.06, y + 0.2))
        alternate = alternate.union(LineString([(x, y), pads[f"{ref}.1"][:2]]).buffer(0.1))
    a, b = (pads[f"JP2.{i}"][:2] for i in (1, 2))
    solder = LineString([a, b]).buffer(0.1)
    results = {}
    for alt, bare in ((False, True), (True, False), (True, True)):
        layer = alternate if alt else back
        if bare:
            layer = layer.union(solder)
        name = ("D6_D7" if alt else "D4_D5") + ("_no_battery" if bare else "_JP2_open")
        nets, _, issues = connectivity(
            [data[".gtl"], (layer, source)], plated, alternate=alt, battery_free=bare
        )
        errors.extend(f"{name} - {msg}" for msg in issues)
        results[name] = nets
    return results


def check_legends(data, pads, errors):
    """Measure printed clearances from the actual plot, including stroke widths."""
    from shapely import get_parts

    silk, mask = data[".gto"][0], data[".gts"][0]
    gaps = {}
    for ref in ("R1", "R2", "R3", "R4", "R5", "R6", "C1", "C2"):
        x, y, _ = pads[f"{ref}.1"]
        mid = (y + pads[f"{ref}.2"][1]) / 2
        cy = mid + (-1.95 if ref in ("R3", "R6", "C1", "C2") else 1.95)
        code = silk.intersection(box(x - 0.9, cy - 0.5, x + 0.9, cy + 0.5))
        if len(get_parts(code)) != 3:
            errors.append(f"Check {ref} EIA code")
            continue
        x0, _, x1, _ = code.bounds
        gaps[ref] = round(code.distance(mask), 4)
        if abs((x0 + x1) / 2 - x) > 0.01 or not 0.2 <= gaps[ref] <= 0.3:
            errors.append(f"Check {ref} EIA code position")

    rear = data[".gbo"][0]
    # Horizontal gaps from D1 and the header GND to the vertical battery labels.
    spans = [
        rear.intersection(box(a, -5.9, b, -4.9)).bounds
        for a, b in [(0, 4.5), (4.5, 7), (10, 12), (12, 17.8)]
    ]
    margins = [round(spans[i + 1][0] - spans[i][2], 3) for i in (0, 2)]
    if not all(1.35 <= g <= 1.4 for g in margins) or abs(margins[0] - margins[1]) > 0.01:
        errors.append("Check battery legend spacing")
    links = {}
    for ref, name in [("JP4", "SDA"), ("JP5", "SCL")]:
        x, y, _ = pads[f"{ref}.1"]
        text = rear.intersection(box(x, y - 0.6, x + 3, y + 0.6))
        opening = data[".gbs"][0].intersection(box(x, y - 0.6, x + 1, y + 0.6))
        links[name] = round(text.distance(opening), 4)
        if not 0.2 <= links[name] <= 0.35:
            errors.append(f"Check {name} legend spacing")
    # The front lettering uses the graphic strokes of the EIA codes.
    header_gaps = {}
    label = silk.intersection(box(0.2, -1.6, 3.2, -0.4))
    x0, y0, x1, y1 = label.bounds
    px, py, _ = pads["J1.1"]
    header_gaps["D0"] = round(y0 - (py + 1.27), 4)
    if (len(get_parts(label)) != 2 or round(y1 - y0, 3) != 0.8
            or abs((x0 + x1) / 2 - 1.70) > 0.01 or not x0 < px < x1
            or header_gaps["D0"] < 0.2 or label.distance(mask) < 0.2
            or silk.intersects(box(14, -1.6, 17.5, -0.4))):
        errors.append("Check D0 and clear front VUSB area")

    voltage = rear.intersection(box(5.5, -18.7, 12.3, -17.55))
    x0, y0, x1, y1 = voltage.bounds
    end_gaps = {}
    for name, a, b in [("D6", 2, 4), ("D7", 13, 16)]:
        legend = rear.intersection(box(a, -19, b, -17))
        end_gaps[name] = round(voltage.distance(legend), 4)
    if (len(get_parts(voltage)) != 14 or round(y1 - y0, 3) != 0.80
            or abs((x0 + x1) / 2 - 8.9) > 0.01 or abs((y0 + y1) / 2 + 18.12) > 0.01
            or min(end_gaps.values()) < 1.5
            or rear.intersects(box(5, -17.5, 12.5, -16.4))):
        errors.append("Check the single centred VIN legend")

    def front_label(name, x, y, half_width, count, height=0.8):
        label = silk.intersection(box(x - half_width, y - 0.6, x + half_width, y + 0.6))
        x0, y0, x1, y1 = label.bounds
        if (len(get_parts(label)) != count or round(y1 - y0, 3) != height
                or abs((x0 + x1) / 2 - x) > 0.01 or abs((y0 + y1) / 2 - y) > 0.01
                or label.distance(mask) < 0.5):
            errors.append(f"Check front {name} position and clearance")
        return round(label.distance(mask), 4)

    row = pads["J4.1"][1] + 0.75
    key_gap = front_label("EIA", 4.45, row, 1.2, 3, height=1.0)
    rtc_gap = front_label("RTC", 13.35, row, 1.2, 3, height=1.0)
    # J3 faces out of the opposite end. Follow its pad nets in front view.
    top_labels = {}
    for i, (letter, expected) in enumerate(zip("CDVG", ["/SCL", "/SDA", "/VIN", "/GND"])):
        pad = f"J3.{4 - i}"
        x, y, net = pads[pad]
        if net != expected or abs(x - (7.4 + i)) > 0.001:
            errors.append(f"Check {pad} net and position for {letter}")
        gap = front_label(letter, x, y - 1.875, 0.45, 1)
        top_labels[letter] = {"pad": pad, "net": net, "to_mask_mm": gap}
    # Physical order differs from the numerical order of the test points.
    test_labels = {}
    for letter, ref, expected in [
        ("G", "TP5", "/GND"), ("V", "TP4", "/VIN"),
        ("D", "TP6", "/SDA"), ("C", "TP7", "/SCL"),
    ]:
        x, y, net = pads[f"{ref}.1"]
        if net != expected:
            errors.append(f"Check {ref} net for {letter}")
        clearance = front_label(letter, x, y - 1.6, 0.45, 1)
        test_labels[letter] = {"pad": ref, "net": net, "to_mask_mm": clearance}
    if not silk.intersection(box(0, -25, 17.8, -21)).is_empty:
        errors.append("Unexpected front legend on removable end")
    no_bat = rear.intersection(box(8.5, -3, 11, -0.65))
    if len(get_parts(no_bat)) != 5 or no_bat.distance(data[".gbs"][0]) < 0.25:
        errors.append("Check two-line NO BAT legend beside JP2")
    d2 = rear.intersection(box(2, -8.6, 4, -7.3))
    jp1 = data[".gbs"][0].intersection(box(3, -8.7, 7.2, -7.2))
    d2_gap = round(d2.distance(jp1), 4)
    if d2.is_empty or jp1.is_empty or d2_gap < 0.6:
        errors.append("Check D2 legend against JP1")
    return {
        "eia_to_mask_mm": gaps, "battery_to_headers_mm": margins, "selector_gaps_mm": links,
        "d2_to_jp1_mm": d2_gap, "label_to_header_mm": header_gaps,
        "eia_key_to_mask_mm": key_gap, "rtc_to_mask_mm": rtc_gap,
        "top_labels": top_labels, "test_labels": test_labels,
        "voltage_to_header_labels_mm": end_gaps,
        "no_bat_to_mask_mm": round(no_bat.distance(data[".gbs"][0]), 4),
    }


def check_rtc(data, pads, holes, errors):
    """RV-3032-C7 application manual sections 2, 8 and 9. Gerber Y is up."""
    from shapely import get_parts

    issues = []
    expected = {
        "U1": "VBAT SDA INT EVI GND VIN CLKOUT SCL",
        "C1": "VIN GND", "C2": "VBAT GND", "W1": "CELL_PLUS GND",
        "R1": "VIN SDA", "R2": "VIN SCL", "R3": "EVI GND",
        "R4": "CELL_PLUS VBAT", "R5": "VIN INT", "JP1": "INT D2",
        "R6": "VBAT NO_BAT", "JP2": "GND NO_BAT",
        "J3": "GND VIN SDA SCL", "J4": "GND VIN SDA SCL",
    }
    for ref, nets in expected.items():
        for i, net in enumerate(nets.split(), 1):
            if pads[f"{ref}.{i}"][2] != "/" + net:
                issues.append(f"Check {ref}.{i} connection to {net}")
    for pin, net in {
        "J1.3": "/D2", "J1.5": "/D4", "J1.6": "/D5", "J2.1": "unconnected-(J2-Pad1)",
        "J1.7": "/D6", "J2.7": "/D7", "J2.2": "/GND", "J2.3": "/VIN",
    }.items():
        if pads[pin][2] != net:
            issues.append(f"Check XIAO connection {pin}")
    # Bound the centred package at the specified +0.1 mm length and width limits.
    cx, cy = 8.9, -12
    body = box(cx - 1.65, cy - 0.8, cx + 1.65, cy + 0.8)
    openings = get_parts(data[".gts"][0])
    lands = {
        obj.attrs[".P"][1]: compose([obj])
        for obj in GerberFile.open(data[".gtl"][1]).objects
        if isinstance(obj.attrs, dict) and obj.attrs.get(".P", ())[:1] == ("U1",)
    }
    region = box(cx - 1.7, cy - 1.1, cx + 1.7, cy + 1.1)
    paste = data[".gtp"][0].intersection(region)
    pattern = []
    # Pin 1 is bottom left. Both rows run anticlockwise in the front view.
    for i, dx in enumerate((-1.35, -0.45, 0.45, 1.35), 1):
        for pin, dy in [(i, -0.6), (9 - i, 0.6)]:
            x, y = round(cx + dx, 3), round(cy + dy, 3)
            land = box(x - 0.25, y - 0.4, x + 0.25, y + 0.4)
            pattern.append(land)
            if (pads[f"U1.{pin}"][:2] != (x, y)
                    or lands[str(pin)].symmetric_difference(land).area > 1e-7):
                issues.append(f"Check U1 copper pad {pin}")
    target = union_all(pattern)
    if paste.symmetric_difference(target).area > 1e-7:
        issues.append("Check U1 full paste")
    mask = data[".gts"][0].intersection(region)
    # KiCad plots a 0.05 mm radial expansion with polygonal corners.
    if (len(get_parts(mask)) != 8 or not mask.covers(target.buffer(0.049))
            or not target.buffer(0.051).covers(mask)):
        issues.append("Check U1 mask openings")
    clearance = min(body.distance(g) for g in openings if not g.intersects(target))
    drill_gap = min(body.distance(Point(x, y)) - d / 2 for x, y, d in holes)
    if clearance < 0.25 or drill_gap < 0.25:
        issues.append("Check RTC package clearance to adjacent openings and drills")
    errors.extend(issues)
    return {
        "part": "RV-3032-C7",
        "pin_nets": [pads[f"U1.{i}"][2] for i in range(1, 9)],
        "body_to_other_front_openings_mm": round(clearance, 4),
        "body_to_plated_drill_mm": round(drill_gap, 4),
        "findings": issues,
    }


def check_order_mark(plain, marked, errors):
    """Require identical plotted primitives except for the third rear text line."""
    window = box(5.8, -24.8, 12, -23.4)
    regular = GerberFile.open(plain).objects
    other, label = [], []
    for obj in GerberFile.open(marked).objects:
        (x0, y0), (x1, y1) = obj.bounding_box(MM)
        (label if window.covers(box(x0, y0, x1, y1)) else other).append(obj)
    if len(label) != 69 or artwork(plain).intersects(window):
        errors.append("Check rear order mark and blank variant")
    # Compare individual strokes to avoid polygon rounding from merging layers.
    def strokes(objects):
        return [p for obj in objects for p in obj.to_primitives(MM)]

    identical = strokes(regular) == strokes(other)
    if not identical:
        errors.append("Rear silkscreens differ outside the order mark")
    return {"mark_strokes": len(label), "mark_mm2": round(compose(label).area, 6),
            "identical_elsewhere": identical}


def inspect_plots(native, refill, marked):
    from shapely import get_parts

    errors = []
    data = {}
    for ext in (".gtl", ".gbl", ".gts", ".gbs", ".gtp", ".gbp", ".gto", ".gbo", ".gm1"):
        [plot] = native.glob("*" + ext)
        data[ext] = artwork(plot), plot
    order_mark = check_order_mark(data[".gbo"][1], marked, errors)
    redrawn = {}
    for ext in (".gtl", ".gbl"):
        area, plot = data[ext]
        revised = artwork(refill / plot.name)
        redrawn[plot.name] = round(area.symmetric_difference(revised).area, 8)
    if any(redrawn.values()):
        errors.append("Zone refill changes copper")

    hits = {}
    counts = {}
    for kind in ["PTH", "NPTH"]:
        [path] = native.glob(f"*-{kind}.drl")
        hits[kind] = drills(path)
        counts[kind] = dict(Counter(str(d) for x, y, d in hits[kind].elements()))
    if counts != {"PTH": {"0.3": 22, "1.0": 14}, "NPTH": {"2.2": 2}}:
        errors.append("Unexpected drill schedule")

    nets, pads, issues = connectivity([data[".gtl"], data[".gbl"]], hits["PTH"])
    errors.extend(issues)
    mounting = [(2.4, -22.6, 2.2), (15.4, -22.6, 2.2)]
    if hits["NPTH"] != Counter(mounting):
        errors.append("Check mounting hole positions")
    headers = check_headers(data, hits["PTH"], errors)
    for ref, y in (("J3", -5.275), ("J4", -19.725)):
        if any(pads[f"{ref}.{i}"][1] != y for i in range(1, 5)):
            errors.append(f"Check {ref} placement")
    # The round marker connects directly to the RTC side of R4.
    probes = {}
    for ref, pin, net, target in [
        ("TP3", "U1.1", "/VBAT", (-0.325, 1.1875)),
        ("TP1", "U1.7", "/CLKOUT", (0, -2.2)),
    ]:
        x, y, probe_net = pads[f"{ref}.1"]
        px, py, pin_net = pads[pin]
        # Gerber Y increases upwards. Report offsets in the PCB editor's axes.
        dx, dy = round(x - px, 5), round(py - y, 5)
        if (dx, dy) != target or pin_net != probe_net or probe_net != net:
            errors.append(f"Check {ref} offset and net")
        probes[ref] = {
            "net": probe_net, "pin": pin, "offset_mm": [dx, dy],
            "centre_distance_mm": round(Point(x, y).distance(Point(px, py)), 4),
        }
    for i, ref in enumerate(["TP5", "TP4", "TP6", "TP7"], 1):
        x, y, net = pads[f"{ref}.1"]
        jx, _, jnet = pads[f"J4.{i}"]
        if (x, y, net) != (jx, -16.35, jnet):
            errors.append(f"Check {ref} alignment with J4")
    lands = []
    for obj in GerberFile.open(data[".gbl"][1]).objects:
        if isinstance(obj.attrs, dict) and obj.attrs.get(".P", ())[:1] == ("W1",):
            (x0, y0), (x1, y1) = obj.bounding_box(MM)
            lands.append([round(x1 - x0, 4), round(y1 - y0, 4)])
    battery = []
    for pin in ("W1.1", "W1.2"):
        x, y, _ = pads[pin]
        [opening] = [g for g in get_parts(data[".gbs"][0]) if g.covers(Point(x, y))]
        x0, y0, x1, y1 = opening.bounds
        battery.append([round(x1 - x0, 4), round(y1 - y0, 4)])
    pitch = round(Point(pads["W1.1"][:2]).distance(Point(pads["W1.2"][:2])), 4)
    battery_gap = round(pitch - sum(land[0] / 2 for land in lands), 4)
    if lands != [[1.5, 2.5]] * 2 or battery != [[1.6, 2.6]] * 2 or battery_gap != 0.9:
        errors.append("Check battery pad dimensions")
    checks = {}
    for side in ("t", "b"):
        cu, mask, silk = (data[".g" + side + ext][0] for ext in "lso")
        openings = list(get_parts(mask))
        web = min(a.distance(b) for i, a in enumerate(openings) for b in openings[i + 1 :])
        exposed = [
            (x, y) for x, y, d in hits["PTH"] if d == 0.3 and Point(x, y).distance(mask) < 0.325
        ]
        npth = min(Point(x, y).distance(cu) - d / 2 for x, y, d in hits["NPTH"])
        checks["front" if side == "t" else "rear"] = {
            "mask_openings": len(openings),
            "min_web_mm": round(web, 5),
            "silk_to_mask_mm": round(silk.distance(mask), 5),
            "npth_to_copper_mm": round(npth, 5),
            "untented_vias": exposed,
        }
        if exposed or silk.intersects(mask) or npth < 0 or web < 0.075:
            errors.append(f"Inspect {side} mask, legend and drills")

    back = data[".gbl"][0]
    mask = data[".gbs"][0]
    links = {}
    for ref, expected in [
        ("JP4", ["/D6", "/SDA", "/D4"]),
        ("JP5", ["/D7", "/SCL", "/D5"]),
        ("JP1", ["/INT", "/D2"]),
        ("JP2", ["/GND", "/NO_BAT"]),
    ]:
        points = [pads[f"{ref}.{n + 1}"] for n in range(len(expected))]
        if [p[2] for p in points] != expected:
            errors.append(f"{ref} net assignment")
        if ref in ("JP4", "JP5"):
            pin = "J1.5" if ref == "JP4" else "J1.6"
            if any(p[1] != pads[pin][1] for p in points):
                errors.append(f"Check {ref} row alignment")
        links[ref] = {}
        for i, (left, right) in enumerate(pairwise(points)):
            x, y = (left[0] + right[0]) / 2, left[1]
            cut = LineString([(x, y - 0.5), (x, y + 0.5)])
            section = cut.intersection(back)
            width = round(section.length, 5)
            links[ref][f"{i + 1}-{i + 2}_copper_mm"] = width
            if width != (0.2 if i else 0) or (width and not mask.covers(section)):
                errors.append(f"{ref} link {i + 1}-{i + 2}")
        if ref in ("JP1", "JP2"):
            line = LineString([p[:2] for p in points])
            for material, shape, link_gap in [("copper", back, 0.3), ("mask", mask, 0.2)]:
                measured = round(line.difference(shape).length, 4)
                links[ref][f"{material}_gap_mm"] = measured
                if measured != link_gap:
                    errors.append(f"Check {ref} {material} gap")
    if not data[".gbp"][0].is_empty:
        errors.append("Unexpected rear paste")
    return {
        "rear_silkscreen": order_mark,
        "refill_xor_mm2": redrawn,
        "drills_mm": counts,
        "headers": headers,
        "probes": probes,
        "rtc": check_rtc(data, pads, hits["PTH"], errors),
        "legends": check_legends(data, pads, errors),
        "battery": {"copper_mm": lands, "openings_mm": battery, "pitch_mm": pitch, "gap_mm": battery_gap},
        "copper": nets,
        "simulated_links": jumper_options(data, hits["PTH"], pads, errors),
        "layers": checks,
        "links": links,
    }, errors
