"""Assembly options for purchasing and placement from native KiCad IPC-2581 and POS."""

import csv
import re
import shutil
import xml.etree.ElementTree as ET
from collections import Counter
from pathlib import Path
from typing import NamedTuple

from gerbonara import GerberFile
from drawing import drawing
from plots import MM, artwork, geometry
from shapely import union_all


class Variant(NamedTuple):
    name: str
    rtc: bool
    marked: bool


VARIANTS = (
    Variant("With_RTC", True, False),
    Variant("With_RTC_WWW", True, True),
    Variant("No_RTC", False, True),
)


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
    expected_counts = {ref: 6 if ref.startswith("J") else 2 for ref in fitted}
    require(counts == expected_counts, "Stencil population mismatch")
    removed = [geometry(p) for o in full if o.attrs[".C"] == ("U1",) for p in o.to_primitives(MM)]
    expected = artwork(source).difference(union_all(removed))
    require(
        artwork(output).symmetric_difference(expected).area < 1e-7,
        "Unexpected paste geometry change",
    )


def assemble(xml, pos, paste, out, schematic_bom):
    # Reconcile KiCad IPC-2581, schematic BOM, native POS and purchasing data.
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
        "R3": "10k", "R4": "330R", "R5": "10k", "R6": "10k",
    }.items():
        require(name in parts and parts[name][0] == expected, f"Check RTC circuit value for {name}")
    symbols = read(schematic_bom)
    by_ref = {line["Reference"]: line for line in symbols}
    require(len(symbols) == len(parts) and set(by_ref) == set(parts), "Schematic BOM population")
    omit = {r for r, v in by_ref.items() if v["Assembly"] == "Omit"}
    require(omit == {"J1", "J2"}, "Review header population")
    placed = set(parts) - omit
    require(placed == {"J3", "J4", "C1", "C2", "R1", "R2", "R3", "R4", "R5", "R6", "U1"},
            "Review IPC population")
    require(parts["U1"] == ("RV-3032-C7", "RV3032_C7", "RV-3032-C7 TA QC"),
            "Review U1 ordering code and package")
    positions = read(pos)
    require(Counter(r["Ref"] for r in positions) == Counter(placed), "Review SMT population")
    codes = {"100nF": "104", "4k7": "472", "10k": "103", "330R": "331"}
    for row in positions:
        ref = row["Ref"]
        value, package, mpn = parts[ref]
        sym = by_ref[ref]
        require(row["Side"] == "top" and (value, package) == (row["Val"], row["Package"]),
                f"Review part selection for {ref}")
        require((sym["Value"], sym["Footprint"], sym["MPN"], sym["EIA"]) ==
                (value, "RTC_XIAO:" + package, mpn, codes.get(value, "")),
                f"Review schematic and purchasing fields for {ref}")
        if ref == "U1":
            require(tuple(float(row[k]) for k in ("PosX", "PosY", "Rot")) == (8.9, -12, 0),
                    "Check U1 centroid and rotation")

    # Source refs and quantities from the design. The catalogue supplies purchasing details.
    catalogue = read(Path("assembly/parts.csv"))
    numbers = [line["Manufacturer_Part_Number"] for line in catalogue]
    require(len(set(numbers)) == len(numbers) and set(numbers) == {parts[r][2] for r in placed},
            "Check catalogue against placed MPNs")
    stencil(paste, out / "No_RTC-F_Paste.gtp", placed - {"U1"})
    variants = {}
    for option in VARIANTS:
        variant = option.name
        rows = [row for row in positions if option.rtc or row["Ref"] != "U1"]
        fitted = {r["Ref"] for r in rows}
        lines = []
        for part in catalogue:
            refs = sorted(r for r in fitted if parts[r][2] == part["Manufacturer_Part_Number"])
            if not refs:
                continue
            require(len({parts[r] for r in refs}) == 1, f"Inconsistent BOM group {refs}")
            value, package, _ = parts[refs[0]]
            lines.append({
                "Item": str(len(lines) + 1), "Designator": ",".join(refs),
                "Quantity_per_board": str(len(refs)), **part, "Mounting": "SMD", "Side": "Top",
                "Value": value, "Footprint": package, "EIA": by_ref[refs[0]]["EIA"],
            })
        file = out / f"{variant}-F_Paste.gtp"
        if option.rtc:
            shutil.copyfile(paste, file)
        counts = Counter(o.attrs[".C"][0] for o in GerberFile.open(file).objects)
        require(counts == Counter({r: 8 if r == "U1" else 6 if r in ("J3", "J4") else 2
                                   for r in fitted}), f"Check {variant} stencil")
        require(Counter(ref for line in lines for ref in line["Designator"].split(",")) ==
                Counter(fitted), f"Check {variant} purchasing")
        write(out / f"BOM_{variant}.csv", lines)
        write(out / f"Centroid_{variant}.csv", rows)
        drawing(paste.parent, positions, lines, out / f"Top_{variant}", option)
        variants[variant] = {"top_placements": len(rows), "purchasing_lines": len(lines),
                             "stencil_flashes": counts.total(), "rear_order_mark": option.marked}

    return {"rtc_mpn": parts["U1"][2], **variants}
