# M7OJC RV3032 RTC 0.1

**Engineering review only.** [PCB DRC passed](verification/) with KiCad defaults. The schematic and project settings are missing.

17.8 × 25 mm. The XIAO header grid starts 2.88 mm from the VUSB edge, 1.28 mm from each side. The [21 mm option](manufacturing/) omits J4 and both mounting holes.

[Front](docs/renders/front.png) · [Rear](docs/renders/rear.png) · [Nine-part assembly](docs/renders/assembly.png) · [21 mm without J4](docs/renders/trimmed.png)

<img src="docs/renders/front.png" width="25%" alt="Bare front"> <img src="docs/renders/rear.png" width="25%" alt="Bare rear"> <img src="docs/renders/assembly.png" width="40%" alt="Assembly without RTC or headers">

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
- [Assembly without RTC](assembly/native/M7OJC_RV3032_RTC_0.1_PCBWay_No_RTC_REVIEW.zip) · [Placement diagram](assembly/native/Top_No_RTC.svg) · [Instructions](assembly/)

The full paste layer includes U1. The assembly ZIP has a separate stencil excluding U1.

## Original CompactLegends downloads

[Board](project/design/rv3032_xiao.kicad_pcb) · [Gerber and drill ZIP](RV3032_CompactLegends_Gerbers.zip) · [Individual files](gerbers/) · [BOM without RTC](assembly/BOM_No_RTC.csv) · [Centroid without RTC](assembly/Centroid_No_RTC.csv)
