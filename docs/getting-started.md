# Getting started

This guide takes you from a new board to your first upload in the Arduino IDE. It takes about
15 minutes, most of it downloads.

**You need:** the PICO Dev Board, a USB cable with a USB-C end that carries data (some
cables are charge-only), and a computer with Windows 10/11, macOS or Linux.

> This revision may not power up from some USB-C to USB-C chargers. Use a USB-A to USB-C cable or
> plug into a computer ([why](../README.md#known-issues-in-this-revision)).

## 1. Install the Arduino IDE

Download and install **Arduino IDE 2** from [arduino.cc/en/software](https://www.arduino.cc/en/software).

## 2. Add ESP32 support

1. Open **Tools → Board → Boards Manager**.
2. Search for **esp32** and install **esp32 by Espressif Systems**. The examples were built with
   version 3.3.11; any 3.x version should work.

If the search finds nothing, open **File → Preferences** and add this line to
*Additional boards manager URLs*, then search again:

```
https://espressif.github.io/arduino-esp32/package_esp32_index.json
```

## 3. Install the libraries

1. Open **Tools → Manage Libraries**, search for **Adafruit NeoPixel** and install it.
2. Download this repository (**Code → Download ZIP** on GitHub) and unzip it.
3. Copy the folder `firmware/PicoDevBoard` into your Arduino libraries folder:

   | System | Libraries folder |
   |---|---|
   | Windows | `Documents\Arduino\libraries` |
   | macOS | `~/Documents/Arduino/libraries` |
   | Linux | `~/Arduino/libraries` |

4. Restart the Arduino IDE. The examples now appear under **File → Examples → PicoDevBoard**.

## 4. Connect the board and find its port

The board uses a **CH340C** USB-to-serial chip.

### Windows

Plug in the board. Windows 10 and 11 usually install the driver on their own; the board then
appears in **Device Manager → Ports (COM & LPT)** as **USB-SERIAL CH340 (COMx)**.

If it shows up with a warning icon, or not at all, install the **CH341SER** driver from the chip
maker, WCH: [wch-ic.com](https://www.wch-ic.com/downloads/CH341SER_EXE.html). Then unplug the board
and plug it in again.

### macOS

Plug in the board and look for a port named `/dev/cu.usbserial-…` or `/dev/cu.wchusbserial…` in
**Tools → Port**. Recent macOS versions include a driver for this chip. If no new port appears,
install WCH's macOS driver from [wch-ic.com](https://www.wch-ic.com/downloads/CH34XSER_MAC_ZIP.html)
and follow its instructions to allow it in **System Settings → Privacy & Security**.

### Linux

The `ch341` driver is part of the Linux kernel, so the board appears as `/dev/ttyUSB0` (or the
next free number). To use the port without `sudo`, add yourself to the serial group, then log out
and back in:

```bash
sudo usermod -aG dialout $USER      # Debian, Ubuntu, Raspberry Pi OS, Fedora
sudo usermod -aG uucp $USER         # Arch, Manjaro
```

If the port appears and then disappears after a second, the `brltty` package (a braille display
service) may be claiming it. Removing that package fixes it if you do not use a braille display.

## 5. Upload your first sketch

1. **Tools → Board → esp32 → ESP32 PICO-D4**.
2. **Tools → Port →** the port you found in step 4.
3. **File → Examples → PicoDevBoard → 01_RGB_LEDs**.
4. Click **Upload** (the arrow button).

You do not need to press any button: the board switches into upload mode on its own. When the
IDE prints *Hard resetting via RTS pin…*, the upload is done and the four LEDs start cycling
through colours.

If the upload fails, see [Troubleshooting](troubleshooting.md).

## 6. Next steps

- Try **04_Tilt_Color**: tilt the board and watch the colour follow.
- Try **06_Web_Dashboard**: the board starts a Wi-Fi network, and your phone shows its motion live.
- Read the [pinout](../README.md#pinout) before connecting anything to the headers.

## Using arduino-cli instead of the IDE

Install the core and the library once:

```bash
arduino-cli core install esp32:esp32
arduino-cli lib install "Adafruit NeoPixel"
```

Compile and upload an example (replace the port with yours, for example `COM7` on Windows):

```bash
arduino-cli compile --fqbn esp32:esp32:pico32 --library firmware/PicoDevBoard firmware/PicoDevBoard/examples/01_RGB_LEDs
arduino-cli upload  --fqbn esp32:esp32:pico32 --port /dev/ttyUSB0 firmware/PicoDevBoard/examples/01_RGB_LEDs
```
