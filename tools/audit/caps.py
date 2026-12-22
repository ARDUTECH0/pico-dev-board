import json,sys,math
sys.stdout.reconfigure(encoding="utf-8")
d=json.load(open(sys.argv[1],encoding="utf-8"))
pads={}
lay={}
for s in d["shape"]:
    if not s.startswith("LIB~"): continue
    subs=s.split("#@$"); h=subs[0].split("~")
    ref=[x.split("~")[10] for x in subs[1:] if x.startswith("TEXT~P")][0]
    lay[ref]={"1":"Top","2":"Bottom"}.get(h[7],h[7])
    for x in subs[1:]:
        f=x.split("~")
        if f[0]=="PAD": pads.setdefault(ref,[]).append((f[8],f[7],float(f[2]),float(f[3])))
targets={"U1":None,"U2":None,"U3":None,"U5":None,"1":None,"2":None,"3":None,"4":None}
for c in sorted(r for r in pads if r.startswith("C")):
    p2=[p for p in pads[c] if p[1]!="GND"][0]
    best=[]
    for t in targets:
        for p in pads[t]:
            if p[1]==p2[1]:
                best.append((math.hypot(p[2]-p2[2],p[3]-p2[3])*0.254,f"{t}.{p[0]}"))
    best.sort()
    print(f"{c} ({lay[c]}) net={p2[1]:7} nearest same-net IC pad: {best[0][1] if best else '-'} {best[0][0]:.1f} mm" if best else f"{c} net={p2[1]} no IC pad on net")
