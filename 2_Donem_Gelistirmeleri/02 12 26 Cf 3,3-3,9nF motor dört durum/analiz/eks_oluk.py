# -*- coding: utf-8 -*-
# Rotor eksantrikligi isaretleri: 2*f1 = 100 Hz elektromanyetik titresim ve yan bantlari (±Fp, ±1x),
# 1x ± Fp, rotor oluk gecisi 18x1x ve ±1x / ±100 Hz yan bantlari. X ve Z (Y motor3'te gecersiz).
import sys
from pathlib import Path
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
sys.stdout.reconfigure(encoding="utf-8")
FS = 10000; F1 = 50.0; R = 18
K = (Path(__file__).resolve().parents[1] / "kayitlar")
GRUP = {"sağlam": (K / "saglam_motor_tekrar", ("yuksuz_saglam_T", "yarimyuk_saglam_T", "tamyuk_saglam_T")),
        "eksantrik 1": (K / "arizali_motor3_rotor_eksantrik", ("yuksuz_eksantrik_", "yarimyuk_eksantrik_", "tamyuk_eksantrik_")),
        "eksantrik 2": (K / "arizali_motor3_rotor_eksantrik_tekrar", ("yuksuz_eksantrik_T", "yarimyuk_eksantrik_T", "tamyuk_eksantrik_T")),
        "rulman": (K / "arizali_motor1", ("yuksuz_arizali_", "yarimyuk_arizali_", "tamyuk_arizali_")),
        "kırık çubuk": (K / "arizali_motor2_rotor_cubugu_tekrar", ("yuksuz_rotor_T", "yarimyuk_rotor_T", "tamyuk_rotor_T"))}
YUK = ("yüksüz", "yarım yük", "tam yük")


def oku(p):
    d = np.fromfile(p, dtype="<u2"); d = d[: len(d) // 3 * 3].reshape(-1, 3).astype(float)
    return d - d.mean(axis=0)


def ince(d, nfft=2 ** 21):
    w = np.hanning(len(d))
    return np.fft.rfftfreq(nfft, 1 / FS), np.abs(np.fft.rfft(d * w[:, None], n=nfft, axis=0)) * 2 / w.sum()


def tp(f, A, f0, g=0.15):
    m = (f > f0 - g) & (f < f0 + g); return A[m].max(axis=0)


S = {}
for ad, (kl, onler) in GRUP.items():
    for yuk, on in zip(YUK, onler):
        L = []
        for p in sorted(kl.glob(on + "[0-9]_*.BIN")):
            d = oku(p); f, A = ince(d)
            m = (f > 44) & (f < 51.5); fr = f[m][np.argmax(A[m][:, [0, 2]].sum(axis=1))]
            L.append((f, A, fr, d[:, [0, 2]].std(axis=0)))
        S[(ad, yuk)] = L

def ort(ad, yuk, fn):
    return np.mean([fn(f, A, fr) for f, A, fr, _ in S[(ad, yuk)]], axis=0)

tablo = [
    ("RMS", lambda f, A, fr: None),
    ("1x", lambda f, A, fr: tp(f, A, fr)),
    ("1x−Fp", lambda f, A, fr: tp(f, A, fr - 2 * (F1 - fr))),
    ("1x+Fp", lambda f, A, fr: tp(f, A, fr + 2 * (F1 - fr))),
    ("2x", lambda f, A, fr: tp(f, A, 2 * fr)),
    ("100 Hz", lambda f, A, fr: tp(f, A, 100.0, 0.1)),
    ("100−Fp", lambda f, A, fr: tp(f, A, 100 - 2 * (F1 - fr))),
    ("100+Fp", lambda f, A, fr: tp(f, A, 100 + 2 * (F1 - fr))),
    ("100−1x", lambda f, A, fr: tp(f, A, 100 - fr)),
    ("100+1x", lambda f, A, fr: tp(f, A, 100 + fr)),
    ("200 Hz", lambda f, A, fr: tp(f, A, 200.0, 0.1)),
    ("18x", lambda f, A, fr: tp(f, A, R * fr, 0.4)),
    ("17x", lambda f, A, fr: tp(f, A, (R - 1) * fr, 0.4)),
    ("19x", lambda f, A, fr: tp(f, A, (R + 1) * fr, 0.4)),
    ("18x−100", lambda f, A, fr: tp(f, A, R * fr - 100, 0.4)),
    ("18x+100", lambda f, A, fr: tp(f, A, R * fr + 100, 0.4)),
    ("5,40x", lambda f, A, fr: tp(f, A, 5.40 * fr, 0.4)),
]
tablo = [
    ("36x", lambda f, A, fr: tp(f, A, 36 * fr, 0.5)),
    ("36x-100", lambda f, A, fr: tp(f, A, 36 * fr - 100, 0.5)),
    ("36x+100", lambda f, A, fr: tp(f, A, 36 * fr + 100, 0.5)),
    ("35x", lambda f, A, fr: tp(f, A, 35 * fr, 0.5)),
    ("37x", lambda f, A, fr: tp(f, A, 37 * fr, 0.5)),
]
for yuk in YUK:
    print(f"\n=== {yuk}  (X/Z tepe genlik, LSB); 36x = 2 * 18 cubuk")
    print(f"{'':10s}" + "".join(f"{ad:>14s}" for ad in GRUP))
    for ad_t, fn in tablo:
        satir = f"{ad_t:10s}"
        for ad in GRUP:
            v = ort(ad, yuk, fn)[[0, 2]]
            satir += f"{v[0]:>8.0f}/{v[1]:<5.0f}"
        print(satir)
    # 1-2,2 kHz arasinda X'in en buyuk tepesi
    for ad in ("eksantrik 1", "eksantrik 2", "sağlam"):
        f, A, fr, _ = S[(ad, yuk)][0]; m = (f > 1000) & (f < 2200); i = np.argmax(A[m, 0])
        print(f"   {ad}: X 1-2,2 kHz en büyük tepe {f[m][i]:.1f} Hz = {f[m][i] / fr:.2f}x, {A[m, 0][i]:.0f} LSB")