"""Make the PCB surface textures and the part list used by build_board.py (Blender).

    py -3 -I tools/render/make_textures.py <PCB.json> [--out build/render] [--ppmm 80] [--mask green]

Outputs, all in PCB coordinates (x right, y down, origin = board bounding-box corner):
  top_color.png / bottom_color.png   solder mask, copper under mask, pads, silkscreen
  top_metal.png / bottom_metal.png   white where copper is exposed (pads, vias)
  top_silk.png  / bottom_silk.png    white where silkscreen ink is
  board.json                         outline (mm), holes, parts with 3D outline boxes and heights
"""
import argparse
import json
import math
import os
import re
import sys

import fitz  # PyMuPDF renders SVG

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "pinout"))
import pcb_render  # noqa: E402

sys.stdout.reconfigure(encoding="utf-8")
U = 0.254  # mm per EasyEDA unit

MASKS = {  # (mask, copper under mask, edge)
    "green": ("#1D5E34", "#2C7A45", "#0E2E1A"),
    "blue": ("#1B3F73", "#285593", "#0D2140"),
    "black": ("#15171A", "#24272B", "#000000"),
    "red": ("#8E1F1F", "#A83232", "#4A0E0E"),
    "white": ("#E9EAE6", "#F4F4F0", "#B9BAB5"),
    "purple": ("#4B2A73", "#5E3A8C", "#24143A"),
}
FINISH = {"hasl": "#CFCFCA", "enig": "#D9B45A"}


def board_bbox(shapes):
    xs, ys = [], []
    for s in shapes:
        f = s.split("~")
        if f[0] == "TRACK" and f[2] == "10":
            v = list(map(float, f[4].split()))
            xs += v[0::2]; ys += v[1::2]
        elif f[0] == "ARC" and f[2] == "10":
            nums = re.findall(r"-?\d+\.?\d*", f[4])
            xs += [float(nums[0]), float(nums[-2])]; ys += [float(nums[1]), float(nums[-1])]
    return min(xs), min(ys), max(xs), max(ys)


def outline_points(path_d, steps=12):
    """Board outline path (M/L/A) -> polygon in PCB units, arcs flattened."""
    toks = re.findall(r"[MLAZ]|-?\d*\.?\d+(?:[eE]-?\d+)?", path_d)
    pts, i, cmd, cur = [], 0, None, None
    while i < len(toks):
        t = toks[i]
        if t in ("M", "L", "A", "Z"):
            cmd = t; i += 1
            continue
        if cmd in ("M", "L"):
            cur = (float(toks[i]), float(toks[i + 1])); pts.append(cur); i += 2
        elif cmd == "A":
            rx, ry, rot, large, sweep, ex, ey = toks[i:i + 7]; i += 7
            end = (float(ex), float(ey))
            pts += arc_points(cur, end, float(rx), int(large), int(sweep), steps)
            cur = end
        else:
            i += 1
    return pts


def arc_points(p0, p1, r, large, sweep, steps):
    (x0, y0), (x1, y1) = p0, p1
    dx, dy = (x1 - x0) / 2, (y1 - y0) / 2
    d2 = dx * dx + dy * dy
    r = max(r, math.sqrt(d2))
    h = math.sqrt(max(r * r - d2, 0))
    mx, my = (x0 + x1) / 2, (y0 + y1) / 2
    n = math.sqrt(d2) or 1
    sgn = 1 if large != sweep else -1
    cx, cy = mx - sgn * h * dy / n, my + sgn * h * dx / n
    a0, a1 = math.atan2(y0 - cy, x0 - cx), math.atan2(y1 - cy, x1 - cx)
    da = a1 - a0
    if sweep and da < 0: da += 2 * math.pi
    if not sweep and da > 0: da -= 2 * math.pi
    return [(cx + r * math.cos(a0 + da * k / steps), cy + r * math.sin(a0 + da * k / steps))
            for k in range(1, steps + 1)]


def part_list(shapes, ox, oy):
    parts = []
    for s in shapes:
        if not s.startswith("LIB"):
            continue
        subs = s.split("#@$")
        head = subs[0].split("~")
        ref = next((x.split("~")[10] for x in subs[1:] if x.startswith("TEXT~P")), "?")
        attrs = dict(zip(head[3].split("`")[0::2], head[3].split("`")[1::2]))
        node = next((x for x in subs[1:] if x.startswith("SVGNODE~")), None)
        if not node:
            continue
        j = json.loads(node.split("~", 1)[1])
        pts = []
        for k in j["childNodes"]:
            v = list(map(float, k["attrs"].get("points", "").split()))
            pts += list(zip(v[0::2], v[1::2]))
        xs = [(x - ox) * U for x, _ in pts]; ys = [(y - oy) * U for _, y in pts]
        pads = []
        for x in subs[1:]:
            f = x.split("~")
            if f[0] == "PAD":
                pads.append({"num": f[8], "x": (float(f[2]) - ox) * U, "y": (float(f[3]) - oy) * U,
                             "w": float(f[4]) * U, "h": float(f[5]) * U, "layer": f[6],
                             "hole_r": float(f[9]) * U if f[9] else 0.0})
        parts.append({
            "ref": ref, "side": "top" if head[7] == "1" else "bottom",
            "package": attrs.get("package", ""), "model": j["attrs"].get("title", ""),
            "rotation": float(j["attrs"].get("c_rotation", "0,0,0").split(",")[2]),
            "bbox_mm": [min(xs), min(ys), max(xs), max(ys)],
            "uuid": j["attrs"].get("uuid", ""),
            "outline_pts_mm": [[round(x, 4), round(y, 4)] for x, y in zip(xs, ys)][::max(1, len(xs) // 400)],
            "z_mm": float(j["attrs"].get("z", 0)) * U,
            "pads": pads,
        })
    return parts


def svg_doc(group, x0, y0, x1, y1, ppmm, bg):
    w, h = (x1 - x0) * U * ppmm, (y1 - y0) * U * ppmm
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{w:.0f}" height="{h:.0f}" '
            f'viewBox="{x0} {y0} {x1 - x0} {y1 - y0}"><rect x="{x0}" y="{y0}" width="{x1 - x0}" '
            f'height="{y1 - y0}" fill="{bg}"/>{group}</svg>')


def raster(svg, out):
    doc = fitz.open(stream=svg.encode("utf-8"), filetype="svg")
    pix = doc[0].get_pixmap(alpha=False)
    pix.save(out)
    return pix.width, pix.height


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("pcb")
    ap.add_argument("--out", default="build/render")
    ap.add_argument("--ppmm", type=float, default=80)
    ap.add_argument("--mask", default="green", choices=sorted(MASKS))
    ap.add_argument("--finish", default="hasl", choices=sorted(FINISH))
    a = ap.parse_args()
    os.makedirs(a.out, exist_ok=True)
    d = json.load(open(a.pcb, encoding="utf-8"))
    x0, y0, x1, y1 = board_bbox(d["shape"])
    mask, under, edge = MASKS[a.mask]
    silk = "#202020" if a.mask == "white" else "#F4F4F0"
    color = {"mask": mask, "mask_copper": under, "edge": mask, "pad": FINISH[a.finish], "silk": silk,
             "hole": "#000000"}
    metal = {"mask": "#000", "mask_copper": "#000", "edge": "#000", "pad": "#fff", "silk": "#000", "hole": "#000"}
    silkm = {"mask": "#000", "mask_copper": "#000", "edge": "#000", "pad": "#000", "silk": "#fff", "hole": "#000"}
    for side in ("top", "bottom"):
        for name, cols, bg in (("color", color, "#000"), ("metal", metal, "#000"), ("silk", silkm, "#000")):
            g, outline = pcb_render.render_top(a.pcb, cols, side=side, bodies=False)
            w, h = raster(svg_doc(g, x0, y0, x1, y1, a.ppmm, bg), os.path.join(a.out, f"{side}_{name}.png"))
            print(f"{side}_{name}.png {w}x{h}")
    poly = [((x - x0) * U, (y - y0) * U) for x, y in outline_points(outline)]
    holes = []
    for s in d["shape"]:
        f = s.split("~")
        if f[0] == "HOLE":
            holes.append({"x": (float(f[1]) - x0) * U, "y": (float(f[2]) - y0) * U, "r": float(f[3]) * U})
    info = {
        "source": os.path.basename(a.pcb),
        "size_mm": [(x1 - x0) * U, (y1 - y0) * U],
        "thickness_mm": 1.6, "thickness_note": "not stored in the PCB file; 1.6 mm assumed (TODO: confirm with fab order)",
        "mask": a.mask, "finish": a.finish,
        "outline_mm": poly, "holes_mm": holes,
        "parts": part_list(d["shape"], x0, y0),
    }
    json.dump(info, open(os.path.join(a.out, "board.json"), "w", encoding="utf-8"), indent=1)
    print("board", info["size_mm"], "outline pts", len(poly), "parts", len(info["parts"]))


if __name__ == "__main__":
    main()
