// Manuela main board - TEST 03
// ESP32-C6-LCD-1.47 PLUGGED INTO THE PCB, powered from the PCB (J1)
//
// What it checks (results on the LCD, the RGB LED and the Serial Monitor):
//   - the PCB power part runs the ESP32 (5 V -> D1 -> C6 board -> 3.3 V)
//   - battery voltage through R2 / R3 on GPIO1
//   - the pull-up resistors reach the ESP32:
//       SCL  GPIO9  (R6 4.7k)   SDA  GPIO0 (R5 4.7k)   NFC_CS GPIO5 (R7 10k)
//   - the motor inputs stay LOW (R14 R15 R18 R19 100k pull-downs),
//     so the motors can not start by themselves
//
// RGB LED:  GREEN = everything OK    RED = something failed (see the LCD)
//
// SAFETY: this test only READS the motor pins. It never switches a MOSFET.
//
// HOW TO RUN
//   1. Upload with the ESP32 OUT of the PCB (USB cable only).
//   2. Unplug USB. Plug the ESP32 into J9 / J10. TF card slot must be EMPTY.
//   3. Nothing else on the board (no RC522, line board, head, motors).
//   4. Bench supply on J1: 7.4 V, current limit 300 mA. Switch on.
//
// Arduino IDE: Board "ESP32C6 Dev Module", USB CDC On Boot: Enabled
// Library: Adafruit ST7735 and ST7789 (+ Adafruit GFX, BusIO)

#include <SPI.h>
#include <Adafruit_GFX.h>
#include <Adafruit_ST7789.h>

// ---- screen pins (inside the C6 board, not on the headers) ----
const int LCD_MOSI = 6;
const int LCD_SCLK = 7;
const int LCD_CS   = 14;
const int LCD_DC   = 15;
const int LCD_RST  = 21;
const int LCD_BL   = 22;
const int RGB_LED_PIN = 8;

// ---- PCB lines (schematic "C6 pin map") ----
const int PIN_SCL    = 9;    // header pin 1   (R6 4.7k pull-up)
const int PIN_SDA    = 0;    // header pin 13  (R5 4.7k pull-up)
const int PIN_NFC_CS = 5;    // header pin 18  (R7 10k pull-up)
const int PIN_VBAT   = 1;    // header pin 14  (R2 / R3 divider)
const int PIN_MR_IN1 = 18;   // header pin 2   (R18 100k pull-down)
const int PIN_MR_IN2 = 19;   // header pin 3   (R19 100k pull-down)
const int PIN_ML_IN1 = 20;   // header pin 4   (R14 100k pull-down)
const int PIN_ML_IN2 = 23;   // header pin 5   (R15 100k pull-down)

// Battery divider. You used R2 = 499k, R3 = 100k:
const float DIVIDER = (499.0 + 100.0) / 100.0;
// If your board has R2 = 100k, R3 = 22k, use this line instead:
// const float DIVIDER = (100.0 + 22.0) / 22.0;

const bool SWAP_RED_GREEN = true;   // this board's RGB LED has red and green swapped
const uint8_t BRIGHT = 40;

Adafruit_ST7789 tft(&SPI, LCD_CS, LCD_DC, LCD_RST);
uint16_t C_PURPLE, C_RED, C_CYAN, C_GREY, C_OK;

// ---------------- helpers ----------------

void setLed(uint8_t r, uint8_t g, uint8_t b) {
  if (SWAP_RED_GREEN) rgbLedWrite(RGB_LED_PIN, g, r, b);
  else                rgbLedWrite(RGB_LED_PIN, r, g, b);
}

// A line with an external pull-up must read HIGH even when we pull it
// down inside the chip (internal pull-down is about 45k, much weaker).
// A broken trace or bad socket pin reads LOW -> FAIL.
bool hasPullUp(int pin) {
  pinMode(pin, INPUT_PULLDOWN);
  delay(2);
  bool high = (digitalRead(pin) == HIGH);
  pinMode(pin, INPUT);
  return high;
}

// Motor inputs: only read, never drive.
bool readsLow(int pin) {
  pinMode(pin, INPUT);
  delay(1);
  return digitalRead(pin) == LOW;
}

float readBattery() {
  uint32_t mv = 0;
  for (int i = 0; i < 16; i++) mv += analogReadMilliVolts(PIN_VBAT);
  mv /= 16;
  return (mv / 1000.0) * DIVIDER;
}

// one result row on the screen (26 characters at text size 2)
void row(int i, const char *label, const char *value, bool ok) {
  char buf[32];
  snprintf(buf, sizeof(buf), "%-14s%-8s", label, value);
  int y = 48 + i * 20;
  tft.setTextSize(2);
  tft.setCursor(4, y);
  tft.setTextColor(ST77XX_WHITE, ST77XX_BLACK);
  tft.print(buf);
  tft.setTextColor(ok ? C_OK : C_RED, ST77XX_BLACK);
  tft.print(ok ? "OK  " : "FAIL");
}

void drawTitle() {
  tft.fillScreen(ST77XX_BLACK);
  tft.fillRect(0, 0, 320, 40, C_PURPLE);
  tft.setTextSize(3);
  tft.setTextColor(ST77XX_WHITE);
  tft.setCursor(10, 10);
  tft.print("MANUELA");
  tft.setTextColor(C_CYAN);
  tft.setCursor(190, 10);
  tft.print("TEST 03");
}

// ---------------- main ----------------

void setup() {
  // motor pins first: inputs, so the pull-downs keep the MOSFETs off
  pinMode(PIN_MR_IN1, INPUT);
  pinMode(PIN_MR_IN2, INPUT);
  pinMode(PIN_ML_IN1, INPUT);
  pinMode(PIN_ML_IN2, INPUT);

  Serial.begin(115200);
  delay(500);

  // screen: hardware SPI on GPIO6 / 7 only (no MISO, GPIO4 / 5 belong to the PCB)
  SPI.begin(LCD_SCLK, -1, LCD_MOSI, LCD_CS);
  tft.init(172, 320);
  tft.setRotation(1);
  pinMode(LCD_BL, OUTPUT);
  digitalWrite(LCD_BL, HIGH);

  C_PURPLE = tft.color565(0x48, 0x3b, 0x8b);
  C_RED    = tft.color565(0xe6, 0x26, 0x45);
  C_CYAN   = tft.color565(0x7c, 0xc8, 0xc5);
  C_GREY   = tft.color565(140, 140, 140);
  C_OK     = tft.color565(80, 220, 120);

  analogReadResolution(12);
  drawTitle();
}

void loop() {
  static unsigned long last = 0;
  if (millis() - last < 500) return;
  last = millis();

  char v[16];
  bool allOk = true;

  // 1. battery
  float vbat = readBattery();
  bool okBat = (vbat > 5.5 && vbat < 9.0);
  snprintf(v, sizeof(v), "%.2fV", vbat);
  row(0, "BATT   GPIO1", v, okBat);
  allOk &= okBat;

  // 2-4. pull-up lines
  bool okScl = hasPullUp(PIN_SCL);
  row(1, "SCL    GPIO9", okScl ? "HIGH" : "LOW", okScl);
  bool okSda = hasPullUp(PIN_SDA);
  row(2, "SDA    GPIO0", okSda ? "HIGH" : "LOW", okSda);
  bool okCs = hasPullUp(PIN_NFC_CS);
  row(3, "NFC_CS GPIO5", okCs ? "HIGH" : "LOW", okCs);
  allOk &= okScl && okSda && okCs;

  // 5-6. motor inputs must be LOW
  bool r1 = readsLow(PIN_MR_IN1), r2 = readsLow(PIN_MR_IN2);
  snprintf(v, sizeof(v), "%c  %c", r1 ? 'L' : 'H', r2 ? 'L' : 'H');
  row(4, "R-MOT 18/19", v, r1 && r2);
  bool l1 = readsLow(PIN_ML_IN1), l2 = readsLow(PIN_ML_IN2);
  snprintf(v, sizeof(v), "%c  %c", l1 ? 'L' : 'H', l2 ? 'L' : 'H');
  row(5, "L-MOT 20/23", v, l1 && l2);
  allOk &= r1 && r2 && l1 && l2;

  // RGB LED: green = all OK, red = something failed
  if (allOk) setLed(0, BRIGHT, 0);
  else       setLed(BRIGHT, 0, 0);

  // Serial only if a computer is connected (USB)
  if (Serial) {
    Serial.printf("BATT %.2f V %s | SCL %s | SDA %s | NFC_CS %s | R-MOT %c%c | L-MOT %c%c | %s\n",
                  vbat, okBat ? "OK" : "FAIL",
                  okScl ? "OK" : "FAIL", okSda ? "OK" : "FAIL", okCs ? "OK" : "FAIL",
                  r1 ? 'L' : 'H', r2 ? 'L' : 'H', l1 ? 'L' : 'H', l2 ? 'L' : 'H',
                  allOk ? "ALL OK" : "CHECK");
  }
}
