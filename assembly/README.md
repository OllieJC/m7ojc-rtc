# M7OJC RV3032 RTC 0.1 - assembly review

**Hold assembly.** Pair with the matching fabrication review ZIP.

- Top only, nine placements, five purchasing lines. Omit U1, J1, J2, cell and wires.
- Use No_RTC-F_Paste.gtp instead of the full front paste. It excludes all eight U1 apertures. No rear paste.
- Centroids use mm, KiCad absolute origin, negative Y below the top edge, rotation in degrees. J3 faces VUSB and J4 faces the mounting strip.
- Leave JP1 open. Retain the JP4 and JP5 factory bridges. Do not populate test points, selectors or wire pads.
- Rear VBAT and GND lands measure 2.5 × 1.5 mm on 3.4 mm centres. VBAT feeds R4. J2 pin 1 (VUSB) is unconnected on this PCB.
- Check XIAO and radio fit, polarity and the first article before a batch.
