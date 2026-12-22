"""Parse an EasyEDA Standard PCB JSON: components, pads, nets, silkscreen text."""
import json, sys, collections, re

sys.stdout.reconfigure(encoding="utf-8")

path = sys.argv[1]
mode = sys.argv[2] if len(sys.argv) > 2 else "summary"
d = json.load(open(path, encoding="utf-8"))
shapes = d["shape"]

LAYERS = {"1": "Top", "2": "Bottom", "3": "TopSilk", "4": "BotSilk", "11": "Multi", "10": "Board", "12": "Doc"}


def parse_cpara(s):
    out = {}
    parts = s.split("`")
    for i in range(0, len(parts) - 1, 2):
        out[parts[i]] = parts[i + 1]
    return out


comps = []
for s in shapes:
    if not s.startswith("LIB~"):
        continue
    subs = s.split("#@$")
    head = subs[0].split("~")
    cp = parse_cpara(head[3])
    comp = {"x": head[1], "y": head[2], "rot": head[4], "layer": head[7] if len(head) > 7 else "",
            "cpara": cp, "pads": [], "texts": []}
    for sub in subs[1:]:
        f = sub.split("~")
        if f[0] == "PAD":
            # PAD~shape~x~y~w~h~layer~net~number~holeR~points~rot~id~holeLen~slotPts~plated~locked
            comp["pads"].append({"num": f[8], "net": f[7], "layer": f[6], "w": f[4], "h": f[5],
                                 "hole": f[9], "x": f[2], "y": f[3]})
        elif f[0] == "TEXT":
            # TEXT~type(P/N/L)~x~y~strokeW~rot~mirror~layer~net~fontSize~text~path~display~id
            comp["texts"].append({"type": f[1], "layer": f[7], "text": f[10], "display": f[12] if len(f) > 12 else ""})
    comps.append(comp)


def ref(c):
    for t in c["texts"]:
        if t["type"] == "P":
            return t["text"]
    return c["cpara"].get("pre", "?")


def val(c):
    for t in c["texts"]:
        if t["type"] == "N":
            return t["text"]
    return ""


if mode == "summary":
    for c in sorted(comps, key=lambda c: ref(c)):
        cp = c["cpara"]
        silk = [t for t in c["texts"] if t["type"] == "P"]
        print(f"{ref(c):6} val={val(c)!r:24} pkg={cp.get('package','')!r} layer={LAYERS.get(c['layer'],c['layer'])} "
              f"LCSC={cp.get('Supplier Part', cp.get('supplierPart',''))!r} MPN={cp.get('Manufacturer Part','')!r} "
              f"silk_ref_shown={[t['display'] for t in silk]}")
elif mode == "cpara":
    for c in comps:
        print(ref(c), c["cpara"])
elif mode == "pads":
    for c in sorted(comps, key=lambda c: ref(c)):
        print(f"== {ref(c)} ({val(c)}) {c['cpara'].get('package','')}")
        for p in sorted(c["pads"], key=lambda p: (len(p["num"]), p["num"])):
            print(f"   pad {p['num']:>4} net={p['net']!r}")
elif mode == "nets":
    nets = collections.defaultdict(list)
    for c in comps:
        for p in c["pads"]:
            nets[p["net"]].append(f"{ref(c)}.{p['num']}")
    for n in sorted(nets):
        print(f"{n!r:28} {' '.join(sorted(nets[n]))}")
elif mode == "text":
    for s in shapes:
        if s.startswith("TEXT~"):
            f = s.split("~")
            print(LAYERS.get(f[7], f[7]), repr(f[10]))
    for c in comps:
        for t in c["texts"]:
            if t["type"] == "L" or t["layer"] in ("3", "4"):
                print(ref(c), t["type"], LAYERS.get(t["layer"], t["layer"]), repr(t["text"]), "display=", t["display"])
elif mode == "tracks":
    # min track width per net
    w = collections.defaultdict(list)
    for s in shapes:
        if s.startswith("TRACK~"):
            f = s.split("~")
            w[f[3]].append(float(f[1]) * 0.254)  # EasyEDA unit = 10 mil = 0.254 mm
    for n in sorted(w):
        print(f"{n!r:28} min={min(w[n]):.3f}mm max={max(w[n]):.3f}mm n={len(w[n])}")
