# Hardware

Hardware reference for the current prototype revision of the PICO Dev Board. Values come from
the board's design files and the manufacturers' datasheets. Anything not yet known is marked
**TODO**.

## Overview

| | |
|---|---|
| Processor | Espressif **ESP32-PICO-D4** system-in-package |
| CPU | Dual-core Xtensa LX6, up to 240 MHz |
| Memory | 520 KB SRAM, 4 MB SPI flash inside the package |
| Clock | 40 MHz crystal inside the package |
| Wi-Fi | 802.11 b/g/n, 2.4 GHz |
| Bluetooth | v4.2 BR/EDR and Bluetooth LE |
| Antenna | Copper antenna on the PCB |
| Motion sensor | TDK InvenSense **MPU-6050**, 3-axis accelerometer + 3-axis gyroscope |
| RGB LEDs | 4 × Worldsemi **WS2812B-2020**, chained |
| USB | USB-C receptacle, WCH **CH340C** USB-to-serial |
| Regulator | **AMS1117-3.3**, 5 V → 3.3 V |
| Buttons | BOOT (GPIO0), EN (reset) |
| Headers | 2 × 15 pins, 2.54 mm pitch |
| PCB | 2 layers, 53.0 × 26.0 mm, black solder mask, white silkscreen |

CPU, memory, clock and radio figures are from the ESP32-PICO Series Datasheet v1.5.

## Close-ups

![ESP32-PICO-D4 and antenna, 3D render](images/details/detail_esp32.png)
![USB-C and buttons, 3D render](images/details/detail_usb.png)

## On-board connections

| Function | GPIO | Notes |
|---|---|---|
| RGB LED data | 2 | WS2812B-2020 chain, LED1 → LED4. GPIO2 is also a boot strapping pin |
| BOOT button | 0 | Pressed = LOW, 10 kΩ pull-up on the board |
| EN button | EN | Resets the ESP32 |
| I²C SDA | 21 | MPU-6050, also on header H1 pin 10 |
| I²C SCL | 22 | MPU-6050, also on header H1 pin 7 |
| Motion sensor address | — | 0x68 |
| USB serial TX | 1 | To the CH340C, also on header H1 pin 9 |
| USB serial RX | 3 | From the CH340C, also on header H1 pin 8 |
| Auto-program | EN, GPIO0 | Driven by the CH340C's DTR and RTS lines through two transistors |

Not connected to any header: GPIO4, the MPU-6050 interrupt pin, and the data output of the last
LED.

## Header pins

The [pinout card](images/pinout.png) shows every pin with its functions. In table form:

### H1 (left side, USB at the top)

| Pin | Printed | Function | Notes |
|---|---|---|---|
| 1 | GND | Ground | |
| 2 | 3.3V | 3.3 V output | From the on-board regulator |
| 3 | A5 | GPIO5 | SPI CS (Arduino default). Boot strapping pin |
| 4 | A18 | GPIO18 | SPI SCK |
| 5 | A23 | GPIO23 | SPI MOSI |
| 6 | A19 | GPIO19 | SPI MISO |
| 7 | SCL | GPIO22 | I²C SCL, shared with the motion sensor |
| 8 | RX | GPIO3 | USB serial RX. See [known issues](../README.md#known-issues-in-this-revision) |
| 9 | TX | GPIO1 | USB serial TX |
| 10 | SDA | GPIO21 | I²C SDA, shared with the motion sensor |
| 11 | VP | GPIO36 | Input only, ADC1 CH0 |
| 12 | VN | **GPIO37** | Input only, ADC1 CH1. Printed "VN" by mistake |
| 13 | A38 | GPIO38 | Input only, ADC1 CH2 |
| 14 | A39 | GPIO39 | Input only, ADC1 CH3 |
| 15 | NC | **GND** | Printed "NC" by mistake: this pin is ground |

### H2 (right side, USB at the top)

| Pin | Printed | Function | Notes |
|---|---|---|---|
| 1 | GND | Ground | |
| 2 | 5V | 5 V | Straight from USB, no fuse or protection |
| 3 | A17 | GPIO17 | **Do not use**: internal flash |
| 4 | A16 | GPIO16 | **Do not use**: internal flash |
| 5 | A15 | GPIO15 | ADC2 CH3, touch T3. Boot strapping pin |
| 6 | A13 | GPIO13 | ADC2 CH4, touch T4 |
| 7 | A12 | GPIO12 | ADC2 CH5, touch T5. **Must be low at power-up** |
| 8 | A14 | GPIO14 | ADC2 CH6, touch T6 |
| 9 | A27 | GPIO27 | ADC2 CH7, touch T7 |
| 10 | A26 | GPIO26 | DAC2, ADC2 CH9 |
| 11 | A25 | GPIO25 | DAC1, ADC2 CH8 |
| 12 | A33 | GPIO33 | ADC1 CH5, touch T8 |
| 13 | A32 | GPIO32 | ADC1 CH4, touch T9 |
| 14 | A35 | GPIO35 | Input only, ADC1 CH7 |
| 15 | A34 | GPIO34 | Input only, ADC1 CH6 |

Every pin was traced from the header through the PCB to the chip; the trace is in
[PINOUT_CHECK.md](PINOUT_CHECK.md).

### Pin rules

- All GPIOs are **3.3 V** and not 5 V tolerant.
- **ADC2** channels cannot be used while Wi-Fi is on. Use ADC1 (GPIO32–39) with Wi-Fi.
- **GPIO34–39** are inputs only and have no internal pull-up or pull-down resistors.
- **Strapping pins** GPIO0, 2, 5, 12 and 15 set the boot mode at reset. Avoid circuits that pull
  them to a fixed level at power-up, and keep GPIO12 low.
- In code, use GPIO numbers: `A17` in Arduino code means GPIO27, not the pin printed "A17".

## Power

- **Input:** 5 V through the USB-C connector.
- **3.3 V:** made by an AMS1117-3.3 linear regulator. It supplies the ESP32, the motion sensor
  and the 3.3V header pin. How much current is left for external circuits: **TODO** (not
  measured).
- **5 V pin:** connected directly to USB power, with no fuse, diode or protection. It also feeds
  the RGB LEDs.
- **USB-C:** in this revision, the board may not power up from some USB-C to USB-C chargers
  (see [known issues](../README.md#known-issues-in-this-revision)). A USB-A to USB-C cable or a
  computer port works.
- **Current draw** (idle, Wi-Fi, LEDs on): **TODO**, not measured. The WS2812B-2020 datasheet
  gives 12 mA per colour channel, so four LEDs at full white can draw up to about 144 mA.

## Mechanical

![Top and bottom of the board, 3D render](images/renders/pico_dev_board_top.png)

| | |
|---|---|
| Board size | 53.0 × 26.0 mm |
| Board thickness | **TODO** (not stored in the design file) |
| Header pitch | 2.54 mm |
| Distance between the two header rows | 22.72 mm (centre to centre) |
| Header mounting | Pins point down from the bottom side; components face up |
| Height above / below the board | **TODO** |
| Mounting holes | 4. Size: **TODO** (to confirm in the design files) |

Mounting hole centres, measured from the corner at the USB end, on the H2 side, top view
(x along the board, y across it):

| Hole | x (mm) | y (mm) |
|---|---|---|
| 1 | 2.55 | 4.33 |
| 2 | 3.05 | 22.35 |
| 3 | 49.29 | 2.93 |
| 4 | 49.29 | 23.00 |

Keep metal and other circuits away from the antenna end (the end opposite the USB connector),
and do not put the board in a metal enclosure.

## Main parts

| Part | Function | Manufacturer | Package |
|---|---|---|---|
| ESP32-PICO-D4 | Processor, Wi-Fi, Bluetooth, flash | Espressif | LGA-48, 7 × 7 mm |
| MPU-6050 | Accelerometer + gyroscope | TDK InvenSense | QFN-24, 4 × 4 mm |
| WS2812B-2020 (×4) | Addressable RGB LED | Worldsemi | 2.0 × 2.0 mm |
| CH340C | USB-to-serial | WCH | SOP-16 |
| AMS1117-3.3 | 3.3 V regulator | AMS | SOT-223 |
| MMBT2222A (×2) | Auto-program transistors | CJ | SOT-23 |
| USB-C 16P | USB connector | Kinghelm | SMD |

## Design files

The schematic, PCB layout and bill of materials will be published in `hardware/` (**TODO**).

## Known issues

See [Known issues in this revision](../README.md#known-issues-in-this-revision).
