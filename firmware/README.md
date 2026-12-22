# PICO Dev Board firmware

Arduino library **PicoDevBoard** with board definitions, a small MPU-6050 driver, examples, a web dashboard demo and the factory test.

## Requirements

| Item | Version used during development |
|---|---|
| Arduino IDE 2.x or arduino-cli | arduino-cli 1.5.1 |
| ESP32 Arduino core (`esp32:esp32`) | 3.3.11 |
| Adafruit NeoPixel library | 1.12.2 |
| Board selection | **ESP32 PICO-D4** (FQBN `esp32:esp32:pico32`) |
| USB driver | WCH CH340 (Windows shows "USB-SERIAL CH340") |

The MPU-6050 driver is part of this library; no IMU library is needed.

## Install

1. Install the ESP32 core: Boards Manager → "esp32 by Espressif Systems".
2. Install **Adafruit NeoPixel** from the Library Manager.
3. Copy the `PicoDevBoard` folder into your Arduino `libraries` folder (Windows: `Documents\Arduino\libraries`), or use *Sketch → Include Library → Add .ZIP Library* with a zip of this folder.
4. The examples appear under *File → Examples → PicoDevBoard*.

## Examples

| Sketch | Feature | Needs |
|---|---|---|
| `01_RGB_LEDs` | 4 × WS2812B-2020 on GPIO2 | NeoPixel |
| `02_Boot_Button` | BOOT button (GPIO0) as a user input | NeoPixel |
| `03_IMU_Readout` | MPU-6050 accel / gyro / temperature over I²C | none |
| `04_Tilt_Color` | Tilt the board → LED colour changes | NeoPixel |
| `05_WiFi_Scan` | Wi-Fi scan with RSSI (antenna check) | none |
| `06_Web_Dashboard` | Wi-Fi access point + live tilt dashboard + LED control from a phone | NeoPixel |
| `07_Factory_Test` | Production test with machine-readable results | NeoPixel |

## Build and upload from the command line

```powershell
arduino-cli compile --fqbn esp32:esp32:pico32 --library firmware\PicoDevBoard firmware\PicoDevBoard\examples\01_RGB_LEDs
```

```powershell
arduino-cli upload --fqbn esp32:esp32:pico32 --port COM7 firmware\PicoDevBoard\examples\01_RGB_LEDs
```

Compile every example:

```powershell
.\firmware\compile_all.ps1 -Cli "$env:LOCALAPPDATA\Programs\Arduino IDE\resources\app\lib\backend\resources\arduino-cli.exe"
```

Uploading does not need any button: the board's DTR/RTS circuit puts the ESP32 into download mode automatically (checked on a prototype board). If an upload does not start, hold **BOOT**, press **EN**, release **BOOT**, then upload again.

## Pin rules (read before wiring anything)

- **Use GPIO numbers in code, not `A12`…`A17`.** The silkscreen "A17" means GPIO17, but the Arduino core's `A17` is GPIO27 (`docs/AUDIT.md` F20).
- **Never use GPIO16 and GPIO17** (header H2 pins 3 and 4). They are wired to the internal flash.
- **Input only:** GPIO34, 35, 36, 37, 38, 39. They have no internal pull-up or pull-down.
- **Strapping pins:** 0, 2, 5, 12, 15. Anything that pulls **GPIO12 high at power-up stops the board from booting.**
- **GPIO1 / GPIO3** are the USB serial port (header H1 TX/RX). On the current board revision they carry about 5 V from the CH340C (`docs/AUDIT.md` F2).
- **I²C (GPIO21/22)** has no external pull-ups on this revision. The library runs the bus at 100 kHz using the ESP32 internal pull-ups.

## Factory test

1. Upload `07_Factory_Test`.
2. Run the logger. It resets the board, asks the operator the LED and button questions, and appends one CSV row per test:

```powershell
py -3 tools\factory_test_logger.py COM7 --operator NAME --board-serial SN0001 --manual --log factory_test_log.csv
```

`--manual` also asks for multimeter readings of VBUS and 3.3 V. Use `--auto` to skip the operator steps; those tests are logged as SKIP. Full procedure: [docs/factory-test.md](../docs/factory-test.md). The column layout is `docs/factory-test/factory_test_log_template.csv`. **The pass/fail limits are provisional** and must be validated on known-good boards.

## Status

| Item | Status |
|---|---|
| All examples compile without warnings (ESP32 core 3.3.11) | Done |
| `07_Factory_Test` on a real board | Run on one prototype: PASS |
| Examples 01–06 on a real board | **Not yet run** (TODO) |
| Automatic build check (CI) | TODO |
