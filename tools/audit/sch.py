import json,sys,collections
sys.stdout.reconfigure(encoding="utf-8")
for p in sys.argv[1:]:
    d=json.load(open(p,encoding="utf-8"))
    print("=====",p.split("/")[-1])
    for s in d["shape"]:
        t=s.split("~",1)[0]
        if t=="LIB":
            subs=s.split("#@$"); h=subs[0].split("~")
            cp=dict(zip(h[3].split("`")[0::2],h[3].split("`")[1::2]))
            texts=[x.split("~") for x in subs[1:] if x.startswith("T~")]
            ref=[x[12] for x in texts if x[1]=="P"]; val=[x[12] for x in texts if x[1]=="N"]
            print(f"  {cp.get('pre','')!s:6} ref={ref} val={val} pkg={cp.get('package','')} LCSC={cp.get('BOM_Supplier Part',cp.get('Supplier Part',''))} MPN={cp.get('BOM_Manufacturer Part','')}")
        elif t=="F":
            f=s.split("^^")
            print("  FLAG", s[:160].replace("\n"," "))
        elif t in ("O","J","T","R"):
            print("  ",t, s[:160])
