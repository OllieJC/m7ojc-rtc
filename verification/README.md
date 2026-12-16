# RESOWares RV3032 RTC v0.1 - verification

KiCad 10.0.9, default rules, 16 December 2026. The [electrical rules check (ERC)](erc.json), design rules check (DRC) and schematic parity check passed with no findings or exclusions. Supplier review and physical testing are pending.

All [64 pin assignments](pin-nets.json) match between the [schematic](../design/rv3032_xiao.kicad_sch) and [PCB](../design/rv3032_xiao.kicad_pcb). The [schematic BOM](schematic-bom.csv) includes the two bare headers. Use the [assembly BOM](../assembly/) for purchasing.

Power flags assume external 3.3 V and ground, plus a cell through R4 or the JP2 pull-down at VBACKUP. ERC cannot test the actual supply or jumper state.

| Board | Edge errors | Unconnected |
| --- | ---: | ---: |
| [Plain, saved fills](drc-saved.json) | 0 | 0 |
| [Plain, refilled](drc-refill.json) | 0 | 0 |
| [WayWayWay, saved fills](drc-www.json) | 0 | 0 |
| [Simulated trim, saved and refilled](checks.json) | 0 | 0 |

J1 and J2 match the [Seeed XIAO through-hole grid](https://files.seeedstudio.com/wiki/XIAO/Seeed_Studio_XIAO_Series-20240814.pretty.zip). Seven pins per row, 2.54 mm pitch, 15.24 mm between rows. Centred on 17.8 × 21 mm, the first pair sits 2.88 mm from the VUSB edge and 1.28 mm from each side.

Both rows use 1.50 × 1.80 mm pads with 1.00 mm plated holes. The minimum annular ring is 0.25 mm. Pads clear the outline by at least 0.525 mm.

## [Trim and connectivity](checks.json)

- [Full board](stats.json) 17.8 × 25 mm. J3 and J4 anchors have 0.50 mm edge clearance. The M2 holes share the centres of the 2.4 mm corner arcs.
- The 21 mm simulation omits J4, its anchors and both holes. Plated drills and retained copper match the full board. Clearance to the new edge is 0.50 mm front and 0.85 mm rear. Physical fit and cutting tolerances remain untested.
- TP3 (VBAT) is 0.325 mm left and 1.1875 mm below U1 pin 1. TP1 (CLKOUT) is 2.20 mm above pin 7. Distances are centre to centre.
- The battery labels clear the header labels by 1.375 mm on each side. SDA and SCL clear the selector openings by 0.267 and 0.284 mm. Each EIA code sits 0.275 mm from its mask opening.
- D0 marks the top left on the front. The rear VIN label marks J2.3. VIN=LOGIC 3-5V clears D6 by 1.776 mm and D7 by 1.626 mm. The nearest via drill clears the voltage text by 0.278 mm.
- The Qwiic test row is 16.35 mm from the VUSB edge. Straight runs from the inner pad edges measure 2.05 mm at J3 and 2.60 mm at J4. No tracks or vias pass behind the contact rows.
- The plots show one ground network and no split nets. JP4 joins SDA to D4 and JP5 joins SCL to D5 through exposed 0.20 mm links. JP1 and JP2 are open, each with a 0.30 mm copper gap and 0.20 mm mask web.
- Virtual cuts and bridges on the rear Gerber select D6 for SDA and D7 for SCL. Both I²C options pass with JP2 open and closed. Closing JP2 grounds only the free end of R6.
- EIA and RTC are both 1.00 mm high and centred 18.975 mm from the top. The front labels follow the pads from left to right. J3 reads C D V G and the test pads read G V D C. G = GND, V = VIN, D = SDA, C = SCL.
- Front and rear minimum silk-to-mask gaps are 0.275 and 0.113 mm. Minimum mask webs are 0.25 and 0.20 mm. All 22 vias are tented.

## RV-3032-C7

- [Land pattern](https://www.microcrystal.com/fileadmin/Media/Products/RTC/Datasheet/RV-3032-C7.pdf) matches all eight 0.50 × 0.80 mm lands and full paste apertures. Pitch 0.90 mm, row spacing 1.20 mm, mask expansion 0.05 mm. Pin 1 is lower left.
- The centred 3.30 × 1.60 mm maximum body clears the nearest other mask opening by 0.616 mm and the nearest plated drill by 0.375 mm. [Package limits](https://www.microcrystal.com/fileadmin/Media/Products/RTC/App.Manual/RV-3032-C7_App-Manual.pdf#page=145). Physical fit remains untested.
- [Pinout](https://www.microcrystal.com/fileadmin/Media/Products/RTC/App.Manual/RV-3032-C7_App-Manual.pdf#page=10) and [backup circuit](https://www.microcrystal.com/fileadmin/Media/Products/RTC/App.Manual/RV-3032-C7_App-Manual.pdf#page=141) checked against Gerbers and IPC-2581. J2.3 and both Qwiic sockets share VIN. Use 3.3 V with XIAO or Qwiic. R1/R2 pull SDA/SCL up through 4.7 kΩ. R5 pulls INT up to VIN through 10 kΩ. R3 holds EVI low through 10 kΩ. R4 feeds VBACKUP from W1 through 330 Ω. C1 and C2 decouple both supplies with 100 nF each.
- JP1 isolates INT from D2 by default. INT has no backup-powered pull-up. Verify I²C rise time with the intended host and cables.
- Before testing a fitted U1, confirm the backup source. For a primary cell, keep charging disabled and configure backup switching in EEPROM. For [permanent operation without a cell](https://www.microcrystal.com/fileadmin/Media/Products/RTC/App.Manual/RV-3032-C7_App-Manual.pdf#page=140), leave W1 empty and bridge JP2. R6 (103) then pulls VBACKUP to ground through 10 kΩ. Keep switchover disabled.

## Manufacturing files

The [Gerbers for both rear legends, drills, stencils, BOMs and centroids](checks.json) match the [v0.1 reference](layout-54a9907.json). The checks ignore export timestamps and verify EIA codes separately. Refilling both copper pours gives identical artwork.

`With_RTC` and `With_RTC_WWW` differ only by the WayWayWay rear marking. Both fit [RV-3032-C7 TA QC](https://www.microcrystal.com/fileadmin/Media/Products/RTC/App.Manual/RV-3032-C7_App-Manual.pdf#page=8). `No_RTC` has the same marking as `With_RTC_WWW` and omits U1 and its eight paste apertures. All three use front paste only.

[Assembly options](../assembly/) · [PCBWay file requirements](https://www.pcbway.com/assembly-file-requirements.html)
