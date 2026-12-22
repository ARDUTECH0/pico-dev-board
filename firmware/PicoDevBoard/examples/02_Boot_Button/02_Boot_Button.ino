// 02_Boot_Button - read the on-board BOOT button (GPIO0) as a user button
//
// BOOT shorts GPIO0 to GND (R5 10k pull-up), so pressed = LOW.
// Holding BOOT while the board resets enters download mode; after boot it is a normal input.
// Each press cycles the LED colour; a long press (>1 s) turns the LEDs off.

#include <PicoDevBoard.h>
#include <Adafruit_NeoPixel.h>

Adafruit_NeoPixel leds(PICO_LED_COUNT, PICO_LED_PIN, NEO_GRB + NEO_KHZ800);

const uint32_t COLOURS[] = {0xFF0000, 0x00FF00, 0x0000FF, 0xFFFFFF};
const uint8_t NUM_COLOURS = sizeof(COLOURS) / sizeof(COLOURS[0]);
uint8_t colourIndex = 0;
uint32_t pressCount = 0;

void showColour(uint32_t c) {
  for (uint8_t i = 0; i < PICO_LED_COUNT; i++) leds.setPixelColor(i, c);
  leds.show();
}

void setup() {
  Serial.begin(115200);
  pinMode(PICO_BOOT_PIN, INPUT);  // external 10k pull-up on the board
  leds.begin();
  leds.setBrightness(PICO_LED_DEFAULT_BRIGHTNESS);
  showColour(0);
  Serial.println("02_Boot_Button: press BOOT to change colour, hold 1 s to turn off");
}

void loop() {
  static bool wasPressed = false;
  static uint32_t pressedAt = 0;
  bool pressed = picoBootPressed();

  if (pressed && !wasPressed) {
    pressedAt = millis();
  } else if (!pressed && wasPressed) {
    uint32_t held = millis() - pressedAt;
    if (held >= 30) {  // ignore contact bounce
      pressCount++;
      if (held > 1000) {
        showColour(0);
        Serial.printf("Long press (%lu ms): LEDs off\n", (unsigned long)held);
      } else {
        showColour(COLOURS[colourIndex]);
        Serial.printf("Press #%lu: colour 0x%06lX\n", (unsigned long)pressCount,
                      (unsigned long)COLOURS[colourIndex]);
        colourIndex = (colourIndex + 1) % NUM_COLOURS;
      }
    }
  }
  wasPressed = pressed;
  delay(5);
}
