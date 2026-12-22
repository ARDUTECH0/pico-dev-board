# PICO Dev Board

**A compact ESP32 board with motion sensing and RGB feedback built in.**

![PICO Dev Board, 3D render](docs/images/renders/pico_dev_board_hero.png)

*3D render of the board from its design files. Real photos will be added here (TODO).*

The PICO Dev Board puts an ESP32 with Wi-Fi and Bluetooth, a 6-axis motion sensor and four
addressable RGB LEDs on a 53 × 26 mm board with USB-C. Plug it in, upload a sketch from the
Arduino IDE, and you have motion and colour working before you wire anything.

> **Project status: prototype.** The board works and has been tested on a prototype (see
> [what has been tested](#what-has-been-tested)). It is not for sale yet, and this revision has
> [known issues](#known-issues-in-this-revision) to fix before production.

---

## Highlights

- **ESP32-PICO-D4**: dual-core ESP32 with 2.4 GHz Wi-Fi and Bluetooth. The 4 MB flash and the
  40 MHz crystal are inside the chip package.
- **MPU-6050 motion sensor**: 3-axis accelerometer and 3-axis gyroscope, on I²C.
- **4 × WS2812B-2020 RGB LEDs**: each LED can show any colour, all on one data pin.
- **USB-C with automatic upload**: the CH340C USB-serial chip and an auto-program circuit mean
  you never have to press a button to upload.
- **BOOT and RESET buttons**: BOOT is also free to use as a button in your own code.
- **30 pins on 2.54 mm headers**: GPIO, analog inputs, touch inputs, two DAC outputs, I²C, UART,
  3.3 V, 5 V and GND.
- **Arduino library and examples**: from a first blink to a phone dashboard over Wi-Fi.

## What's on the board

![What each part on the top side does](docs/images/features_top.png)

![What each part on the bottom side does](docs/images/features_bottom.png)

### Close-ups

| | |
|---|---|
| ![ESP32-PICO-D4 and antenna](docs/images/details/detail_esp32.png) | ![USB-C and buttons](docs/images/details/detail_usb.png) |

*All images in this section are 3D renders made from the board's design files.*

## Pinout

![PICO Dev Board pinout](docs/images/pinout.png)

[Pinout as a printable A4 PDF](docs/images/pinout.pdf) · [pin-by-pin table](docs/PINOUT_CHECK.md)

**Before you wire anything:**

- The board runs at **3.3 V**. The GPIO pins are not 5 V tolerant.
- In code, use **GPIO numbers**. The pin printed "A17" is GPIO17, but Arduino's `A17` constant
  means GPIO27.
- Do not use **GPIO16 and GPIO17**: they belong to the internal flash.
- **GPIO34 to 39** are inputs only.
- Keep **GPIO12** low when the board powers up, or it will not start.
- The **ADC2** analog inputs do not work while Wi-Fi is on. Use the ADC1 pins for analog readings
  with Wi-Fi.

## Quick start

1. Install the [Arduino IDE](https://www.arduino.cc/en/software) (version 2).
2. In **Boards Manager**, install **esp32 by Espressif Systems**.
3. In **Library Manager**, install **Adafruit NeoPixel**.
4. Copy [`firmware/PicoDevBoard`](firmware/PicoDevBoard) into your Arduino `libraries` folder.
5. Connect the board, select the board **ESP32 PICO-D4** and its port, open
   *File → Examples → PicoDevBoard → 01_RGB_LEDs* and click **Upload**.

The full guide for Windows, macOS and Linux, including USB drivers, is in
[Getting started](docs/getting-started.md).

## Examples

| Example | What it shows |
|---|---|
| `01_RGB_LEDs` | Colours, one LED at a time, and a rainbow on the four LEDs |
| `02_Boot_Button` | The BOOT button as your own input: press to change colour |
| `03_IMU_Readout` | Acceleration, rotation and temperature in the Serial Monitor or Plotter |
| `04_Tilt_Color` | Tilt the board and the LEDs change colour |
| `05_WiFi_Scan` | Lists nearby Wi-Fi networks and their signal strength |
| `06_Web_Dashboard` | The board makes its own Wi-Fi network; your phone shows live motion and controls the LEDs |
| `07_Factory_Test` | Checks every part of the board and prints a pass/fail report |

Details and expected output: [Examples](docs/examples.md).

## Specifications

| | |
|---|---|
| Processor | ESP32-PICO-D4 system-in-package, dual-core, up to 240 MHz |
| Memory | 4 MB flash (in the package), 520 KB SRAM |
| Wireless | Wi-Fi 802.11 b/g/n (2.4 GHz), Bluetooth v4.2 BR/EDR and Bluetooth LE |
| Antenna | PCB antenna on the board |
| Motion sensor | MPU-6050, 3-axis accelerometer + 3-axis gyroscope, I²C address 0x68 (GPIO21 SDA, GPIO22 SCL) |
| LEDs | 4 × WS2812B-2020 addressable RGB, data on GPIO2 |
| USB | USB-C, CH340C USB-to-serial, automatic reset and download |
| Buttons | BOOT (GPIO0), EN (reset) |
| Pins | 2 × 15, 2.54 mm pitch, rows 22.72 mm apart |
| Power input | 5 V from USB-C |
| Logic level | 3.3 V (on-board AMS1117-3.3 regulator) |
| Board size | 53.0 × 26.0 mm, 4 mounting holes |
| Board thickness | TODO |
| Current draw, operating temperature | TODO: not measured yet |

Processor, memory and wireless figures are from the Espressif ESP32-PICO datasheet. More detail:
[Hardware](docs/hardware.md).

## What has been tested

Tested on one prototype board:

| Feature | Result |
|---|---|
| USB connection | Shows up on the PC as a USB serial port |
| Chip and flash | ESP32-PICO-D4 and 4 MB flash detected |
| Automatic upload | Works with no button pressed |
| Motion sensor | Responds on I²C and reads about 1 g at rest |
| RGB LEDs | All four showed red, green, blue and white |
| BOOT button | Press detected |
| Wi-Fi | Scan finds nearby networks |
| Factory test | Passed |

Not tested yet: examples 01 to 06 on the board, Wi-Fi range, current draw, operation with
external loads on every pin, and more than one board.

## Known issues in this revision

This prototype revision has design issues that should be fixed before production.
None of them stopped the prototype from working in the tests above, but you should know about them:

- **USB-C power:** the board may not power up from some USB-C to USB-C chargers. Use a USB-A to
  USB-C cable, or a computer's USB port, until this is fixed.
- **USB serial pins:** the serial chip drives GPIO3 (RX) at about 5 V, above the ESP32's 3.3 V
  rating. Do not connect other devices to the TX/RX header pins.
- **I²C:** there are no pull-up resistors on SDA/SCL; the library uses the ESP32's internal ones
  at 100 kHz. Add 4.7 kΩ pull-ups to 3.3 V if you connect other I²C devices or need a faster bus.
- **Printed labels:** H1 pin 12 is printed "VN" but is GPIO37, and H1 pin 15 is printed "NC" but
  is GND. The pinout above shows the correct functions.
- **GPIO16 and GPIO17** are on the header but must not be used.
- **5V pin:** it is connected straight to USB power, with no fuse or protection.
- **Wi-Fi antenna:** it has no tuning circuit; range has not been measured.
- **Part supply:** the ESP32-PICO-D4 is marked "not recommended for new designs" by Espressif.
  Production may need a replacement part (TODO).

## Documentation

| | |
|---|---|
| [Getting started](docs/getting-started.md) | Install, drivers, first upload on Windows, macOS and Linux |
| [Examples](docs/examples.md) | What each example does and what you should see |
| [Hardware](docs/hardware.md) | Specifications, pins, power, size and mounting holes |
| [Troubleshooting](docs/troubleshooting.md) | Upload problems, port not found, board not starting |
| [Factory test](docs/factory-test.md) | How every board is checked |
| [Hardware audit](docs/AUDIT.md) | Full design review of this revision, with proposed fixes |
| [Changelog](CHANGELOG.md) · [Contributing](CONTRIBUTING.md) | |

## Get one

Not available yet. A crowdfunding campaign is planned: TODO (link).

## Certification

This board has **no FCC, CE or other certification** at this stage.

## License

TODO: the owner will choose licenses for the hardware, firmware and documentation. See
[licensing options](docs/LICENSING.md). Until then, all rights are reserved.
