# M7OJC RV3032 RTC 0.1 - assembly review

**Hold assembly.** Use the matching 25 mm fabrication ZIP and one assembly ZIP. Both are top only.

| Package | Placements | BOM lines | Paste apertures |
| --- | ---: | ---: | ---: |
| With_RTC | 11 | 6 | 36 |
| No_RTC | 10 | 5 | 28 |

- Use the stencil in the selected ZIP. No rear paste. Omit J1, J2, battery and wires. For 21 mm, omit J4 and its paste.
- Centroids use mm, KiCad absolute origin, negative Y below the top edge and rotation in degrees. J3 faces VUSB. J4 faces outwards between the holes.
- U1 is Micro Crystal RV-3032-C7 TA QC. Pin 1 faces TP3 (VBAT) at lower left. TP1 is CLKOUT. Leave both bare.
- C1 and C2 have 104 below them. R3 and R6 have 103 below them. Other codes sit above their parts.
- Leave JP1 (INT to D2) and JP2 (NO BAT) open at assembly. Keep JP4 and JP5 joined on pads 2-3.

## Configuration

- **Battery** - leave JP2 open. W1 lands are 1.5 × 2.5 mm with a 0.9 mm gap. VBAT feeds U1 through R4. Keep charging disabled for primary cells.
- **No battery** - leave W1 empty, bridge JP2 and keep backup switching disabled. R6 connects VBACKUP to ground through 10 kΩ.
- **I²C** - default SDA D4 and SCL D5. For SDA D6 and SCL D7, cut both 2-3 links and verify isolation before bridging 1-2 on JP4 and JP5. Never join all three lands. Configure the host accordingly.
- **Fit** - J2 pin 1 (VUSB) is unconnected. Check USB, Qwiic and radio clearance on a sample. For surface mounting, allow access to the rear links and keep host copper clear of exposed rear pads.
