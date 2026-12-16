# RESOWares RV3032 RTC v0.1 - fabrication

[Fabrication drawing](native/Fabrication.pdf) · [With_RTC](packages/RESOWares_RV3032_RTC_0.1_With_RTC.zip) · [With_RTC_WWW](packages/RESOWares_RV3032_RTC_0.1_With_RTC_WWW.zip) · [No_RTC](packages/RESOWares_RV3032_RTC_0.1_No_RTC.zip)

Unpack one 25 mm package. Upload its Gerber ZIP, BOM and centroid. Supply the three PDFs with the order. Request a manufacturability review before production.

- 17.8 × 25 mm on the Edge.Cuts centreline. All corners R2.4 mm.
- Two layers, 1.0 mm FR-4, 1 oz copper, lead-free HASL, green mask, white legends both sides, 5/5 mil capability.
- Tent both sides of 22 vias (0.30 mm drill). Finish 14 plated header holes at 1.00 mm.
- Header pads 1.50 × 1.80 mm on 2.54 mm pitch, rows 15.24 mm apart.
- Leave the board edges unplated.
- Two 2.20 mm non-plated M2 holes on 13 mm centres, concentric with the 2.4 mm corner radii. Hole centres are 2.4 mm from each adjacent edge.
- Keep JP4 and JP5 pads 2-3 joined by 0.20 mm copper. Leave 1-2, JP1 and JP2 open.
- Confirm rails, fiducials and depanelisation with the supplier.

## Optional 21 mm board

All three packages specify 25 mm without scoring. A shorter build requires a separate BOM, centroid and stencil omitting J4. Cut the bare board 21 mm from the VUSB edge. Keep the kerf on the mounting side. This removes both M2 holes and the J4 anchors. The four J4 contact pads remain, with 0.50 mm nominal copper clearance. Verify cutting tolerance and fit on a sample.

## Plots

Native plots use the saved pours. The job file includes the outline stroke and omits the specified finish. Use the profile centreline and these notes. The loose plots match `With_RTC`. Only `With_RTC_WWW` and `No_RTC` carry WayWayWay on the rear. Use the stencil in the selected package. `No_RTC` omits U1 paste.
