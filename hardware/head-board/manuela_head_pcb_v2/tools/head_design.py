"""Manuela head board: parts, nets, XIAO pin map and PCB placement (shared by head.py and head_build.py).

Single-sided FR1. SMD parts sit on the copper side. Sockets, headers and the two electrolytic capacitors go in
from the side WITHOUT copper. The XIAO ESP32-S3 Sense plugs into J4 + J5 with its metal shield facing away from
the board, so its Sense camera board faces the board and looks through the WINDOW cut between the sockets.

KiCad shows the copper side. Seen from that side the XIAO is mirrored:
  right column (J4) top -> bottom = XIAO pins 1..7 = D0 D1 D2 D3 D4 D5 D6
  left column  (J5) top -> bottom = XIAO pins 14..8 = 5V GND 3V3 D10 D9 D8 D7
(USB-C at the top edge in both views).
"""
FP_R = 'PCM_fab:R_1206'
FP_C = 'PCM_fab:C_1206'
FP_CP = 'Capacitor_THT:CP_Radial_D6.3mm_P2.50mm'
FP_REG = 'Package_TO_SOT_SMD:SOT-223-3_TabPin2'
FP_D = 'Diode_SMD:D_SMA'
FP_H = lambda n: f'Connector_PinHeader_2.54mm:PinHeader_1x{n:02d}_P2.54mm_Vertical'
FP_S7 = 'Connector_PinSocket_2.54mm:PinSocket_1x07_P2.54mm_Vertical'
REG = ('Regulator_Linear', 'SPX2920M3-3.3_SOT223')      # same pinout as LM2940 SOT-223: 1 IN, 2 GND (tab), 3 OUT

BOARD_W, BOARD_H = 54.0, 46.0
WINDOW = None                                            # v2: no camera window
SHIFT = (-5.134214, 0.044214)                            # move the finished board onto Mariam's outline

# XIAO ESP32-S3 Sense pin -> (name, GPIO, net)
XIAO = {
    1: ('D0', 'GPIO1', 'I2S_LRC'), 2: ('D1', 'GPIO2', 'I2S_BCLK'), 3: ('D2', 'GPIO3', 'I2S_DIN'),
    4: ('D3', 'GPIO4', 'SERVO_PWM'), 5: ('D4', 'GPIO5', None), 6: ('D5', 'GPIO6', None), 7: ('D6', 'GPIO43', 'UART_TX'),
    8: ('D7', 'GPIO44', 'UART_RX'), 9: ('D8', 'GPIO7', None), 10: ('D9', 'GPIO8', None), 11: ('D10', 'GPIO9', None),
    12: ('3V3', '', None), 13: ('GND', '', 'GND'), 14: ('5V', '', '5V_XIAO'),
}

PARTS = {
    # power in
    'J1': ('Connector_Generic', 'Conn_01x02', 'From body J7 (battery)', FP_H(2), {'1': '+VBAT', '2': 'GND'}),
    # regulator 1: XIAO only
    'U1': (REG[0], REG[1], 'LM2940-5.0', FP_REG, {'1': '+VBAT', '2': 'GND', '3': '5V_REG'}),
    'C1': ('Device', 'C', '10µF 25V', FP_C, {'1': '+VBAT', '2': 'GND'}),
    'C2': ('Device', 'C', '100nF', FP_C, {'1': '+VBAT', '2': 'GND'}),
    'C3': ('Device', 'C_Polarized', '100µF 10V', FP_CP, {'1': '5V_REG', '2': 'GND'}),
    'C4': ('Device', 'C', '100nF', FP_C, {'1': '5V_REG', '2': 'GND'}),
    'D1': ('Device', 'D_Schottky', 'SS34', FP_D, {'1': '5V_XIAO', '2': '5V_REG'}),
    # regulator 2: servo + amplifier
    'U2': (REG[0], REG[1], 'LM2940-5.0', FP_REG, {'1': '+VBAT', '2': 'GND', '3': '5V_SERVO'}),
    'C5': ('Device', 'C', '10µF 25V', FP_C, {'1': '+VBAT', '2': 'GND'}),
    'C6': ('Device', 'C', '100nF', FP_C, {'1': '+VBAT', '2': 'GND'}),
    'C7': ('Device', 'C_Polarized', '100µF 10V', FP_CP, {'1': '5V_SERVO', '2': 'GND'}),
    'C8': ('Device', 'C', '100nF', FP_C, {'1': '5V_SERVO', '2': 'GND'}),
    # XIAO ESP32-S3 Sense, Fab library footprint, on the copper side (v2)
    'M1': ('fab-kicad', 'Module_XIAO-ESP32S3', 'Module_XIAO-ESP32S3', 'PCM_fab:SeeedStudio_XIAO_ESP32S3',
           {**{str(i): XIAO[i][2] for i in range(1, 15)}, '15': None, '16': None}),
    # MAX98357A I2S amplifier module on a 1x7 socket: LRC BCLK DIN GAIN SD GND VIN
    'J6': ('Connector_Generic', 'Conn_01x07', 'MAX98357A module', FP_S7,
           {'1': 'I2S_LRC', '2': 'I2S_BCLK', '3': 'I2S_DIN', '4': None, '5': None, '6': 'GND', '7': '5V_SERVO'}),
    'C9': ('Device', 'C', '10µF', FP_C, {'1': '5V_SERVO', '2': 'GND'}),
    'C10': ('Device', 'C', '100nF', FP_C, {'1': '5V_SERVO', '2': 'GND'}),
    # SG90 servo: brown GND, red +5V, orange signal
    'J3': ('Connector_Generic', 'Conn_01x03', 'SG90 servo', FP_H(3), {'1': 'GND', '2': '5V_SERVO', '3': 'SERVO_SIG'}),
    'R2': ('Device', 'R', '330Ω', FP_R, {'1': 'SERVO_PWM', '2': 'SERVO_SIG'}),
    # UART to the body board (straight cable to body J8: 1 body TX, 2 body RX, 3 GND)
    'J2': ('Connector_Generic', 'Conn_01x03', 'To body J8 (UART)', FP_H(3), {'1': 'UART_RX', '2': 'UART_TX_OUT', '3': 'GND'}),
    'R1': ('Device', 'R', '330Ω', FP_R, {'1': 'UART_TX', '2': 'UART_TX_OUT'}),
}

# ---------------- PCB placement (board-relative mm, rotation) ----------------
# v2 = v1 mirrored left <-> right, because the XIAO now sits on the copper side (D0-D6 on the left column).
P = {
    'M1': (34.38, 12.12, 0),        # USB-C at the top edge; left column D0..D6, right column 5V..D7
    'J6': (18.0, 4.5, 0),           # pin 1 (LRC) at the top, pin 7 (VIN) at the bottom
    'R2': (23.0, 23.0, 270),
    'J3': (18.0, 33.08, 180),       # pin 1 GND at the bottom, SIG at the top
    'C9': (13.0, 23.5, 270), 'C10': (10.0, 23.5, 270),
    'R1': (34.5, 27.04, 0),
    'J2': (42.0, 24.5, 0),          # RX, TX, GND from the top
    'D1': (45.2, 6.5, 270),         # cathode at the top (to the XIAO 5V pin), anode below
    'C3': (50.7, 8.6, 270),         # + at the top pad, - below
    'C4': (47.0, 12.6, 0),
    'U1': (48.0, 19.0, 90),         # pins along the bottom: IN left, GND, OUT right; tab above
    'C1': (48.5, 25.5, 0), 'C2': (48.5, 28.5, 0),
    'U2': (34.34, 39.35, 270),      # pins along the top: OUT left, GND, IN right; tab below
    'C5': (41.0, 36.0, 180), 'C6': (41.0, 33.0, 180),
    'C7': (27.97, 35.88, 180), 'C8': (28.5, 42.5, 180),
    'J1': (43.46, 42.5, 90),        # pin 1 +VBAT left, pin 2 GND right
}
HOLES = [(50.1, 3.88), (50.11, 42.49), (3.73, 42.24), (3.96, 4.01)]   # Mariam's positions
LABELS = []
TITLE = ('MANUELA HEAD v2 - FAB LAB ARMENIA', 27.0, 44.6)
