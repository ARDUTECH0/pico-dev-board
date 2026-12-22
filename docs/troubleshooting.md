# Troubleshooting

## The board does not show up as a port

- **Try another cable.** Many USB-C cables only carry power. Use one you know transfers data.
- **Try a USB-A to USB-C cable or a computer port.** This board revision may not power up from
  some USB-C to USB-C chargers and hubs.
- **Install the CH340 driver** (Windows and older macOS): see
  [Getting started, step 4](getting-started.md#4-connect-the-board-and-find-its-port).
- **Linux:** check `ls /dev/ttyUSB*` after plugging in. If the port appears and vanishes, remove
  the `brltty` package. If it is there but the IDE cannot open it, add yourself to the `dialout`
  (or `uucp`) group and log in again.

## The upload fails

Messages such as *Failed to connect to ESP32: No serial data received* or *Wrong boot mode
detected*:

1. Check that **Tools → Board** is **ESP32 PICO-D4** and **Tools → Port** is the board's port.
2. Close anything else that uses the port: another Serial Monitor, a terminal program or another IDE.
3. Start upload mode by hand: **hold BOOT, press and release EN, release BOOT**, then click
   **Upload** again.
4. If it still fails, lower the upload speed: **Tools → Upload Speed → 115200**.
5. Unplug anything connected to **GPIO0, GPIO2, GPIO5, GPIO12 and GPIO15**. These pins decide how
   the board starts, and something connected to them can stop the upload.

## The board does not start after uploading

- **Something is pulling GPIO12 high.** If GPIO12 is high at power-up, the chip uses the wrong
  flash voltage and does not start. Disconnect it, or use a different pin.
- **Something is connected to GPIO16 or GPIO17.** These pins belong to the internal flash.
  Disconnect them; never use them.
- **The sketch crashes.** Open the Serial Monitor at 115200 baud and press **EN**. A message such
  as *Guru Meditation Error* or a reboot loop means the problem is in the sketch.

## Nothing in the Serial Monitor

- Set the baud rate to **115200** (bottom right of the Serial Monitor).
- Press **EN** to restart the board; some examples print only at the start.
- Only one program can use the port at a time. Close other serial tools.

## The LEDs stay off

- Make sure the **Adafruit NeoPixel** library is installed and the sketch uses `PICO_LED_PIN`
  (GPIO2) with `NEO_GRB + NEO_KHZ800`.
- Call `leds.show()` after changing colours.
- The LEDs run from USB power. Check the cable and USB port.

## The motion sensor is not found

The examples print *MPU-6050 not found* (04_Tilt_Color also turns the LEDs red).

- Do not use **GPIO21 and GPIO22** for anything else; they are the sensor's I²C bus.
- If you added other I²C devices, remove them and try again. With extra devices, add 4.7 kΩ
  pull-up resistors from SDA and SCL to 3.3 V: this board revision has none on the bus.

## Analog readings are wrong with Wi-Fi on

The **ADC2** pins (GPIO0, 2, 4, 12–15, 25–27) cannot read analog values while Wi-Fi is on. Use
the **ADC1** pins instead: GPIO32–39.

## "A17" in my code reads the wrong pin

The labels printed on the board ("A12" to "A35") are **GPIO numbers**. The Arduino constants with
the same names point to different pins: `A17` in code is GPIO27. Write the plain number:
`analogRead(34)`, `digitalWrite(17, HIGH)`… and note that 16 and 17 must not be used at all.

## Wi-Fi is weak

- Keep the antenna end of the board (opposite the USB connector) away from metal, wires,
  batteries and your hand.
- Do not put the board in a metal case.
- Compare with `05_WiFi_Scan` and a phone in the same place.

The antenna on this revision has no tuning circuit, and its range has not been measured yet.

## Still stuck?

Open an issue on this repository with: your operating system, Arduino IDE and ESP32 core
versions, the board and port selected, what you connected to the board, and the full error text.
