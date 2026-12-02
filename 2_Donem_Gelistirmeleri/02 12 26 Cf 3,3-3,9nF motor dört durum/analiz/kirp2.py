import sys, glob, numpy as np
sys.stdout.reconfigure(encoding="utf-8")
FS=10000
for p in sorted(glob.glob(sys.argv[1]+r"\*.BIN")):
    d=np.fromfile(p,dtype="<u2"); d=d[:len(d)//3*3].reshape(-1,3).astype(float); med=np.median(d,axis=0)
    ust=(d>=4095).sum(axis=0); alt=(d<=25).sum(axis=0)
    print(f"{p.split(chr(92))[-1][:22]:22s} medyan {med.astype(int)} std {d.std(axis=0).astype(int)} | ust raya {ust} alt (op-amp) {alt} | oran % {np.round(100*(ust+alt)/len(d),2)}")
    # Z kirpilan orneklerin zaman dagilimi: kac ayri olay, araliklari
    z=np.where(d[:,2]>=4095)[0]
    if len(z):
        olay=z[np.r_[True,np.diff(z)>20]]
        ara=np.diff(olay)/FS
        print(f"     Z kirpilma olaylari: {len(olay)}, ortalama aralik {ara.mean()*1000 if len(ara) else 0:.1f} ms, medyan aralik {np.median(ara)*1000 if len(ara) else 0:.1f} ms")
