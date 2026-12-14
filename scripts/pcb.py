"""M7OJC RV3032 RTC 0.1. Run from the repository root via make."""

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

from assembly import assemble, require

STEM = "rv3032_xiao"
LAYERS = "F.Cu,B.Cu,F.Paste,B.Paste,F.Silkscreen,B.Silkscreen,F.Mask,B.Mask,Edge.Cuts"
NAME = "M7OJC_RV3032_RTC_0.1"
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
        ("assembly-no-rtc", "top", "-33,0,28", 2048, 2048, "0.84"),
        ("assembly", "top", "-33,0,28", 2048, 2048, "0.84"),
        ("fitted", "top", "0,0,0", 1440, 1960, "0.88"),
        ("trimmed", "top", "-33,0,28", 2048, 2048, "0.71"),
    ]
    stage = work / "render"
    stage.mkdir()
    pcb = stage / board.name
    shutil.copyfile(board, pcb)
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
    if not board.with_suffix(".kicad_pro").is_file():
        problems.append("Project settings missing - KiCad defaults active")
    if not schematic.exists():
        problems.append("Schematic missing - ERC, parity and schematic BOM blocked")
    else:
        cli(
            "sch", "erc", "--format", "json", "--severity-all", "-o", report / "erc.json", schematic
        )
        erc = json.loads((report / "erc.json").read_text())
        if any(sheet["violations"] for sheet in erc["sheets"]):
            problems.append("Check ERC findings")
        cli("sch", "export", "bom", "-o", report / "schematic-bom.csv", schematic)
    for title, flags in [("saved", []), ("refill", ["--refill-zones"])]:
        if schematic.exists():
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
        counts = Counter(
            f["severity"]
            for group in ["violations", "unconnected_items", "schematic_parity"]
            for f in data[group]
        )
        print(title, dict(counts), "unconnected", len(data["unconnected_items"]))
        if counts:
            problems.append(
                f"DRC {title} - "
                + ", ".join(f"{n} {s}{'s' if n != 1 else ''}" for s, n in counts.items())
            )
    cli("pcb", "export", "stats", "--format", "json", "-o", report / "stats.json", board)
    return problems


def archive(path, files):
    with ZipFile(path, "w") as z:
        for source, name in sorted(files, key=lambda pair: pair[1]):
            z.writestr(ZipInfo(name), source.read_bytes(), compress_type=ZIP_DEFLATED)
    with ZipFile(path) as z:
        require(z.testzip() is None and len(z.namelist()) == len(files), "Bad ZIP")


def package(fab, asm, summary):
    archive(
        fab / f"{NAME}_PCBWay_Fab_REVIEW.zip",
        [(p, p.name) for p in fab.iterdir() if p.suffix not in (".zip", ".gbrjob")]
        + [(Path("manufacturing/README.md"), "FABRICATION.md"), (summary, "checks.json")],
    )
    for variant in ("With_RTC", "No_RTC"):
        files = [f"BOM_{variant}.csv", f"Centroid_{variant}.csv",
                 f"{variant}-F_Paste.gtp", f"Top_{variant}.svg"]
        archive(
            asm / f"{NAME}_PCBWay_{variant}_REVIEW.zip",
            [(asm / name, name) for name in files]
            + [(Path("assembly/README.md"), "ASSEMBLY.md"), (summary, "checks.json")],
        )


def evaluate(board, work, packages, version):
    report, fab, asm, refill = [
        work / n for n in ("verification", "manufacturing", "assembly", "refill")
    ]
    for folder in (report, fab, asm, refill):
        folder.mkdir()
    problems = validation(board, report)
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
    results, issues = inspect_plots(fab, refill)
    results["trim"], trim_issues = inspect_trim(board, fab, report, cli)
    problems.extend(trim_issues)
    problems.extend(issues)
    parts = assemble(xml, pos, fab / f"{STEM}-F_Paste.gtp", asm)
    if not parts["bom_matches_review"]:
        problems.append("BOM differs from review")
    if not parts["centroid_matches_review"]:
        problems.append("Centroid differs from review")
    summary = report / "checks.json"
    summary.write_text(
        json.dumps(
            {
                "project": "M7OJC RV3032 RTC",
                "version": "0.1",
                "kicad": version,
                "board_sha256": digest(board),
                "status": "REVIEW ONLY",
                "findings": problems,
                **results,
                "assembly": parts,
            },
            indent=2,
        )
        + "\n"
    )
    install([summary], BUILD / "verification")
    if packages:
        package(fab, asm, summary)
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
            if args.task == "pcbway":
                print("REVIEW ONLY - see build/manufacturing and build/assembly")
    require(before == digest(board), "Board changed while running")
    if args.task == "check" and issues:
        raise SystemExit("Validation blocked - see build/verification")


if __name__ == "__main__":
    main()
