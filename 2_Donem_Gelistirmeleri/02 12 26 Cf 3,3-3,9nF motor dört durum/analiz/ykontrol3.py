import sys, glob, numpy as np
sys.stdout.reconfigure(encoding="utf-8")
K = None  # kullanilmiyor (klasor argumanla verilir)
for p in sorted(glob.glob(sys.argv[1]+r"\*.BIN")):
    d=np.fromfile(p,dtype="<u2"); d=d[:len(d)//3*3].reshape(-1,3).astype(float); med=np.median(d,axis=0); x=d-d.mean(axis=0)
    c=np.corrcoef(x.T)
    # Y'nin X ve Z'den dogrusal tahmini ne kadarini aciklar
    A=np.c_[x[:,0],x[:,2]]; coef,res,_,_=np.linalg.lstsq(A,x[:,1],rcond=None); r2=1-np.sum((x[:,1]-A@coef)**2)/np.sum(x[:,1]**2)
    print(f"{p.split(chr(92))[-2][:14]:14s} {p.split(chr(92))[-1][:26]:26s} Ymed {med[1]:5.0f} | kor X-Y {c[0,1]:+.2f} Y-Z {c[1,2]:+.2f} X-Z {c[0,2]:+.2f} | Y'nin X,Z ile aciklanan kismi R2={r2:.2f} katsayi {coef.round(2)}")
