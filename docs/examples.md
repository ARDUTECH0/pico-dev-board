# Examples

All examples are in [`firmware/PicoDevBoard/examples`](../firmware/PicoDevBoard/examples) and appear
in the Arduino IDE under **File → Examples → PicoDevBoard**. Set up the IDE first with
[Getting started](getting-started.md).

Open the Serial Monitor at **115200 baud** to see what each example prints.

> **Test status:** every example compiles with no warnings (ESP32 Arduino core 3.3.11). Only
> `07_Factory_Test` has been run on a board so far. Examples 01 to 06 still need to be run on
> real hardware (TODO); the expected results below describe what the code does.

## 01_RGB_LEDs: the four RGB LEDs

Shows the four WS2812B-2020 LEDs: all red, green, blue and white, then a chase (one LED at a time),
then a rainbow. Repeats forever.

- **Needs:** Adafruit NeoPixel.
- **Serial output:** `01_RGB_LEDs: red, green, blue, chase, rainbow`
- **Try:** change the colours in `fillAll(...)`, or the brightness at the top of the sketch.

Full white on all four LEDs draws more current than a single colour. The sketch keeps the
brightness low by default; keep it that way if the board is powered from a weak USB port.

## 02_Boot_Button: BOOT as your own button

After the board has started, the BOOT button is a normal input on GPIO0 (pressed = LOW). Each
press changes the LED colour; holding it for more than one second turns the LEDs off.

- **Needs:** Adafruit NeoPixel.
- **Serial output:** `Press #1: colour 0x…`, `Long press (1234 ms): LEDs off`

Holding BOOT *while the board resets* still enters upload mode, so don't hold it during a reset
unless you mean to.

## 03_IMU_Readout: motion sensor values

Reads the MPU-6050 ten times a second and prints acceleration (g), rotation (degrees per second),
the sensor's temperature, and the roll and pitch angles.

- **Needs:** nothing extra (the driver is part of the PicoDevBoard library).
- **Keep the board still** for the first two seconds: the gyroscope offset is measured then.
- **Serial output:** one header line, then lines like
  `0.012 -0.004 1.003 0.15 -0.08 0.02 27.4 0.7 -0.2`
  (ax ay az, gx gy gz, temperature, roll, pitch).
- **Tip:** open **Tools → Serial Plotter** to see the values as graphs.

With the board lying flat, `az` is close to 1 g and the others are close to 0.

## 04_Tilt_Color: tilt to change colour

The board's signature demo. Tilting left and right (roll) chooses the colour around the colour
wheel; tilting forward and back (pitch) changes the brightness. Lay the board flat for a steady
colour.

- **Needs:** Adafruit NeoPixel.
- **Serial output:** `roll  12.3  pitch  -4.5  hue  …  brightness …`
- If the motion sensor is not found, all LEDs turn red and the Serial Monitor says so.

## 05_WiFi_Scan: nearby networks

Scans for Wi-Fi networks every five seconds and lists each one with its signal strength (RSSI,
in dBm; closer to 0 is stronger), channel and whether it is open or secured.

- **Needs:** nothing extra.
- **Serial output:**

  ```
  5 networks found
   #  RSSI  CH  Security  SSID
   1   -53   6  secured   MyNetwork
  ```

Compare the numbers with a phone in the same place to get a feel for the board's antenna. The
antenna's range has not been measured yet.

## 06_Web_Dashboard: phone dashboard over Wi-Fi

The board starts its own Wi-Fi network. Your phone connects to it and opens a page that shows the
board's tilt live and lets you control the LEDs.

1. Upload the sketch and open the Serial Monitor.
2. On your phone, join the network **PICO-DevBoard-XXXX** (XXXX is part of the board's address,
   shown in the Serial Monitor). The password is **picodevboard**.
3. Open **http://192.168.4.1** in the phone's browser.
4. Choose **Tilt** (LEDs follow the board) or **Colour** (pick a colour on the page).

To use your home network instead, enter its name and password in `STA_SSID` and `STA_PASSWORD`
at the top of the sketch. The Serial Monitor then prints the address to open. If the board cannot
connect, it falls back to its own network.

**Change the password** (`AP_PASSWORD`) before using the board anywhere other people are around.

- **Needs:** Adafruit NeoPixel. Everything else comes with the ESP32 core.

## 07_Factory_Test: check the whole board

Tests the chip, flash, motion sensor, LEDs, BOOT button and Wi-Fi, and prints a machine-readable
result for each test, ending with `FT,RESULT,PASS` or `FT,RESULT,FAIL`. It asks you to confirm
the LED colours and to press BOOT.

It is meant as the production test for each board. How to run it and log the results:
[Factory test](factory-test.md).

## Using the library in your own sketch

```cpp
#include <PicoDevBoard.h>
#include <Adafruit_NeoPixel.h>

Adafruit_NeoPixel leds(PICO_LED_COUNT, PICO_LED_PIN, NEO_GRB + NEO_KHZ800);

void setup() {
  pinMode(PICO_BOOT_PIN, INPUT);
  leds.begin();
  leds.setBrightness(PICO_LED_DEFAULT_BRIGHTNESS);
}

void loop() {
  uint32_t c = picoBootPressed() ? leds.Color(0, 255, 0) : leds.Color(0, 0, 255);
  leds.fill(c);
  leds.show();
}
```

The library defines the board's pins (`PICO_LED_PIN`, `PICO_BOOT_PIN`, `PICO_SDA_PIN`,
`PICO_SCL_PIN`, `PICO_IMU_ADDR`) and small helpers such as `picoBootPressed()` and
`picoIsSafeOutput(gpio)`. See [`PicoDevBoard.h`](../firmware/PicoDevBoard/src/PicoDevBoard.h).
