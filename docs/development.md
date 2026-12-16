# RESOWares RV3032 RTC v0.1 - development

## Apple Silicon

Tested on macOS 27.2.1 arm64, Apple Git 2.54.0, GNU Make 3.81, [KiCad and GerbView 10.0.9](https://www.kicad.org/download/macos/), CPython 3.13.18 and pip 26.2.2. Use the Xcode Command Line Tools and native Python 3.13.

Run these commands from the repository root.

```sh
./scripts/install-macos.sh
export PATH="$HOME/bin:$PATH"
kicad-cli version --format about
make setup
```

The installer checks the official CERN image against the recorded SHA-256 and verifies signing and notarisation. It installs in `~/Applications/KiCad`, links `~/bin/kicad-cli` and seeds missing global tables from the bundled libraries. Keep `~/bin` on the shell path.

Setup uses the existing arm64 interpreter under `~/.local/share/uv/python/`. Elsewhere use `make setup PYTHON=/path/to/python3.13`. The [locked packages](../scripts/requirements.txt) install in `.venv`. Gerbonara and Shapely inspect the plots. Open individual layers in GerbView for visual review.

## Editing and validation

1. Edit the [schematic](../design/rv3032_xiao.kicad_sch) for circuit changes. Update the PCB from the schematic. For scripted layout changes, write a local Python file defining `edit(board, pcbnew)`. Run `make candidate EDIT=change.py`. KiCad 10's bundled Python 3.9.13 runs the edit on a copy with bytecode writes disabled.
2. Run `make check DESIGN=build/candidate` and `make previews DESIGN=build/candidate`. Review the diff before moving any changes into `design/`.
3. Run the [four project commands](../README.md#development). `make check` returns a non-zero exit code on findings. `make pcbway` exports packages only when the checks pass. Copy reviewed outputs from `build/{verification,manufacturing,assembly,packages}` to `verification/`, `manufacturing/native/`, `assembly/native/` and `manufacturing/packages/` respectively. Commit generated outputs separately.

`make check` runs ERC, DRC and schematic parity. It compares KiCad XML pin nets with all numbered pads and checks part numbers and EIA values against the schematic and IPC-2581. The checks simulate both I²C selections with JP2 open and closed on the exported copper. The 21 mm simulation retains J4’s four contacts in a temporary footprint. It compares DRC results, plated holes and retained copper with the full board. ReportLab draws the assembly and drill sheets.

## Variants

Leave `ORDER_MARK` empty in KiCad for `With_RTC`. The exporter sets `ORDER_MARK=WayWayWay` for the rear silkscreen of `With_RTC_WWW` and `No_RTC`. Only `No_RTC` omits U1 from the BOM, centroid and stencil. Compare [plain](renders/rear.png) and [marked](renders/rear-www.png) views.

[Purchasing details](../assembly/parts.csv) are keyed by manufacturer part number. Keep the [v0.1 reference hashes](../verification/layout-54a9907.json) fixed. The checks verify both rear silkscreens and compare every stroke outside the order mark. Review geometry and purchasing changes before updating the reference.

## Local libraries

- [Symbols](../design/sym-lib-table) and [footprints](../design/fp-lib-table) use `${KIPRJMOD}`. `make extract` copies the 11 embedded footprints into a fresh `build/RTC_XIAO.pretty`.
- Four STEP models come from KiCad 10.0.9. Keep their headers and [licence](../design/3dmodels/LICENSE.md).
- U1 uses a nominal model based on the [package drawing](https://www.microcrystal.com/fileadmin/Media/Products/RTC/Datasheet/RV-3032-C7.pdf). Regenerate with `.venv/bin/python scripts/rtc_model.py`. Colours and markings are illustrative.
