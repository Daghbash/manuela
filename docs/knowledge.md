# Manuela — knowledge from earlier chats (status 11 Dec 2026)

## Status
- Main board: milled 2-sided, all 13 vias wired and soldered on both sides, all parts soldered,
  all connections checked with the tester. TEST 03 not run yet.
- Line board v2 and head board: designed in KiCad, NOT milled yet. Line board will be 2-sided.
- Next steps: run TEST 03 (tests/test_main_board_power), then TEST 04 (motors).
- Manuela tours the machines for Neil in the DILIJAN lab (NFC tags, floor tape and Wi-Fi are tested there).

## Main board: soldered values that differ from the schematic
Mariam used values from the lab's resistor box (10 Dec):
- Battery divider R2 = 499k, R3 = 100k (schematic still says 100k / 22k). Battery V = ADC V x 5.99.
- RC522 SPI series resistors: 49.9 ohm (schematic 33 ohm).
- UART TX series resistor: 499 ohm (schematic 330 ohm).
- I2C pull-ups R5, R6: 4.99k (schematic 4.7k).
Use these real values for tester checks and code. Don't change the KiCad files unless Mariam asks.

## ESP32-C6-LCD-1.47 (main board)
- Arduino: board "ESP32C6 Dev Module", USB CDC On Boot = Enabled, esp32 core 3.x.
- Its RGB LED has red and green swapped: use SWAP_RED_GREEN = true.
- The TF card slot must stay EMPTY (GPIO4/5 are used by the PCB).
- Upload with the ESP32 out of the PCB (USB only), then plug it into J9/J10. Bench supply on J1.

## Motor rules (12GA-N20 motors are 3 V, battery is 6.0-8.4 V) — for ALL motor code
- PWM 20 kHz. Duty never above 3.0 V / battery voltage (36-50 %). Never 100 %.
- Every motor command goes through ONE function that has this limit inside. Soft start over about 0.3 s.
- NEVER set IN1 and IN2 HIGH together (it shorts the battery through the MOSFETs).
  To change direction: both LOW, wait 2 ms, then switch on the other pin.
- TEST 04 plan: one motor at a time, slowly, each direction; screen shows duty, direction and battery;
  bench supply current limit about 500 mA.

## Line board v2
- Sensor board is a BFD-1000. J7 wiring: 3V3, GND, S1-S5, CLP, NEAR (connect by the names printed on the BFD-1000).
- CLP (front bumper) -> ATtiny PB4, NEAR (front obstacle) -> ATtiny PB3: Manuela can stop when she touches or nearly touches something.
- ATtiny3216: programmed through UPDI with megaTinyCore; planned I2C slave address 0x30.
- The 5 x 8 mm LEDs run from 5 V, switched by NDS355AN MOSFETs (the ATtiny runs on 3.3 V).

## Head board (XIAO ESP32-S3 Sense)
- Already on the Sense board, no wiring: camera, PDM microphone (CLK GPIO42, DATA GPIO41), microSD (CS GPIO21).
  Leave D8, D9, D10 free for the microSD.
- UART to the body board at 115200. Both boards print boot text on UART at power-up,
  so every message needs a start byte and a checksum.

## Not decided yet (ask Mariam before building)
- Manuela's brain: a laptop over Wi-Fi (speech -> text -> AI in Manuela's character -> speech, AI keys stay
  on the laptop) OR the XIAO calling a cloud AI directly.
- How the tour starts and stops (the clap sensor was dropped).
- Manuela's character and way of speaking.
- Planned: each participant's QR code holds only an ID like FA27-014; details are looked up from that ID.

## Milling 2-sided boards
- Export the back copper (B.Cu) MIRRORED, with the same origin as all other layers.
- Order: front traces -> holes -> flip the board -> back traces -> outline last.
- Milled vias are not plated: push a wire through each via and solder it on both sides.

## Known outdated files
- The README.md in each hardware/ board folder describes an older version of that board
  (for example, the main board README still says single-sided with jumper wires). Don't trust them.
