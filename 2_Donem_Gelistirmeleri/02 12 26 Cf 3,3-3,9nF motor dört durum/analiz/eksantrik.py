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
for yuk in YUK:
    print(f"\n=== {yuk}  (X/Z tepe genlik, LSB)")
    print(f"{'':10s}" + "".join(f"{ad:>14s}" for ad in GRUP))
    for ad_t, fn in tablo:
        satir = f"{ad_t:10s}"
        for ad in GRUP:
            if ad_t == "RMS":
                v = np.mean([s for *_, s in S[(ad, yuk)]], axis=0)
            else:
                v = ort(ad, yuk, fn)
                v = v[[0, 2]]
            satir += f"{v[0]:>8.0f}/{v[1]:<5.0f}"
        print(satir)

# grafik: 100 Hz cevresi ve 1x cevresi (X ve Z), saglam ve eksantrik 1-2, tam yuk ve yuksuz
fig, ax = plt.subplots(2, 3, figsize=(17, 8))
renk = {"sağlam": "#2ca02c", "eksantrik 1": "#9467bd", "eksantrik 2": "#c5b0d5"}
for j, yuk in enumerate(YUK):
    for i, k in enumerate((0, 2)):
        for ad in ("sağlam", "eksantrik 1", "eksantrik 2"):
            f, A, fr, _ = S[(ad, yuk)][0]
            m = (f > 30) & (f < 130)
            ax[i, j].semilogy(f[m], A[m, k], color=renk[ad], lw=0.9, label=f"{ad} (1× {fr:.2f} Hz)")
        ax[i, j].axvline(100, color="k", ls="--", lw=0.7)
        ax[i, j].set_ylim(0.05, 100); ax[i, j].grid(alpha=0.3, which="both"); ax[i, j].legend(fontsize=7)
        ax[i, j].set_ylabel(f"{'XYZ'[k]}\ngenlik (LSB)")
    ax[0, j].set_title(f"{yuk}: 1× ve 2×f1 = 100 Hz (kesikli) çevresi"); ax[1, j].set_xlabel("frekans (Hz)")
fig.suptitle("Rotor eksantrikliği (motor3, iki tur) ve sağlam motor: 30–130 Hz")
fig.tight_layout(); fig.savefig(K / "arizali_motor3_rotor_eksantrik_tekrar" / "eksantrik_100Hz.png", dpi=110)
print("\ngrafik kaydedildi")
