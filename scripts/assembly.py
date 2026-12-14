"""Two assembly options for purchasing and placement from native KiCad IPC-2581 and POS."""

import csv
import re
import shutil
import xml.etree.ElementTree as ET
from collections import Counter
from pathlib import Path

from gerbonara import GerberFile
from drawing import drawing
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
    original = read(REVIEW / "Centroid_No_RTC.csv")
    approved = {r["Ref"]: (r["Val"], r["Package"]) for r in original}
    require(len(approved) == len(original) == 9, "Check archived centroid")
    approved["R6"] = approved["R3"]
    require(set(parts) == set(approved) | {"J1", "J2", "U1"}, "Review IPC population")
    require(parts["U1"] == ("RV-3032-C7", "RV3032_C7", "RV-3032-C7 TA QC"),
            "Review U1 ordering code and package")
    positions = read(pos)
    require(
        Counter(r["Ref"] for r in positions) == Counter([*approved, "U1"]), "Review SMT population"
    )
    fitted = [r for r in positions if r["Ref"] != "U1"]
    u1 = next(r for r in positions if r["Ref"] == "U1")
    require(tuple(float(u1[k]) for k in ("PosX", "PosY", "Rot")) == (8.9, -12, 0),
            "Check U1 centroid and rotation")
    for row in positions:
        ref = row["Ref"]
        old = approved[ref] if ref != "U1" else parts["U1"][:2]
        require(
            row["Side"] == "top"
            and parts[ref][:2] == (row["Val"], row["Package"]) == old,
            f"Review part selection for {ref}",
        )
    bom = []
    for line in read(REVIEW / "BOM_No_RTC.csv"):
        refs = line["Designator"].split(",")
        if refs == ["R3", "R5"]:
            require(line["Manufacturer_Part_Number"] == "RC0603FR-0710KL", "Review 10k MPN")
            refs.append("R6")
        require(
            set(refs) <= approved.keys() and len({parts[r] for r in refs}) == 1,
            f"Review BOM group {refs}",
        )
        value, package, mpn = parts[refs[0]]
        require(not mpn or mpn == line["Manufacturer_Part_Number"], f"MPN mismatch {refs}")
        bom.append(
            {**line, "Designator": ",".join(refs), "Quantity_per_board": str(len(refs)),
             "Value": value, "Footprint": package}
        )
    require(
        Counter(ref for line in bom for ref in line["Designator"].split(","))
        == Counter(approved.keys()),
        "BOM and positions differ",
    )
    rtc = {
        "Item": str(len(bom) + 1), "Designator": "U1", "Quantity_per_board": "1",
        "Manufacturer": "Micro Crystal AG", "Manufacturer_Part_Number": parts["U1"][2],
        "Description": "I2C real-time clock with integrated crystal",
        "Package": "C7 ceramic 3.2 x 1.5 mm", "Mounting": "SMD", "Side": "Top",
        "Value": parts["U1"][0], "Footprint": parts["U1"][1],
    }
    symbols = read(schematic_bom)
    by_ref = {line["Reference"]: line for line in symbols}
    require(len(symbols) == len(parts) and set(by_ref) == set(parts), "Schematic BOM population")
    require({r for r, v in by_ref.items() if v["Assembly"] == "Omit"} == {"J1", "J2"},
            "Review header population")
    codes = {"100nF": "104", "4k7": "472", "10k": "103", "330R": "331"}
    for line in [*bom, rtc]:
        line["EIA"] = codes.get(line["Value"], "")
        for ref in line["Designator"].split(","):
            sym = by_ref[ref]
            require((sym["Value"], sym["Footprint"], sym["MPN"], sym["EIA"]) ==
                    (line["Value"], "RTC_XIAO:" + line["Footprint"],
                     line["Manufacturer_Part_Number"], line["EIA"]),
                    f"Review schematic and purchasing fields for {ref}")
            require(parts[ref][2] == sym["MPN"], f"Review PCB MPN for {ref}")
    stencil(paste, out / "No_RTC-F_Paste.gtp", set(approved))
    shutil.copyfile(paste, out / "With_RTC-F_Paste.gtp")
    variants = {}
    for variant, rows, lines in [
        ("With_RTC", positions, [*bom, rtc]), ("No_RTC", fitted, bom)
    ]:
        file = out / f"{variant}-F_Paste.gtp"
        placed = {r["Ref"] for r in rows}
        counts = Counter(o.attrs[".C"][0] for o in GerberFile.open(file).objects)
        require(set(counts) == placed and counts["U1"] == (8 if "U1" in placed else 0),
                f"Check {variant} stencil")
        require(Counter(ref for r in lines for ref in r["Designator"].split(",")) ==
                Counter(placed), f"Check {variant} purchasing")
        write(out / f"BOM_{variant}.csv", lines)
        write(out / f"Centroid_{variant}.csv", rows)
        drawing(paste.parent, positions, lines, out / f"Top_{variant}")
        variants[variant] = {"top_placements": len(rows), "purchasing_lines": len(lines),
                             "stencil_flashes": counts.total()}

    return {
        "bom_matches_review": [
            {k: row[k] for k in row if k not in ("Value", "Footprint", "EIA")} for row in bom
        ]
        == read(REVIEW / "BOM_No_RTC.csv"),
        "centroid_matches_review": {r["Ref"]: r for r in fitted} == {
            r["Ref"]: r for r in original
        },
        "rtc_mpn": parts["U1"][2],
        **variants,
    }
