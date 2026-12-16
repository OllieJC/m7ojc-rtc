"""RESOWares RV3032 RTC 0.1. Run from the repository root via make."""

import argparse
import hashlib
import json
import shutil
import subprocess
import tempfile
from collections import Counter
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

import sexpdata
from PIL import Image
from plots import inspect_plots
from trim import inspect_trim, items, shorten

from assembly import VARIANTS, assemble, require
from audit import compare, compare_pins
from drawing import fabrication

STEM = "rv3032_xiao"
LAYERS = "F.Cu,B.Cu,F.Paste,B.Paste,F.Silkscreen,B.Silkscreen,F.Mask,B.Mask,Edge.Cuts"
NAME = "RESOWares_RV3032_RTC_0.1"
MARK = ("--define-var", "ORDER_MARK=WayWayWay")
BUILD = Path("build")
BASE = Path("design")


def cli(*args):
    proc = subprocess.run(["kicad-cli", *args], stdout=subprocess.PIPE, text=True, check=False)
    if proc.returncode:
        print(proc.stdout)
        proc.check_returncode()
    return proc.stdout.strip()


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def render(board, work):
    # Resolve assembly models in a scratch copy. Board bytes stay intact.
    contents = sexpdata.loads(board.read_text())
    models = {}
    for footprint in items(contents, "footprint"):
        props = {p[1]: p[2] for p in items(footprint, "property")}
        for model in items(footprint, "model"):
            models[props["Reference"]] = model[1]
    views = [
        ("front", "top", "0,0,0", 1440, 1960, "0.88"),
        ("rear", "bottom", "0,0,0", 1440, 1960, "0.88"),
        ("rear-www", "bottom", "0,0,0", 1440, 1960, "0.88"),
        ("assembly-no-rtc", "top", "-33,0,28", 2048, 2048, "0.84"),
        ("assembly", "top", "-33,0,28", 2048, 2048, "0.84"),
        ("fitted", "top", "0,0,0", 1440, 1960, "0.88"),
        ("trimmed", "top", "-33,0,28", 2048, 2048, "0.71"),
    ]
    stage = work / "render"
    stage.mkdir()
    pcb = stage / board.name
    shutil.copyfile(board, pcb)
    shutil.copyfile(board.with_suffix(".kicad_pro"), pcb.with_suffix(".kicad_pro"))
    for name, side, angle, w, h, zoom in views:
        if name in ("assembly-no-rtc", "assembly"):
            fitted = {"R1", "R2", "R3", "R4", "R5", "R6", "C1", "C2", "J3", "J4"}
            require(models.keys() - {"J1", "J2", "U1"} == fitted, "Review 3D population")
            # The bare views use no models. Add the RTC only for the fitted views.
            for ref in sorted(fitted) if name == "assembly-no-rtc" else ["U1"]:
                path = models[ref]
                require(path.startswith("${KIPRJMOD}/3dmodels/"), f"Review {ref} model path")
                relative = Path(path.removeprefix("${KIPRJMOD}/"))
                require(".." not in relative.parts, "Unexpected model path")
                (stage / relative).parent.mkdir(exist_ok=True)
                shutil.copyfile(board.parent / relative, stage / relative)
        if name == "trimmed":
            shorten(contents)
            pcb.write_text(sexpdata.dumps(contents))
        out = stage / f"{name}.png"
        print(f"Rendering {name}", flush=True)
        cli(
            "pcb",
            "render",
            *(MARK if name == "rear-www" else ()),
            "--width",
            str(w),
            "--height",
            str(h),
            "--side",
            side,
            "--quality",
            "high",
            "--background",
            "transparent",
            "--rotate",
            angle,
            "--zoom",
            zoom,
            "-o",
            out,
            pcb,
        )
        with Image.open(out) as img:
            x0, y0, x1, y1 = img.getchannel("A").getbbox()
            require(min(x0, y0, w - x1, h - y1) > 6, "Clipped preview")
    install(stage.glob("*.png"), BUILD / "previews")


def install(paths, destination):
    destination.mkdir(exist_ok=True, parents=True)
    for path in paths:
        shutil.copyfile(path, destination / path.name)


def validation(board, report):
    schematic = board.with_suffix(".kicad_sch")
    problems = []
    require(board.with_suffix(".kicad_pro").is_file(), "Missing project settings")
    require(schematic.is_file(), "Missing schematic")
    project = json.loads(board.with_suffix(".kicad_pro").read_text())
    require(project.get("text_variables", {}).get("ORDER_MARK") == "",
            "Set ORDER_MARK to an empty string for the standard board")
    cli("sch", "erc", "--format", "json", "--severity-all", "-o", report / "erc.json", schematic)
    erc = json.loads((report / "erc.json").read_text())
    counts = {"erc": sum(len(sheet["violations"]) for sheet in erc["sheets"])}
    print("ERC findings", counts["erc"])
    if counts["erc"]:
        problems.append("Check ERC findings")
    fields = "Reference,Value,Footprint,MPN,EIA,Assembly"
    cli("sch", "export", "bom", "--fields", fields, "--labels", fields,
        "-o", report / "schematic-bom.csv", schematic)
    xml = report.parent / "circuit.xml"
    cli("sch", "export", "netlist", "--format", "kicadxml", "-o", xml, schematic)
    counts["pin_check"] = compare_pins(board, xml, report)
    if counts["pin_check"]["differences"]:
        problems.append("Schematic pin nets differ from board")
    for title, flags in [("saved", []), ("refill", ["--refill-zones"]), ("www", list(MARK))]:
        flags.append("--schematic-parity")
        path = report / f"drc-{title}.json"
        cli(
            "pcb",
            "drc",
            "--severity-all",
            "--all-track-errors",
            "--format",
            "json",
            *flags,
            "-o",
            path,
            board,
        )
        data = json.loads(path.read_text())
        counts[title] = {k: len(data[k]) for k in
                         ("violations", "unconnected_items", "schematic_parity")}
        findings = Counter(
            f["severity"]
            for group in ["violations", "unconnected_items", "schematic_parity"]
            for f in data[group]
        )
        print(title, counts[title])
        if findings:
            problems.append(
                f"DRC {title} - "
                + ", ".join(f"{n} {s}{'s' if n != 1 else ''}" for s, n in findings.items())
            )
    cli("pcb", "export", "stats", "--format", "json", "-o", report / "stats.json", board)
    return problems, counts


def archive(path, files):
    with ZipFile(path, "w") as z:
        for source, name in sorted(files, key=lambda pair: pair[1]):
            z.writestr(ZipInfo(name), source.read_bytes(), compress_type=ZIP_DEFLATED)
    with ZipFile(path) as z:
        require(z.testzip() is None and len(z.namelist()) == len(files), "Bad ZIP")


def package(board, fab, asm, marked, summary, destination):
    destination.mkdir()
    diagram = asm / "Schematic.pdf"
    cli("sch", "export", "pdf", "--exclude-pdf-property-popups", "--no-background-color",
        "-o", diagram, board.with_suffix(".kicad_sch"))
    layers = [p for p in fab.iterdir() if p.suffix not in (".zip", ".gbrjob")]
    require(len(layers) == 11, "Expected nine Gerbers and two drills")
    fabrication(fab)
    specs = fab / "Fabrication.pdf"
    def layers_for(use_mark, paste=None):
        files = []
        for layer in layers:
            source = layer
            if use_mark and layer.suffix == ".gbo":
                source = marked
            if paste is not None and layer.suffix == ".gtp":
                source = paste
            files.append((source, layer.name))
        return files

    for suffix, use_mark in [("", False), ("_WWW", True)]:
        archive(
            fab / f"{NAME}_PCBWay_Fab{suffix}_REVIEW.zip",
            layers_for(use_mark) + [(specs, specs.name),
                (Path("manufacturing/README.md"), "FABRICATION.md"), (summary, "checks.json")],
        )
    for option in VARIANTS:
        variant = option.name
        paste = asm / f"{variant}-F_Paste.gtp"
        files = [asm / name for name in (f"BOM_{variant}.csv", f"Centroid_{variant}.csv",
                                         f"Top_{variant}.pdf", diagram.name)]
        archive(
            asm / f"{NAME}_PCBWay_{variant}_REVIEW.zip",
            [(p, p.name) for p in [*files, paste, asm / f"Top_{variant}.svg"]]
            + [(Path("assembly/README.md"), "ASSEMBLY.md"), (summary, "checks.json")],
        )
        artwork = destination.parent / f"Gerbers_{variant}.zip"
        archive(artwork, layers_for(option.marked, paste))
        archive(destination / f"{NAME}_{variant}.zip",
                [(p, p.name) for p in [artwork, *files, specs]])


def signature(board):
    return {suffix: digest(board.with_suffix(".kicad_" + suffix))
            for suffix in ("pcb", "sch", "pro")}


def evaluate(board, work, packages, version):
    source_hashes = signature(board)
    report, fab, asm, refill = [
        work / n for n in ("verification", "manufacturing", "assembly", "refill")
    ]
    for folder in (report, fab, asm, refill):
        folder.mkdir()
    problems, electrical = validation(board, report)
    install(report.iterdir(), BUILD / "verification")
    cli("pcb", "export", "gerbers", "-l", LAYERS, "-o", str(fab) + "/", board)
    cli("pcb", "export", "drill", "--excellon-separate-th", "-o", str(fab) + "/", board)
    cli(
        "pcb",
        "export",
        "gerbers",
        "-l",
        "F.Cu,B.Cu",
        "--check-zones",
        "-o",
        str(refill) + "/",
        board,
    )
    xml, pos = work / "ipc.xml", work / "pos.csv"
    cli("pcb", "export", "ipc2581", "--bom-col-mfg-pn", "MPN", "--bom-rev", "0.1", "-o", xml, board)
    cli(
        "pcb",
        "export",
        "pos",
        "--units",
        "mm",
        "--side",
        "both",
        "--format",
        "csv",
        "--smd-only",
        "--exclude-dnp",
        "-o",
        pos,
        board,
    )
    # Generate only the alternate rear silkscreen. All other layers are shared.
    marked_dir = work / "www"
    marked_dir.mkdir()
    cli("pcb", "export", "gerbers", *MARK, "-l", "B.Silkscreen",
        "-o", str(marked_dir) + "/", board)
    [marked] = marked_dir.glob("*.gbo")
    results, issues = inspect_plots(fab, refill, marked)
    results["trim"], trim_issues = inspect_trim(board, fab, report, cli)
    problems.extend(trim_issues)
    problems.extend(issues)
    parts = assemble(xml, pos, fab / f"{STEM}-F_Paste.gtp", asm, report / "schematic-bom.csv")
    results["layout_comparison"] = compare(fab, asm, marked)
    for filename in results["layout_comparison"]["changed"]:
        reference = results["layout_comparison"]["commit"][:7]
        problems.append(f"{filename} differs from layout {reference}")
    summary = report / "checks.json"
    summary.write_text(
        json.dumps(
            {
                "project": "RESOWares RV3032 RTC",
                "version": "0.1",
                "kicad": version,
                "board_sha256": source_hashes["pcb"],
                "schematic_sha256": source_hashes["sch"],
                "project_sha256": source_hashes["pro"],
                "status": "BLOCKED" if problems else "Checks passed - supplier review pending",
                "electrical": electrical,
                "findings": problems,
                **results,
                "assembly": parts,
            },
            indent=2,
        )
        + "\n"
    )
    install([summary], BUILD / "verification")
    if packages and not problems:
        package(board, fab, asm, marked, summary, work / "packages")
        require(signature(board) == source_hashes, "Design changed during export")
        install((work / "packages").iterdir(), BUILD / "packages")
        install(fab.iterdir(), BUILD / "manufacturing")
        install(asm.iterdir(), BUILD / "assembly")
    for reason in problems:
        print("-", reason)
    return problems


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("task", choices=["check", "previews", "pcbway"])
    parser.add_argument("--design", type=Path, default=BASE)
    args = parser.parse_args()
    board = args.design / f"{STEM}.kicad_pcb"
    version = cli("version")
    require(version.startswith("10."), "Use KiCad 10")
    before = digest(board)
    BUILD.mkdir(exist_ok=True)
    issues = []
    with tempfile.TemporaryDirectory(dir=BUILD) as temp:
        if args.task == "previews":
            render(board, Path(temp))
        else:
            issues = evaluate(board, Path(temp), args.task == "pcbway", version)
            if args.task == "pcbway" and not issues:
                print("Supplier packages in build/packages")
    require(before == digest(board), "Board changed while running")
    if issues:
        raise SystemExit("Validation blocked - see build/verification")


if __name__ == "__main__":
    main()
