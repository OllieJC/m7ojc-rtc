# RESOWares RV3032 RTC v0.1 - assembly

Use the BOM, centroid and stencil from the same package. Fit all parts on the top side. [Schematic](native/Schematic.pdf)

| Package | WayWayWay | Placements | BOM lines | Paste apertures | Drawing |
| --- | --- | ---: | ---: | ---: | --- |
| [With_RTC](../manufacturing/packages/RESOWares_RV3032_RTC_0.1_With_RTC.zip) | No | 11 | 6 | 36 | [PDF](native/Top_With_RTC.pdf) |
| [With_RTC_WWW](../manufacturing/packages/RESOWares_RV3032_RTC_0.1_With_RTC_WWW.zip) | Yes | 11 | 6 | 36 | [PDF](native/Top_With_RTC_WWW.pdf) |
| [No_RTC](../manufacturing/packages/RESOWares_RV3032_RTC_0.1_No_RTC.zip) | Yes | 10 | 5 | 28 | [PDF](native/Top_No_RTC.pdf) |

## Parts per board

| References | Qty | Value | EIA | Manufacturer | Part number |
| --- | ---: | --- | --- | --- | --- |
| C1, C2 | 2 | 100 nF | 104 | KEMET | C0603C104K4RACTU |
| R1, R2 | 2 | 4.7 kΩ | 472 | YAGEO | RC0603FR-074K7L |
| R3, R5, R6 | 3 | 10 kΩ | 103 | YAGEO | RC0603FR-0710KL |
| R4 | 1 | 330 Ω | 331 | YAGEO | RC0603FR-07330RL |
| J3, J4 | 2 | SH 4-way | - | JST | SM04B-SRSS-TB(LF)(SN) |
| U1 | 1 | RTC | - | Micro Crystal | RV-3032-C7 TA QC |

All passives are 0603 (1608 metric). EIA codes identify values. Order by part number. Omit U1 and its paste for `No_RTC`.

## Placement

- Use the selected front stencil. No rear paste. Omit J1, J2, battery and wires.
- Centroids use mm, KiCad absolute origin, negative Y below the top edge and rotation in degrees. J3 faces D0. J4 faces outwards between the holes.
- U1 is Micro Crystal RV-3032-C7 TA QC. Pin 1 faces TP3 (VBAT) at lower left. TP1 is CLKOUT. Leave both bare.
- C1 and C2 have 104 below them. R3 and R6 have 103 below them. Other codes sit above their parts.
- Leave JP1 (INT to D2) and JP2 (NO BAT) open at assembly. Keep JP4 and JP5 joined on pads 2-3.

## Configuration

Set up the backup supply before powering a fitted U1. Do not leave VBACKUP floating. [Micro Crystal application manual](https://www.microcrystal.com/fileadmin/Media/Products/RTC/App.Manual/RV-3032-C7_App-Manual.pdf#page=140).

- **VIN** - use 3.3 V with [XIAO](https://wiki.seeedstudio.com/Seeeduino-XIAO/) or [Qwiic](https://www.sparkfun.com/qwiic). The 3-5 V range applies to standalone use with compatible logic. VIN feeds both connectors, J2.3 and the pull-ups directly.
- **Battery** - leave JP2 open. W1 lands are 1.5 × 2.5 mm with a 0.9 mm gap. VBAT feeds U1 through R4. Keep charging disabled for primary cells.
- **No battery** - leave W1 empty, bridge JP2 and keep backup switching disabled. R6 connects VBACKUP to ground through 10 kΩ.
- **I²C** - default SDA D4 and SCL D5. For SDA D6 and SCL D7, cut both 2-3 links and verify isolation before bridging 1-2 on JP4 and JP5. Never join all three lands. Configure the host accordingly.
- **Fit** - J2 pin 1 (VUSB) is unconnected. Check USB, Qwiic and radio clearance on a sample. Allow access to the rear links.
