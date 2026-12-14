"""Measure the actual plotted artwork in millimetres, including clear regions."""

import warnings
from collections import Counter
from itertools import groupby, pairwise
from pathlib import Path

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


def connectivity(sides, plated):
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
                pads[".".join(obj.attrs[".P"][:2])] = (point.x, point.y, obj.attrs[".N"][0])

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
    if len(pads) != 60 or sum("/GND" in labels for labels in nets.values()) != 1:
        errors.append("Review pad count and ground continuity")
    if split or ties != [["/D4", "/SDA"], ["/D5", "/SCL"]]:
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
    for layer in (".gtl", ".gbl"):
        seen = Counter()
        for obj in GerberFile.open(data[layer][1]).objects:
            key = obj.attrs.get(".P", ())[:2] if isinstance(obj.attrs, dict) else ()
            if key not in expected:
                continue
            seen[key] += 1
            x, y = expected[key]
            pad = compose([obj])
            x0, y0, x1, y1 = pad.bounds
            size = (round(x1 - x0, 5), round(y1 - y0, 5))
            if (obj.x, obj.y) != (x, y) or holes[x, y, 1.0] != 1 or size != (1.5, 1.8):
                errors.append(f"Check {key[0]} pad {key[1]} and drill on {layer}")
            gaps.append(pad.distance(body.boundary) if body.covers(pad) else 0)
            rings.append(Point(x, y).distance(pad.boundary) - 0.5)
        if seen != Counter(expected.keys()):
            errors.append(f"Check header pad count on {layer}")
    clearance = round(min(gaps, default=0), 4)
    ring = round(min(rings, default=0), 4)
    if clearance < 0.5 or ring < 0.25:
        errors.append("Check header edge clearance and annular ring")
    return {"minimum_edge_mm": clearance, "minimum_annular_ring_mm": ring}


def check_legends(data, pads, errors):
    """Measure printed clearances from the actual plot, including stroke widths."""
    from shapely import get_parts

    silk, mask = data[".gto"][0], data[".gts"][0]
    gaps = {}
    for ref in ("R1", "R2", "R3", "R4", "R5", "C1", "C2"):
        x, y, _ = pads[f"{ref}.1"]
        mid = (y + pads[f"{ref}.2"][1]) / 2
        cy = mid + (-1.95 if ref == "R3" else 1.95)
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
    for name, cx in [("D0", 3.85), ("VUSB", 13.95)]:
        label = silk.intersection(box(cx - 1.5, -3.6, cx + 1.5, -2.1))
        x0, y0, x1, y1 = label.bounds
        if (len(get_parts(label)) != len(name) or round(y1 - y0, 3) != 0.8
                or abs((x0 + x1) / 2 - cx) > 0.01):
            errors.append(f"Check front {name} size and alignment")
    key = silk.intersection(box(3, -17.5, 6.5, -15))
    if len(get_parts(key)) != 8 or not silk.intersection(box(0, -25, 17.8, -17.5)).is_empty:
        errors.append("Check EIA key beside the test pads and clear lower front")
    d2 = rear.intersection(box(2, -8.6, 4, -7.3))
    jp1 = data[".gbs"][0].intersection(box(3, -8.7, 7.2, -7.2))
    d2_gap = round(d2.distance(jp1), 4)
    if d2.is_empty or jp1.is_empty or d2_gap < 0.6:
        errors.append("Check D2 legend against JP1")
    # A fitted 2.54 mm header body extends beyond its mask openings.
    vusb = silk.intersection(box(12, -3.6, 16, -2.1))
    header_gap = round(pads["J2.1"][0] - 1.27 - vusb.bounds[2], 4)
    if vusb.is_empty or header_gap < 0.2 or vusb.distance(mask) < 0.2:
        errors.append("Check VUSB clearance to J2 and J3")
    return {
        "eia_to_mask_mm": gaps, "battery_to_headers_mm": margins, "selector_gaps_mm": links,
        "d2_to_jp1_mm": d2_gap, "vusb_to_header_mm": header_gap,
        "eia_key_to_mask_mm": round(key.distance(mask), 4),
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
        "J3": "GND VIN SDA SCL", "J4": "GND VIN SDA SCL",
    }
    for ref, nets in expected.items():
        for i, net in enumerate(nets.split(), 1):
            if pads[f"{ref}.{i}"][2] != "/" + net:
                issues.append(f"Check {ref}.{i} connection to {net}")
    for pin, net in {
        "J1.3": "/D2", "J1.5": "/D4", "J1.6": "/D5", "J2.1": "unconnected-(J2-Pad1)",
        "J2.2": "/GND", "J2.3": "/VIN",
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


def inspect_plots(native, refill):
    from zipfile import ZipFile

    from shapely import get_parts

    errors = []
    with ZipFile("RV3032_CompactLegends_Gerbers.zip") as archive:
        if len(archive.namelist()) != 11:
            raise ValueError("Expected nine review layers and two drill files")
        for name in archive.namelist():
            p = Path("gerbers") / name
            if archive.read(name) != p.read_bytes():
                raise ValueError(f"Review archive mismatch for {p}")
    data = {}
    differences = {}
    for old in sorted(Path("gerbers").glob("*.g*")):
        plot = native / old.name
        geometry_now = artwork(plot)
        data[plot.suffix] = geometry_now, plot
        delta = geometry_now.symmetric_difference(artwork(old))
        differences[plot.name] = round(delta.area, 8)
        if delta.area > 1e-7:
            errors.append(f"{plot.name} differs from review")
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
        if hits[kind] != drills(Path("gerbers") / path.name):
            errors.append(f"{kind} drill data changed")
        counts[kind] = dict(Counter(str(d) for x, y, d in hits[kind].elements()))
    if counts != {"PTH": {"0.3": 21, "1.0": 14}, "NPTH": {"2.2": 2}}:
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
    gap = round(pitch - sum(land[0] / 2 for land in lands), 4)
    if lands != [[1.5, 2.5]] * 2 or battery != [[1.6, 2.6]] * 2 or gap != 0.9:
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
        ("JP4", ["/D7", "/SDA", "/D4"]),
        ("JP5", ["/D6", "/SCL", "/D5"]),
        ("JP1", ["/INT", "/D2"]),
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
    if not data[".gbp"][0].is_empty:
        errors.append("Unexpected rear paste")
    return {
        "review_xor_mm2": differences,
        "refill_xor_mm2": redrawn,
        "drills_mm": counts,
        "headers": headers,
        "probes": probes,
        "rtc": check_rtc(data, pads, hits["PTH"], errors),
        "legends": check_legends(data, pads, errors),
        "battery": {"copper_mm": lands, "openings_mm": battery, "pitch_mm": pitch, "gap_mm": gap},
        "copper": nets,
        "layers": checks,
        "links": links,
    }, errors
