"""Close-up "anatomy" cards: one render per area of the board, with leader lines to each part.

    py -3 -I tools/graphics/make_details.py --renders build/render/final [--suffix ""] --out docs/images/details
    then: powershell -File tools/pinout/render.ps1 -Svg docs/images/details/detail_<name>.svg -NoPdf

Leader end points come from render_detail_<name>.json, written by build_board.py: the part's 3D
position projected through the render camera, so every line lands on the real part.
Text uses only datasheet facts or results measured on the real board (docs/AUDIT.md section 2b).
"""
import argparse
import itertools
import base64
import json
import os
import sys
import textwrap
from html import escape

sys.stdout.reconfigure(encoding="utf-8")
FONT = "'Segoe UI', 'Inter', Roboto, Arial, sans-serif"
ACCENT, ACCENT_SOFT = "#3DDC97", "#A6F4C5"

# name -> (kicker, title, intro, [(refs, label, text, tested_note or "")])
CARDS = {
    "esp32": ("01 · Processor & radio", "ESP32-PICO-D4",
              "The whole ESP32 system in one 7 × 7 mm package, with its antenna etched into the board.",
              [(["U1"], "ESP32-PICO-D4 SiP",
                "Dual-core ESP32 up to 240 MHz with Wi-Fi and Bluetooth. The 4 MB flash and 40 MHz crystal "
                "are inside the package.",
                "Chip and 4 MB flash checked over USB on a prototype"),
               (["ANT2"], "2.4 GHz PCB antenna",
                "Copper antenna for Wi-Fi and Bluetooth. Keep this end clear of metal, wires and "
                "metal enclosures.",
                "Wi-Fi scan works on a prototype")]),
    "usb": ("02 · Connect & program", "USB-C and buttons",
            "One cable powers the board and uploads code. No buttons needed.",
            [(["USB1"], "USB-C connector",
              "Power from USB and the serial link for uploading and the Serial Monitor.",
              "Shows up as a serial port on the PC"),
             (["SW1"], "BOOT button (GPIO0)",
              "Hold during reset to force download mode. Your sketch can also read it as a button.",
              "Press detected by the factory test"),
             (["SW2"], "EN / RESET button", "Restarts the ESP32 without unplugging.", ""),
             (["DTR1"], "Auto-program transistors",
              "Two small transistors (one here, one next to the sensor) let the PC reset the chip and start "
              "upload mode on its own.",
              "Automatic upload works on a prototype")]),
    "imu": ("03 · Sense & show", "Motion sensor and RGB LEDs",
            "Motion sensing and colour feedback built in, before you wire anything.",
            [(["U2"], "MPU-6050 motion sensor",
              "3-axis accelerometer and 3-axis gyroscope on I²C, address 0x68.",
              "Sensor responds and reads about 1 g at rest"),
             (["1", "2", "3", "4"], "4 × WS2812B-2020 RGB LEDs",
              "Addressable colour LEDs chained on one data pin (GPIO2). Set any colour on each LED.",
              "Red, green, blue and white checked on a prototype")]),
    "power": ("04 · Bottom side", "Power and USB bridge",
              "The supply and USB-to-serial parts sit underneath, between the headers.",
              [(["U5"], "CH340C USB-to-serial",
                "Connects USB to the ESP32's UART0 (GPIO1 / GPIO3) and drives the auto-program circuit.",
                "Shows up as a USB serial port on the PC"),
               (["U3"], "AMS1117-3.3 regulator",
                "Makes the 3.3 V rail for the ESP32, sensor and pins from the 5 V USB input.", ""),
               (["C1", "C8", "C9"], "Decoupling capacitors",
                "Filter the supply close to the regulator and the USB chip.", "")]),
}


def _cross(a, b, c, d):
    """True if segment ab properly crosses segment cd."""
    def o(p, q, r):
        return (q[0] - p[0]) * (r[1] - p[1]) - (q[1] - p[1]) * (r[0] - p[0])
    return (o(a, b, c) * o(a, b, d) < 0) and (o(c, d, a) * o(c, d, b) < 0)


def _near(p, a, b, r=90):
    """True if point p lies within r px of segment ab (excluding its end)."""
    ax, ay = a; bx, by = b
    dx, dy = bx - ax, by - ay
    t = max(0.0, min(0.97, ((p[0] - ax) * dx + (p[1] - ay) * dy) / (dx * dx + dy * dy or 1)))
    return ((ax + t * dx - p[0]) ** 2 + (ay + t * dy - p[1]) ** 2) ** 0.5 < r


def best_order(blocks, pts, y0, gap, kx):
    """Try every order of the label blocks; keep the one whose leaders cross least, then shortest."""
    best = None
    for perm in itertools.permutations(range(len(blocks))):
        y, segs, length = y0, [], 0.0
        for i in perm:
            refs, h = blocks[i][0], blocks[i][4]
            cy = y + 26
            for r in refs:
                segs.append((i, (kx, cy), pts[r]))
                length += abs(pts[r][1] - cy)
            y += h + gap
        crosses = sum(_cross(a1, b1, a2, b2) for (i1, a1, b1), (i2, a2, b2) in itertools.combinations(segs, 2)
                      if i1 != i2)
        # a leader that runs over another callout's part reads as a crossing too
        crosses += sum(_near(pts[r], a, b) for (i, a, b) in segs for j, blk in enumerate(blocks)
                       if j != i for r in blk[0])
        key = (crosses, length)
        if best is None or key < best[0]:
            best = (key, perm)
    return [blocks[i] for i in best[1]]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--renders", default="build/render/final")
    ap.add_argument("--suffix", default="")
    ap.add_argument("--out", default="docs/images/details")
    ap.add_argument("--only", default="")
    a = ap.parse_args()
    os.makedirs(a.out, exist_ok=True)
    CW, CH = 3840, 2160
    for name, (kicker, title, intro, callouts) in CARDS.items():
        if a.only and name != a.only:
            continue
        base = os.path.join(a.renders, f"render_detail_{name}{a.suffix}")
        meta = json.load(open(base + ".json", encoding="utf-8"))
        sx, sy = CW / meta["size"][0], CH / meta["size"][1]
        pts = {r: (x * sx, y * sy) for r, (x, y) in meta["points"].items()}
        img = base64.b64encode(open(base + ".png", "rb").read()).decode()
        el = ['<defs><linearGradient id="pn" x1="0" x2="1" y1="0" y2="0">'
              '<stop offset="0" stop-color="#050807" stop-opacity="0"/>'
              '<stop offset="0.22" stop-color="#050807" stop-opacity="0.78"/>'
              '<stop offset="1" stop-color="#050807" stop-opacity="0.9"/></linearGradient>'
              '<filter id="glow" x="-50%" y="-50%" width="200%" height="200%">'
              '<feGaussianBlur stdDeviation="6" result="b"/><feMerge><feMergeNode in="b"/>'
              '<feMergeNode in="SourceGraphic"/></feMerge></filter></defs>',
              f'<image x="0" y="0" width="{CW}" height="{CH}" href="data:image/png;base64,{img}"/>']
        px0 = 2330
        el.append(f'<rect x="{px0 - 380}" y="0" width="{CW - px0 + 380}" height="{CH}" fill="url(#pn)"/>')
        tx = px0 + 40
        el.append(f'<text x="{tx}" y="200" font-family="{FONT}" font-size="34" font-weight="600" fill="{ACCENT}" '
                  f'letter-spacing="4">{escape(kicker.upper())}</text>')
        el.append(f'<text x="{tx}" y="290" font-family="{FONT}" font-size="80" font-weight="700" fill="#fff">'
                  f'{escape(title)}</text>')
        for j, ln in enumerate(textwrap.wrap(intro, 52)):
            el.append(f'<text x="{tx}" y="{360 + j * 48}" font-family="{FONT}" font-size="36" fill="#C9D2CD">'
                      f'{escape(ln)}</text>')
        y = 360 + len(textwrap.wrap(intro, 52)) * 48 + 90
        order = callouts
        avail = CH - 170 - y
        blocks = []
        for refs, label, text, note in order:
            lines = textwrap.wrap(text, 50)
            h = 64 + 44 * len(lines) + (58 if note else 0) + 46
            blocks.append((refs, label, lines, note, h))
        gap = max(0, (avail - sum(b[4] for b in blocks)) / max(len(blocks), 1))
        blocks = best_order(blocks, pts, y, gap, px0 - 140)
        for n, (refs, label, lines, note, h) in enumerate(blocks, 1):
            cy = y + 26
            el.append(f'<circle cx="{tx + 26}" cy="{cy}" r="26" fill="{ACCENT}"/>')
            el.append(f'<text x="{tx + 26}" y="{cy + 1}" font-family="{FONT}" font-size="28" font-weight="700" '
                      f'fill="#06110B" text-anchor="middle" dominant-baseline="central">{n}</text>')
            el.append(f'<text x="{tx + 76}" y="{cy}" font-family="{FONT}" font-size="46" font-weight="700" fill="#fff" '
                      f'dominant-baseline="central">{escape(label)}</text>')
            for j, ln in enumerate(lines):
                el.append(f'<text x="{tx + 76}" y="{cy + 62 + j * 44}" font-family="{FONT}" font-size="33" '
                          f'fill="#C9D2CD" dominant-baseline="central">{escape(ln)}</text>')
            if note:
                ny = cy + 62 + len(lines) * 44 + 16
                el.append(f'<text x="{tx + 76}" y="{ny}" font-family="{FONT}" font-size="28" fill="{ACCENT_SOFT}" '
                          f'dominant-baseline="central">✓ {escape(note)}</text>')
            # leader: number dot -> left of the panel -> each part
            kx = px0 - 140
            for r in refs:
                qx, qy = pts[r]
                el.append(f'<polyline points="{tx - 4},{cy} {kx},{cy} {qx:.1f},{qy:.1f}" fill="none" stroke="#fff" '
                          f'stroke-opacity="0.85" stroke-width="3.5" stroke-linejoin="round"/>')
            for r in refs:
                qx, qy = pts[r]
                el.append(f'<circle cx="{qx:.1f}" cy="{qy:.1f}" r="22" fill="none" stroke="{ACCENT}" stroke-width="5" '
                          f'filter="url(#glow)"/>')
                el.append(f'<circle cx="{qx:.1f}" cy="{qy:.1f}" r="8" fill="#fff"/>')
            y += h + gap
        # render label + footer
        el.append(f'<rect x="80" y="80" width="190" height="56" rx="28" fill="#050807" fill-opacity="0.55" '
                  f'stroke="#fff" stroke-opacity="0.6" stroke-width="2.5"/>')
        el.append(f'<text x="175" y="109" font-family="{FONT}" font-size="26" font-weight="700" fill="#fff" '
                  f'text-anchor="middle" dominant-baseline="central" letter-spacing="3">RENDER</text>')
        el.append(f'<text x="{tx}" y="{CH - 60}" font-family="{FONT}" font-size="26" fill="#8A968F">'
                  f'3D render, not a photo  ·  ✓ checked on a prototype board</text>')
        svg = (f'<svg xmlns="http://www.w3.org/2000/svg" width="{CW}" height="{CH}" viewBox="0 0 {CW} {CH}">'
               + "\n".join(el) + "</svg>\n")
        out = os.path.join(a.out, f"detail_{name}.svg")
        open(out, "w", encoding="utf-8").write(svg)
        print("wrote", out)


if __name__ == "__main__":
    main()
