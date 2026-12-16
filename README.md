# RESOWares RV3032 RTC v0.1

An I²C real-time clock board for XIAO and Qwiic, with a Micro Crystal RV-3032-C7, optional battery backup and selectable SDA and SCL pins.

[KiCad project](design/) · [Schematic](assembly/native/Schematic.pdf) · [Fabrication drawing](manufacturing/native/Fabrication.pdf) · [Assembly drawing](assembly/native/Top_With_RTC.pdf) · [Parts and EIA codes](assembly/#parts-per-board)

<img src="docs/renders/fitted.png" width="25%" alt="Populated front"> <img src="docs/renders/rear.png" width="25%" alt="Rear with solder links"> <img src="docs/renders/assembly.png" width="40%" alt="Assembly with RV-3032-C7">

## PCBWay packages

| Download | RTC fitted | WayWayWay | Rear |
| --- | --- | --- | --- |
| [With_RTC](manufacturing/packages/RESOWares_RV3032_RTC_0.1_With_RTC.zip) | Yes | No | [Preview](docs/renders/rear.png) |
| [With_RTC_WWW](manufacturing/packages/RESOWares_RV3032_RTC_0.1_With_RTC_WWW.zip) | Yes | Yes | [Preview](docs/renders/rear-www.png) |
| [No_RTC](manufacturing/packages/RESOWares_RV3032_RTC_0.1_No_RTC.zip) | No | Yes | [Preview](docs/renders/rear-www.png) |

Each ZIP includes Gerbers, drills, stencil, BOM, centroid, schematic and drawings.

[ERC, DRC and schematic parity passed](verification/). Supplier review and physical testing are pending.

## Board

17.8 × 25 mm. The 14 XIAO through-holes start 2.88 mm from the VUSB edge and 1.28 mm from each side. The [21 mm option](manufacturing/) omits J4 and both mounting holes.

[Bare front](docs/renders/front.png) · [Fitted front](docs/renders/fitted.png) · [Rear](docs/renders/rear.png) · [With RTC](docs/renders/assembly.png) · [Without RTC](docs/renders/assembly-no-rtc.png) · [21 mm without J4](docs/renders/trimmed.png)

## [Configuration](assembly/#configuration)

- VIN sets the logic voltage. Use 3.3 V with XIAO or Qwiic.
- Leave JP2 open for a battery. Bridge NO BAT only with W1 empty for a 10 kΩ pull-down.
- JP4/JP5 select D4/D5 or D6/D7 for SDA/SCL. Cut the default links before switching. See [host connections](firmware/).

## Development

[Set up the Mac](docs/development.md) and work in [design](design/).

| Command | Result |
| --- | --- |
| `make open` | Open the KiCad project |
| `make check` | Validate and report blockers in `build/verification/` |
| `make previews` | Render front, rear, full and trimmed 3D views in `build/previews/` |
| `make pcbway` | Verify and export all three options in `build/packages/` |

## PCBWay review

[Fabrication](manufacturing/native/RESOWares_RV3032_RTC_0.1_PCBWay_Fab_REVIEW.zip) · [Fabrication with WayWayWay](manufacturing/native/RESOWares_RV3032_RTC_0.1_PCBWay_Fab_WWW_REVIEW.zip) · [Specification](manufacturing/) · [Assembly instructions](assembly/)

- [With_RTC](assembly/native/RESOWares_RV3032_RTC_0.1_PCBWay_With_RTC_REVIEW.zip) · [BOM](assembly/native/BOM_With_RTC.csv) · [Centroid](assembly/native/Centroid_With_RTC.csv) · [Placement diagram](assembly/native/Top_With_RTC.svg)
- [With_RTC_WWW](assembly/native/RESOWares_RV3032_RTC_0.1_PCBWay_With_RTC_WWW_REVIEW.zip) · [BOM](assembly/native/BOM_With_RTC_WWW.csv) · [Centroid](assembly/native/Centroid_With_RTC_WWW.csv) · [Placement diagram](assembly/native/Top_With_RTC_WWW.svg)
- [No_RTC](assembly/native/RESOWares_RV3032_RTC_0.1_PCBWay_No_RTC_REVIEW.zip) · [BOM](assembly/native/BOM_No_RTC.csv) · [Centroid](assembly/native/Centroid_No_RTC.csv) · [Placement diagram](assembly/native/Top_No_RTC.svg)
