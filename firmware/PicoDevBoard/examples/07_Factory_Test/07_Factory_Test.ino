// 07_Factory_Test - production test for the PICO Dev Board
//
// Runs automatically after reset and prints one machine-readable line per test:
//   FT,<test>,<PASS|FAIL|INFO|SKIP>,<measured>,<limit>
// and a final line:
//   FT,RESULT,<PASS|FAIL>,<mac>,<failed tests>
// tools/factory_test_logger.py reads these lines and appends them to a CSV log.
//
// Operator steps (answered over serial, or by the logger script):
//   LEDs:  type y if every LED shows the colour asked for, n otherwise
//   BOOT:  press and release the BOOT button when asked
// Send "auto" within 3 s of reset to skip operator steps (they are reported as SKIP).
// Send "r" at any time to run the test again.
//
// LIMITS ARE PROVISIONAL. They come from datasheet nominal values, not from measured
// boards. TODO: validate on known-good boards before production (see docs/AUDIT.md T1-T10).

#include <PicoDevBoard.h>
#include <Adafruit_NeoPixel.h>
#include <WiFi.h>
#include <esp_mac.h>

#define FT_VERSION "0.1.0"

// Provisional limits
const uint32_t FLASH_EXPECTED_BYTES = 4UL * 1024 * 1024;  // ESP32-PICO-D4: 4 MB
const float ACC_MAG_MIN_G = 0.90f, ACC_MAG_MAX_G = 1.10f;   // board lying flat, still
const float GYRO_OFFSET_MAX_DPS = 20.0f;                    // at rest
const float TEMP_MIN_C = 5.0f, TEMP_MAX_C = 70.0f;          // IMU die temperature
const int WIFI_MIN_NETWORKS = 1;                            // at least one AP visible
const uint32_t OPERATOR_TIMEOUT_MS = 30000;

PicoIMU imu;
Adafruit_NeoPixel leds(PICO_LED_COUNT, PICO_LED_PIN, NEO_GRB + NEO_KHZ800);
bool autoMode = false;
String failed;

void report(const char *test, bool pass, const String &value, const String &limit) {
  Serial.printf("FT,%s,%s,%s,%s\n", test, pass ? "PASS" : "FAIL", value.c_str(), limit.c_str());
  if (!pass) failed += String(failed.length() ? ";" : "") + test;
}
void info(const char *test, const String &value) {
  Serial.printf("FT,%s,INFO,%s,\n", test, value.c_str());
}
void skip(const char *test, const char *why) { Serial.printf("FT,%s,SKIP,%s,\n", test, why); }

String macString() {
  uint8_t m[6];
  esp_read_mac(m, ESP_MAC_WIFI_STA);
  char s[18];
  snprintf(s, sizeof(s), "%02x:%02x:%02x:%02x:%02x:%02x", m[0], m[1], m[2], m[3], m[4], m[5]);
  return s;
}

// Wait for a line from the operator. Returns "" on timeout.
String waitLine(uint32_t timeoutMs) {
  String line;
  uint32_t t0 = millis();
  while (millis() - t0 < timeoutMs) {
    while (Serial.available()) {
      char c = Serial.read();
      if (c == '\n' || c == '\r') {
        if (line.length()) return line;
      } else {
        line += c;
      }
    }
    delay(5);
  }
  return "";
}

void fill(uint8_t r, uint8_t g, uint8_t b) {
  for (uint8_t i = 0; i < PICO_LED_COUNT; i++) leds.setPixelColor(i, leds.Color(r, g, b));
  leds.show();
}

void testChip() {
  // Core 3.x reports the revision as major * 100 + minor (e.g. 100 = v1.0).
  uint16_t rev = ESP.getChipRevision();
  info("CHIP_MODEL", String(ESP.getChipModel()) + " v" + String(rev / 100) + "." + String(rev % 100));
  info("MAC", macString());
  info("SDK", ESP.getSdkVersion());
  uint32_t fs = ESP.getFlashChipSize();
  report("FLASH_SIZE", fs == FLASH_EXPECTED_BYTES, String(fs), String(FLASH_EXPECTED_BYTES));
}

void testI2C() {
  Wire.begin(PICO_SDA_PIN, PICO_SCL_PIN, PICO_I2C_HZ);
  String found;
  bool imuSeen = false;
  for (uint8_t a = 1; a < 127; a++) {
    Wire.beginTransmission(a);
    if (Wire.endTransmission() == 0) {
      char h[6];
      snprintf(h, sizeof(h), "0x%02X", a);
      found += String(found.length() ? " " : "") + h;
      if (a == PICO_IMU_ADDR) imuSeen = true;
    }
  }
  report("I2C_SCAN", imuSeen, found.length() ? found : "none", "0x68 present");
}

void testIMU() {
  bool ok = imu.begin();
  char id[8];
  snprintf(id, sizeof(id), "0x%02X", imu.whoAmI());
  report("IMU_WHOAMI", ok, id, "0x68");
  if (!ok) {
    skip("IMU_ACCEL", "no IMU");
    skip("IMU_GYRO", "no IMU");
    skip("IMU_TEMP", "no IMU");
    return;
  }
  Serial.println("# Keep the board flat and still...");
  delay(500);
  const int N = 100;
  double sAx = 0, sAy = 0, sAz = 0, sGx = 0, sGy = 0, sGz = 0, sT = 0;
  float gMin = 1e9, gMax = -1e9;
  int good = 0;
  for (int i = 0; i < N; i++) {
    PicoIMUData d;
    if (imu.read(d)) {
      sAx += d.ax; sAy += d.ay; sAz += d.az;
      sGx += d.gx; sGy += d.gy; sGz += d.gz; sT += d.tempC;
      gMin = min(gMin, d.gx); gMax = max(gMax, d.gx);
      good++;
    }
    delay(10);
  }
  if (good < N * 9 / 10) {
    report("IMU_READ", false, String(good) + "/" + String(N), ">=90% reads OK");
    return;
  }
  float ax = sAx / good, ay = sAy / good, az = sAz / good;
  float mag = sqrtf(ax * ax + ay * ay + az * az);
  report("IMU_ACCEL", mag >= ACC_MAG_MIN_G && mag <= ACC_MAG_MAX_G, String(mag, 3) + "g",
         String(ACC_MAG_MIN_G, 2) + "-" + String(ACC_MAG_MAX_G, 2) + "g");

  float gx = sGx / good, gy = sGy / good, gz = sGz / good;
  float off = max(fabsf(gx), max(fabsf(gy), fabsf(gz)));
  // A gyro that never changes value (gMin == gMax) is treated as not running.
  bool alive = gMax > gMin;
  report("IMU_GYRO", alive && off <= GYRO_OFFSET_MAX_DPS,
         String(off, 2) + "dps" + (alive ? "" : " (stuck)"),
         "<=" + String((int)GYRO_OFFSET_MAX_DPS) + "dps and changing");

  float t = sT / good;
  report("IMU_TEMP", t >= TEMP_MIN_C && t <= TEMP_MAX_C, String(t, 1) + "C",
         String((int)TEMP_MIN_C) + "-" + String((int)TEMP_MAX_C) + "C");
}

void testLEDs() {
  leds.begin();
  leds.setBrightness(PICO_LED_DEFAULT_BRIGHTNESS);
  if (autoMode) {
    // Still exercise the LEDs so a watching operator can see them.
    fill(255, 0, 0); delay(300); fill(0, 255, 0); delay(300);
    fill(0, 0, 255); delay(300); fill(0, 0, 0);
    skip("LEDS", "auto mode");
    return;
  }
  const char *names[] = {"RED", "GREEN", "BLUE", "WHITE"};
  const uint8_t rgb[4][3] = {{255, 0, 0}, {0, 255, 0}, {0, 0, 255}, {255, 255, 255}};
  String bad;
  for (int c = 0; c < 4; c++) {
    fill(rgb[c][0], rgb[c][1], rgb[c][2]);
    Serial.printf("? Are all 4 LEDs %s? (y/n)\n", names[c]);
    String a = waitLine(OPERATOR_TIMEOUT_MS);
    a.toLowerCase();
    if (a != "y") bad += String(bad.length() ? " " : "") + names[c] + (a.length() ? "" : "(timeout)");
  }
  fill(0, 0, 0);
  report("LEDS", bad.length() == 0, bad.length() ? bad : "all OK", "operator confirms R,G,B,W");
}

void testBootButton() {
  pinMode(PICO_BOOT_PIN, INPUT);
  if (autoMode) {
    skip("BOOT_BUTTON", "auto mode");
    return;
  }
  if (picoBootPressed()) {
    report("BOOT_BUTTON", false, "LOW before press", "HIGH when released");
    return;
  }
  Serial.println("? Press and release the BOOT button");
  uint32_t t0 = millis();
  bool down = false, done = false;
  while (millis() - t0 < OPERATOR_TIMEOUT_MS && !done) {
    if (!down && picoBootPressed()) { down = true; delay(30); }
    if (down && !picoBootPressed()) done = true;
    delay(5);
  }
  report("BOOT_BUTTON", done, done ? "press+release seen" : "timeout", "press+release");
}

void testWiFi() {
  WiFi.mode(WIFI_STA);
  WiFi.disconnect();
  delay(100);
  int n = WiFi.scanNetworks();
  long best = -200;
  for (int i = 0; i < n; i++) best = max(best, (long)WiFi.RSSI(i));
  report("WIFI_SCAN", n >= WIFI_MIN_NETWORKS, String(n < 0 ? 0 : n) + " networks",
         ">=" + String(WIFI_MIN_NETWORKS));
  if (n > 0) info("WIFI_BEST_RSSI", String(best) + "dBm");  // depends on location: record only
  WiFi.scanDelete();
  WiFi.mode(WIFI_OFF);
}

void runAll() {
  failed = "";
  Serial.println();
  Serial.printf("FT,START,INFO,PICO Dev Board factory test %s,\n", FT_VERSION);
  testChip();
  testI2C();
  testIMU();
  testLEDs();
  testBootButton();
  testWiFi();
  bool pass = failed.length() == 0;
  Serial.printf("FT,RESULT,%s,%s,%s\n", pass ? "PASS" : "FAIL", macString().c_str(),
                failed.c_str());
  // Result indication on the LEDs: green = pass, red = fail.
  leds.setBrightness(PICO_LED_DEFAULT_BRIGHTNESS);
  pass ? fill(0, 255, 0) : fill(255, 0, 0);
  Serial.println("# Send r to run again");
}

void setup() {
  Serial.begin(115200);
  delay(300);
  Serial.println("# PICO Dev Board factory test. Send 'auto' within 3 s to skip operator steps.");
  String first = waitLine(3000);
  first.trim();
  autoMode = first.equalsIgnoreCase("auto");
  runAll();
}

void loop() {
  String cmd = waitLine(100);
  cmd.trim();
  if (cmd.equalsIgnoreCase("r")) runAll();
  else if (cmd.equalsIgnoreCase("auto")) { autoMode = true; runAll(); }
}
