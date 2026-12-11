"""Wire the XIAO symbol (M1) in Mariam's KiCad 9 schematic with labels, GND labels and no-connect flags."""
import uuid, re
src = open('her_v1.kicad_sch', encoding='utf-8').read()
X0, Y0 = 340.36, 44.45                      # M1 position (rotation 0)
# pin number: (lib x, lib y, angle, net or None)
PINS = {
    '1': (-12.7, 12.7, 0, 'I2S_LRC'), '2': (-12.7, 10.16, 0, 'I2S_BCLK'), '3': (-12.7, 7.62, 0, 'I2S_DIN'),
    '4': (-12.7, 5.08, 0, 'SERVO_PWM'), '5': (-12.7, 2.54, 0, None), '6': (-12.7, 0, 0, None),
    '7': (-12.7, -2.54, 0, 'UART_TX'), '8': (-12.7, -5.08, 0, 'UART_RX'), '9': (-12.7, -7.62, 0, None),
    '10': (-12.7, -10.16, 0, None), '11': (-12.7, -12.7, 0, None),
    '12': (-2.54, 17.78, 270, None), '14': (0, 17.78, 270, '5V_XIAO'), '16': (2.54, 17.78, 270, None),
    '15': (-2.54, -17.78, 90, None), '25': (0, -17.78, 90, None), '13': (2.54, -17.78, 90, 'GND'), '21': (5.08, -17.78, 90, 'GND'),
    '18': (12.7, 10.16, 180, None), '17': (12.7, 5.08, 180, None), '22': (12.7, 2.54, 180, None), '19': (12.7, 0, 180, None),
    '20': (12.7, -2.54, 180, None), '23': (12.7, -7.62, 180, None), '24': (12.7, -10.16, 180, None),
}
U = lambda: str(uuid.uuid4())
items = []
L = 5.08
for n, (px, py, a, net) in PINS.items():
    x, y = round(X0 + px, 2), round(Y0 - py, 2)
    if net is None:
        items.append(f'\t(no_connect\n\t\t(at {x} {y})\n\t\t(uuid "{U()}")\n\t)')
        continue
    dx, dy, la, just = {0: (-L, 0, 180, 'right bottom'), 180: (L, 0, 0, 'left bottom'),
                        270: (0, -L, 90, 'left bottom'), 90: (0, L, 270, 'right bottom')}[a]
    ex, ey = round(x + dx, 2), round(y + dy, 2)
    items.append(f'\t(wire\n\t\t(pts\n\t\t\t(xy {x} {y}) (xy {ex} {ey})\n\t\t)\n\t\t(stroke\n\t\t\t(width 0)\n\t\t\t(type default)\n\t\t)\n\t\t(uuid "{U()}")\n\t)')
    items.append(f'\t(label "{net}"\n\t\t(at {ex} {ey} {la})\n\t\t(effects\n\t\t\t(font\n\t\t\t\t(size 1.27 1.27)\n\t\t\t)\n\t\t\t(justify {just})\n\t\t)\n\t\t(uuid "{U()}")\n\t)')
# a short note next to the XIAO
note = ('\t(text "XIAO ESP32-S3 Sense (M1) on the COPPER side, USB-C at the top edge.\\n'
        'D0 D1 D2 = I2S to the MAX98357A · D3 = servo · D6 TX / D7 RX = body UART.\\n'
        'D8 D9 D10 = microSD on the Sense board (free) · D4 D5 free · bottom pads not used."\n'
        '\t\t(exclude_from_sim no)\n\t\t(at 299.72 76.2 0)\n\t\t(effects\n\t\t\t(font\n\t\t\t\t(size 1.5 1.5)\n\t\t\t)\n\t\t\t(justify left bottom)\n\t\t)\n'
        f'\t\t(uuid "{U()}")\n\t)')
items.append(note)
k = src.index('\n\t(symbol\n')                      # insert before the first placed symbol
out = src[:k] + '\n' + '\n'.join(items) + src[k:]
out = re.sub(r'\(rev "v1"\)', '(rev "v2")', out, count=1)
out = out.replace('v1: single-sided FR1, camera window between the XIAO sockets',
                  'v2: XIAO footprint on the copper side (Fab library), no camera window')
open('manuela_head.kicad_sch', 'w', encoding='utf-8').write(out)
print('added', len(items), 'items')
