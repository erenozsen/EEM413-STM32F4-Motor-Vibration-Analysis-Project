import sys, numpy as np
from pathlib import Path
from scipy.signal import butter, sosfiltfilt, hilbert, welch
sys.stdout.reconfigure(encoding="utf-8")
FS=10000; K=(Path(__file__).resolve().parents[1] / "kayitlar")
sos=butter(4,(1000,4500),btype="bandpass",fs=FS,output="sos")
for kl,on,f1 in [("arizali_motor3_rotor_eksantrik","yuksuz_eksantrik_[0-9]",49.51),("arizali_motor3_rotor_eksantrik_tekrar","yuksuz_eksantrik_T",49.51),("arizali_motor3_rotor_eksantrik","yarimyuk_eksantrik_[0-9]",48.21),("arizali_motor3_rotor_eksantrik_tekrar","yarimyuk_eksantrik_T",48.21),("arizali_motor3_rotor_eksantrik","tamyuk_eksantrik_[0-9]",46.49),("arizali_motor3_rotor_eksantrik_tekrar","tamyuk_eksantrik_T",46.49)]:
    P=[]
    for p in sorted((K/kl).glob(on+"*.BIN")):
        d=np.fromfile(p,dtype="<u2"); d=d[:len(d)//3*3].reshape(-1,3).astype(float); d-=d.mean(axis=0)
        e=np.abs(hilbert(sosfiltfilt(sos,d,axis=0),axis=0)); fz,s=welch(e,fs=FS,nperseg=2**15,noverlap=2**14,scaling="spectrum",axis=0); P.append(np.sqrt(2*s))
    Z=np.mean(P,axis=0); m=(fz>5)&(fz<400); tb=np.median(Z[m],axis=0)
    def t(r): mm=(fz>r*f1-0.8)&(fz<r*f1+0.8); return Z[mm].max(axis=0)
    print(f"{kl[-7:]:8s} {on[:9]:9s} taban X/Z {tb[0]:.1f}/{tb[2]:.1f} | BPFI 5,40x {t(5.40)[0]:.0f}/{t(5.40)[2]:.0f}  4,40x {t(4.40)[0]:.0f}/{t(4.40)[2]:.0f}  3,40x {t(3.40)[0]:.0f}/{t(3.40)[2]:.0f}  FTF 0,40x {t(0.40)[0]:.0f}/{t(0.40)[2]:.0f}")
