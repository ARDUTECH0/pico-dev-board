"""Capture serial output from the PICO Dev Board without writing to flash.

Usage: py -3 tools/serial_capture.py COM7 [seconds] [--reset] [--send TEXT] [--out FILE]

--reset pulses EN through the CH340 RTS line (auto-reset circuit) so the boot log is captured.
DTR is kept released so the chip boots normally (not into download mode).
"""
import argparse
import sys
import time

import serial

ap = argparse.ArgumentParser()
ap.add_argument("port")
ap.add_argument("seconds", nargs="?", type=float, default=8.0)
ap.add_argument("--baud", type=int, default=115200)
ap.add_argument("--reset", action="store_true")
ap.add_argument("--send", action="append", default=[], help="text to send (\\n appended); may repeat")
ap.add_argument("--send-delay", type=float, default=3.0, help="seconds before each --send")
ap.add_argument("--out")
a = ap.parse_args()

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
s = serial.Serial()
s.port, s.baudrate, s.timeout = a.port, a.baud, 0.1
s.dtr = False
s.rts = False
s.open()
if a.reset:
    s.rts = True   # EN low
    time.sleep(0.15)
    s.rts = False  # release EN -> normal boot (DTR released keeps GPIO0 high)

buf = bytearray()
t_end = time.time() + a.seconds
sends = list(a.send)
next_send = time.time() + a.send_delay
while time.time() < t_end:
    chunk = s.read(4096)
    if chunk:
        buf += chunk
        sys.stdout.write(chunk.decode("utf-8", errors="replace"))
        sys.stdout.flush()
    if sends and time.time() >= next_send:
        s.write((sends.pop(0) + "\n").encode())
        next_send = time.time() + a.send_delay
s.close()
if a.out:
    open(a.out, "wb").write(bytes(buf))
