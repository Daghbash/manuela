# Manuela head board v2

Fab Lab Armenia · single-sided FR1 · 54 × 46 mm (your outline) · 4 × M3 holes (your positions) · 8 Dec 2026

v2 is built from your v1 changes: the Fab library XIAO (M1, `PCM_fab:SeeedStudio_XIAO_ESP32S3`) with your 2.1 mm pads and 0.95 mm holes, on the **copper side**, no camera window, your board outline and your mounting holes.

Open `manuela_head.kicad_pro` in KiCad 9. The PCB file is in the older KiCad 7 format: KiCad 9 opens it and saves it in the new format. The schematic is your own file with the XIAO wired. Press **B** after any edit to refill the GND copper.

## What changed from v1
- **XIAO:** the two sockets J4 + J5 are replaced by your M1 footprint. The XIAO sits on the copper side, USB-C at the top edge.
- **Layout mirrored left ↔ right.** On the copper side, D0–D6 are on the XIAO's left column and 5V, GND, D7 on the right. So the amplifier (J6), servo (J3, R2) and C9, C10 moved to the left, and the XIAO power (U1, D1, C1–C4) to the right. Every connection is the same as in v1.
- **No camera window.**
- **Schematic:** every M1 pin is wired: signals by labels, GND pins 13 and 21 to GND, unused pins with no-connect flags. The old notes about sockets and the window are updated.
- Your U2 and C7 moves are kept (mirrored with the rest).

## Status
- 20 parts + 4 mounting holes, all routed. **No wire jumpers.**
- KiCad's rule check finds no clearance, width, hole, edge or connection errors and 0 unconnected pads. The only notices are silkscreen, courtyard and library-path notices, which don't matter for milling.
- Every pad has the same signal as in your v1 board after you updated it from the schematic, and M1 gets the nets below. All 20 parts are linked to your schematic.
- Rules: clearance 0.4 mm · tracks 0.5 mm (power 1.0 mm) · minimum connection 0.5 mm · copper to hole 0.25 mm · copper to edge 0.5 mm · round 2.1 mm pads with 0.95 mm holes.
- GND is one copper fill (minimum width 0.6 mm), a single piece.

## XIAO pin map (unchanged from v1)
| XIAO pin | GPIO | Signal |
|---|---|---|
| D0 | GPIO1 | I2S LRC → MAX98357A |
| D1 | GPIO2 | I2S BCLK → MAX98357A |
| D2 | GPIO3 | I2S DIN → MAX98357A |
| D3 | GPIO4 | SERVO_PWM → R2 → servo |
| D4 D5 | GPIO5 6 | free |
| D6 | GPIO43 | UART TX → R1 → body C6 RX |
| D7 | GPIO44 | UART RX ← body C6 TX |
| D8 D9 D10 | GPIO7 8 9 | microSD on the Sense board: free |
| 3V3 | — | not used |
| GND | — | GND |
| 5V | — | power in, from U1 through D1 |
| pads 15, 16 (BAT) | — | not used |

```cpp
#define I2S_LRC     1    // D0 -> MAX98357A LRC
#define I2S_BCLK    2    // D1 -> MAX98357A BCLK
#define I2S_DOUT    3    // D2 -> MAX98357A DIN
#define PIN_SERVO   4    // D3 (LEDC, 50 Hz, 0.5–2.5 ms)
#define BODY_TX    43    // D6 -> body (boot text also appears here at power-up)
#define BODY_RX    44    // D7 <- body
// Serial1.begin(115200, SERIAL_8N1, BODY_RX, BODY_TX);
```

## Where things are (copper side up, as in KiCad)
| Ref | What | Where | Pin order |
|---|---|---|---|
| M1 | XIAO ESP32-S3 Sense | top middle, USB-C at the top edge | left column D0–D6 from the top, right column 5V, GND, 3V3, D10, D9, D8, D7 from the top |
| J6 | MAX98357A socket | left of the XIAO | top → bottom: LRC, BCLK, DIN, GAIN, SD, GND, VIN |
| J3 | SG90 servo | left, below J6 | top → bottom: SIG (orange), +5V (red), GND (brown) |
| J2 | body J8 (straight 3-wire cable) | under the XIAO's right column | top → bottom: RX (J8-1), TX (J8-2), GND (J8-3) |
| J1 | body J7 (straight 2-wire cable) | bottom right | left pin +VBAT, right pin GND |
| U1, D1, C1–C4 | 5 V for the XIAO | right edge | D1 cathode at the top, toward the XIAO 5V pin |
| U2, C5–C8 | 5 V for servo + speaker | bottom middle | |
| C9, C10 | amplifier VIN capacitors | below-left of J6 | |

GND pins are the ones joined to the copper fill. The − leg of C3 and C7 goes in the pad joined to the fill.

## Milling (mods, 1000 dpi, all images the same size and aligned)
| File | What | Tool |
|---|---|---|
| `milling/manuela_head_traces.png` | traces (white = copper stays) | 1/64" end mill, 4 offsets |
| `milling/manuela_head_holes.png` | holes (0.95 mm pads, 3.2 mm mounting) | 1/32" end mill |
| `milling/manuela_head_interior.png` | board outline | 1/32" end mill |

`gerbers/` has F.Cu, Edge.Cuts and the drill file. The schematic PDF isn't included: export it from KiCad 9 (File → Plot).

## Assembly
1. Mill the traces, then the holes, then the outline, without moving the board or the zero between jobs.
2. Solder the SMD parts on the copper side: U1, U2 (tab = GND), D1, then the 1206 parts.
3. Insert the J1, J2, J3, J6 headers / socket and the electrolytic capacitors from the side without copper and solder them on the copper side.
4. Before fitting the XIAO: connect the battery and measure about 4.6 V on the XIAO's 5V pad (right column, top) and about 5 V on J6 VIN.
5. Fit the XIAO on the copper side.

U1 drops about 3.4 V at full battery and gets warm with the camera and Wi-Fi on (about 1 W): the GND copper around its tab is the heat sink, so don't cover it.

## Files
- `manuela_head.kicad_pro / .kicad_pcb / .kicad_sch`: KiCad project
- `milling/`: mods images and preview
- `gerbers/`: Gerber and drill files
- `tools/`: the design file (`head_design.py`: parts, pin map, placement), the XIAO footprint copy and the scripts that build, route and export the board
