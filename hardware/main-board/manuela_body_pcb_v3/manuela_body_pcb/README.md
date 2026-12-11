# Manuela main board v3 (routed from your layout)

Fab Lab Armenia · single-sided FR1 · 86.4 × 81.6 mm · rounded corners · 4 × M3 holes

**v3 (3 Dec 2026):** made from your KiCad 9 file `manuela_body_pcb_v2.1_MY-CHANGESS`.
- Your board outline, mounting holes and all connector positions are kept: J1, J2, J3, J4 (RC522), J5, J7, J8, J9, J10. The board uses the same coordinates as your file.
- **SW1 is removed**, as in your schematic. J1 pin 1 is now +VBAT directly, so put the power switch in the battery cable.
- All other parts (U1, D1, D2, the capacitors and resistors, and both H-bridges) are placed again around your connectors, and every track is routed again.

Open `manuela_body.kicad_pro` in KiCad 9. The schematic is your own file, unchanged, and all 59 footprints are linked to it by the same IDs. "Update PCB from schematic" should show no changes.
After any edit, press **B** to refill the GND copper.

## Status
- 59 parts, 156 pads checked against your schematic: 0 errors.
- KiCad's rule check: 0 clearance, track width, hole or edge errors, and 0 unconnected pads.
  The remaining notices don't matter for a milled board:
  - courtyard overlaps, all with the big RC522 outline (J4): the parts sit under the module;
  - silkscreen and library notices.
- Rules: clearance 0.4 mm · tracks 0.5 mm (battery, 5 V and motor wires 1.0 mm; the 5 V line to J5 0.6 mm) · min. connection 0.5 mm · copper to hole 0.25 mm · copper to edge 0.5 mm.
- Through-hole pads: 2.1 mm with 0.95 mm holes.
  - **J4 pin 1:** I made the pad 2.1 × 2.1 mm square. Your footprint had 2.1 × 1.725 mm, which leaves only a 0.39 mm copper ring around the 0.95 mm hole.
- GND is a copper fill. The mill only cuts the 0.4 mm isolation around the tracks.
- **19 wire jumpers**, 150 mm of wire in total. Most are 4–7 mm long; W12 (19.6 mm), W8 (16.8 mm) and W14 (13.8 mm) are the long ones. See `milling/jumper_wires.md` and the numbers W1–W19 in `milling/manuela_body_preview.png`.

## RC522 antenna area (important)
- **No GND fill under the antenna.** There is no copper fill in the 40 × 40 mm area under the RC522 antenna (the upper part of the module outline). This is a KiCad rule area, so a refill keeps it empty. Only thin tracks run there.
- **Opposite sides.** The ESP32-C6 sockets (J9, J10) and the line-board connector J5 are inside the RC522 outline, as in your layout. So the RC522 module must go on the other side of the board from the C6. Mount it on a header high enough that the J5 and J9/J10 pins don't touch it.
- **Test the read range.** The C6 board and its metal sit near the antenna. Test the NFC read range with everything mounted before you fix the stops on the line.

## C6 pins (unchanged from v2.1 / schematic v10)

| J9 (C6 pins 1–9) | J10 (C6 pins 10–18) |
|---|---|
| 1 I2C SCL | 10 5V (via D1) |
| 2 right motor IN1 | 11 GND |
| 3 right motor IN2 | 12 3V3 |
| 4 left motor IN1 | 13 I2C SDA |
| 5 left motor IN2 | 14 battery sense |
| 6, 7 not used | 15 SPI MISO |
| 8 UART RX (from head) | 16 SPI MOSI |
| 9 UART TX (to head, via R12) | 17 SPI SCK |
| | 18 NFC CS |

**C6 socket spacing:** in your layout the two socket rows are 17.75 mm apart (v2.1 used 17.78 mm). Please measure the real ESP32-C6-LCD-1.47 before milling.

## Where things go
- **J10 area:** battery sense divider R2, R3, C8 (left of J10) and the 3V3 capacitors C6, C7 (right of J10).
- **Between the sockets:** the SPI resistors R8–R10 and the I2C pull-ups R5, R6.
- **R7:** the NFC CS pull-up, just below J10.
- **Around J4:** R11 (RST pull-up) under the J4 pins, C16 above J4 pin 8 and C15 left of it.
- **J9 to the head (UART):** both lines run around the left and bottom edge of the board to J8, so they cross nothing.
- **SPI bus to J4:** it passes left of J5 and comes into the J4 pins from below.
- **Regulator and LED:** U1, C1–C5 and D1 stay in the top-left corner, with the power LED (R1, D2) above J10/J9.
- **H-bridges:** right motor (J3) at the top, left motor (J2) below it, both next to their connectors.

## Copper marks
- "+" next to J1 (battery) and J7 (head power).
- "1" under J8 (pin 1 = TX out, bottom pin).
- "5V" at the C6 5V pin (top hole of J10).
- "MANUELA v3 / FAB LAB ARMENIA" in the empty bottom-right corner.

## Milling (mods, 1000 dpi, all images the same size and aligned)
| File | What | Tool |
|---|---|---|
| `milling/manuela_body_traces.png` | traces (white = copper stays) | 1/64" end mill, 4 offsets |
| `milling/manuela_body_holes.png` | all holes (pads and jumpers 0.95 mm, mounting 3 mm) | 1/32" end mill |
| `milling/manuela_body_interior.png` | board outline | 1/32" end mill |

`gerbers/` has F.Cu, Edge.Cuts and the drill file, if you prefer FlatCAM or another CAM tool.
`manuela_body_parts_A4_1to1.pdf` is the 1:1 print. Page 1 shows the placement, page 2 the parts to cut out and lay on the board.

## Assembly
1. Mill the traces, then the holes, then the outline.
2. Solder all SMD parts on the copper side.
3. Insert the through-hole parts (headers, C1, C4) from the side WITHOUT copper, and solder them on the copper side. Choose the C6 socket side and the RC522 side as described above.
4. Fit the 19 wire jumpers. Pass insulated wire through the two holes from the side without copper and solder it on the copper side. The list is in `milling/jumper_wires.md`.

## Files
- **KiCad project:** `manuela_body.kicad_pro / .kicad_pcb / .kicad_sch`, `manuela.kicad_sym`, `sym-lib-table`. The schematic is your file. For a PDF of it, use File → Plot in KiCad 9.
- **`milling/`:** mods images, preview and the jumper list.
- **`gerbers/`:** Gerber and drill files.
- **`tools/`:** the Python scripts used to place, route and check the board:
  - `body3_design.py`: placement;
  - `pre10.json`: hand-planned tracks;
  - `router3.py`: router;
  - `gnd_fix.py` / `prune_gnd.py`: GND fill check;
  - `finalize3.py`: final checks.
