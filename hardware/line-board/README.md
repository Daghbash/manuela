# Manuela line sensor board v2

Fab Lab Armenia · single-sided FR1 · 62 × 48 mm · 4 × M3 holes · 7 Dec 2026

Open `manuela_line.kicad_pro` in KiCad 7 or newer (KiCad 9 asks to update the file: say yes). The schematic and the PCB are linked.
After any edit, press **B** to refill the GND copper.

## What changed from v1.1
- **J7 has 9 pins for the BFD-1000 line sensor** (it was 7 pins for a plain TCRT5000 board). The two new pins use the two ATtiny pins that were free:
  - **CLP** (BFD-1000 front bumper switch) → PB4, pin 7
  - **NEAR** (BFD-1000 front obstacle sensor) → PB3, pin 8
- **1 wire jumper instead of 2.** It's on the UPDI line, 4 mm long, next to J2 (W1 in the preview).
- **J3 (debug TX) moved 4 mm to the right**, so the pin-1 marks of J3 and J4 can't be confused.
- **Pin-1 marks in copper** next to J1, J3, J4, J6 and J7. Every mark is placed so it's clearly closer to its own pin 1 than to any other pin.
- J1 still matches your milled main board: J5 there is 3V3, 5V, GND, SDA, SCL, the same order as J1 here, so the cable is straight (pin 1 to pin 1).

## Status
- 32 parts, all routed. 103 pads checked against the schematic: 0 errors. All 32 parts are linked to the schematic.
- KiCad's rule check finds no clearance, width, hole or edge errors and 0 unconnected pads. The only notices are silkscreen and library-path notices, which don't matter for milling.
- Same rules as the main board:
  - clearance 0.4 mm · tracks 0.5 mm (+5V 1.0 mm) · minimum connection 0.5 mm
  - copper to hole 0.25 mm · copper to edge 0.5 mm
  - round 2.1 mm pads with 0.95 mm holes
- GND is a copper fill with a 0.6 mm minimum width, so no thin copper strip is left to peel off.

## ATtiny3216 pin map
| Pin | Port | Signal |
|---|---|---|
| 1 | VCC | +3V3 |
| 2 3 4 5 6 | PA4 PA5 PA6 PA7 PB5 | S1 S2 S3 S4 S5 (line sensors) |
| 7 | PB4 | **CLP** (bumper, read with `INPUT_PULLUP`) |
| 8 | PB3 | **NEAR** (obstacle, read with `INPUT_PULLUP`) |
| 9 | PB2 | DBG_TX (Serial TX, 115200) |
| 10 | PB1 | FRONT_IR (GP2D12, analog AIN10) |
| 11 12 13 14 15 | PB0 PC0 PC1 PC2 PC3 | LED1 LED2 LED3 LED4 LED5 (HIGH = on) |
| 16 | PA0 | UPDI |
| 17 | PA1 | I2C SDA |
| 18 | PA2 | I2C SCL |
| 19 | PA3 | STAT (status LED D1) |
| 20 | GND | GND |

**I2C uses the ALTERNATE pins PA1/PA2.** In megaTinyCore call `Wire.swap(1);` before `Wire.begin(0x30);`.
No I2C pull-ups on this board: they are on the main board.

## Connectors (copper side up)
| Ref | To | Where | Pin order |
|---|---|---|---|
| J1 | main board J5 (straight 5-wire cable) | bottom edge | pin 1 at the RIGHT end (copper "1"). Right to left: 3V3, 5V, GND, SDA, SCL |
| J7 | BFD-1000 line sensor | right edge | pin 1 at the BOTTOM (copper "1"). Bottom to top: 3V3, GND, S1, S2, S3, S4, S5, CLP, NEAR |
| J4 | GP2D12 | top edge, middle | pin 1 at the RIGHT end (copper "1"). Right to left: Vo, GND, 5V |
| J3 | debug TX (optional) | top edge, right | pin 1 on the LEFT (copper "1"): TX, then GND |
| J6 | 8 mm LEDs | left edge | pin 1 at the TOP (copper "1"): +5V, then LED1−…LED5− |
| J2 | UPDI programmer | left edge, bottom | bottom to top: UPDI, 3V3, GND (the GND pin is the one joined to the copper fill) |

**BFD-1000 wiring:** connect each wire **by the name printed on the BFD-1000**, not by position. Its header may list the pins in a different order from J7. Power it from 3.3 V (it runs on 3.0–5.5 V), so all its outputs are safe for the ATtiny.

## Milling (mods, 1000 dpi, all images the same size and aligned)
| File | What | Tool |
|---|---|---|
| `milling/manuela_line_traces.png` | traces (white = copper stays) | 1/64" end mill, 4 offsets |
| `milling/manuela_line_holes.png` | holes (0.95 mm pads, 3.2 mm mounting) | 1/32" end mill |
| `milling/manuela_line_interior.png` | board outline | 1/32" end mill |

`gerbers/` has F.Cu, Edge.Cuts and the drill file.

## Wire jumper
| Wire | Signal | From (x, y mm) | To (x, y mm) | Length |
|---|---|---|---|---|
| W1 | UPDI | 6.4, 40.4 | 9.2, 37.6 | 4.0 mm |

Coordinates are from the top-left corner of the board, copper side up. The wire goes through its two 0.95 mm holes from the side without copper and is soldered on the copper side. Use insulated wire.

## Assembly
1. Mill the traces, then the holes, then the outline, without moving the board or the zero between jobs.
2. Solder the ATtiny (pin 1 = VCC, at the bottom-right of the chip in this layout), then the other SMD parts, on the copper side.
3. Insert the headers from the side without copper and solder them on the copper side.
4. Fit wire jumper W1.
5. Program through J2 (UPDI) with the board powered from J1 or from the adapter.

## Files
- `manuela_line.kicad_pro / .kicad_pcb / .kicad_sch`: KiCad project
- `manuela_line_schematic_v2.pdf`: schematic
- `milling/`: mods images, preview, jumper list
- `gerbers/`: Gerber and drill files
- `tools/`: the design file (`line_design.py`: parts, pin map, placement) and the scripts that build, route, mark and export the board
