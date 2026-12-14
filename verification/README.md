# M7OJC RV3032 RTC 0.1 - 14 December 2026

**Hold fabrication and assembly.** KiCad 10.0.9 used default constraints because the project settings are missing. No layout or electrical edits.

| Check | Result |
| --- | --- |
| ERC and schematic parity | Blocked. No schematic. Empty parity lists do not indicate a pass. |
| [Original board](drc-original.json) | 23 edge errors, 24 missing-library warnings, no unconnected items |
| [Saved fills](drc-saved.json) | 23 edge errors, no warnings or unconnected items after footprint extraction |
| [In-memory refill](drc-refill.json) | 21 edge errors, no warnings or unconnected items |
| [Board statistics](stats.json) | 17.8 x 25 mm, 1 mm thick, minimum track 0.20 mm |

## Edge clearance

KiCad requires 0.50 mm by default. Confirm the original constraints and fabrication limits before changing anything.

| Copper | Count | Measured mm |
| --- | ---: | ---: |
| J1 and J2 plated pads | 14 | 0.3800 |
| J3 and J4 anchor pads | 4 | 0.3250 |
| Ground vias | 3 | 0.2750 to 0.3924 |
| Ground pours | 2 | 0.2505 |

Refilling changes 8.796 mm² front and 11.245 mm² rear. The native review exports retain the saved pours.

## [Plot and assembly checks](checks.json)

- Eight Gerber layers match the review geometry. Front mask differs by 0.00943 mm² at TP1 and TP3. The two openings use 24 edges each instead of 96. Review their size before release.
- Plotted copper has one ground network and no split named nets. JP4 joins SDA to D4 and JP5 joins SCL to D5 through exposed 0.20 mm necks. Alternate links and JP1 are open.
- Front and rear minimum silk-to-mask gaps are 0.165 and 0.185 mm. Minimum mask webs are 0.25 and 0.20 mm. All 36 via lands are tented.
- Drill positions and diameters match for 36 vias, 14 headers and two mounting holes.
- KiCad IPC-2581 BOM groups and native positions agree with the original five purchasing lines and nine top placements. Purchasing details come from the supplied BOM. The separate stencil retains 26 of 34 paste apertures.

Comparison uses Gerber polygon differences in mm², X2 nets linked through plated holes and Excellon hit counts by position and diameter. [PCBWay file requirements](https://www.pcbway.com/assembly-file-requirements.html).
