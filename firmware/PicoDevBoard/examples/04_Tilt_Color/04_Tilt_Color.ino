// 04_Tilt_Color - the board's signature demo: tilt the board, the LEDs change colour
//
// Roll angle selects the hue; pitch angle sets brightness. Lay the board flat to get a
// steady colour. Uses the MPU-6050 and the four WS2812B-2020 LEDs.

#include <PicoDevBoard.h>
#include <Adafruit_NeoPixel.h>

PicoIMU imu;
Adafruit_NeoPixel leds(PICO_LED_COUNT, PICO_LED_PIN, NEO_GRB + NEO_KHZ800);

float smoothRoll = 0, smoothPitch = 0;

void setup() {
  Serial.begin(115200);
  leds.begin();
  leds.clear();
  leds.show();

  if (!imu.begin()) {
    Serial.println("MPU-6050 not found - showing red");
    leds.setBrightness(PICO_LED_DEFAULT_BRIGHTNESS);
    for (uint8_t i = 0; i < PICO_LED_COUNT; i++) leds.setPixelColor(i, 255, 0, 0);
    leds.show();
    while (true) delay(1000);
  }
  Serial.println("04_Tilt_Color: tilt the board");
}

void loop() {
  PicoIMUData d;
  if (!imu.read(d)) return;

  // Simple low-pass filter so the colour does not flicker.
  smoothRoll  = 0.85f * smoothRoll  + 0.15f * PicoIMU::roll(d);
  smoothPitch = 0.85f * smoothPitch + 0.15f * PicoIMU::pitch(d);

  float hue = smoothRoll + 180.0f;  // -180..180 deg -> 0..360
  float tilt = constrain(fabsf(smoothPitch), 0.0f, 60.0f);
  uint8_t brightness = 10 + (uint8_t)(tilt / 60.0f * (PICO_LED_DEFAULT_BRIGHTNESS * 2 - 10));

  uint8_t r, g, b;
  for (uint8_t i = 0; i < PICO_LED_COUNT; i++) {
    picoHueToRgb(hue + i * 15.0f, r, g, b);
    leds.setPixelColor(i, leds.Color(r, g, b));
  }
  leds.setBrightness(brightness);
  leds.show();

  static uint32_t lastPrint = 0;
  if (millis() - lastPrint > 250) {
    lastPrint = millis();
    Serial.printf("roll %6.1f  pitch %6.1f  hue %5.1f  brightness %3u\n",
                  smoothRoll, smoothPitch, hue, brightness);
  }
  delay(20);
}
