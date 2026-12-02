# -*- coding: utf-8 -*-
# Arizali motor1: sabah (Cf 2 nF, filtre ~2,6 nF) ile tekrar (Cf 3,46/3,27/3,88 nF, filtre 2 nF) karsilastirmasi
import sys
from pathlib import Path
import numpy as np
from scipy.signal import welch, butter, sosfiltfilt, hilbert
sys.stdout.reconfigure(encoding="utf-8")
FS = 10000; NPS = 2 ** 15
ESKI = (Path(__file__).resolve().parents[1] / "kayitlar" / "arizali_motor1")
YENI = (Path(__file__).resolve().parents[1] / "kayitlar" / "arizali_motor1_tekrar")
CF_ESKI = np.array([3.46, 3.27, 3.88]); CF_YENI = np.array([3.46, 3.27, 3.88])
beklenen = CF_ESKI / CF_YENI   # orta bant (100 Hz - 1 kHz) beklenen oran
sos = butter(4, (1000, 4500), btype="bandpass", fs=FS, output="sos")


def oku(p):
    d = np.fromfile(p, dtype="<u2"); d = d[: len(d) // 3 * 3].reshape(-1, 3).astype(float)
    return d - np.median(d, axis=0)


def spek(ds, zarf=False):
    P = []
    for d in ds:
        x = np.abs(hilbert(sosfiltfilt(sos, d, axis=0), axis=0)) if zarf else d
        f, s = welch(x, fs=FS, nperseg=NPS, noverlap=NPS // 2, scaling="spectrum", axis=0, detrend="constant"); P.append(s)
    return f, np.sqrt(2 * np.mean(P, axis=0))


def tepe(f, A, f0, g=0.8):
    m = (f > f0 - g) & (f < f0 + g); return A[m].max(axis=0)


print("Beklenen orta bant orani (Cf'den) X/Y/Z:", "/".join(f"{x:.2f}" for x in beklenen))
for ad, on in (("yüksüz", "yuksuz_"), ("yarım yük", "yarimyuk_"), ("tam yük", "tamyuk_")):
    de = [oku(p) for p in sorted(ESKI.glob(on + "arizali_*[0-9]_XY*.BIN"))]; dy = [oku(p) for p in sorted(YENI.glob(on + "arizali_*[0-9]_XY*.BIN"))]
    fe, Ae = spek(de); fy, Ay = spek(dy)
    m = (fe > 40) & (fe < 52); f1e = fe[m][np.argmax(Ae[m, 0])]; f1y = fy[m][np.argmax(Ay[m, 0])]
    print(f"\n== {ad}: 1x sabah {f1e:.2f} Hz, tekrar {f1y:.2f} Hz")
    print("  RMS X/Y/Z  sabah:", "/".join(f"{np.mean([d.std(axis=0) for d in de], axis=0)[k]:.0f}" for k in range(3)),
          " tekrar:", "/".join(f"{np.mean([d.std(axis=0) for d in dy], axis=0)[k]:.0f}" for k in range(3)))
    for h in (1, 2, 4):
        a, b = tepe(fe, Ae, h * f1e), tepe(fy, Ay, h * f1y)
        print(f"  {h}x  sabah {'/'.join(f'{x:.0f}' for x in a):>14s}  tekrar {'/'.join(f'{x:.0f}' for x in b):>14s}  oran {'/'.join(f'{y / x:.2f}' for x, y in zip(a, b))}")
    for lo, hi in ((45, 520), (520, 1000), (1000, 2000), (2000, 3000), (3000, 5000)):
        me = (fe >= lo) & (fe < hi)
        a = np.sqrt(np.sum(Ae[me] ** 2, axis=0) / 2); b = np.sqrt(np.sum(Ay[me] ** 2, axis=0) / 2)
        print(f"  {lo:4d}-{hi:4d} Hz  oran X/Y/Z {'/'.join(f'{y / x:.2f}' for x, y in zip(a, b))}   (tekrar: {'/'.join(f'{x:.0f}' for x in b)})")
    fze, Ze = spek(de, True); fzy, Zy = spek(dy, True)
    taban = np.median(Zy[(fzy > 5) & (fzy < 400)], axis=0)
    for etiket, r in (("BPFI 5,40x", 5.40), ("FTF 0,40x", 0.40), ("2xBSF 4,74x", 4.745)):
        a, b = tepe(fze, Ze, r * f1e), tepe(fzy, Zy, r * f1y)
        print(f"  zarf {etiket:12s} sabah {'/'.join(f'{x:.0f}' for x in a):>12s}  tekrar {'/'.join(f'{x:.0f}' for x in b):>12s}  (tekrar taban {'/'.join(f'{x:.1f}' for x in taban)})")
