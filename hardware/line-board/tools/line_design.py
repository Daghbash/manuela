"""Manuela line sensor board: parts, nets, ATtiny pin map and PCB placement (shared by line.py and line_build.py)."""
FP_R = 'Resistor_SMD:R_1206_3216Metric'
FP_C = 'Capacitor_SMD:C_1206_3216Metric'
FP_Q = 'Package_TO_SOT_SMD:SOT-23'
FP_LED = 'LED_SMD:LED_1206_3216Metric'
FP_U = 'Package_SO:SOIC-20W_7.5x12.8mm_P1.27mm'
FP_H = lambda n: f'Connector_PinHeader_2.54mm:PinHeader_1x{n:02d}_P2.54mm_Vertical'

BOARD_W, BOARD_H = 62.0, 48.0

# ATtiny3216 (SOIC-20) pin -> net. VCC 1, GND 20, UPDI PA0 (16) are fixed.
# I2C uses the alternate TWI pins: SDA = PA1 (17), SCL = PA2 (18).
PINMAP = {
    '1': '+3V3', '20': 'GND', '16': 'UPDI',
    '17': 'I2C_SDA', '18': 'I2C_SCL',
    '2': 'S1', '3': 'S2', '4': 'S3', '5': 'S4', '6': 'S5',      # PA4 PA5 PA6 PA7 PB5
    '7': 'CLP',          # PB4: BFD-1000 bumper switch (v2)
    '8': 'NEAR',         # PB3: BFD-1000 front obstacle sensor (v2)
    '9': 'DBG_TX',       # PB2 (USART0 TX)
    '10': 'FRONT_IR',    # PB1 (AIN10)
    '11': 'LED1', '12': 'LED2', '13': 'LED3', '14': 'LED4', '15': 'LED5',   # PB0 PC0 PC1 PC2 PC3
    '19': 'STAT',        # PA3
}
PIN_NAMES = {'1': 'VCC', '2': 'PA4', '3': 'PA5', '4': 'PA6', '5': 'PA7', '6': 'PB5', '7': 'PB4', '8': 'PB3',
             '9': 'PB2', '10': 'PB1', '11': 'PB0', '12': 'PC0', '13': 'PC1', '14': 'PC2', '15': 'PC3',
             '16': 'PA0', '17': 'PA1', '18': 'PA2', '19': 'PA3', '20': 'GND'}

# ref: (lib, symbol, value, footprint, {pin: net})
PARTS = {
    'U1': ('MCU_Microchip_ATtiny', 'ATtiny3216-S', 'ATtiny3216-SF', FP_U, PINMAP),
    'C1': ('Device', 'C', '100nF', FP_C, {'1': '+3V3', '2': 'GND'}),
    'C2': ('Device', 'C', '1µF', FP_C, {'1': '+3V3', '2': 'GND'}),
    'J1': ('Connector_Generic', 'Conn_01x05', 'To body J5', FP_H(5),
           {'1': '+3V3', '2': '+5V', '3': 'GND', '4': 'I2C_SDA', '5': 'I2C_SCL'}),
    'C3': ('Device', 'C', '10µF', FP_C, {'1': '+5V', '2': 'GND'}),
    'J2': ('Connector_Generic', 'Conn_01x03', 'UPDI', FP_H(3), {'1': 'UPDI', '2': '+3V3', '3': 'GND'}),
    'J3': ('Connector_Generic', 'Conn_01x02', 'Debug TX', FP_H(2), {'1': 'DBG_TX', '2': 'GND'}),
    'R1': ('Device', 'R', '1k', FP_R, {'1': 'STAT', '2': 'STAT_LED'}),
    'D1': ('Device', 'LED', 'Status', FP_LED, {'2': 'STAT_LED', '1': 'GND'}),
    'J7': ('Connector_Generic', 'Conn_01x09', 'BFD-1000', FP_H(9),
           {'1': '+3V3', '2': 'GND', '3': 'S1', '4': 'S2', '5': 'S3', '6': 'S4', '7': 'S5', '8': 'CLP', '9': 'NEAR'}),
    'C6': ('Device', 'C', '10µF', FP_C, {'1': '+3V3', '2': 'GND'}),
    'C7': ('Device', 'C', '100nF', FP_C, {'1': '+3V3', '2': 'GND'}),
    'J4': ('Connector_Generic', 'Conn_01x03', 'GP2D12', FP_H(3), {'1': 'FRONT_VO', '2': 'GND', '3': '+5V'}),
    'R2': ('Device', 'R', '1k', FP_R, {'1': 'FRONT_VO', '2': 'FRONT_IR'}),
    'C4': ('Device', 'C', '100nF', FP_C, {'1': 'FRONT_IR', '2': 'GND'}),
    'C5': ('Device', 'C', '10µF', FP_C, {'1': '+5V', '2': 'GND'}),
    'J6': ('Connector_Generic', 'Conn_01x06', '8 mm LEDs', FP_H(6),
           {'1': '+5V', '2': 'K1', '3': 'K2', '4': 'K3', '5': 'K4', '6': 'K5'}),
}
for i in range(1, 6):
    PARTS[f'R{2+i}'] = ('Device', 'R', '330Ω', FP_R, {'1': f'K{i}', '2': f'LD{i}'})
    PARTS[f'Q{i}'] = ('Device', 'Q_NMOS_GSD', 'NDS355AN', FP_Q, {'1': f'LED{i}', '2': 'GND', '3': f'LD{i}'})
    PARTS[f'R{7+i}'] = ('Device', 'R', '100k', FP_R, {'1': f'LED{i}', '2': 'GND'})

# ---------------- PCB placement (board-relative mm, rotation) ----------------
P = {
    'U1': (32.0, 28.0, 180),
    'J1': (37.08, 44.4, 270),                 # left to right: SCL SDA GND 5V 3V3
    'C1': (41.4, 35.0, 0), 'C2': (41.4, 38.4, 0),
    'J7': (57.0, 39.4, 180),                  # top to bottom: NEAR CLP S5 S4 S3 S2 S1 GND 3V3
    'C6': (52.0, 40.6, 0), 'C7': (52.0, 44.0, 0),
    'J4': (38.08, 4.0, 270),                  # left to right: 5V GND Vo
    'R2': (38.0, 10.0, 270), 'C4': (34.0, 13.0, 90), 'C5': (30.0, 9.0, 90), 'C3': (26.0, 9.0, 90),
    'J3': (49.0, 4.0, 90),                    # TX GND (v2: moved right, away from J4's pin-1 mark)
    'J6': (4.0, 10.0, 0),                     # top to bottom: 5V K1..K5
    'J2': (4.0, 39.2, 180),                  # top to bottom: GND 3V3 UPDI
    'R1': (12.0, 40.0, 0), 'D1': (17.0, 40.0, 180),
}
for i in range(1, 6):        # LED driver rows: R330 (K -> drain), Q (gate from the ATtiny), R100k gate pull-down
    y = 12.0 + 5.0 * (i - 1)
    P[f'R{2+i}'] = (9.4, y, 0)
    P[f'Q{i}'] = (14.6, y, 180)
    P[f'R{7+i}'] = (20.0, y - 0.51, 90)
HOLES = [(3.5, 3.5), (58.5, 3.5), (3.5, 44.8), (58.5, 44.8)]

# copper labels (text, x, y, size): pin-1 marks, re-placed next to their pin after routing; long text = title
LABELS = []          # pin-1 marks are placed after routing by marks.py (v2)
TITLE = ('MANUELA LINE v2 - FAB LAB ARMENIA', 31.0, 46.6)   # on the silkscreen
