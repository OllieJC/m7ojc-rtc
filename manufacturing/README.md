# M7OJC RV3032 RTC 0.1 - fabrication review

**Hold fabrication.** Confirm the design against the schematic and review the revised plots before ordering.

- 17.8 × 25 mm on the Edge.Cuts centreline. All corners R2.4 mm.
- Two layers, 1.0 mm FR-4, 1 oz copper, lead-free HASL, white legends both sides, 5/5 mil capability.
- Tent both sides of 21 vias (0.30 mm drill). Finish 14 plated header holes at 1.00 mm.
- Header pads 1.50 × 1.80 mm on 2.54 mm pitch, rows 15.24 mm apart.
- Two 2.20 mm non-plated M2 holes on 13 mm centres, concentric with the 2.4 mm corner radii. Hole centres are 2.4 mm from each adjacent edge.
- Keep JP4 and JP5 pads 2-3 joined by 0.20 mm copper. Leave 1-2 and JP1 open.
- Confirm rails, fiducials and depanelisation with the supplier.

## Optional 21 mm board

Supply the full 25 mm board without scoring. For the shorter version, omit J4 and cut the bare board 21 mm from the VUSB edge. Keep the kerf on the mounting side. This removes both M2 holes and the J4 anchors. The four J4 contact pads remain, with 0.50 mm nominal copper clearance. Verify cutting tolerance and fit on a sample.

## Plots

Native plots use the saved pours. The job file includes the outline stroke and omits the specified finish. Use the profile centreline and these notes. Front paste includes U1. Use the separate No_RTC stencil for the nine-part build.
