"""Check the independent KiCad exports against the design and the v0.1 layout."""

import csv
import hashlib
import io
import json
import xml.etree.ElementTree as ET
from pathlib import Path

import sexpdata

from trim import field, items, ref

BASELINE = Path("verification/layout-6470117.json")


def plot_hash(path):
    # KiCad writes the export time twice. Retain all other X2 and drill records.
    dates = (b"%TF.CreationDate,", b"G04 Created by KiCad (PCBNEW ",
             b"; DRILL file KiCad ", b"; #@! TF.CreationDate,")
    records = [line for line in path.read_bytes().splitlines() if not line.startswith(dates)]
    return hashlib.sha256(b"\n".join(records)).hexdigest()


def table_hash(path):
    # Check EIA directly against the schematic and keep the reference CSV schema.
    with path.open(newline="") as source:
        rows = csv.DictReader(source)
        out = io.StringIO()
        writer = csv.DictWriter(out, [key for key in rows.fieldnames if key != "EIA"],
                                extrasaction="ignore", lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    return hashlib.sha256(out.getvalue().encode()).hexdigest()


def hashes(fab, asm):
    plots = [p for p in fab.iterdir() if p.suffix not in (".zip", ".gbrjob", ".pdf")]
    return {
        **{p.name: plot_hash(p) for p in sorted(plots + list(asm.glob("*.gtp")))},
        **{p.name: table_hash(p) for p in sorted(asm.glob("*.csv"))},
    }


def compare(fab, asm, marked):
    reference = json.loads(BASELINE.read_text())
    current = hashes(fab, asm)
    # The approved v0.1 reference is the marked board. The plain rear layer
    # is verified stroke by stroke in check_order_mark().
    previous = reference["sha256"]
    current[marked.name] = plot_hash(marked)
    for name, digest in list(previous.items()):
        if "With_RTC" in name:
            previous[name.replace("With_RTC", "With_RTC_WWW")] = digest
    changes = sorted(k for k in current.keys() | previous.keys()
                     if current.get(k) != previous.get(k))
    return {"commit": reference["commit"], "files_checked": len(current), "changed": changes}


def compare_pins(board, xml, report):
    """Compare every pin, including the unused XIAO pins."""
    sch = {}
    for net in ET.parse(xml).iterfind("./nets/net"):
        for pin in net.findall("node"):
            name = f"{pin.attrib['ref']}.{pin.attrib['pin']}"
            if name in sch:
                raise ValueError(f"Repeated schematic pin {name}")
            sch[name] = net.attrib["name"]
    pcb = {}
    count = 0
    for part in items(sexpdata.loads(board.read_text()), "footprint"):
        for pad in items(part, "pad"):
            if not pad[1]:
                continue
            count += 1
            name = f"{ref(part)}.{pad[1]}"
            net = field(pad, "net")
            if pcb.setdefault(name, net) != net:
                raise ValueError(f"Inconsistent duplicate pads for {name}")
    different = sorted(k for k in sch.keys() | pcb.keys() if sch.get(k) != pcb.get(k))
    if not sch or not pcb:
        raise ValueError("Empty netlist")
    (report / "pin-nets.json").write_text(json.dumps(sch, indent=2, sort_keys=True) + "\n")
    return {"schematic_pins": len(sch), "numbered_pads": count, "differences": different}
