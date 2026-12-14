# M7OJC RV3032 RTC 0.1 - development

## Apple Silicon

Tested on macOS 27.2.1 arm64, Apple Git 2.54.0, GNU Make 3.81, [KiCad and GerbView 10.0.9](https://www.kicad.org/download/macos/), CPython 3.13.18 and pip 26.2.2. Use the Xcode Command Line Tools and native Python 3.13.

```sh
cd ~/github/m7ojc-rtc
./scripts/install-macos.sh
export PATH="$HOME/bin:$PATH"
kicad-cli version --format about
make setup
```

The installer checks the official CERN image against the recorded SHA-256 and verifies signing and notarisation. It installs in `~/Applications/KiCad`, links `~/bin/kicad-cli` and seeds missing global tables from the bundled libraries. Keep `~/bin` on the shell path.

Setup uses the existing arm64 interpreter under `~/.local/share/uv/python/`. Elsewhere use `make setup PYTHON=/path/to/python3.13`. The [locked packages](../scripts/requirements.txt) install in `.venv`. Gerbonara and Shapely inspect the plots. Open individual layers in GerbView for visual review.

## Changes

1. Edit the [schematic](../design/rv3032_xiao.kicad_sch) for circuit changes. Update the PCB from the schematic. For scripted layout changes, write a local Python file defining `edit(board, pcbnew)`. Run `make candidate EDIT=change.py`. KiCad 10's bundled Python 3.9.13 runs the edit on a copy with bytecode writes disabled.
2. Run `make check DESIGN=build/candidate` and `make previews DESIGN=build/candidate`. Review the diff before moving any changes into `design/`.
3. Run the [four project commands](../README.md#development). Check returns non-zero on findings. Only a passing run writes new packages. Copy reviewed outputs from `build/{verification,manufacturing,assembly,packages}` to `verification/`, `manufacturing/native/`, `assembly/native/` and `manufacturing/packages/` respectively. Commit generated outputs separately.

`make check` runs ERC, DRC and schematic parity. It compares KiCad XML pin nets with all numbered pads and checks part numbers and EIA values against the schematic and IPC-2581. ReportLab draws the assembly and drill sheets. It simulates both I²C selections with JP2 open and closed on the exported copper. The 21 mm simulation retains J4’s four contacts in a temporary footprint. It compares DRC, plated holes and retained copper against the full PCB.

Keep the [layout hashes](../verification/layout-8560170.json) fixed for 0.1. The archived CompactLegends comparison remains in the report. Review geometry and purchasing changes before setting a new baseline with `scripts/audit.py` on independently reviewed files.

## Recovery

Baseline `5b71e44` contains the board, review plots, drills, BOM, centroid and notes. No full `RV3032_XIAO_v0_1_CompactLegends.zip` or restoration script was found. The original schematic, settings, libraries, custom U1 model and firmware remain unavailable.

The new schematic uses the 0.1 pad nets, footprint paths and [RTC pinout](https://www.microcrystal.com/fileadmin/Media/Products/RTC/App.Manual/RV-3032-C7_App-Manual.pdf#page=10). R6 and JP2 have new symbol links. Project settings start from the KiCad 10.0.9 template. The [symbol table](../design/sym-lib-table) loads the editable local library.

- `make extract` writes 11 embedded footprints to a fresh `build/RTC_XIAO.pretty` with generic reference and value fields. The [local table](../design/fp-lib-table) uses `${KIPRJMOD}`.
- Four matching STEP files come from KiCad 10.0.9. Their original headers and [library licence](../design/3dmodels/LICENSE.md) are retained. The two header variants add left or right castellations to the extracted footprint.
- U1 uses a new nominal preview from the [package drawing](https://www.microcrystal.com/fileadmin/Media/Products/RTC/Datasheet/RV-3032-C7.pdf). Regenerate with `.venv/bin/python scripts/rtc_model.py`. Colours and markings are illustrative.
- If recovered, compare the archive board to the [original](../project/design/) before importing matching sources. Keep the original structure. Reconcile R6, JP2, both headers and the alternate selectors.
