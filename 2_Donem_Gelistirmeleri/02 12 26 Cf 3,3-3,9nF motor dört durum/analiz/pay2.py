import sys, glob, numpy as np
sys.stdout.reconfigure(encoding="utf-8")
m=sys.argv[1]
for p in sorted(glob.glob(m+r"\*.BIN")):
    d=np.fromfile(p,dtype="<u2"); d=d[:len(d)//3*3].reshape(-1,3).astype(float); med=np.median(d,axis=0)
    dev=np.abs(d-med); pay=[min(med[k]-20, 4095-med[k]) for k in range(3)]
    print(f"{p.split(chr(92))[-1]:40s} min {d.min(axis=0).astype(int)} max {d.max(axis=0).astype(int)} | en buyuk sapma {dev.max(axis=0).astype(int)} | %99,9 sapma {np.percentile(dev,99.9,axis=0).astype(int)} | pay kullanimi % {np.round(100*dev.max(axis=0)/pay).astype(int)}")

