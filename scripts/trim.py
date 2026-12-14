"""Check the removable mounting strip against a temporary 21 mm board."""

import json
import shutil
from collections import Counter
from math import dist
from pathlib import Path

import sexpdata
from gerbonara import GerberFile
from gerbonara.utils import MM
from shapely import LineString, Point, box

from plots import artwork, compose, drills

CUT = 21.0


def items(node, name):
    return [x for x in node if isinstance(x, list) and str(x[0]) == name]


def field(node, name):
    return items(node, name)[0][1]


def ref(part):
    return next(p[2] for p in items(part, "property") if p[1] == "Reference")


def assignments(board):
    return Counter(
        (ref(part), p[1], str(p[2]), field(p, "net") if items(p, "net") else "")
        for part in items(board, "footprint")
        for p in items(part, "pad")
    )


def check_routing(pcb, problems):
    # Protect the full row of signal pads on both layers, including track widths.
    runs = {}
    tracks = items(pcb, "segment")
    parts = {ref(f): f for f in items(pcb, "footprint")}
    for name, sign in [("J3", 1), ("J4", -1)]:
        connector = parts[name]
        _, cx, cy, *rotation = items(connector, "at")[0]
        if (rotation or [0]) != ([180] if sign == 1 else [0]):
            problems.append(f"Check {name} orientation")
        pads = [p for p in items(connector, "pad") if p[1]]
        if len(pads) != 4:
            problems.append(f"Check {name} signal pad count")
            continue
        lengths = []
        exits = []
        bounds = []
        for pad in pads:
            _, dx, dy, *_ = items(pad, "at")[0]
            x, y = round(cx - sign * dx, 6), round(cy - sign * dy, 6)
            _, width, height = items(pad, "size")[0]
            half = height / 2
            bounds.append((x - width / 2, x + width / 2, y + sign * half))
            for track in tracks:
                if field(track, "layer") != "F.Cu" or field(track, "net") != field(pad, "net"):
                    continue
                a, b = (items(track, k)[0][1:] for k in ("start", "end"))
                if a[0] == b[0] == x and [x, y] in (a, b):
                    lengths.append(round(sign * (a[1] + b[1] - 2 * y) - half, 4))
                    exits.append(track)
                    break
        if len(lengths) != 4 or min(lengths) < 2:
            problems.append(f"Check {name} straight exits")
        runs[name] = lengths
        left, right, edges = zip(*bounds)
        behind = box(min(left), 0, max(right), max(edges)) if sign == 1 else (
            box(min(left), min(edges), max(right), 25)
        )
        for track in tracks:
            if track in exits:
                continue
            line = LineString([items(track, k)[0][1:] for k in ("start", "end")])
            if line.distance(behind) < field(track, "width") / 2:
                problems.append(f"Track behind {name} pads")
        for via in items(pcb, "via"):
            if Point(items(via, "at")[0][1:]).distance(behind) < field(via, "size") / 2:
                problems.append(f"Via behind {name} pads")
    return runs


def contacts_only(footprint):
    """Model the four J4 lands left on a shortened bare PCB."""
    footprint[1] += "_contacts"
    for kind in ("fp_line", "fp_rect", "model", "pad"):
        for obj in items(footprint, kind):
            if kind != "pad" or not obj[1]:
                footprint.remove(obj)


def shorten(pcb):
    """Simulate the cut without changing any routed copper."""
    for part in items(pcb, "footprint"):
        if ref(part) in {"H1", "H2"}:
            pcb.remove(part)
        elif ref(part) == "J4":
            contacts_only(part)
    for zone in items(pcb, "zone"):
        pts = items(items(zone, "polygon")[0], "pts")[0]
        if items(zone, "keepout") and len(pts) == 65 and min(p[2] for p in pts[1:]) >= 20.2:
            pcb.remove(zone)
    for group in items(pcb, "group"):
        if group[1] == "Rear legend":
            pcb.remove(group)
        elif group[1] == "EIA Codes":
            # The optional cut falls in the space between the two words.
            members = items(group, "members")[0]
            for line in items(pcb, "gr_line"):
                key = field(line, "uuid")
                if key in members and min(items(line, k)[0][2] for k in ("start", "end")) > CUT:
                    members.remove(key)
                    pcb.remove(line)
            group[1] = "EIA"
    for text in items(pcb, "gr_text"):
        if field(text, "layer") == "B.SilkS" and items(text, "at")[0][2] > CUT:
            pcb.remove(text)
    for arc in items(pcb, "gr_arc"):
        if field(arc, "layer") == "Edge.Cuts" and items(arc, "mid")[0][2] > CUT:
            pcb.remove(arc)
    for line in items(pcb, "gr_line"):
        a, b = (items(line, k)[0] for k in ("start", "end"))
        layer = field(line, "layer")
        if layer == "B.SilkS" and min(a[2], b[2]) > CUT:
            pcb.remove(line)
        if layer == "Edge.Cuts":
            if a[2] == b[2] == 25:
                a[1:], b[1:] = [17.8, CUT], [0, CUT]
            for point in (a, b):
                if point[2] > CUT:
                    point[2] = CUT


def findings(drc):
    return Counter(
        (v["severity"], v["type"], v["description"], tuple(sorted(i["uuid"] for i in v["items"])))
        for v in drc["violations"]
    )


def inspect_trim(board, fab, report, cli):
    problems = []
    pcb = sexpdata.loads(board.read_text())
    original = sexpdata.loads((Path("project/design") / board.name).read_text())
    baseline = assignments(original)
    actual = assignments(pcb)
    # Every header pin now has a second, identically numbered plated edge pad.
    headers = Counter({k: v for k, v in baseline.items() if k[0] in ("J1", "J2")})
    expected = baseline + headers
    for name, old, new in [("JP4", "/D7", "/D6"), ("JP5", "/D6", "/D7")]:
        expected[name, "1", "smd", old] -= 1
        expected[name, "1", "smd", new] += 1
    for name, nets in [("JP2", ("/GND", "/NO_BAT")), ("R6", ("/VBAT", "/NO_BAT"))]:
        for i, net in enumerate(nets, 1):
            expected[name, str(i), "smd", net] += 1
    if actual != expected:
        problems.append("Unexpected pad changes against the recovered PCB")
    for part in items(pcb, "footprint"):
        if ref(part) not in ("J1", "J2"):
            continue
        edge = [p for p in items(part, "pad") if items(p, "property")
                and str(field(p, "property")) == "pad_prop_castellated"]
        if sorted(p[1] for p in edge) != list("1234567") or any(
            field(p, "drill") != 0.65 for p in edge
        ):
            problems.append(f"Check {ref(part)} castellated pad types")
    legends = items(pcb, "gr_text")
    groups = {g[1] for g in items(pcb, "group")}
    if not {"D0", "VUSB", "EIA Codes"} <= groups:
        problems.append("Check grouped front legends")
    for name in ("D0", "VUSB"):
        layers = {field(t, "layer") for t in legends if t[1] == name}
        if layers != {"F.Fab", "B.SilkS"}:
            problems.append(f"Check {name} orientation label")
    for label, x, y in [("D6", 7.4, 11.73), ("D7", 7.4, 14.31),
                        ("NO", 9.717, 1.344), ("BAT", 9.7514, 2.424)]:
        if not any(t[1] == label and field(t, "layer") == "B.SilkS"
                   and items(t, "at")[0][1:] == [x, y, 0] for t in legends):
            problems.append(f"Check {label} jumper legend")
    title = ["RV-3032 RTC", "M7OJC v0.1", "WayWayWay"]
    lines = [t for t in legends if field(t, "layer") == "B.SilkS" and t[1] in title]
    lines.sort(key=lambda t: items(t, "at")[0][2])
    if (
        [t[1] for t in lines] != title
        or [items(t, "at")[0][1:] for t in lines] != [[8.9, y, 0] for y in (21.69, 22.84, 23.99)]
        or any(items(t, "effects") != items(lines[0], "effects") for t in lines)
    ):
        problems.append("Check rear title and spacing")
    outline = {
        tuple(items(l, k)[0][1:]) for l in items(pcb, "gr_line")
        if field(l, "layer") == "Dwgs.User" for k in ("start", "end")
    }
    if outline != {(0, 0), (17.8, 0), (0, CUT), (17.8, CUT)}:
        problems.append("Check XIAO body reference")
    for x in (1.28, 16.52):
        pins = [t for t in legends if field(t, "layer") == "B.SilkS"]
        names = [f"D{i}" for i in range(7)] if x == 1.28 else (
            ["VUSB", "GND", "3V3", "D10", "D9", "D8", "D7"]
        )
        column = 3.25 if x == 1.28 else 15.26
        for i, label in enumerate(names):
            row = round(2.88 + 2.54 * i, 2)
            if not any(t[1] == label and items(t, "at")[0][1:3] == [column, row] for t in pins):
                problems.append(f"Check {label} header legend")
    for layer in ("B.SilkS", "F.SilkS"):
        marks = [
            line for line in items(pcb, "gr_line")
            if field(line, "layer") == layer
            and all(items(line, k)[0][2] == CUT for k in ("start", "end"))
        ]
        if marks or any(t[1] == "TRIM" for t in legends):
            problems.append(f"Unexpected {layer} cut marking")
    for centre in [(2.4, 2.4), (15.4, 2.4), (2.4, 22.6), (15.4, 22.6)]:
        if not any(
            field(arc, "layer") == "Edge.Cuts"
            and all(abs(dist(centre, items(arc, k)[0][1:]) - 2.4) < 0.00001
                    for k in ("start", "mid", "end"))
            for arc in items(pcb, "gr_arc")
        ):
            problems.append(f"Check 2.4 mm corner at {centre}")
    runs = check_routing(pcb, problems)
    stage = fab.parent / "trimmed"
    shutil.copytree(board.parent, stage, ignore=shutil.ignore_patterns("*.kicad_prl", "*-backups"))
    test = stage / board.name
    # Match the derived footprint only in this disposable library.
    library = stage / "RTC_XIAO.pretty"
    source = library / "Qwiic_SM04B_SRSS_TB.kicad_mod"
    footprint = sexpdata.loads(source.read_text())
    contacts_only(footprint)
    (library / f"{footprint[1]}.kicad_mod").write_text(sexpdata.dumps(footprint))
    shorten(pcb)
    test.write_text(sexpdata.dumps(pcb))
    result = {
        "cut_from_vusb_mm": CUT,
        "omitted": ["H1", "H2", "J4 socket and anchor pads"],
        "pad_assignments_match_original": actual == baseline,
        "pad_assignments_match_revision": actual == expected,
        "removed_assignments": sorted((baseline - actual).elements()),
        "added_assignments": sorted((actual - baseline).elements()),
        "straight_exits_mm": runs,
    }
    for mode, flags in (("saved", []), ("refill", ["--refill-zones"])):
        output = stage / "trim.json"
        cli("pcb", "drc", "--severity-all", "--all-track-errors", "--format", "json",
            *flags, "-o", output, test)
        check = json.loads(output.read_text())
        full = json.loads((report / f"drc-{mode}.json").read_text())
        extra = sum((findings(check) - findings(full)).values())
        opens = len(check["unconnected_items"])
        result[mode] = {"violations": len(check["violations"]), "additional": extra, "opens": opens}
        if extra or opens:
            problems.append(f"Check trimmed PCB - {mode}")
    cli("pcb", "export", "gerbers", "-l", "F.Cu,B.Cu", "--check-zones", "-o", str(stage) + "/", test)
    cli("pcb", "export", "drill", "--excellon-separate-th", "-o", str(stage) + "/", test)
    plated = next(fab.glob("*-PTH.drl"))
    result["plated_drills_identical"] = drills(plated) == drills(stage / plated.name)
    if not result["plated_drills_identical"]:
        problems.append("Plated holes changed on trim")
    for side in ("gtl", "gbl"):
        path = next(fab.glob("*." + side))
        # Exclude only J4's two isolated anchor flashes before polygon union.
        # Combining then clipping changes how Gerber arcs are rounded.
        objects = GerberFile.open(path).objects
        anchors = [
            obj for obj in objects
            if isinstance(obj.attrs, dict) and obj.attrs.get(".P") == ("J4", "")
        ]
        if len(anchors) != (2 if side == "gtl" else 0) or any(
            obj.bounding_box(MM)[1][1] >= -CUT for obj in anchors
        ):
            problems.append(f"Check {side} J4 anchors")
        retained = compose(obj for obj in objects if obj not in anchors)
        margin = round(CUT + retained.bounds[1], 6)
        delta = round(retained.symmetric_difference(artwork(stage / path.name)).area, 8)
        result[side] = {"copper_to_cut_mm": margin, "retained_copper_xor_mm2": delta}
        if margin < 0.5 or delta:
            problems.append(f"Check {side} copper at trim")
    return result, problems
