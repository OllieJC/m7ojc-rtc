# M7OJC RV3032 RTC 0.1

**Engineering review only.** [PCB DRC passed](verification/) with KiCad defaults. The schematic and project settings are missing.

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
| `make open` | Open the project or standalone PCB |
| `make check` | Validate and report blockers in `build/verification/` |
| `make previews` | Render front, rear, full and trimmed 3D views in `build/previews/` |
| `make pcbway` | Export review ZIPs in `build/manufacturing/` and `build/assembly/` |

## PCBWay review

- [Fabrication](manufacturing/native/M7OJC_RV3032_RTC_0.1_PCBWay_Fab_REVIEW.zip) · [Specification](manufacturing/)
- [Assembly with RTC](assembly/native/M7OJC_RV3032_RTC_0.1_PCBWay_With_RTC_REVIEW.zip) · [BOM](assembly/native/BOM_With_RTC.csv) · [Centroid](assembly/native/Centroid_With_RTC.csv) · [Placement diagram](assembly/native/Top_With_RTC.svg)
- [Assembly without RTC](assembly/native/M7OJC_RV3032_RTC_0.1_PCBWay_No_RTC_REVIEW.zip) · [BOM](assembly/native/BOM_No_RTC.csv) · [Centroid](assembly/native/Centroid_No_RTC.csv) · [Placement diagram](assembly/native/Top_No_RTC.svg)

Use the stencil in the selected assembly ZIP. See [assembly instructions](assembly/).

## Original CompactLegends downloads

[Board](project/design/rv3032_xiao.kicad_pcb) · [Gerber and drill ZIP](RV3032_CompactLegends_Gerbers.zip) · [Individual files](gerbers/) · [BOM without RTC](assembly/BOM_No_RTC.csv) · [Centroid without RTC](assembly/Centroid_No_RTC.csv)
