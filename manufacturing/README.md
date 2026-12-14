# M7OJC RV3032 RTC 0.1 - fabrication review

[Fabrication drawing](native/Fabrication.pdf) · [Fit U1](packages/M7OJC_RV3032_RTC_0.1_With_RTC.zip) · [Omit U1](packages/M7OJC_RV3032_RTC_0.1_No_RTC.zip)

Unpack one option. Upload its Gerber ZIP, BOM and centroid. Supply the three PDFs with the order. Request a manufacturability review before production.

- 17.8 × 25 mm on the Edge.Cuts centreline. All corners R2.4 mm.
- Two layers, 1.0 mm FR-4, 1 oz copper, lead-free HASL, green mask, white legends both sides, 5/5 mil capability.
- Tent both sides of 22 vias (0.30 mm drill). Finish 14 plated header holes at 1.00 mm.
- Header pads 1.50 × 1.80 mm on 2.54 mm pitch, rows 15.24 mm apart.
- Specify 14 plated half-holes (castellations), seven per side, Ø0.65 mm on the profile centreline. Plate before routing. Retain the adjacent 1.00 mm holes. Confirm the 0.455 mm drill gap and panel tabs with PCBWay.
- Two 2.20 mm non-plated M2 holes on 13 mm centres, concentric with the 2.4 mm corner radii. Hole centres are 2.4 mm from each adjacent edge.
- Keep JP4 and JP5 pads 2-3 joined by 0.20 mm copper. Leave 1-2, JP1 and JP2 open.
- Confirm rails, fiducials and depanelisation with the supplier.

## Optional 21 mm board

Both packages specify 25 mm without scoring. A shorter build requires a separate BOM, centroid and stencil omitting J4. Cut the bare board 21 mm from the VUSB edge. Keep the kerf on the mounting side. This removes both M2 holes and the J4 anchors. The four J4 contact pads remain, with 0.50 mm nominal copper clearance. Verify cutting tolerance and fit on a sample.

## Plots

Native plots use the saved pours. The job file includes the outline stroke and omits the specified finish. Use the profile centreline and these notes. The standalone review plots include U1. Each complete package contains only the selected stencil.
