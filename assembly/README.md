# M7OJC RV3032 RTC 0.1 - assembly review

**Hold assembly.** Pair with the matching fabrication review ZIP.

- The files cover the 25 mm board. For 21 mm, omit J4 and its paste.
- Top only, nine placements, five purchasing lines. Omit U1, J1, J2, cell and wires.
- Use No_RTC-F_Paste.gtp instead of the full front paste. It excludes all eight U1 apertures. No rear paste.
- Centroids use mm, KiCad absolute origin, negative Y below the top edge, rotation in degrees. J3 faces VUSB. J4 faces outwards between the mounting holes.
- Leave JP1 open. Retain the JP4 and JP5 factory bridges. Do not populate test points, selectors or wire pads.
- Rear VBAT and GND lands measure 1.5 × 2.5 mm with a 0.9 mm gap. VBAT feeds R4. J2 pin 1 (VUSB) is unconnected on this PCB.
- If fitting U1 separately, face pin 1 towards TP3 (VBAT) at lower left. TP1 is CLKOUT. Leave both bare.
- EIA codes sit above each passive except R3, marked 103 below.
- The XIAO body reference sits flush with the VUSB edge. Check USB, Qwiic and radio fit on a sample.
