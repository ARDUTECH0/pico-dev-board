"""Run the PICO Dev Board factory test (07_Factory_Test) and append results to a CSV log.

Usage:
  py -3 tools/factory_test_logger.py COM7 --operator NAME [--board-serial ID] [--auto]
                                         [--manual] [--log factory_test_log.csv]

  --auto    skip operator steps (LED colours, BOOT button); they are logged as SKIP
  --manual  ask the operator for multimeter readings (VBUS, 3V3) and log them as MANUAL

The board must already be flashed with 07_Factory_Test. One CSV row is written per test,
using the columns of docs/factory-test/factory_test_log_template.csv.
"""
import argparse
import csv
import datetime as dt
import os
import sys
import time

import serial

COLUMNS = ["timestamp_utc", "board_serial", "mac", "ft_version", "operator", "test",
           "status", "measured", "limit"]

MANUAL_STEPS = [
    ("MANUAL_VBUS_V", "VBUS (+5V) at header H2.2, in volts", "TODO: limit not yet defined"),
    ("MANUAL_3V3_V", "3.3 V rail at header H1.2, in volts", "TODO: limit not yet defined"),
]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("port")
    ap.add_argument("--operator", required=True)
    ap.add_argument("--board-serial", default="")
    ap.add_argument("--auto", action="store_true")
    ap.add_argument("--manual", action="store_true")
    ap.add_argument("--log", default="factory_test_log.csv")
    ap.add_argument("--timeout", type=float, default=240.0)
    a = ap.parse_args()
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

    s = serial.Serial()
    s.port, s.baudrate, s.timeout = a.port, 115200, 0.2
    s.dtr = False
    s.rts = False
    s.open()
    s.rts = True   # reset through EN
    time.sleep(0.15)
    s.rts = False

    rows, mac, version, result = [], "", "", None
    t_end = time.time() + a.timeout
    sent_auto = False
    buf = b""
    while time.time() < t_end and result is None:
        buf += s.read(512)
        while b"\n" in buf:
            raw, buf = buf.split(b"\n", 1)
            line = raw.decode("utf-8", errors="replace").strip()
            if not line:
                continue
            print(line)
            if line.startswith("# PICO Dev Board factory test") and a.auto and not sent_auto:
                s.write(b"auto\n")
                sent_auto = True
            elif line.startswith("?"):
                answer = input("> ").strip()
                s.write((answer + "\n").encode())
            elif line.startswith("FT,"):
                parts = (line.split(",", 4) + ["", "", "", ""])[:5]
                _, test, status, measured, limit = parts
                if test == "START":
                    version = measured.rsplit(" ", 1)[-1]
                    continue
                if test == "MAC":
                    mac = measured
                if test == "RESULT":
                    result = status
                    mac = mac or measured
                rows.append([test, status, measured, limit])
    s.close()

    if result is None:
        print("ERROR: no FT,RESULT line received (is 07_Factory_Test flashed?)", file=sys.stderr)
        rows.append(["RESULT", "FAIL", "no result from board", "FT,RESULT line"])
        result = "FAIL"

    if a.manual:
        for key, prompt, limit in MANUAL_STEPS:
            v = input(f"{prompt} (leave empty to skip): ").strip()
            rows.insert(-1, [key, "INFO" if v else "SKIP", v, limit])

    now = dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    new_file = not os.path.exists(a.log)
    with open(a.log, "a", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        if new_file:
            w.writerow(COLUMNS)
        for test, status, measured, limit in rows:
            w.writerow([now, a.board_serial, mac, version, a.operator, test, status, measured, limit])
    print(f"\n{result}: {len(rows)} rows appended to {a.log}")
    return 0 if result == "PASS" else 1


if __name__ == "__main__":
    sys.exit(main())
