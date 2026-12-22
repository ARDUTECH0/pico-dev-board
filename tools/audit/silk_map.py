"""Map top-level silkscreen labels to nearest header pad; list orphan tracks, copper areas, holes, outline."""
import json, sys, math
sys.stdout.reconfigure(encoding="utf-8")
d = json.load(open(sys.argv[1], encoding="utf-8"))
sh = d["shape"]

pads = []  # (ref, num, net, x, y)
for s in sh:
    if not s.startswith("LIB~"):
        continue
    subs = s.split("#@$")
    ref = "?"
    for sub in subs[1:]:
        f = sub.split("~")
        if f[0] == "TEXT" and f[1] == "P":
            ref = f[10]
    for sub in subs[1:]:
        f = sub.split("~")
        if f[0] == "PAD":
            pads.append((ref, f[8], f[7], float(f[2]), float(f[3])))

hdr = [p for p in pads if p[0] in ("H1", "H2")]
print("Header pads (x,y in 10-mil units):")
for p in sorted(hdr, key=lambda p: (p[0], int(p[1]))):
    print(f"  {p[0]}.{p[1]:>2} {p[2]:14} ({p[3]:.1f},{p[4]:.1f})")

print("\nSilk labels -> nearest pad (any component):")
for s in sh:
    if s.startswith("TEXT~"):
        f = s.split("~")
        x, y = float(f[2]), float(f[3])
        best = min(pads, key=lambda p: math.hypot(p[3] - x, p[4] - y))
        bh = min(hdr, key=lambda p: math.hypot(p[3] - x, p[4] - y))
        dist = math.hypot(bh[3] - x, bh[4] - y)
        print(f"  {f[10]!r:12} layer={f[7]} at ({x:.1f},{y:.1f}) rot={f[5]} -> nearest header {bh[0]}.{bh[1]} ({bh[2]}) d={dist*0.254:.2f}mm; nearest pad {best[0]}.{best[1]} ({best[2]})")

print("\nTracks on board-outline layer 10 / orphan nets:")
xs, ys = [], []
for s in sh:
    if s.startswith("TRACK~"):
        f = s.split("~")
        if f[2] == "10":
            pts = list(map(float, f[4].split()))
            xs += pts[0::2]; ys += pts[1::2]
        if f[3] in ("", "S$13028", "S$20336"):
            print("  ", f[1], "layer", f[2], "net", repr(f[3]), f[4])
if xs:
    print(f"  outline bbox: {(max(xs)-min(xs))*0.254:.2f} x {(max(ys)-min(ys))*0.254:.2f} mm")

for s in sh:
    t = s.split("~")[0]
    if t in ("COPPERAREA", "HOLE", "DIMENSION", "SVGNODE"):
        print("\n", t, s[:400])
    if t == "VIA":
        pass
vias = [s.split("~") for s in sh if s.startswith("VIA~")]
import collections
print("\nVIA diameters/drill:", collections.Counter((v[3], v[5]) for v in vias))
print("VIA nets:", collections.Counter(v[4] for v in vias))
