// 01_RGB_LEDs - drive the four on-board WS2812B-2020 RGB LEDs
//
// Board: "ESP32 PICO-D4". Needs the "Adafruit NeoPixel" library.
// The LEDs are powered from USB 5 V and their data line is GPIO2.
// Shows: single colours, one LED at a time, and a rainbow.

#include <PicoDevBoard.h>
#include <Adafruit_NeoPixel.h>

Adafruit_NeoPixel leds(PICO_LED_COUNT, PICO_LED_PIN, NEO_GRB + NEO_KHZ800);

void fillAll(uint8_t r, uint8_t g, uint8_t b) {
  for (uint8_t i = 0; i < PICO_LED_COUNT; i++) leds.setPixelColor(i, leds.Color(r, g, b));
  leds.show();
}

void setup() {
  Serial.begin(115200);
  leds.begin();
  leds.setBrightness(PICO_LED_DEFAULT_BRIGHTNESS);
  leds.clear();
  leds.show();
  Serial.println("01_RGB_LEDs: red, green, blue, chase, rainbow");
}

void loop() {
  // 1. Solid colours
  fillAll(255, 0, 0);   delay(600);
  fillAll(0, 255, 0);   delay(600);
  fillAll(0, 0, 255);   delay(600);
  fillAll(255, 255, 255); delay(600);

  // 2. One LED at a time (shows the chain order LED1 -> LED4)
  for (uint8_t i = 0; i < PICO_LED_COUNT; i++) {
    leds.clear();
    leds.setPixelColor(i, leds.Color(255, 120, 0));
    leds.show();
    delay(300);
  }

  // 3. Rainbow for ~3 seconds
  for (uint16_t step = 0; step < 360; step += 4) {
    for (uint8_t i = 0; i < PICO_LED_COUNT; i++) {
      uint8_t r, g, b;
      picoHueToRgb(step + i * 90, r, g, b);
      leds.setPixelColor(i, leds.Color(r, g, b));
    }
    leds.show();
    delay(30);
  }
}
