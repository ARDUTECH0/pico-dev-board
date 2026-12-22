"""Copy finished renders to docs/images/renders with a small "3D RENDER" tag in a corner.

    py -3 -I tools/render/label_renders.py [--src build/render/final] [--out docs/images/renders]

Studio and top/bottom views only; close-ups get their tag in tools/graphics/make_details.py.
Transparent top/bottom renders keep their alpha; the tag sits in the bottom-right corner.
"""
import argparse
import glob
import os

from PIL import Image, ImageDraw, ImageFont

NAMES = {
    "render_studio_hero": "hero",
    "render_studio_flat": "top_angle",
    "render_studio_low": "low_angle",
    "render_top": "top",
    "render_bottom": "bottom",
}


def font(size):
    for f in ("C:/Windows/Fonts/segoeuib.ttf", "C:/Windows/Fonts/arialbd.ttf"):
        if os.path.exists(f):
            return ImageFont.truetype(f, size)
    return ImageFont.load_default()


def tag(im, dark_bg):
    w, h = im.size
    s = max(w, h) / 3840
    f = font(int(30 * s))
    text = "3D RENDER"
    tw = f.getlength(text)
    pad_x, pad_y = 26 * s, 12 * s
    bw, bh = tw + 2 * pad_x, f.size + 2 * pad_y
    x1, y1 = w - 60 * s, h - 60 * s
    x0, y0 = x1 - bw, y1 - bh
    over = Image.new("RGBA", im.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(over)
    fill = (0, 0, 0, 120) if dark_bg else (255, 255, 255, 200)
    ink = (255, 255, 255, 230) if dark_bg else (40, 46, 56, 255)
    d.rounded_rectangle((x0, y0, x1, y1), radius=bh / 2, fill=fill, outline=ink, width=max(2, int(2.5 * s)))
    d.text((x0 + pad_x, y0 + pad_y - 3 * s), text, font=f, fill=ink)
    return Image.alpha_composite(im.convert("RGBA"), over)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--src", default="build/render/final")
    ap.add_argument("--out", default="docs/images/renders")
    a = ap.parse_args()
    os.makedirs(a.out, exist_ok=True)
    for path in sorted(glob.glob(os.path.join(a.src, "render_*.png"))):
        stem = os.path.splitext(os.path.basename(path))[0]
        if stem not in NAMES:
            continue
        im = Image.open(path)
        transparent = stem in ("render_top", "render_bottom")
        out = tag(im, dark_bg=not transparent)
        dst = os.path.join(a.out, f"pico_dev_board_{NAMES[stem]}.png")
        if transparent:
            out.save(dst, optimize=True)
        else:
            out.convert("RGB").save(dst, optimize=True)
        print("wrote", dst, out.size)


if __name__ == "__main__":
    main()
