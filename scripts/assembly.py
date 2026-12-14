"""RTC-excluded purchasing and placement from native KiCad IPC-2581 and POS."""

import csv
import re
import xml.etree.ElementTree as ET
from collections import Counter
from pathlib import Path

from gerbonara import GerberFile
from plots import MM, artwork, geometry
from shapely import union_all

REVIEW = Path("assembly")


def read(path):
    with path.open(newline="") as f:
        return list(csv.DictReader(f))


def write(path, rows):
    with path.open("w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator="\n")
        w.writeheader()
        w.writerows(rows)


def require(ok, message):
    if not ok:
        raise ValueError(message)


def stencil(source, output, fitted):
    # Only accept the isolated KiCad X2 component block of eight flashes.
    data, n = re.subn(
        rb"%TO\.C,U1\*%\n(?:X-?\d+Y-?\d+D03\*\n){8}%TD\*%\n",
        b"G04 Review stencil - U1 excluded*\n",
        source.read_bytes(),
    )
    require(n == 1, "Unexpected U1 aperture block")
    output.write_bytes(data)
    full = GerberFile.open(source).objects
    selected = GerberFile.open(output).objects
    counts = Counter(o.attrs[".C"][0] for o in selected)
    require(set(counts) == fitted and len(selected) == 26, "Stencil population mismatch")
    removed = [geometry(p) for o in full if o.attrs[".C"] == ("U1",) for p in o.to_primitives(MM)]
    expected = artwork(source).difference(union_all(removed))
    require(
        artwork(output).symmetric_difference(expected).area < 1e-7,
        "Unexpected paste geometry change",
    )


def assemble(xml, pos, paste, out):
    # IPC-2581 carries the board values. The purchasing fields for passives
    # exist only in the original BOM. Reject any ambiguous or changed mapping.
    parts = {}
    for item in ET.parse(xml).iterfind(".//{*}BomItem"):
        fields = {
            x.get("textualCharacteristicName"): x.get("textualCharacteristicValue")
            for x in item.iterfind(".//{*}Textual")
        }
        for pin in item.findall("{*}RefDes"):
            ref = pin.get("name")
            if pin.get("populate") == "true":
                require(ref not in parts, f"Duplicate IPC reference {ref}")
                parts[ref] = (fields["Value"], pin.get("packageRef"), fields.get("MPN"))
    for name, expected in {
        "U1": "RV-3032-C7", "C1": "100nF", "C2": "100nF", "R1": "4k7", "R2": "4k7",
        "R3": "10k", "R4": "330R", "R5": "10k",
    }.items():
        require(name in parts and parts[name][0] == expected, f"Check RTC circuit value for {name}")
    original = read(REVIEW / "Centroid_No_RTC.csv")
    approved = {r["Ref"]: r for r in original}
    require(
        len(approved) == len(original) == 9 and set(parts) == set(approved) | {"J1", "J2", "U1"},
        "Review IPC population",
    )
    positions = read(pos)
    require(
        Counter(r["Ref"] for r in positions) == Counter([*approved, "U1"]), "Review SMT population"
    )
    fitted = [r for r in positions if r["Ref"] != "U1"]
    for row in fitted:
        ref = row["Ref"]
        old = approved[ref]
        require(
            row["Side"] == "top"
            and parts[ref][:2] == (row["Val"], row["Package"]) == (old["Val"], old["Package"]),
            f"Review part selection for {ref}",
        )
    bom = []
    for line in read(REVIEW / "BOM_No_RTC.csv"):
        refs = line["Designator"].split(",")
        require(
            set(refs) <= approved.keys() and len({parts[r] for r in refs}) == 1,
            f"Review BOM group {refs}",
        )
        value, package, mpn = parts[refs[0]]
        require(not mpn or mpn == line["Manufacturer_Part_Number"], f"MPN mismatch {refs}")
        bom.append(
            {**line, "Quantity_per_board": str(len(refs)), "Value": value, "Footprint": package}
        )
    require(
        Counter(ref for line in bom for ref in line["Designator"].split(","))
        == Counter(approved.keys()),
        "BOM and positions differ",
    )
    write(out / "BOM_No_RTC.csv", bom)
    write(out / "Centroid_No_RTC.csv", fitted)
    stencil(paste, out / "No_RTC-F_Paste.gtp", set(approved))
    drawing(paste, positions, out / "Top_No_RTC.svg")
    return {
        "bom_matches_review": [
            {k: row[k] for k in row if k not in ("Value", "Footprint")} for row in bom
        ]
        == read(REVIEW / "BOM_No_RTC.csv"),
        "centroid_matches_review": {r["Ref"]: r for r in fitted} == approved,
        "top_placements": len(fitted),
        "purchasing_lines": len(bom),
        "native_paste_flashes": len(GerberFile.open(paste).objects),
        "stencil_flashes": len(GerberFile.open(out / "No_RTC-F_Paste.gtp").objects),
    }


def drawing(paste, positions, destination):
    """Top view in the same absolute coordinate system as the placement file."""
    from plots import drills
    from shapely import get_parts

    fab = paste.parent
    outline = artwork(next(fab.glob("*.gm1")))

    # Trace the outer edge of the profile stroke, with positive Y pointing down.
    def path(poly, colour):
        coords = " ".join(f"{x:.4f},{-y:.4f}" for x, y in poly.exterior.coords)
        return f'<polygon points="{coords}" fill="{colour}"/>'

    svg = [
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 23 33" width="552" height="792">',
        "<title>M7OJC RV3032 RTC 0.1 - top assembly review</title>",
        '<rect width="23" height="33" fill="#f4f7fa"/>',
        '<g font-family="Helvetica,Arial,sans-serif" fill="#16324c">',
        '<text x="2.6" y="1.9" font-size="1.12" font-weight="bold">M7OJC RV3032 RTC</text>',
        '<text x="2.6" y="3.2" font-size=".75">0.1  /  TOP  /  ASSEMBLY REVIEW</text>',
        '<g transform="translate(2.6 4.5)">',
        path(outline, "#154f4c"),
    ]
    for f in fab.glob("*.drl"):
        for x, y, d in drills(f):
            if d >= 1:
                svg.append(f'<circle cx="{x}" cy="{-y}" r="{d / 2}" fill="#f4f7fa"/>')
    for flash in get_parts(artwork(destination.parent / "No_RTC-F_Paste.gtp")):
        svg.append(path(flash.simplify(0.003), "#9ddbc9"))
    for r in positions:
        ref = r["Ref"]
        colour = "#ffd398" if ref == "U1" else "#ffffff"
        label = "U1 omit" if ref == "U1" else ref
        svg.append(
            f'<text x="{r["PosX"]}" y="{-float(r["PosY"]) + 0.22:.3f}" text-anchor="middle" '
            f'font-size=".66" font-weight="bold" fill="{colour}">{label}</text>'
        )
    svg.extend(
        [
            "</g>",
            '<text x="2.6" y="31.2" font-size=".73">9 placements  /  Omit J1, J2 and U1</text>',
            '<text x="2.6" y="32.2" font-size=".60">Reference positions only. See centroid for rotation.</text>',
            "</g></svg>",
        ]
    )
    destination.write_text("\n".join(svg) + "\n")
