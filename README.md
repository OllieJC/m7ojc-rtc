# M7OJC RV3032 RTC 0.1

[ERC, DRC and schematic parity passed](verification/). Confirm the castellations and panel layout with PCBWay before production.

**[Download with RTC](manufacturing/packages/M7OJC_RV3032_RTC_0.1_With_RTC.zip)** · [Without RTC](manufacturing/packages/M7OJC_RV3032_RTC_0.1_No_RTC.zip)

[KiCad project](design/) · [Reconstructed schematic](assembly/native/Schematic.pdf) · [Fabrication drawing](manufacturing/native/Fabrication.pdf) · [Assembly drawing](assembly/native/Top_With_RTC.pdf) · [Parts and EIA codes](assembly/#parts-per-board)

17.8 × 25 mm. The 14 XIAO through-holes start 2.88 mm from the VUSB edge and 1.28 mm from each side. Each pin also has a castellated edge pad. The [21 mm option](manufacturing/) omits J4 and both mounting holes.

[Bare front](docs/renders/front.png) · [Fitted front](docs/renders/fitted.png) · [Rear](docs/renders/rear.png) · [With RTC](docs/renders/assembly.png) · [Without RTC](docs/renders/assembly-no-rtc.png) · [21 mm without J4](docs/renders/trimmed.png)

<img src="docs/renders/fitted.png" width="25%" alt="Populated front"> <img src="docs/renders/rear.png" width="25%" alt="Bare rear"> <img src="docs/renders/assembly.png" width="40%" alt="Assembly with nominal RTC model">

## [Configuration](assembly/#configuration)

- JP2 open for a battery. Bridge NO BAT only with W1 empty for a 10 kΩ pull-down.
- JP4/JP5 select D4/D5 or D6/D7 for SDA/SCL. Cut the default links before switching.

## Development

[Set up the Mac](docs/development.md) and work in [design](design/).

| Command | Result |
| --- | --- |
| `make open` | Open the KiCad project |
| `make check` | Validate and report blockers in `build/verification/` |
| `make previews` | Render front, rear, full and trimmed 3D views in `build/previews/` |
| `make pcbway` | Verify and export both options in `build/packages/` |

## PCBWay review

Each complete download includes Gerbers, drills, paste, BOM, centroid, schematic and drawings. Individual review files follow.

- [Fabrication](manufacturing/native/M7OJC_RV3032_RTC_0.1_PCBWay_Fab_REVIEW.zip) · [Specification](manufacturing/)
- [Assembly with RTC](assembly/native/M7OJC_RV3032_RTC_0.1_PCBWay_With_RTC_REVIEW.zip) · [BOM](assembly/native/BOM_With_RTC.csv) · [Centroid](assembly/native/Centroid_With_RTC.csv) · [Placement diagram](assembly/native/Top_With_RTC.svg)
- [Assembly without RTC](assembly/native/M7OJC_RV3032_RTC_0.1_PCBWay_No_RTC_REVIEW.zip) · [BOM](assembly/native/BOM_No_RTC.csv) · [Centroid](assembly/native/Centroid_No_RTC.csv) · [Placement diagram](assembly/native/Top_No_RTC.svg)

Use one option and its matching stencil. See [assembly instructions](assembly/).

## Original CompactLegends downloads

[Board](project/design/rv3032_xiao.kicad_pcb) · [Gerber and drill ZIP](RV3032_CompactLegends_Gerbers.zip) · [Individual files](gerbers/) · [BOM without RTC](assembly/BOM_No_RTC.csv) · [Centroid without RTC](assembly/Centroid_No_RTC.csv)
