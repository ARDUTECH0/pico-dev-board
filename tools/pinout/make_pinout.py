"""Generate the PICO Dev Board pinout card (SVG) and the pin-by-pin check table.

    py -3 -I tools/pinout/make_pinout.py <PCB.json> [--out docs/images] [--check docs/PINOUT_CHECK.md]

Everything geometric (board outline, header pad positions, component positions, silkscreen
labels) is read from the EasyEDA PCB file. Pin functions come from the ESP32-PICO Series
Datasheet v1.5, Table 2 (encoded below). Nothing is placed by hand.
Run tools/pinout/render.ps1 afterwards to make the PNG and PDF.
"""
import argparse
import json
import math
import os
import sys
from html import escape

sys.stdout.reconfigure(encoding="utf-8")

# --------------------------------------------------------------------------------------
# ESP32-PICO Series Datasheet v1.5, Table 2 (ESP32-PICO-D4 pin description).
# U1 pad -> (datasheet pin name, GPIO, type, functions as listed in the datasheet)
DS = {
    5: ("SENSOR_VP", 36, "I", ["ADC1_CH0", "RTC_GPIO0"]),
    6: ("SENSOR_CAPP", 37, "I", ["ADC1_CH1", "RTC_GPIO1"]),
    7: ("SENSOR_CAPN", 38, "I", ["ADC1_CH2", "RTC_GPIO2"]),
    8: ("SENSOR_VN", 39, "I", ["ADC1_CH3", "RTC_GPIO3"]),
    10: ("IO34", 34, "I", ["ADC1_CH6", "RTC_GPIO4"]),
    11: ("IO35", 35, "I", ["ADC1_CH7", "RTC_GPIO5"]),
    12: ("IO32", 32, "I/O", ["ADC1_CH4", "TOUCH9", "RTC_GPIO9", "32K_XP"]),
    13: ("IO33", 33, "I/O", ["ADC1_CH5", "TOUCH8", "RTC_GPIO8", "32K_XN"]),
    14: ("IO25", 25, "I/O", ["DAC_1", "ADC2_CH8", "RTC_GPIO6"]),
    15: ("IO26", 26, "I/O", ["DAC_2", "ADC2_CH9", "RTC_GPIO7"]),
    16: ("IO27", 27, "I/O", ["ADC2_CH7", "TOUCH7", "RTC_GPIO17"]),
    17: ("MTMS", 14, "I/O", ["ADC2_CH6", "TOUCH6", "RTC_GPIO16", "HSPICLK", "MTMS"]),
    18: ("MTDI", 12, "I/O", ["ADC2_CH5", "TOUCH5", "RTC_GPIO15", "HSPIQ", "MTDI"]),
    20: ("MTCK", 13, "I/O", ["ADC2_CH4", "TOUCH4", "RTC_GPIO14", "HSPID", "MTCK"]),
    21: ("MTDO", 15, "I/O", ["ADC2_CH3", "TOUCH3", "RTC_GPIO13", "HSPICS0", "MTDO"]),
    22: ("IO2", 2, "I/O", ["ADC2_CH2", "TOUCH2", "RTC_GPIO12"]),
    23: ("IO0", 0, "I/O", ["ADC2_CH1", "TOUCH1", "RTC_GPIO11"]),
    24: ("IO4", 4, "I/O", ["ADC2_CH0", "TOUCH0", "RTC_GPIO10"]),
    25: ("IO16", 16, "I/O", ["U2RXD", "FLASH_CS (Table 3)"]),
    27: ("IO17", 17, "I/O", ["U2TXD", "FLASH SO/SIO1 (Table 3)"]),
    34: ("IO5", 5, "I/O", ["VSPICS0"]),
    35: ("IO18", 18, "I/O", ["VSPICLK"]),
    36: ("IO23", 23, "I/O", ["VSPID"]),
    38: ("IO19", 19, "I/O", ["VSPIQ", "U0CTS"]),
    39: ("IO22", 22, "I/O", ["VSPIWP", "U0RTS"]),
    40: ("U0RXD", 3, "I/O", ["U0RXD"]),
    41: ("U0TXD", 1, "I/O", ["U0TXD"]),
    42: ("IO21", 21, "I/O", ["VSPIHD"]),
}
STRAPPING = {0, 2, 5, 12, 15}          # ESP32-PICO datasheet §3 (strapping pins)
FLASH = {16, 17}                       # Table 3: in-package flash
# Default roles on this board / Arduino core 3.3.11 variant "pico32" (pins_arduino.h)
ROLE = {
    21: ("I2C", "SDA · IMU"), 22: ("I2C", "SCL · IMU"),
    1: ("UART", "TX0 · USB"), 3: ("UART", "RX0 · USB"),
    5: ("SPI", "SPI CS"), 18: ("SPI", "SPI SCK"), 19: ("SPI", "SPI MISO"), 23: ("SPI", "SPI MOSI"),
}

PALETTE = {
    "bg": "#F7F8FA", "ink": "#111827", "muted": "#5B6472", "line": "#D5DAE1",
    "gpio": "#2D3748", "adc": "#2F9E44", "touch": "#E8590C", "dac": "#0C8599",
    "I2C": "#7048E8", "UART": "#C2255C", "SPI": "#1C7ED6",
    "3V3": "#E03131", "5V": "#A61E4D", "GND": "#111827",
    "warn": "#F59F00", "danger": "#E03131", "info": "#868E96",
    "pcb": "#1E3A5F", "pcb_edge": "#0F2238", "copper": "#D4A64A", "part": "#2A2F36",
}
FONT = "'Segoe UI', 'Inter', Roboto, 'Helvetica Neue', Arial, sans-serif"
MONO = "Consolas, 'JetBrains Mono', 'DejaVu Sans Mono', monospace"


# --------------------------------------------------------------------------------------
def parse_path(d):
    """SVG-style path with M/L/A/Z -> list of points (arcs reduced to their end point)."""
    toks = d.replace(",", " ").split()
    pts, i, cmd = [], 0, None
    while i < len(toks):
        t = toks[i]
        if t.isalpha():
            cmd = t.upper()
            i += 1
            continue
        if cmd in ("M", "L"):
            pts.append((float(toks[i]), float(toks[i + 1])))
            i += 2
        elif cmd == "A":
            pts.append((float(toks[i + 5]), float(toks[i + 6])))
            i += 7
        else:
            i += 1
    return pts


def load_pcb(path):
    d = json.load(open(path, encoding="utf-8"))
    comps, outline, holes, texts = {}, [], [], []
    for s in d["shape"]:
        t = s.split("~", 1)[0]
        if t == "LIB":
            subs = s.split("#@$")
            head = subs[0].split("~")
            ref = next((x.split("~")[10] for x in subs[1:] if x.startswith("TEXT~P")), "?")
            pads, regions = [], []
            for x in subs[1:]:
                f = x.split("~")
                if f[0] == "PAD":
                    pads.append({"num": f[8], "net": f[7], "x": float(f[2]), "y": float(f[3]),
                                 "w": float(f[4]), "h": float(f[5]), "shape": f[1]})
                elif f[0] == "SOLIDREGION" and f[2] == "ANT":
                    regions.append(parse_path(f[3]))
            comps[ref] = {"layer": head[7], "pads": pads, "regions": regions,
                          "x": float(head[1]), "y": float(head[2])}
        elif t == "TRACK":
            f = s.split("~")
            if f[2] == "10":
                pts = list(map(float, f[4].split()))
                outline.append(list(zip(pts[0::2], pts[1::2])))
        elif t == "HOLE":
            f = s.split("~")
            holes.append((float(f[1]), float(f[2]), float(f[3])))
        elif t == "TEXT":
            f = s.split("~")
            texts.append({"layer": f[7], "x": float(f[2]), "y": float(f[3]), "text": f[10]})
    return comps, outline, holes, texts


def silk_for_pads(texts, pads):
    """Silk text -> header pad. Labels sit ~4.5 units left of their pin (see docs/AUDIT.md F9)."""
    hdr = [p for p in pads]
    out = {}
    for t in texts:
        if t["layer"] != "3":
            continue
        cx = t["x"] + 4.0
        best = min(hdr, key=lambda p: math.hypot(p["x"] - cx, p["y"] - t["y"]))
        if math.hypot(best["x"] - cx, best["y"] - t["y"]) * 0.254 < 3.5:
            out[(best["ref"], best["num"])] = t["text"]
    return out


def silk_meaning(label):
    if label is None:
        return None
    L = label.upper()
    if L in ("GND",):
        return "GND"
    if L in ("3.3V", "3V3"):
        return "3.3"
    if L in ("5V", "VCC"):
        return "+5V"
    if L == "NC":
        return "NC"
    if L == "VP":
        return 36
    if L == "VN":
        return 39
    if L == "TX":
        return 1
    if L == "RX":
        return 3
    if L == "SDA":
        return 21
    if L == "SCL":
        return 22
    if L.startswith("A") and L[1:].isdigit():
        return int(L[1:])
    return label


# --------------------------------------------------------------------------------------
def build_pins(comps, texts):
    u1 = {p["num"]: p["net"] for p in comps["U1"]["pads"]}
    net_to_u1 = {}
    for num, net in u1.items():
        if net and num.isdigit():
            net_to_u1.setdefault(net, []).append(int(num))
    header_pads = []
    for ref in ("H1", "H2"):
        for p in comps[ref]["pads"]:
            p = dict(p, ref=ref)
            header_pads.append(p)
    silk = silk_for_pads(texts, header_pads)
    pins = []
    for p in sorted(header_pads, key=lambda p: (p["ref"], int(p["num"]))):
        net = p["net"]
        row = {"ref": p["ref"], "num": int(p["num"]), "net": net, "x": p["x"], "y": p["y"],
               "silk": silk.get((p["ref"], p["num"])), "kind": "gpio"}
        if net == "GND":
            row.update(kind="GND", gpio=None)
        elif net == "3.3":
            row.update(kind="3V3", gpio=None)
        elif net == "+5V":
            row.update(kind="5V", gpio=None)
        else:
            pads = [n for n in net_to_u1.get(net, []) if n in DS]
            if len(pads) != 1:
                raise SystemExit(f"{p['ref']}.{p['num']} net {net}: expected one U1 GPIO pad, got {pads}")
            name, gpio, typ, funcs = DS[pads[0]]
            row.update(u1pad=pads[0], dsname=name, gpio=gpio, type=typ, funcs=funcs)
        meaning = silk_meaning(row["silk"])
        if row["kind"] == "gpio":
            row["silk_ok"] = meaning == row["gpio"]
        else:
            row["silk_ok"] = meaning == {"GND": "GND", "3V3": "3.3", "5V": "+5V"}[row["kind"]]
        pins.append(row)
    return pins


def pills_for(pin):
    """Return the list of (column, text, colour, style) for one header pin."""
    k = pin["kind"]
    if k == "GND":
        return [("gpio", "GND", PALETTE["GND"], "solid")]
    if k == "3V3":
        return [("gpio", "3V3", PALETTE["3V3"], "solid"),
                ("role", "3.3 V OUT", PALETTE["3V3"], "outline")]
    if k == "5V":
        return [("gpio", "5V", PALETTE["5V"], "solid"),
                ("role", "USB VBUS", PALETTE["5V"], "outline")]
    g = pin["gpio"]
    out = [("gpio", f"GPIO{g}", PALETTE["gpio"], "solid")]
    if g in ROLE:
        cat, txt = ROLE[g]
        out.append(("role", txt, PALETTE[cat], "solid"))
    for f in pin["funcs"]:
        if f.startswith("ADC"):
            out.append(("adc", f.replace("_CH", " CH"), PALETTE["adc"], "solid"))
        elif f.startswith("TOUCH"):
            out.append(("touch", "T" + f[5:], PALETTE["touch"], "solid"))
        elif f.startswith("DAC"):
            out.append(("dac", f.replace("_", ""), PALETTE["dac"], "solid"))
    if g in FLASH:
        out.append(("warn", "FLASH · DO NOT USE", PALETTE["danger"], "solid"))
    elif pin["type"] == "I":
        out.append(("warn", "INPUT ONLY", PALETTE["warn"], "solid"))
    elif g in STRAPPING:
        out.append(("warn", "STRAPPING" + (" ¹" if g == 12 else ""), PALETTE["warn"], "solid"))
    return out


# --------------------------------------------------------------------------------------
class Svg:
    def __init__(self, w, h):
        self.w, self.h, self.el = w, h, []

    def add(self, s):
        self.el.append(s)

    def rect(self, x, y, w, h, fill, rx=0, stroke="none", sw=0, extra=""):
        self.add(f'<rect x="{x:.1f}" y="{y:.1f}" width="{w:.1f}" height="{h:.1f}" rx="{rx:.1f}" '
                 f'fill="{fill}" stroke="{stroke}" stroke-width="{sw}" {extra}/>')

    def text(self, x, y, s, size, fill, weight=400, anchor="start", family=FONT, extra=""):
        self.add(f'<text x="{x:.1f}" y="{y:.1f}" font-family="{family}" font-size="{size}" '
                 f'font-weight="{weight}" fill="{fill}" text-anchor="{anchor}" '
                 f'dominant-baseline="central" {extra}>{escape(s)}</text>')

    def render(self):
        return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{self.w}" height="{self.h}" '
                f'viewBox="0 0 {self.w} {self.h}">\n' + "\n".join(self.el) + "\n</svg>\n")


COLW = {"gpio": 176, "role": 214, "adc": 176, "touch": 92, "dac": 112, "warn": 300}
COLS = ["gpio", "role", "adc", "touch", "dac", "warn"]
GAP = 12


def drawn_parts(svg, part, bbox):
    """Simplified part drawing, used when no board render is given."""
    part("U1", "ESP32", "PICO-D4", size=34)
    part("U2", "MPU", "6050", size=28)
    x, y, w, h = bbox("USB1", 2.0)
    svg.rect(x, y - 40, w, h + 40, "#C9CED6", rx=18, stroke="#868E96", sw=3)
    svg.text(x + w / 2, y + h / 2 - 10, "USB-C", 34, "#212529", 700, "middle")
    # Buttons
    for ref, lab in (("SW1", "BOOT"), ("SW2", "EN / RST")):
        x, y, w, h = bbox(ref, 1.0)
        x, y, w, h = x + w * 0.2, y + h * 0.1, w * 0.6, h * 0.8
        svg.rect(x, y, w, h, "#ADB5BD", rx=10, stroke="#495057", sw=2)
        svg.add(f'<circle cx="{x + w / 2:.1f}" cy="{y + h / 2:.1f}" r="{min(w, h) * 0.28:.1f}" fill="#343A40"/>')
        svg.text(x + w / 2, y + h + 26, lab, 26, "#E9ECEF", 700, "middle")
    # LEDs
    for i in range(1, 5):
        x, y, w, h = bbox(str(i), 1.0)
        svg.rect(x, y, w, h, "#F8F9FA", rx=6, stroke="#ADB5BD", sw=2)
        svg.add(f'<circle cx="{x + w / 2:.1f}" cy="{y + h / 2:.1f}" r="{min(w, h) * 0.3:.1f}" '
                f'fill="url(#rgb)"/>')
        svg.text(x + w / 2, y - 18, f"LED{i}", 22, "#E9ECEF", 600, "middle")
    svg.el.insert(1, '<defs><radialGradient id="rgb"><stop offset="0" stop-color="#fff"/>'
                     '<stop offset="0.5" stop-color="#74C0FC"/><stop offset="1" stop-color="#F783AC"/>'
                     '</radialGradient></defs>')


def draw(comps, outline, holes, pins, src_name, board_img=None, img_margin=1.12):
    W, H = 3840, 2715
    S = 32.0 / 3.937  # px per EasyEDA unit (32 px per mm; 1 unit = 0.254 mm)
    xs = [x for seg in outline for x, _ in seg]
    ys = [y for seg in outline for _, y in seg]
    bx0, bx1, by0, by1 = min(xs), max(xs), min(ys), max(ys)
    board_w = (by1 - by0) * S          # after 90° clockwise rotation
    board_h = (bx1 - bx0) * S
    ox = W / 2 - board_w / 2
    oy = 330

    def P(x, y):  # PCB coords -> card coords (rotate 90° clockwise: USB on top)
        return ox + (by1 - y) * S, oy + (x - bx0) * S

    svg = Svg(W, H)
    svg.rect(0, 0, W, H, PALETTE["bg"])

    # ---- Title
    svg.text(120, 120, "PICO Dev Board", 92, PALETTE["ink"], 700)
    svg.text(120, 205, "Pinout  ·  ESP32-PICO-D4  ·  MPU-6050 6-axis IMU  ·  4 × WS2812B-2020 RGB  ·  USB-C (CH340C)",
             40, PALETTE["muted"], 400)
    svg.text(W - 120, 120, "TOP VIEW", 44, PALETTE["ink"], 700, "end")
    if board_img:
        svg.text(W - 120, 185, "3D render, not a photo", 30, PALETTE["muted"], 400, "end")

    # ---- Board outline (rounded rectangle, radius read from the outline)
    r = (min(x for seg in outline for x, _ in seg if True) and 0)
    # corner radius = distance from board edge to start of the straight top edge
    top = [seg for seg in outline if abs(seg[0][1] - seg[-1][1]) < 1e-6 and abs(seg[0][1] - by0) < 1e-3]
    radius = (min(min(p[0] for p in s) for s in top) - bx0) * S if top else 0
    if board_img:
        # Blender top render (ortho, USB at the top, board length = image height / margin)
        import base64
        import struct
        with open(board_img, "rb") as f:
            iw, ih = struct.unpack(">II", f.read(24)[16:24])
            f.seek(0)
            data = base64.b64encode(f.read()).decode()
        img_h = board_h * img_margin
        img_w = img_h * iw / ih
        svg.add(f'<image x="{ox + board_w / 2 - img_w / 2:.1f}" y="{oy - (img_h - board_h) / 2:.1f}" '
                f'width="{img_w:.1f}" height="{img_h:.1f}" filter="url(#shadow)" '
                f'href="data:image/png;base64,{data}"/>')
    else:
        svg.rect(ox, oy, board_w, board_h, PALETTE["pcb"], rx=radius, stroke=PALETTE["pcb_edge"], sw=6,
                 extra='filter="url(#shadow)"')
    svg.el.insert(1, '<defs><filter id="shadow" x="-10%" y="-10%" width="120%" height="120%">'
                     '<feDropShadow dx="0" dy="14" stdDeviation="18" flood-color="#0b1726" flood-opacity="0.28"/>'
                     '</filter></defs>')

    # ---- Mounting holes
    for hx, hy, hr in ([] if board_img else holes):
        cx, cy = P(hx, hy)
        svg.add(f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="{hr * S * 1.25:.1f}" fill="{PALETTE["copper"]}"/>')
        svg.add(f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="{hr * S * 0.85:.1f}" fill="{PALETTE["bg"]}"/>')

    # ---- Components on the top side (layer 1), drawn from their pad extents
    def bbox(ref, margin=1.5):
        ps = comps[ref]["pads"]
        x0 = min(p["x"] - p["w"] / 2 for p in ps) - margin
        x1 = max(p["x"] + p["w"] / 2 for p in ps) + margin
        y0 = min(p["y"] - p["h"] / 2 for p in ps) - margin
        y1 = max(p["y"] + p["h"] / 2 for p in ps) + margin
        (ax, ay), (bxp, byp) = P(x0, y0), P(x1, y1)
        return min(ax, bxp), min(ay, byp), abs(bxp - ax), abs(byp - ay)

    # antenna copper
    for reg in ([] if board_img else comps["ANT2"]["regions"]):
        pts = " ".join(f"{P(x, y)[0]:.1f},{P(x, y)[1]:.1f}" for x, y in reg)
        svg.add(f'<polygon points="{pts}" fill="{PALETTE["copper"]}" opacity="0.9"/>')

    small = [r_ for r_, c in comps.items() if c["layer"] == "1" and r_[0] in "RCD" and r_ not in ("DTR1",)]
    for ref in ([] if board_img else small + ["DTR1", "RTS1"]):
        if comps[ref]["layer"] != "1":
            continue
        x, y, w, h = bbox(ref, 0.5)
        svg.rect(x, y, w, h, "#3B4452", rx=4)

    def part(ref, label, sub=None, fill=PALETTE["part"], size=30):
        x, y, w, h = bbox(ref, 1.0)
        svg.rect(x, y, w, h, fill, rx=10, stroke="#000", sw=2)
        cy = y + h / 2 - (14 if sub else 0)
        svg.text(x + w / 2, cy, label, size, "#F1F3F5", 600, "middle")
        if sub:
            svg.text(x + w / 2, cy + 34, sub, 22, "#ADB5BD", 400, "middle")

    if not board_img:
        drawn_parts(svg, part, bbox)
    # Antenna label
    ant = [P(x, y) for reg in comps["ANT2"]["regions"] for x, y in reg]
    axm = sum(p[0] for p in ant) / len(ant)
    aym = max(p[1] for p in ant)
    svg.text(ox + board_w / 2, oy + board_h + 44, "▲ 2.4 GHz PCB antenna: keep metal and wires away from this end",
             26, PALETTE["muted"], 600, "middle")

    # ---- Header pads + labels
    side_cols = {}
    for is_left in (True, False):
        side_pins = [p for p in pins if (P(p["x"], p["y"])[0] < W / 2) == is_left]
        have = {c for p in side_pins for c, *_ in pills_for(p)}
        side_cols[is_left] = [c for c in COLS if c in have]
    pitch = 10 * S  # 2.54 mm
    pill_h = pitch * 0.72
    for pin in pins:
        cx, cy = P(pin["x"], pin["y"])
        square = pin["num"] == 1
        if board_img:
            pass
        elif square:
            svg.rect(cx - 26, cy - 26, 52, 52, PALETTE["copper"], rx=4)
        else:
            svg.add(f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="27" fill="{PALETTE["copper"]}"/>')
        if not board_img:
            svg.add(f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="13" fill="#0B1726"/>')

        left = cx < W / 2
        side = -1 if left else 1
        # printed silkscreen label, shown inside the board next to the pad
        silk = pin["silk"] or "—"
        sx = cx - side * 52
        col = "#F1F3F5" if pin["silk_ok"] else "#FFA8A8"
        if board_img:
            if not pin["silk_ok"]:  # the render shows the real (wrong) print: ring the pad
                svg.add(f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="34" fill="none" stroke="{PALETTE["danger"]}" '
                        f'stroke-width="6"/>')
        else:
            svg.text(sx, cy, silk, 24, col, 700, "end" if not left else "start", MONO)
        if not pin["silk_ok"] and not board_img:
            svg.text(sx, cy + 26, "silk error", 16, "#FFA8A8", 600, "end" if not left else "start")

        # pin number just outside the board edge
        edge_x = ox if left else ox + board_w
        svg.text(edge_x + side * 26, cy, str(pin["num"]), 22, PALETTE["muted"], 600, "middle", MONO)
        # leader line
        x_start = edge_x + side * 50
        svg.add(f'<line x1="{x_start:.1f}" y1="{cy:.1f}" x2="{x_start + side * 30:.1f}" y2="{cy:.1f}" '
                f'stroke="{PALETTE["line"]}" stroke-width="4"/>')

        cursor = x_start + side * 40
        used = side_cols[left]
        cells = {c: None for c in COLS}
        for colname, txt, colour, style in pills_for(pin):
            cells[colname] = (txt, colour, style)
        for colname in used:
            w = COLW[colname]
            cell = cells[colname]
            x0 = cursor if not left else cursor - w
            if cell:
                txt, colour, style = cell
                if style == "solid":
                    svg.rect(x0, cy - pill_h / 2, w, pill_h, colour, rx=pill_h / 2)
                    tcol = PALETTE["ink"] if colour == PALETTE["warn"] else "#FFFFFF"
                else:
                    svg.rect(x0 + 2, cy - pill_h / 2 + 2, w - 4, pill_h - 4, "#FFFFFF", rx=pill_h / 2,
                             stroke=colour, sw=4)
                    tcol = colour
                svg.text(x0 + w / 2, cy + 1, txt, 26 if colname != "warn" else 24, tcol, 700, "middle")
            cursor += side * (w + GAP)

    # header names
    for ref in ("H1", "H2"):
        p1 = next(p for p in pins if p["ref"] == ref and p["num"] == 1)
        cx, cy = P(p1["x"], p1["y"])
        if board_img:
            edge = ox - 26 if cx < W / 2 else ox + board_w + 26
            svg.text(edge, cy - 60, ref, 28, PALETTE["muted"], 700, "middle")
        else:
            svg.text(cx, cy - 64, ref, 30, "#E9ECEF", 700, "middle")

    # ---- Legend
    ly = oy + board_h + 120
    svg.add(f'<line x1="120" y1="{ly - 50}" x2="{W - 120}" y2="{ly - 50}" stroke="{PALETTE["line"]}" stroke-width="3"/>')
    legend = [("GPIO", PALETTE["gpio"]), ("Power 3.3 V", PALETTE["3V3"]), ("Power 5 V", PALETTE["5V"]),
              ("Ground", PALETTE["GND"]), ("ADC", PALETTE["adc"]), ("Touch", PALETTE["touch"]),
              ("DAC", PALETTE["dac"]), ("I²C", PALETTE["I2C"]), ("UART", PALETTE["UART"]),
              ("SPI (Arduino default)", PALETTE["SPI"]), ("Caution", PALETTE["warn"]),
              ("Do not use", PALETTE["danger"])]
    x = 120
    for name, colour in legend:
        svg.rect(x, ly - 22, 56, 44, colour, rx=22)
        svg.text(x + 72, ly, name, 30, PALETTE["ink"], 600)
        x += 72 + len(name) * 16 + 70

    notes = [
        "Logic level 3.3 V. GPIOs are not 5 V tolerant.",
        "¹ Keep GPIO12 LOW at power-up, or the board will not boot.",
        "GPIO16/17 are used by the internal flash. GPIO34–39 are input only, without pull-ups.",
        "ADC2 channels cannot be used while Wi-Fi is on.",
        "In code, use GPIO numbers: printed “A17” is GPIO17, but Arduino’s A17 constant is GPIO27.",
        "H1 pin 12 is printed “VN” but is GPIO37. H1 pin 15 is printed “NC” but is GND.",
        "On board: GPIO2 → 4 × WS2812B-2020 · GPIO21/22 → MPU-6050 (I²C 0x68) · GPIO0 → BOOT · EN → RESET · GPIO1/3 → CH340C.",
        "5V pin is USB power, with no protection." + ("  Red ring = printed label is wrong." if board_img else ""),
    ]
    ny = ly + 90
    for i, n in enumerate(notes):
        colx = 120 if i < 4 else W / 2 + 40
        rowy = ny + (i % 4) * 52
        svg.text(colx, rowy, n, 27, PALETTE["ink"] if i else PALETTE["ink"], 400)
    return svg.render()


def check_table(pins):
    lines = [
        "# PICO Dev Board: pin-by-pin check",
        "",
        "Generated by `tools/pinout/make_pinout.py` from the PCB file. Each header pin is traced through",
        "the PCB netlist to the ESP32-PICO-D4 pad, and the pad is looked up in the ESP32-PICO Series",
        "Datasheet v1.5, Table 2. \"Silk\" is the text printed next to the pin on the board.",
        "",
        "| Header pin | Net | U1 pad | Datasheet pin | GPIO | Silk | Silk correct? | Datasheet functions | Notes |",
        "|---|---|---|---|---|---|---|---|---|",
    ]
    for p in pins:
        if p["kind"] == "gpio":
            g = p["gpio"]
            notes = []
            if g in FLASH: notes.append("**in-package flash, do not use**")
            if p["type"] == "I": notes.append("input only")
            if g in STRAPPING: notes.append("strapping pin")
            if g in ROLE: notes.append(ROLE[g][1].replace(" · ", ", "))
            if any(f.startswith("ADC2") for f in p["funcs"]): notes.append("ADC2: not with Wi-Fi")
            lines.append(f"| {p['ref']}.{p['num']} | `{p['net']}` | {p['u1pad']} | {p['dsname']} | {g} | "
                         f"`{p['silk']}` | {'yes' if p['silk_ok'] else '**NO**'} | {', '.join(p['funcs'])} | "
                         f"{'; '.join(notes)} |")
        else:
            lines.append(f"| {p['ref']}.{p['num']} | `{p['net']}` | — | — | — | `{p['silk']}` | "
                         f"{'yes' if p['silk_ok'] else '**NO**'} | — | {p['kind']} |")
    bad = [p for p in pins if not p["silk_ok"]]
    lines += ["", f"**Result:** {len(pins)} header pins checked, {len(bad)} silkscreen mismatch(es): " +
              ", ".join(f"{p['ref']}.{p['num']} printed `{p['silk']}`" for p in bad) + "."]
    return "\n".join(lines) + "\n"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("pcb")
    ap.add_argument("--out", default="docs/images")
    ap.add_argument("--check", default="docs/PINOUT_CHECK.md")
    ap.add_argument("--board-image", default="", help="ortho top render from tools/render/build_board.py")
    a = ap.parse_args()
    comps, outline, holes, texts = load_pcb(a.pcb)
    pins = build_pins(comps, texts)
    os.makedirs(a.out, exist_ok=True)
    svg = draw(comps, outline, holes, pins, os.path.basename(a.pcb), a.board_image or None)
    with open(os.path.join(a.out, "pinout.svg"), "w", encoding="utf-8") as f:
        f.write(svg)
    with open(a.check, "w", encoding="utf-8") as f:
        f.write(check_table(pins))
    for p in pins:
        print(p["ref"], p["num"], p["net"], p.get("gpio"), p["silk"], "OK" if p["silk_ok"] else "SILK MISMATCH")


if __name__ == "__main__":
    main()
