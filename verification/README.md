# M7OJC RV3032 RTC 0.1 - 14 December 2026

KiCad 10.0.9 with default rules. [Electrical Rules Check](erc.json), DRC and schematic parity passed with no findings or exclusions. Supplier review and physical testing remain outstanding.

The [schematic](../design/rv3032_xiao.kicad_sch) was reconstructed from the PCB. [All 64 pins](pin-nets.json) match all 78 numbered pads including the 14 castellations. The [schematic BOM](schematic-bom.csv) also lists the two bare headers. Use the [assembly BOM](../assembly/) for purchasing.

Power flags assume external 3.3 V and ground, plus a cell through R4 or the JP2 pull-down at VBACKUP. ERC cannot test the actual supply or jumper state.

| Board | Edge errors | Unconnected |
| --- | ---: | ---: |
| [Recovered](drc-original.json) | 23 | 0 |
| [Revised, saved fills](drc-saved.json) | 0 | 0 |
| [Revised, refilled](drc-refill.json) | 0 | 0 |
| [Simulated trim, saved and refilled](checks.json) | 0 | 0 |

J1 and J2 match the [Seeed XIAO through-hole grid](https://files.seeedstudio.com/wiki/XIAO/Seeed_Studio_XIAO_Series-20240814.pretty.zip). Seven pins per row, 2.54 mm pitch, 15.24 mm between rows. Centred on 17.8 × 21 mm, the first pair sits 2.88 mm from the VUSB edge and 1.28 mm from each side.

The 1.50 × 1.80 mm pads retain 1.00 mm drills. Minimum annular ring is 0.25 mm. Full-hole pads clear the outline by at least 0.525 mm. All 14 edge pads intentionally cross the profile. Both copper layers and mask openings join each 0.65 mm castellation to its header pin. The drill gaps are 1.89 mm between neighbouring [half-holes](https://www.pcbway.com/pcb_prototype/What_are_Plated_Half_Holes_Castellated_Holes_.html) and 0.455 mm to the [paired hole](https://www.pcbway.com/helpcenter/design_instruction/How_to_design_the_half__castellated__holes_for_PCB_.html). Confirm the paired gap with PCBWay.

## [Trim and connectivity](checks.json)

- [Full board](stats.json) 17.8 × 25 mm. J3 and J4 anchors have 0.50 mm edge clearance. The M2 holes share the centres of the 2.4 mm corner arcs.
- The 21 mm simulation omits J4, its anchors and both holes. Plated drills and retained copper match the full board. Clearance to the new edge is 0.50 mm front and 0.85 mm rear. Physical fit and cutting tolerances remain untested.
- The only pad changes are the castellations, R6, JP2 and the D6/D7 swap on JP4/JP5. TP3 (VBAT) is 0.325 mm left and 1.1875 mm below U1 pin 1. TP1 (CLKOUT) is 2.20 mm above pin 7. Distances are centre to centre.
- The battery labels clear the header labels by 1.375 mm on each side. SDA and SCL clear the selector openings by 0.267 and 0.284 mm. Each EIA code sits 0.275 mm from its mask opening.
- D0 and VUSB mark the top row on both faces. The 0.80 mm front lettering matches the EIA digits. Both clear the header bodies by 0.21 mm. D2 clears JP1 by 0.649 mm.
- The Qwiic test row is 16.35 mm from the VUSB edge. Straight runs from the inner pad edges measure 2.05 mm at J3 and 2.60 mm at J4. No tracks or vias pass behind the contact rows.
- The plots show one ground network and no split nets. JP4 joins SDA to D4 and JP5 joins SCL to D5 through exposed 0.20 mm links. JP1 and JP2 are open, each with a 0.30 mm copper gap and 0.20 mm mask web.
- Virtual cuts and bridges on the rear Gerber select D6 for SDA and D7 for SCL. Both I²C options pass with JP2 open and closed. Closing JP2 grounds only the free end of R6.
- EIA Codes is centred 0.65 mm below the J3 openings. The 1.00 mm RTC legend sits between J4 and D7 and clears the 21 mm cut by 1.525 mm. G, V, D and C mark GND, VIN, SDA and SCL respectively, 0.55 mm below the test pad openings.
- Front and rear minimum silk-to-mask gaps are 0.275 and 0.113 mm. Minimum mask webs are 0.25 and 0.20 mm. All 22 vias are tented.

## RV-3032-C7

- [Land pattern](https://www.microcrystal.com/fileadmin/Media/Products/RTC/Datasheet/RV-3032-C7.pdf) matches all eight 0.50 × 0.80 mm lands and full paste apertures. Pitch 0.90 mm, row spacing 1.20 mm, mask expansion 0.05 mm. Pin 1 is lower left.
- The centred 3.30 × 1.60 mm maximum body clears the nearest other mask opening by 0.616 mm and the nearest plated drill by 0.375 mm. [Package limits](https://www.microcrystal.com/fileadmin/Media/Products/RTC/App.Manual/RV-3032-C7_App-Manual.pdf#page=145). Physical fit remains untested.
- [Pinout](https://www.microcrystal.com/fileadmin/Media/Products/RTC/App.Manual/RV-3032-C7_App-Manual.pdf#page=10) and [backup circuit](https://www.microcrystal.com/fileadmin/Media/Products/RTC/App.Manual/RV-3032-C7_App-Manual.pdf#page=141) checked against Gerbers and IPC-2581. J2.3 supplies 3.3 V. R1/R2 pull SDA/SCL up through 4.7 kΩ. R5 pulls INT up to 3.3 V through 10 kΩ. R3 holds EVI low through 10 kΩ. R4 feeds VBACKUP from W1 through 330 Ω. C1 and C2 decouple both supplies with 100 nF each.
- JP1 isolates INT from D2 by default. INT has no backup-powered pull-up. Verify I²C rise time with the intended host and cables.
- Before testing a fitted U1, confirm the backup source. For a primary cell, keep charging disabled and configure backup switching in EEPROM. For [permanent operation without a cell](https://www.microcrystal.com/fileadmin/Media/Products/RTC/App.Manual/RV-3032-C7_App-Manual.pdf#page=140), leave W1 empty and bridge JP2. R6 (103) then pulls VBACKUP to ground through 10 kΩ. Keep switchover disabled.

## Review files

[Comparison](checks.json) against [layout 8560170](layout-8560170.json) matches all nine layers, both drills, both stencils and both BOM/centroid pairs. Export timestamps and the new EIA column are excluded from the hashes. The EIA codes are checked separately against component values.

Both pours reproduce exactly after refill. The outline, routing and components change eight Gerber layers, both drill files, the BOM and the centroid against the [archive](../gerbers/). Rear paste remains empty. Use matching native packages only.

IPC-2581 gives [RV-3032-C7 TA QC](https://www.microcrystal.com/fileadmin/Media/Products/RTC/App.Manual/RV-3032-C7_App-Manual.pdf#page=8) for U1. [Both assembly options](../assembly/) include R6. The RTC-excluded stencil removes exactly eight U1 apertures. [PCBWay file requirements](https://www.pcbway.com/assembly-file-requirements.html).
