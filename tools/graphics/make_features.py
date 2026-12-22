"""Labeled feature graphics: what each part on the PICO Dev Board is and why it is there.

    py -3 -I tools/graphics/make_features.py --side top    --render build/render/hires/render_top.png
    py -3 -I tools/graphics/make_features.py --side bottom --render build/render/hires/render_bottom.png
    powershell -File tools/pinout/render.ps1 -Svg docs/images/features_top.svg -NoPdf

Badge positions come from the part positions in build/render/board.json (from the PCB file), mapped
through the same orthographic camera build_board.py uses (USB end at the top, 12 % margin).
Text uses only datasheet facts or results measured on the real board (docs/AUDIT.md §2b);
"Tested on board" marks the features that were exercised on board d4:d4:da:83:58:44.
"""
import argparse
import base64
import json
import os
import struct
import sys
from html import escape

sys.stdout.reconfigure(encoding="utf-8")

INK, BODY, MUTED, LINE = "#0F172A", "#475467", "#98A2B3", "#CBD2DB"
ACCENT, ACCENT_DARK, ACCENT_SOFT = "#12B76A", "#067647", "#E7F8EF"
BG, CARD = "#F4F6F8", "#FFFFFF"
FONT = "'Segoe UI', 'Inter', Roboto, Arial, sans-serif"

# (refs, side, title, description lines, tags, tested-on-board)
TOP = [
    (["USB1"], "L", "USB-C connector",
     ["Powers the board from USB and carries the", "serial link for uploading and Serial Monitor."],
     ["5 V input", "USB serial"], True),
    (["SW1"], "L", "BOOT button",
     ["Hold during reset to force download mode.", "Free to use as a button in your sketches."],
     ["GPIO0"], True),
    (["U2"], "L", "MPU-6050 motion sensor",
     ["3-axis accelerometer and 3-axis gyroscope", "for tilt, motion and orientation projects."],
     ["I²C 0x68", "GPIO21 / 22"], True),
    (["H1", "H2"], "L", "2 × 15-pin headers",
     ["GPIO, ADC, touch, I²C, UART, 3.3 V, 5 V and", "GND on a 2.54 mm grid. See the pinout card."],
     ["30 pins", "2.54 mm"], False),
    (["ANT2"], "L", "2.4 GHz PCB antenna",
     ["Wi-Fi and Bluetooth antenna etched in copper.", "Keep metal and wires away from this end."],
     ["2.4 GHz"], True),
    (["SW2"], "R", "EN / RESET button",
     ["Restarts the ESP32 without unplugging."],
     ["EN"], False),
    (["DTR1", "RTS1"], "R", "Auto-program circuit",
     ["Lets the PC reset the ESP32 and enter", "download mode. No buttons needed to upload."],
     ["DTR / RTS"], True),
    (["1", "2", "3", "4"], "R", "4 × addressable RGB LEDs",
     ["WS2812B-2020 LEDs on one data pin.", "Set any colour on each LED from code."],
     ["GPIO2", "WS2812B"], True),
    (["U1"], "R", "ESP32-PICO-D4",
     ["Dual-core ESP32 system-in-package with", "Wi-Fi, Bluetooth, flash and crystal inside."],
     ["Wi-Fi", "Bluetooth", "4 MB flash"], True),
]
BOTTOM = [
    (["U5"], "L", "CH340C USB-to-serial",
     ["Connects USB to the ESP32's UART0 and", "drives the auto-program circuit."],
     ["UART0", "GPIO1 / 3"], True),
    (["H1", "H2"], "L", "Pin headers",
     ["Fitted from the bottom: the pins point down", "and the parts face up."],
     ["2 × 15", "2.54 mm"], False),
    (["U3"], "R", "AMS1117-3.3 regulator",
     ["Makes the 3.3 V rail for the ESP32, sensor", "and pins from the 5 V USB input."],
     ["5 V → 3.3 V"], False),
    (["C1", "C8", "C9"], "L", "Decoupling capacitors",
     ["Local supply filtering for the regulator", "and the USB-serial chip."],
     [], False),
]
SPECS = [("53.0 × 26.0 mm", "board size"), ("ESP32-PICO-D4", "Wi-Fi + Bluetooth"),
         ("MPU-6050", "6-axis IMU"), ("4 × RGB", "WS2812B-2020"), ("USB-C", "CH340C serial"),
         ("30 pins", "2 × 15, 2.54 mm")]


def png_size(path):
    with open(path, "rb") as f:
        head = f.read(24)
    return struct.unpack(">II", head[16:24])


def text_w(s, size, bold=False):
    """Rough text width for layout (Segoe UI average advance)."""
    return len(s) * size * (0.56 if bold else 0.52)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--side", default="top", choices=["top", "bottom"])
    ap.add_argument("--render", required=True)
    ap.add_argument("--data", default="build/render/board.json")
    ap.add_argument("--out", default="docs/images")
    ap.add_argument("--margin", type=float, default=1.12)
    a = ap.parse_args()
    B = json.load(open(a.data, encoding="utf-8"))
    W, H = B["size_mm"]
    parts = {p["ref"]: p for p in B["parts"]}
    iw, ih = png_size(a.render)

    CW, CH = 3840, 2160
    img_h = 1640
    img_w = img_h * iw / ih
    ix, iy = CW / 2 - img_w / 2, 250
    s = img_h / (W * a.margin)

    def to_card(x, y):
        cy = iy + img_h / 2 + (x - W / 2) * s
        cx = ix + img_w / 2 + (-(y - H / 2) if a.side == "top" else (y - H / 2)) * s
        return cx, cy

    def point(ref, side):
        if ref == "ANT2":
            return to_card(W - 3.4, H / 2)
        x0, y0, x1, y1 = parts[ref]["bbox_mm"]
        if ref in ("H1", "H2"):
            return to_card(x0 + (x1 - x0) * 0.70, (y0 + y1) / 2)
        return to_card((x0 + x1) / 2, (y0 + y1) / 2)

    items = TOP if a.side == "top" else BOTTOM
    el = []
    defs = ('<defs>'
            '<filter id="sh" x="-10%" y="-20%" width="120%" height="150%"><feDropShadow dx="0" dy="6" '
            'stdDeviation="10" flood-color="#0F172A" flood-opacity="0.08"/></filter>'
            '<filter id="bsh" x="-20%" y="-20%" width="140%" height="140%"><feDropShadow dx="0" dy="24" '
            'stdDeviation="30" flood-color="#0F172A" flood-opacity="0.25"/></filter>'
            '<radialGradient id="halo" cx="50%" cy="50%" r="50%"><stop offset="0" stop-color="#12B76A" '
            'stop-opacity="0.16"/><stop offset="1" stop-color="#12B76A" stop-opacity="0"/></radialGradient>'
            '</defs>')
    el.append(defs)
    el.append(f'<rect width="{CW}" height="{CH}" fill="{BG}"/>')
    el.append(f'<ellipse cx="{CW / 2}" cy="{iy + img_h / 2}" rx="{img_w * 1.3}" ry="{img_h * 0.62}" fill="url(#halo)"/>')
    # header
    el.append(f'<text x="110" y="118" font-family="{FONT}" font-size="76" font-weight="700" fill="{INK}">PICO Dev Board</text>')
    el.append(f'<text x="110" y="186" font-family="{FONT}" font-size="36" fill="{BODY}">'
              f'{"Top" if a.side == "top" else "Bottom"} side · what each part does</text>')
    tag = "RENDER"
    el.append(f'<rect x="{CW - 110 - 190}" y="78" width="190" height="56" rx="28" fill="none" stroke="{MUTED}" stroke-width="3"/>')
    el.append(f'<text x="{CW - 110 - 95}" y="107" font-family="{FONT}" font-size="26" font-weight="700" fill="{BODY}" '
              f'text-anchor="middle" dominant-baseline="central" letter-spacing="3">{tag}</text>')
    el.append(f'<text x="{CW - 110}" y="172" font-family="{FONT}" font-size="26" fill="{MUTED}" text-anchor="end">'
              f'3D render, not a photo</text>')
    # board
    data = base64.b64encode(open(a.render, "rb").read()).decode()
    el.append(f'<image x="{ix:.1f}" y="{iy:.1f}" width="{img_w:.1f}" height="{img_h:.1f}" filter="url(#bsh)" '
              f'href="data:image/png;base64,{data}"/>')

    # cards
    card_w, pad = 980, 34
    cols = {"L": [], "R": []}
    for n, (refs, side, title, lines, tags, tested) in enumerate(items, 1):
        pts = [point(r, side) for r in refs]
        pt = min(pts, key=lambda q: q[0]) if side == "L" else max(pts, key=lambda q: q[0])
        h = pad + 50 + 42 * len(lines) + (64 if (tags or tested) else 0) + pad - 6
        cols[side].append({"n": n, "title": title, "lines": lines, "tags": tags, "tested": tested, "pt": pt, "h": h})

    badges = []
    for cs in cols.values():
        cs.sort(key=lambda c: c["pt"][1])
    for n, c in enumerate(cols["L"] + cols["R"], 1):  # number top-to-bottom, left column first
        c["n"] = n
    for side, cs in cols.items():
        top_y, bot_y, gap = 250, CH - 260, 26
        ys = [c["pt"][1] - 50 for c in cs]
        for _ in range(60):
            for k in range(1, len(ys)):
                ys[k] = max(ys[k], ys[k - 1] + cs[k - 1]["h"] + gap)
            if ys[-1] + cs[-1]["h"] > bot_y:
                ys[-1] = bot_y - cs[-1]["h"]
                for k in range(len(ys) - 2, -1, -1):
                    ys[k] = min(ys[k], ys[k + 1] - cs[k]["h"] - gap)
            ys[0] = max(ys[0], top_y)
        for c, y in zip(cs, ys):
            x = 110 if side == "L" else CW - 110 - card_w
            el.append(f'<rect x="{x}" y="{y:.1f}" width="{card_w}" height="{c["h"]}" rx="22" fill="{CARD}" '
                      f'stroke="#E4E7EC" stroke-width="2" filter="url(#sh)"/>')
            # number badge on the card
            bx, by = x + pad + 26, y + pad + 24
            el.append(f'<circle cx="{bx}" cy="{by:.1f}" r="26" fill="{ACCENT}"/>')
            el.append(f'<text x="{bx}" y="{by + 1:.1f}" font-family="{FONT}" font-size="28" font-weight="700" fill="#fff" '
                      f'text-anchor="middle" dominant-baseline="central">{c["n"]}</text>')
            tx = bx + 50
            el.append(f'<text x="{tx}" y="{by:.1f}" font-family="{FONT}" font-size="40" font-weight="700" fill="{INK}" '
                      f'dominant-baseline="central">{escape(c["title"])}</text>')
            for j, ln in enumerate(c["lines"]):
                el.append(f'<text x="{tx}" y="{by + 56 + j * 42:.1f}" font-family="{FONT}" font-size="30" fill="{BODY}" '
                          f'dominant-baseline="central">{escape(ln)}</text>')
            ty = by + 56 + len(c["lines"]) * 42 + 22
            cx_ = tx
            for t in c["tags"]:
                w = text_w(t, 25, True) + 40
                el.append(f'<rect x="{cx_:.1f}" y="{ty - 22:.1f}" width="{w:.1f}" height="44" rx="10" fill="#F2F4F7"/>')
                el.append(f'<text x="{cx_ + w / 2:.1f}" y="{ty:.1f}" font-family="{FONT}" font-size="25" font-weight="600" '
                          f'fill="{INK}" text-anchor="middle" dominant-baseline="central">{escape(t)}</text>')
                cx_ += w + 12
            if c["tested"]:
                t = "✓ Tested on board"
                w = text_w(t, 25, True) + 40
                el.append(f'<rect x="{cx_:.1f}" y="{ty - 22:.1f}" width="{w:.1f}" height="44" rx="10" fill="{ACCENT_SOFT}"/>')
                el.append(f'<text x="{cx_ + w / 2:.1f}" y="{ty:.1f}" font-family="{FONT}" font-size="25" font-weight="600" '
                          f'fill="{ACCENT_DARK}" text-anchor="middle" dominant-baseline="central">{escape(t)}</text>')
            # leader: from card edge, horizontal, then to the badge on the board
            px, py = c["pt"]
            ex = x + card_w if side == "L" else x
            ey = by
            knee = (ix - 70) if side == "L" else (ix + img_w + 70)
            el.append(f'<polyline points="{ex:.1f},{ey:.1f} {knee:.1f},{ey:.1f} {px:.1f},{py:.1f}" fill="none" '
                      f'stroke="{INK}" stroke-opacity="0.55" stroke-width="3" stroke-linejoin="round"/>')
            el.append(f'<circle cx="{ex:.1f}" cy="{ey:.1f}" r="6" fill="{INK}" fill-opacity="0.55"/>')
            badges.append((c["n"], px, py))
    for n, px, py in badges:  # badges last so they sit on top of every leader
        el.append(f'<circle cx="{px:.1f}" cy="{py:.1f}" r="30" fill="#fff" fill-opacity="0.96" stroke="{ACCENT}" stroke-width="6"/>')
        el.append(f'<text x="{px:.1f}" y="{py + 1:.1f}" font-family="{FONT}" font-size="30" font-weight="700" fill="{ACCENT_DARK}" '
                  f'text-anchor="middle" dominant-baseline="central">{n}</text>')

    # spec strip
    sy = CH - 190
    el.append(f'<rect x="110" y="{sy}" width="{CW - 220}" height="120" rx="22" fill="{INK}"/>')
    cw_ = (CW - 220) / len(SPECS)
    for k, (big, small) in enumerate(SPECS):
        cx_ = 110 + cw_ * (k + 0.5)
        el.append(f'<text x="{cx_:.1f}" y="{sy + 46}" font-family="{FONT}" font-size="38" font-weight="700" fill="#fff" '
                  f'text-anchor="middle" dominant-baseline="central">{escape(big)}</text>')
        el.append(f'<text x="{cx_:.1f}" y="{sy + 88}" font-family="{FONT}" font-size="26" fill="#A6F4C5" '
                  f'text-anchor="middle" dominant-baseline="central">{escape(small)}</text>')
        if k:
            el.append(f'<line x1="{110 + cw_ * k:.1f}" y1="{sy + 26}" x2="{110 + cw_ * k:.1f}" y2="{sy + 94}" '
                      f'stroke="#344054" stroke-width="2"/>')
    el.append(f'<text x="{CW / 2}" y="{CH - 32}" font-family="{FONT}" font-size="24" fill="{MUTED}" text-anchor="middle">'
              f'"Tested on board" = checked on a prototype board</text>')

    svg = (f'<svg xmlns="http://www.w3.org/2000/svg" width="{CW}" height="{CH}" viewBox="0 0 {CW} {CH}">'
           + "\n".join(el) + "</svg>\n")
    os.makedirs(a.out, exist_ok=True)
    out = os.path.join(a.out, f"features_{a.side}.svg")
    open(out, "w", encoding="utf-8").write(svg)
    print("wrote", out)


if __name__ == "__main__":
    main()
