# M7OJC RV3032 RTC 0.1 - 14 December 2026

**Hold fabrication and assembly.** KiCad 10.0.9 used default rules. The schematic and project settings remain missing. ERC and schematic parity are blocked.

| Board | Edge errors | Unconnected |
| --- | ---: | ---: |
| [Recovered](drc-original.json) | 23 | 0 |
| [Revised, saved fills](drc-saved.json) | 0 | 0 |
| [Revised, refilled](drc-refill.json) | 0 | 0 |
| [Simulated trim, saved and refilled](checks.json) | 0 | 0 |

J1 and J2 match the [Seeed XIAO through-hole grid](https://files.seeedstudio.com/wiki/XIAO/Seeed_Studio_XIAO_Series-20240814.pretty.zip). Seven pins per row, 2.54 mm pitch, 15.24 mm between rows. Centred on 17.8 × 21 mm, the first pair sits 2.88 mm from the VUSB edge and 1.28 mm from each side.

The 1.50 × 1.80 mm pads retain 1.00 mm drills. Minimum annular ring is 0.25 mm. Header copper clears the rounded outline by at least 0.525 mm against the 0.50 mm rule.

## [Trim and connectivity](checks.json)

- [Full board](stats.json) 17.8 × 25 mm. J3 and J4 anchors have 0.50 mm edge clearance. The M2 holes share the centres of the 2.4 mm corner arcs.
- The 21 mm simulation omits J4, its anchors and both holes. Plated drills and retained copper match the full board. Clearance to the new edge is 0.50 mm front and 0.85 mm rear. Physical fit and cutting tolerances remain untested.
- All pad assignments match the recovered PCB. TP3 (VBAT) is 0.325 mm left and 1.1875 mm below U1 pin 1. TP1 (CLKOUT) is 2.20 mm above pin 7. Distances are centre to centre.
- The battery labels clear the header labels by 1.375 mm on each side. SDA and SCL clear the selector openings by 0.267 and 0.284 mm. Each EIA code sits 0.275 mm from its mask opening.
- The Qwiic test row is 16.35 mm from the VUSB edge. Straight runs from the inner pad edges measure 2.05 mm at J3 and 2.60 mm at J4. No tracks or vias pass behind the contact rows.
- The plots show one ground network and no split nets. JP4 joins SDA to D4 and JP5 joins SCL to D5 through exposed 0.20 mm links. Alternate links and JP1 are open.
- Front and rear minimum silk-to-mask gaps are 0.275 and 0.113 mm. Minimum mask webs are 0.25 and 0.20 mm. All 21 vias are tented.

## Review files

Both pours reproduce exactly after refill. The new outline, routing and placements change eight Gerber layers, both drill files and the centroid against the [archive](../gerbers/). Rear paste remains empty. Use matching native packages only.

The RTC-excluded BOM retains five purchasing lines and nine top placements. The stencil retains 26 of 34 apertures. [PCBWay file requirements](https://www.pcbway.com/assembly-file-requirements.html).
