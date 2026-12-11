"""KiCad schematic for the Manuela line sensor board, generated from line_design.py."""
import sys, json
sys.path.insert(0, '..')
from gen_lib import *
import line_design as D

S = Sch('Manuela — line sensor board', paper='A3')
S.project = 'manuela_line'
INTENDED = {}


def part(ref, x, y, a=0):
    lib, sym, value, fp, nets = D.PARTS[ref]
    ends = S.place(lib, sym, ref, value, fp, x, y, a)
    INTENDED[ref] = dict(nets)
    for pin, net in nets.items():
        if net is None:
            S.nc(ends[pin][0], ends[pin][1])
        else:
            S.stub(ends[pin], net)
    return ends


def block(x1, y1, x2, y2, title):
    S.rect(x1, y1, x2, y2)
    S.text(title, x1 + 2.54, y1 + 5.08, 2.0, True)


def notes(x, y, lines, size=1.5, lh=3.3):
    for i, l in enumerate(lines):
        S.text(l.lstrip('*'), x, y + i * lh, size, l.startswith('**'))


# ================= CONNECTORS =================
block(12.7, 12.7, 109.22, 121.92, 'CONNECTORS')
part('J1', 33.02, 33.02)
part('C3', 60.96, 33.02)
notes(71.12, 25.4, ['J1 = cable to the body board J5', '(same pin order: straight cable).',
                    'C3 = 5 V reserve for the GP2D12', 'and the 8 mm LEDs.'])
part('J2', 33.02, 68.58)
notes(50.8, 63.5, ['UPDI programming (serial-UPDI adapter).', 'Power from J1 or from the adapter (3.3 V).'])
part('J3', 33.02, 96.52)
notes(50.8, 93.98, ['Debug: 115200 baud, TX only (PB2).', 'Prints sensor values while you tune.'])

# ================= MCU =================
block(114.3, 12.7, 238.76, 121.92, 'MCU — ATtiny3216 (I2C slave 0x30, 3.3 V, 8 MHz)')
part('U1', 167.64, 63.5)
part('C1', 132.08, 33.02)
part('C2', 132.08, 50.8)
part('R1', 210.82, 96.52)
part('D1', 223.52, 96.52, a=90)
notes(119.38, 99.06, ['C1 next to pin 1 (VCC).', 'D1 = status LED (STAT).'])

# ================= LINE SENSOR =================
block(243.84, 12.7, 408.94, 121.92, 'LINE SENSOR — BFD-1000 5-channel board (J7)')
part('J7', 269.24, 48.26)
part('C6', 289.56, 40.64)
part('C7', 304.8, 40.64)
notes(320.04, 30.48, ['**BFD-1000 5-channel line sensor (9 pins)',
                      'VCC GND S1 S2 S3 S4 S5 CLP NEAR.',
                      'Powered from 3.3 V (it runs on 3.0–5.5 V),',
                      'so all outputs are 3.3 V signals for the ATtiny.',
                      'Connect each wire BY NAME: check the names',
                      'printed on your board, the order can differ.',
                      '',
                      'S1…S5 = line sensors (S1 far left, S3 centre).',
                      'CLP = front bumper switch → PB4.',
                      'NEAR = front obstacle sensor → PB3.',
                      'Read CLP and NEAR with INPUT_PULLUP.',
                      '',
                      '**Tuning: hold it 5–10 mm above the floor and turn',
                      'each potentiometer until its LED changes between',
                      'the floor and the black tape.'])

# ================= FRONT SENSOR =================
block(12.7, 127.0, 172.72, 200.66, 'FRONT SENSOR (GP2D12)')
part('J4', 33.02, 152.4)
part('R2', 60.96, 147.32, a=90)
part('C4', 76.2, 157.48)
part('C5', 48.26, 175.26)
notes(86.36, 142.24, ['GP2D12: 10–80 cm, 5 V, about 33 mA.', 'Vo 2.6 V (10 cm) … 0.4 V (80 cm): fine for the 3.3 V ADC.',
                      'R2 + C4 smooth the signal. C5 right at J4.'])
# J5 (KY-038 clap sensor) removed in v1.1: PB3 is free

# ================= LED DRIVERS =================
block(177.8, 127.0, 408.94, 200.66, '8 mm LEDs — 5 low-side switches (Q1–Q5), LEDs on Manuela via J6')
part('J6', 195.58, 160.02)
for i in range(1, 6):
    x = 215.9 + 38.1 * (i - 1)
    part(f'R{2+i}', x, 147.32)
    part(f'Q{i}', x + 2.54, 167.64)
    part(f'R{7+i}', x - 12.7, 176.53)
notes(185.42, 193.04, ['Pin HIGH = LED on. R8–R12 keep the LEDs off while the ATtiny boots.',
                       'Each LED: long leg (anode) → J6-1 (+5V), short leg (cathode) → its own pin J6-2…6.'])

# ================= NOTES =================
block(12.7, 205.74, 408.94, 284.48, 'NOTES')
pm = [f'{k:>2} {D.PIN_NAMES[k]:<4} {D.PINMAP[k] or "free"}' for k in sorted(D.PINMAP, key=int)]
notes(17.78, 215.9, ['**ATtiny3216 pins (SOIC-20)'] + pm[:10], lh=3.3)
notes(76.2, 215.9, [''] + pm[10:], lh=3.3)
notes(134.62, 215.9, [
    '**Signals',
    'I2C: SDA = PA1, SCL = PA2 (the ALTERNATE TWI pins: Wire.swap(1) in megaTinyCore).',
    'No I2C pull-ups here: they are R5/R6 on the body board.',
    'S1…S5 = PA4 PA5 PA6 PA7 PB5 · FRONT_IR = PB1 (AIN10) · NEAR = PB3',
    'LED1…LED5 = PB0 PC0 PC1 PC2 PC3 · STAT = PA3 · DBG_TX = PB2 · CLP = PB4',
    '',
    '**I2C slave 0x30 (suggested registers)',
    '0x00 line bits S1…S5 (1 = black) · 0x05 position −100…+100 · 0x06 flags (bumper, obstacle)',
    '0x07 LEDs on · 0x08 LEDs blink · 0x09 front distance in cm',
    '',
    '**Single-sided FR1: SMD on the copper side, headers through from the other side.',
    'megaTinyCore · ATtiny3216 · 8 MHz internal (safe at 3.3 V) · 1206 parts.',
], lh=3.3)

S.save('manuela_line.kicad_sch', 'v2', '2026-12-07',
       comments=['ATtiny3216 · BFD-1000 line sensor · GP2D12 · 5× 8 mm LEDs · I2C 0x30',
                 'Pin map chosen for the single-sided PCB', 'Mariam Daghbashyan · Fab Lab Armenia'])
json.dump(INTENDED, open('intended_line.json', 'w'), indent=1)
print('parts:', len(INTENDED))
