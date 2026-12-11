# Manuela main board v3 - wire jumpers

Coordinates in mm from the top-left corner of the board outline (copper side up). Each wire goes through its two 0.95 mm holes from the side WITHOUT copper and is soldered on the copper side. Use insulated wire.

| Wire | Signal | From (x, y mm) | To (x, y mm) | Length |
|---|---|---|---|---|
| W1 | +VBAT | 81.8, 10.1 | 75.0, 16.5 | 9.3 mm |
| W2 | MR_IN1 | 62.2, 14.2 | 65.0, 17.1 | 4.0 mm |
| W3 | MR_IN1 | 59.0, 17.1 | 65.0, 17.1 | 6.0 mm |
| W4 | +VBAT | 75.0, 16.5 | 75.0, 21.1 | 4.6 mm |
| W5 | GND | 9.5, 22.2 | 12.5, 19.2 | 4.2 mm |
| W6 | MR_PG_A | 73.0, 23.5 | 66.8, 23.5 | 6.2 mm |
| W7 | MR_IN2 | 59.4, 28.0 | 64.0, 23.5 | 6.5 mm |
| W8 | MR_IN2 | 76.2, 28.9 | 59.4, 28.0 | 16.8 mm |
| W9 | GND | 65.0, 41.0 | 65.0, 35.2 | 5.8 mm |
| W10 | +VBAT | 75.0, 41.5 | 75.0, 34.9 | 6.6 mm |
| W11 | ML_PG_B | 67.7, 41.7 | 70.4, 38.9 | 4.0 mm |
| W12 | ML_IN1 | 60.8, 52.5 | 60.8, 32.9 | 19.6 mm |
| W13 | GND | 64.7, 47.2 | 65.0, 41.0 | 6.2 mm |
| W14 | GND | 80.4, 37.5 | 80.4, 51.2 | 13.8 mm |
| W15 | I2C_SDA | 44.8, 44.7 | 50.2, 44.7 | 5.4 mm |
| W16 | +VBAT | 75.2, 47.0 | 75.2, 42.7 | 4.4 mm |
| W17 | +VBAT | 65.0, 50.5 | 73.2, 42.2 | 11.6 mm |
| W18 | ML_IN2 | 72.8, 49.2 | 72.8, 53.2 | 4.0 mm |
| W19 | GND | 43.8, 53.9 | 33.0, 53.9 | 10.8 mm |

Total: 19 wires, 150 mm of wire.

W15 (I2C_SDA) and W19 (GND) were planned by hand: SDA has to cross +3V3 and +5V on its way to J5, and the GND pin of J5 sits between +5V and SDA, with no copper pour around it.
