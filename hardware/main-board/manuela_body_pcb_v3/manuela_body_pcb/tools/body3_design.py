"""Manuela main board v3: Mariam's connector layout (KiCad 9 file, 3 Dec 2026) + all other parts placed and routed.
Board-relative mm (top-left of the outline's bounding box = 0,0), seen from the COPPER side."""
import json, os
HERE = os.path.dirname(os.path.abspath(__file__))
K = os.path.join(HERE, '..')
DX, DY = 86.89, 38.85            # her KiCad 9 absolute coordinates = relative + (DX, DY)
BOARD_W, BOARD_H = 173.25 - DX, 120.48 - DY

_I = json.load(open(os.path.join(K, 'intended.json')))          # schematic v10
_S = json.load(open(os.path.join(K, 'manuela_body_symbols.json')))
NETS = {r: dict(p) for r, p in _I.items() if r != 'SW1'}        # SW1 removed (off-board switch in the battery cable)
NETS['J1']['1'] = '+VBAT'                                       # BAT_IN joined to +VBAT in her schematic
FP = {r: _S[r]['fp'] for r in NETS}
VAL = {r: _S[r]['value'] for r in NETS}
UUID = {r: _S[r]['uuid'] for r in NETS}                        # same UUIDs as her KiCad 9 schematic
FP['J4'] = 'Mariam_RFID_RC522:MODULE_CEG006900'

# her footprint for the RC522 module (copied from her board file; local coordinates)
J4_PADS = [('1', 'rect', -8.45, -27.76, 2.1, 2.1)] + [(str(n), 'circle', -8.45 + 2.54 * (n - 1), -27.76, 2.1, 2.1) for n in range(2, 9)]
J4_NPTH = [(-17.5, -14.0), (-14.0, 24.0), (14.0, 24.0), (17.5, -14.0)]      # 3 mm module mounting holes
J4_BOX = (-20.0, -30.0, 20.0, 30.0)                                       # module outline (40 x 60 mm)


def rel(x, y):
    return round(x - DX, 3), round(y - DY, 3)


# ---- fixed: her connector positions (absolute from her file -> relative) ----
FIXED = {
    'J1': (*rel(104.36, 42.93), 90),       # battery: pin 1 +VBAT left, pin 2 GND right
    'J10': (*rel(122.14, 56.75), 0),       # ESP32-C6 pins 10-18
    'J9': (*rel(139.89, 56.78), 0),        # ESP32-C6 pins 1-9
    'J5': (*rel(126.195, 95.31), 90),      # line board
    'J4': (*rel(130.95, 84.88), 180),      # RC522 module
    'J3': (*rel(165.06, 63.34), 180),      # right motor
    'J2': (*rel(165.06, 81.415), 180),     # left motor
    'J7': (*rel(92.74, 77.05), 0),         # head battery
    'J8': (*rel(93.39, 64.1), 180),        # head UART
}
HOLES = [rel(95.070002, 47.030002), rel(165.069998, 47.030002), rel(95.084135, 112.265865), rel(165.069998, 112.299998)]
OUTLINE = [('line', rel(86.904133, 112.26586), rel(86.89, 47.03)), ('line', rel(95.07, 38.85), rel(165.07, 38.85)),
           ('line', rel(165.07, 120.48), rel(95.08414, 120.445867)), ('line', rel(173.25, 47.03), rel(173.25, 112.3)),
           ('arc', rel(86.89, 47.03), rel(89.285867, 41.245867), rel(95.07, 38.85)),
           ('arc', rel(95.084133, 120.445867), rel(89.3, 118.05), rel(86.904133, 112.265867)),
           ('arc', rel(165.07, 38.85), rel(170.854133, 41.245867), rel(173.25, 47.03)),
           ('arc', rel(173.25, 112.3), rel(170.854133, 118.084133), rel(165.07, 120.48))]
CORNER_R = 8.18

# RC522 module outline and antenna area (relative). J4 rot 180: pins at the bottom, antenna toward the top.
_jx, _jy = FIXED['J4'][0], FIXED['J4'][1]
MODULE = (_jx - 20.25, _jy - 30.25, _jx + 20.25, _jy + 30.25)
ANTENNA = (_jx - 20.0, _jy - 30.0, _jx + 20.0, _jy + 10.0)      # module half away from its pins: no GND fill here

P = dict(FIXED)
P.update({
    # ---- power: battery J1 -> U1 LM2940 -> +5V -> D1 -> ESP32-C6 5V (J10-1); +VBAT lane along the top edge ----
    'U1': (27.0, 9.6, 0),          # pins on the left: IN (top) GND OUT (bottom), tab right
    'C3': (20.1, 7.3, 180),        # 10uF at U1 IN (pin 1 right)
    'C2': (13.2, 8.0, 270),        # 100nF on +VBAT next to J1
    'C1': (10.5, 15.4, 0),         # 100uF 25V (+ left)
    'C4': (17.5, 14.9, 0),         # 100uF 10V on +5V (+ left)
    'C5': (24.6, 14.8, 0),       # 100nF on +5V (pin 1 right, at U1 OUT)
    'D1': (35.25, 12.3, 90),       # SS34: anode top, cathode (band) bottom -> J10-1
    'R1': (40.4, 13.2, 0),         # power LED resistor
    'D2': (45.4, 13.2, 180),       # power LED
    # ---- ESP32-C6 3V3 pin (J10-3): decoupling right of J10 ----
    'C7': (38.3, 21.71, 90),        # 100nF: GND top (J10-2 side), +3V3 bottom (J10-3 side)
    'C6': (40.7, 21.71, 90),        # 10uF, same orientation
    # ---- battery sense divider -> J10-5, left of J10 ----
    'R2': (30.4, 28.06, 0),        # +VBAT (left) -> VBAT_SENSE (right, next to J10-5)
    'R3': (30.4, 31.0, 180),      # straddles the +3V3 trunk: SENSE right, GND left
    'C8': (30.4, 33.94, 180),     # straddles the +3V3 trunk: SENSE right, GND left
    # ---- RC522 SPI: 33R resistors left of J10-6/7/8, bundle goes down-left then right above J4 ----
    'R10': (39.4, 30.6, 0),      # SPI_MISO: pin 1 at J10-6
    'R9': (39.4, 33.14, 0),      # SPI_MOSI: pin 1 at J10-7
    'R8': (39.4, 35.68, 0),      # SPI_SCK: pin 1 at J10-8
    'R7': (35.25, 41.8, 0),      # NFC_CS pull-up, right of J4-1 (pin 2 next to J4-1)
    'R11': (36.0, 76.4, 0),       # NFC_RST pull-up under J4-8/J4-7
    'C16': (34.73, 69.4, 90),     # 100nF above J4-8 (+3V3 bottom)
    'C15': (27.6, 69.0, 180),       # 10uF left of the +3V3 trunk
    # ---- I2C pull-ups under J5 ----
    'R5': (45.0, 28.2, 180),       # SDA (pin 2 top, at J5-4)
    'R6': (48.6, 17.93, 0),       # SCL (pin 2 top, at J5-5)
    # ---- UART to the head: R12 on the TX line right of J9 ----
    'R12': (55.8, 44.0, 270),
    # ---- right motor bridge (J3: MR_B top 21.95, MR_A bottom 24.49) ----
    'Q10': (73.8, 18.9, 0),        # high side B (P): D -> MR_B
    'Q7': (73.8, 27.0, 0),         # high side A (P): D -> MR_A
    'Q11': (82.3, 16.9, 270),      # low side B (N): D down -> MR_B, gate IN1 from above
    'Q8': (82.3, 29.5, 90),        # low side A (N): D up -> MR_A, gate IN2 from below
    'C14': (82.6, 23.25, 90),      # across the motor: pin 2 MR_B top, pin 1 MR_A bottom
    'Q9': (66.6, 20.0, 0),         # driver A (N): gate IN1, D -> PG_A
    'Q12': (66.6, 26.2, 0),        # driver B (N): gate IN2, D -> PG_B
    'R17': (69.2, 16.4, 0),        # +VBAT -> PG_B
    'R16': (69.2, 29.6, 0),        # +VBAT -> PG_A
    'R18': (62.0, 18.4, 90),       # IN1 pull-down
    'R19': (62.0, 26.6, 90),       # IN2 pull-down
    'C12': (77.9, 15.6, 90),       # +VBAT 10uF
    'C13': (73.2, 13.9, 0),        # +VBAT 100nF
    # ---- left motor bridge (J2: ML_B top 40.03, ML_A bottom 42.57): same layout, 18.075 mm lower ----
    'Q4': (73.8, 36.975, 0),
    'Q1': (73.8, 45.075, 0),
    'Q5': (82.3, 34.975, 270),
    'Q2': (82.3, 47.575, 90),
    'C11': (82.6, 41.325, 90),
    'Q3': (66.6, 38.075, 0),
    'Q6': (66.6, 44.275, 0),
    'R13': (69.2, 34.475, 0),
    'R4': (69.2, 47.675, 0),
    'R14': (62.0, 36.475, 90),
    'R15': (62.0, 44.675, 90),
    'C9': (77.9, 33.675, 90),
    'C10': (73.2, 31.975, 0),
})

LABELS = [('+', 14.7, 4.08, 1.8), ('+', 5.85, 35.4, 1.8), ('1', 6.5, 28.4, 1.8), ('5V', 30.9, 17.4, 1.8)]
TITLE = ('MANUELA MAIN v3 - FAB LAB ARMENIA', 43.0, 79.6)


def corner_keepouts(step=0.4):
    """rectangles covering the area outside the four rounded corners (copper keep-out for the router)"""
    import math
    out = []
    for (cx, cy), sx, sy in zip(HOLES, (-1, 1, -1, 1), (-1, -1, 1, 1)):
        x = 0.0
        while x < CORNER_R:
            d = x + step                                   # distance band from the outer edge, along x
            dx = CORNER_R - x                              # worst case inside this strip
            yb = CORNER_R - math.sqrt(max(CORNER_R ** 2 - dx ** 2, 0.0)) if dx <= CORNER_R else CORNER_R
            ex = cx + sx * CORNER_R                        # board edge x on this side
            x0, x1 = sorted((ex - sx * x, ex - sx * d))
            ey = cy + sy * CORNER_R
            y0, y1 = sorted((ey - sy * 0.0 + sy * 1.0, ey - sy * yb))
            if yb > 0.05:
                out.append([round(x0, 3), round(y0, 3), round(x1, 3), round(y1, 3)])
            x = d
    return out
