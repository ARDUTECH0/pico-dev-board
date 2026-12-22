# Factory test

Every board should pass this test before it ships. It uses the `07_Factory_Test` sketch and the
logger script [`tools/factory_test_logger.py`](../tools/factory_test_logger.py), which writes
one CSV row per test.

> **Status:** the test has been run on one prototype board, which passed. The pass/fail limits
> below come from datasheet values, not from measured boards. They are **provisional** and must be
> checked on a batch of known-good boards before production (TODO).

## Equipment

- A computer with the Arduino IDE (or arduino-cli) set up as in
  [Getting started](getting-started.md).
- Python 3 with the `pyserial` package: `pip install pyserial`.
- A USB-A to USB-C data cable.
- A place with at least one Wi-Fi network in range.
- Optional, for `--manual`: a multimeter.

## Procedure

1. **Flash the test.** Upload `07_Factory_Test` to the board.
2. **Lay the board flat and keep it still** on the bench (the motion test needs it).
3. **Run the logger** with the board's port, your name and the board's serial number:

   ```bash
   py -3 tools/factory_test_logger.py COM7 --operator NAME --board-serial SN0001 --log factory_test_log.csv
   ```

   On macOS or Linux use `python3` and a port such as `/dev/ttyUSB0`.

4. **Answer the questions.** The logger resets the board and the tests run. When asked:
   - **LEDs:** the four LEDs show red, green, blue and white in turn. For each colour, type `y`
     if all four LEDs show it, `n` if any LED is wrong or off.
   - **BOOT:** press and release the BOOT button.
5. **Read the result.** The last line is `FT,RESULT,PASS` or `FT,RESULT,FAIL` with the names of
   any failed tests. Put failed boards aside for repair.

Options:

| Option | Effect |
|---|---|
| `--auto` | Skips the LED and BOOT steps; they are logged as SKIP. For quick checks only, not for shipping boards |
| `--manual` | Also asks for multimeter readings of the 5 V (VBUS) and 3.3 V rails and logs them |
| `--log FILE` | CSV file to append to (default `factory_test_log.csv`) |

## What is tested

| Test | Checks | Pass when (provisional) |
|---|---|---|
| `CHIP_MODEL` | The processor answers and reports its model | ESP32-PICO-D4 |
| `MAC` | The board's unique address | Logged (identifies the board) |
| `FLASH_SIZE` | Flash memory size | 4 MB |
| `IMU_WHOAMI` | Motion sensor answers on I²C | ID 0x68 |
| `IMU_READ` | Repeated sensor reads | All reads succeed |
| `IMU_ACCEL` | Gravity measured with the board flat | 0.90 to 1.10 g |
| `IMU_GYRO` | Rotation reading at rest | Offset below 20 °/s |
| `IMU_TEMP` | Sensor temperature | 5 to 70 °C |
| `LEDS` | All four LEDs show red, green, blue and white | Operator answers yes to every colour |
| `BOOT_BUTTON` | BOOT button press | Press and release detected |
| `WIFI_SCAN` | The radio and antenna receive | At least 1 network found |
| `WIFI_BEST_RSSI` | Strongest signal | Logged for information |

## The log file

One row per test, with these columns:

```
timestamp_utc,board_serial,mac,ft_version,operator,test,status,measured,limit
```

`status` is PASS, FAIL, INFO or SKIP (multimeter readings from `--manual` are logged as INFO). Keep the log: it ties each serial number to its
MAC address and test results. An example from the prototype is in
[`factory-test/results`](factory-test/results).

## Running the test without the logger

Open the Serial Monitor at 115200 baud and press EN. Answer `y` or `n` to the LED questions and
press BOOT when asked. Send `auto` within 3 seconds of a reset to skip the operator steps, or `r`
to run the test again.

## Not covered yet

These checks are planned but not part of the test yet: USB-C power-up with different cables and
chargers, current draw, 3.3 V rail quality during Wi-Fi transmission, Wi-Fi range, and every
header pin (TODO).
