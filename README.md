# M7OJC RV3032 RTC v0.1

CompactLegends revision - engineering prototype, manufacturing review only.

## Downloads

- [Gerber and drill ZIP](RV3032_CompactLegends_Gerbers.zip)
- [Individual Gerber and drill files](gerbers/)
- [BOM without RTC](assembly/BOM_No_RTC.csv)
- [Centroid without RTC](assembly/Centroid_No_RTC.csv)

## Fabrication and assembly

- 17.8 x 25 mm, two copper layers, 1.0 mm FR-4, 1 oz copper, lead-free HASL, white silkscreen both sides, 5/5 mil capability, tented vias both sides.
- 0.30 mm via drills; 1.00 mm finished header holes; two 2.20 mm non-plated mounting holes. Follow the rounded board outline.
- Preserve the two 0.20 mm default I2C selector bridges and leave the INT link and alternate selector gaps open.
- Top-only SMT assembly: five unique purchased parts, nine placements per board. Do not fit the RV3032-C7 (U1), XIAO headers, battery or battery wires. Omit U1 from stencil paste if the RTC will be fitted separately. The supplied front paste Gerber still includes U1; the assembler must adjust its stencil accordingly.
- Supplier to agree panel rails, fiducials and depanelisation.

**Not released for fabrication:** These are the previously supplied CompactLegends review Gerbers, not a fresh native KiCad plot. Native KiCad DRC and Gerber regeneration remain outstanding. Verify the production files and the first physical prototype before manufacturing the batch.
