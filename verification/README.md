# M7OJC RV3032 RTC 0.1 - 14 December 2026

**Hold fabrication and assembly.** KiCad 10.0.9 used default rules. The schematic and project settings remain missing. ERC and schematic parity are blocked.

| Board | Edge errors | Unconnected |
| --- | ---: | ---: |
| [Recovered](drc-original.json) | 23 | 0 |
| [Revised, saved fills](drc-saved.json) | 14 | 0 |
| [Revised, refilled](drc-refill.json) | 14 | 0 |
| [Simulated trim, saved and refilled](checks.json) | 14 | 0 |

All remaining errors are J1 and J2 pad clearances to the side edges. Measured 0.38 mm against the 0.50 mm default. Confirm the original limits and supplier capability before release.

## [Trim and connectivity](checks.json)

- [Full board](stats.json) 17.8 × 25 mm. Removing the 4 mm strip leaves both sockets, identical plated drills and zero copper difference on either layer. Minimum copper distance to the cut is 0.775 mm. Physical fit and cutting tolerances remain untested.
- All pad assignments match the recovered PCB. Eight Qwiic traces run straight inwards for 2.025 to 2.075 mm from the inner pad edges. No tracks or vias pass behind the contact rows.
- The plots show one ground network and no split nets. JP4 joins SDA to D4 and JP5 joins SCL to D5 through exposed 0.20 mm links. Alternate links and JP1 are open.
- Front and rear minimum silk-to-mask gaps are 0.255 and 0.175 mm. Minimum mask webs are 0.25 and 0.20 mm. All 21 vias are tented.

## Review files

Both pours reproduce exactly after refill. The new outline, routing and placements change eight Gerber layers, both drill files and the centroid against the [archive](../gerbers/). Rear paste remains empty. Use matching native packages only.

The RTC-excluded BOM retains five purchasing lines and nine top placements. The stencil retains 26 of 34 apertures. [PCBWay file requirements](https://www.pcbway.com/assembly-file-requirements.html).
