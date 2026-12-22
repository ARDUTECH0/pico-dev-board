"""Draw the top side of an EasyEDA Standard PCB as SVG, like EasyEDA's photo view.

Everything comes from the PCB file: board outline (layer 10), top copper tracks and the computed
copper-pour fill (layer 1), pads, vias, holes, top silkscreen (layer 3, including the stroke-font
text paths EasyEDA stores), component body shapes (layer 99), lead shapes (layer 100) and
component markings (layer 101). Nothing is drawn by hand.

    render_top(pcb_json_path, colors) -> (svg_group_string, bbox)   # PCB units (1 unit = 10 mil)
"""
import json
import re
import math

LAYER_TOP, LAYER_SILK, LAYER_OUTLINE, LAYER_MULTI = "1", "3", "10", "11"
LAYER_BODY, LAYER_LEAD, LAYER_MARK = "99", "100", "101"

DEFAULT_COLORS = {
    "mask": "#1F6B3A",          # solder mask (green); pass the real board colour
    "mask_copper": "#2A8049",   # copper under mask
    "silk": "#F4F4F0",
    "pad": "#D9B45A",           # exposed copper / HASL or ENIG finish
    "hole": "#101418",
    "body": "#24272B",
    "lead": "#C9CDD2",
    "mark": "#8A8F96",
    "edge": "#0E2E1A",
}

# Body colours by reference prefix (package colour, not electrical meaning)
BODY_COLORS = {
    "led": "#F2F2EE",           # WS2812B-2020: white package
    "USB": "#BFC4CA",           # metal shell
    "SW": "#C3C7CC",            # metal tact switch frame
}


def _num(v):
    return float(v)


def _pts(s):
    v = [float(x) for x in s.replace(",", " ").split()]
    return list(zip(v[0::2], v[1::2]))


def _poly(points):
    return " ".join(f"{x:.3f},{y:.3f}" for x, y in points)


def _outline(shapes):
    """Chain board-outline segments (TRACK/ARC on layer 10) into one closed path."""
    segs = []
    for s in shapes:
        f = s.split("~")
        if f[0] == "TRACK" and f[2] == LAYER_OUTLINE:
            p = _pts(f[4])
            for a, b in zip(p, p[1:]):
                segs.append((a, b, f"L {b[0]:.3f} {b[1]:.3f}", f"L {a[0]:.3f} {a[1]:.3f}"))
        elif f[0] == "ARC" and f[2] == LAYER_OUTLINE:
            d = re.findall(r"[MLAZmlaz]|-?\d*\.?\d+(?:[eE]-?\d+)?", f[4])
            a = (float(d[1]), float(d[2]))
            ai = d.index("A")
            rx, ry, rot, large, sweep, ex, ey = d[ai + 1:ai + 8]
            b = (float(ex), float(ey))
            fwd = f"A {rx} {ry} {rot} {large} {sweep} {b[0]:.3f} {b[1]:.3f}"
            rev = f"A {rx} {ry} {rot} {large} {1 - int(sweep)} {a[0]:.3f} {a[1]:.3f}"
            segs.append((a, b, fwd, rev))
    if not segs:
        raise ValueError("no board outline on layer 10")
    close = lambda p, q: math.hypot(p[0] - q[0], p[1] - q[1]) < 0.05
    a, cur, fwd, _ = segs.pop(0)
    path = [f"M {a[0]:.3f} {a[1]:.3f}", fwd]
    while segs:
        for i, (p, q, f_, r_) in enumerate(segs):
            if close(p, cur):
                path.append(f_); cur = q; segs.pop(i); break
            if close(q, cur):
                path.append(r_); cur = p; segs.pop(i); break
        else:
            raise ValueError("board outline is not closed")
    return " ".join(path) + " Z"


def _pad_svg(f, c, cu=LAYER_TOP):
    shape, x, y, w, h, layer = f[1], _num(f[2]), _num(f[3]), _num(f[4]), _num(f[5]), f[6]
    if layer not in (cu, LAYER_MULTI):
        return ""
    hole_r = _num(f[9]) if f[9] else 0.0
    pts = f[10].strip()
    out = []
    if shape == "ELLIPSE":
        out.append(f'<ellipse cx="{x}" cy="{y}" rx="{w / 2}" ry="{h / 2}" fill="{c["pad"]}"/>')
    elif shape == "OVAL" and not pts:
        rot = _num(f[11]) if f[11] else 0
        r = min(w, h) / 2
        out.append(f'<rect x="{x - w / 2}" y="{y - h / 2}" width="{w}" height="{h}" rx="{r}" '
                   f'transform="rotate({rot} {x} {y})" fill="{c["pad"]}"/>')
    elif pts:
        if shape == "OVAL":
            # EasyEDA stores an OVAL outline as a path with arcs
            out.append(f'<path d="{pts}" fill="{c["pad"]}"/>')
        else:
            out.append(f'<polygon points="{_poly(_pts(pts))}" fill="{c["pad"]}"/>')
    else:
        out.append(f'<rect x="{x - w / 2}" y="{y - h / 2}" width="{w}" height="{h}" fill="{c["pad"]}"/>')
    if hole_r > 0:
        out.append(f'<circle cx="{x}" cy="{y}" r="{hole_r}" fill="{c["hole"]}"/>')
    return "".join(out)


def _body_color(ref, comp_head):
    if ref.isdigit():                      # LEDs are designated "1".."4" on this board
        return BODY_COLORS["led"]
    for k, v in BODY_COLORS.items():
        if ref.startswith(k):
            return v
    return None


def render_top(path, colors=None, side="top", bodies=True):
    """side: "top" or "bottom" (drawn in PCB coordinates, i.e. as seen through the board from the top).
    bodies=False leaves out component bodies/leads/markings (for 3D texturing)."""
    c = dict(DEFAULT_COLORS, **(colors or {}))
    LAYER_CU, LAYER_SK = ("1", "3") if side == "top" else ("2", "4")
    FP_SIDE = "1" if side == "top" else "2"
    d = json.load(open(path, encoding="utf-8"))
    shapes = d["shape"]

    L = {k: [] for k in ("copper", "pads", "vias", "holes", "silk", "body", "lead", "mark")}

    def silk_track(f):
        L["silk"].append(f'<polyline points="{_poly(_pts(f[4]))}" fill="none" stroke="{c["silk"]}" '
                         f'stroke-width="{f[1]}" stroke-linecap="round" stroke-linejoin="round"/>')

    def handle(f, ref=None, body_fill=None):
        t = f[0]
        if t == "TRACK":
            if f[2] == LAYER_CU:
                L["copper"].append(f'<polyline points="{_poly(_pts(f[4]))}" fill="none" stroke="{c["mask_copper"]}" '
                                   f'stroke-width="{f[1]}" stroke-linecap="round" stroke-linejoin="round"/>')
            elif f[2] == LAYER_SK:
                silk_track(f)
        elif t == "ARC" and f[2] == LAYER_SK:
            L["silk"].append(f'<path d="{f[4]}" fill="none" stroke="{c["silk"]}" stroke-width="{f[1]}" '
                             f'stroke-linecap="round"/>')
        elif t == "CIRCLE":
            layer = f[5]
            if layer == LAYER_SK:
                L["silk"].append(f'<circle cx="{f[1]}" cy="{f[2]}" r="{f[3]}" fill="none" stroke="{c["silk"]}" '
                                 f'stroke-width="{f[4]}"/>')
            elif layer == LAYER_MARK:
                L["mark"].append(f'<circle cx="{f[1]}" cy="{f[2]}" r="{f[3]}" fill="{c["mark"]}"/>')
        elif t == "TEXT":
            if f[7] == LAYER_SK and f[11] and f[12] != "none":
                L["silk"].append(f'<path d="{f[11]}" fill="none" stroke="{c["silk"]}" stroke-width="{f[4]}" '
                                 f'stroke-linecap="round" stroke-linejoin="round"/>')
        elif t == "SOLIDREGION":
            layer, dpath, kind = f[1], f[3], f[4]
            if kind == "cutout":
                return
            if layer == LAYER_CU:
                L["copper"].append(f'<path d="{dpath}" fill="{c["mask_copper"]}"/>')
            elif layer == LAYER_SK:
                L["silk"].append(f'<path d="{dpath}" fill="{c["silk"]}"/>')
            elif layer == LAYER_BODY:
                L["body"].append(f'<path d="{dpath}" fill="{body_fill or c["body"]}" stroke="#000" '
                                 f'stroke-opacity="0.35" stroke-width="0.25"/>')
            elif layer == LAYER_LEAD:
                L["lead"].append(f'<path d="{dpath}" fill="{c["lead"]}"/>')
        elif t == "PAD":
            L["pads"].append(_pad_svg(f, c, LAYER_CU))
        elif t == "VIA":
            x, y, dia, hr = _num(f[1]), _num(f[2]), _num(f[3]), _num(f[5])
            L["vias"].append(f'<circle cx="{x}" cy="{y}" r="{dia / 2}" fill="{c["pad"]}"/>'
                             f'<circle cx="{x}" cy="{y}" r="{hr}" fill="{c["hole"]}"/>')
        elif t == "HOLE":
            L["holes"].append(f'<circle cx="{f[1]}" cy="{f[2]}" r="{f[3]}" fill="{c["hole"]}"/>')
        elif t == "COPPERAREA" and f[2] == LAYER_CU:
            try:
                fills = json.loads(f[10]) if f[10].startswith("[") else []
            except ValueError:
                fills = []
            for poly in fills:
                dd = " ".join(poly) if isinstance(poly, list) else poly
                L["copper"].append(f'<path d="{dd}" fill="{c["mask_copper"]}" fill-rule="evenodd"/>')

    for s in shapes:
        t = s.split("~", 1)[0]
        if t == "LIB":
            subs = s.split("#@$")
            head = subs[0].split("~")
            if head[7] != FP_SIDE:
                # footprint on the other side: only its through-hole pads show on this side
                for x in subs[1:]:
                    if x.startswith("PAD~"):
                        handle(x.split("~"))
                continue
            ref = next((x.split("~")[10] for x in subs[1:] if x.startswith("TEXT~P")), "")
            fill = _body_color(ref, head)
            for x in subs[1:]:
                handle(x.split("~"), ref, fill)
        else:
            handle(s.split("~"))

    outline = _outline(shapes)
    clip = '<clipPath id="board-clip"><path d="{}"/></clipPath>'.format(outline)
    g = [
        f"<defs>{clip}</defs>",
        f'<path d="{outline}" fill="{c["mask"]}"/>',
        '<g clip-path="url(#board-clip)">',
        *L["copper"], *L["pads"], *L["vias"], *L["silk"],
        *((L["body"] + L["lead"] + L["mark"]) if bodies else []),
        "</g>",
        *L["holes"],
        f'<path d="{outline}" fill="none" stroke="{c["edge"]}" stroke-width="1.2"/>',
    ]
    return "\n".join(g), outline
