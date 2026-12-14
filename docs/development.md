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

1. Write a local Python file defining `edit(board, pcbnew)`. Run `make candidate EDIT=change.py`. KiCad 10's bundled Python 3.9.13 runs the edit on a copy with bytecode writes disabled.
2. Run `make check DESIGN=build/candidate` and `make previews DESIGN=build/candidate`. Review the diff before moving any changes into `design/`.
3. Run the [four project commands](../README.md#development). Check returns non-zero on findings. PCBWay exports remain review-only. Copy reviewed results from `build/` into their matching tracked directories, with manufacturing and assembly outputs in a separate commit.

`make check` compares pad assignments with the recovered PCB and checks Qwiic routing, header alignment and battery pads. It trims a temporary copy to 21 mm and compares DRC, plated holes and refilled copper with the full board.

Keep the 0.1 review inputs fixed. Update population and geometry expectations explicitly for a new revision. Native timestamps and library UUIDs can vary.

## Recovery

Baseline `5b71e44` contains the board, review plots, drills, BOM, centroid and notes. The working PCB has a removable mounting strip. No full `RV3032_XIAO_v0_1_CompactLegends.zip` or restoration script was found. The original schematic, settings, libraries, custom U1 model, firmware and supporting files remain unavailable.

- `make extract` writes 11 embedded footprints to a fresh `build/RTC_XIAO.pretty` with generic reference and value fields. The [local table](../design/fp-lib-table) uses `${KIPRJMOD}`.
- Four matching STEP files come from KiCad 10.0.9. Their original headers and [library licence](../design/3dmodels/LICENSE.md) are retained. The 3D view shows the RTC-excluded assembly. Colours are illustrative.
- If recovered, compare the archive board to the [original](../project/design/) before importing matching sources. Keep the original structure. A matching `design/rv3032_xiao.kicad_sch` enables [native ERC, parity and schematic BOM](https://docs.kicad.org/10.0/en/cli/cli.html).
