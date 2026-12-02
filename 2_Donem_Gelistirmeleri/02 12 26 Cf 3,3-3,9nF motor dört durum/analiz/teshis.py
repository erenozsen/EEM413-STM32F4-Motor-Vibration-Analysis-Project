# -*- coding: utf-8 -*-
# Bilinmeyen arizali motor3: saglam motor (2. tur) ile kor karsilastirma, X ve Z (Y gecersiz)
# Bakilan isaretler: kayma, alt harmonikler (0,5x), 1x..8x, 50/100 Hz elektriksel, bant enerjileri,
# zarf spektrumu tepeleri (rulman), 18x1x (rotor), senkron olmayan tepeler.
import sys
from pathlib import Path
import numpy as np
from scipy.signal import butter, sosfiltfilt, hilbert, welch, find_peaks
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
sys.stdout.reconfigure(encoding="utf-8")
FS = 10000; F1 = 50.0
K = (Path(__file__).resolve().parents[1] / "kayitlar")
GRUP = {"sağlam": (K / "saglam_motor_tekrar", ("yuksuz_saglam_T", "yarimyuk_saglam_T", "tamyuk_saglam_T")),
        "motor3": (K / "arizali_motor3_bilinmeyen", ("yuksuz_motor3_", "yarimyuk_motor3_", "tamyuk_motor3_")),
        "rulman": (K / "arizali_motor1", ("yuksuz_arizali_", "yarimyuk_arizali_", "tamyuk_arizali_")),
        "rotor": (K / "arizali_motor2_rotor_cubugu_tekrar", ("yuksuz_rotor_T", "yarimyuk_rotor_T", "tamyuk_rotor_T"))}
YUK = ("yüksüz", "yarım yük", "tam yük")
KAN = (0, 2)   # X, Z


def oku(p):
    d = np.fromfile(p, dtype="<u2"); d = d[: len(d) // 3 * 3].reshape(-1, 3).astype(float)
    return d - d.mean(axis=0)


def ince(d, nfft=2 ** 20):
    w = np.hanning(len(d))
    return np.fft.rfftfreq(nfft, 1 / FS), np.abs(np.fft.rfft(d * w[:, None], n=nfft, axis=0)) * 2 / w.sum()


def tp(f, A, f0, g=0.4):
    m = (f > f0 - g) & (f < f0 + g); return A[m].max(axis=0)


V = {}
for ad, (kl, onler) in GRUP.items():
    for yuk, on in zip(YUK, onler):
        L = []
        for p in sorted(kl.glob(on + "[0-9]_*.BIN")):
            d = oku(p); f, A = ince(d)
            m = (f > 44) & (f < 51.5); fr = f[m][np.argmax(A[m][:, [0, 2]].sum(axis=1))]
            L.append((d, f, A, fr))
        V[(ad, yuk)] = L

print("1x ve kayma (iki kaydın ortalaması):")
for ad in GRUP:
    print(f"  {ad:7s} " + "  ".join(f"{yuk}: {np.mean([x[3] for x in V[(ad, yuk)]]):.2f} Hz (%{100 * (F1 - np.mean([x[3] for x in V[(ad, yuk)]])) / F1:.2f})" for yuk in YUK))

print("\nRMS X/Z (LSB):")
for ad in GRUP:
    print(f"  {ad:7s} " + "  ".join(f"{yuk}: " + "/".join(f"{np.mean([x[0][:, k].std() for x in V[(ad, yuk)]]):.0f}" for k in KAN) for yuk in YUK))

print("\nHarmonikler ve elektriksel çizgiler (tepe LSB, X/Z), iki kaydın ortalaması:")
etik = [("0,5x", 0.5), ("1x", 1), ("1,5x", 1.5), ("2x", 2), ("3x", 3), ("4x", 4), ("5x", 5), ("6x", 6), ("7x", 7), ("8x", 8)]
for yuk in YUK:
    print(f"  -- {yuk}")
    for ad in GRUP:
        s = []
        for e, h in etik:
            v = np.mean([tp(f, A, h * fr, 0.3) for d, f, A, fr in V[(ad, yuk)]], axis=0)
            s.append(f"{e} {v[0]:.0f}/{v[2]:.0f}")
        for e, fe in (("50Hz", 50.0), ("100Hz", 100.0), ("200Hz", 200.0)):
            v = np.mean([tp(f, A, fe, 0.15) for d, f, A, fr in V[(ad, yuk)]], axis=0)
            s.append(f"{e} {v[0]:.0f}/{v[2]:.0f}")
        print(f"     {ad:7s} " + " | ".join(s))

print("\nBant RMS X/Z (LSB) [motor3 / sağlam oranı]:")
bant = [(5, 45), (45, 520), (520, 1000), (1000, 2000), (2000, 3000), (3000, 5000)]
for yuk in YUK:
    s = []
    for lo, hi in bant:
        r = {}
        for ad in ("sağlam", "motor3"):
            vals = []
            for d, f, A, fr in V[(ad, yuk)]:
                ff, P = welch(d, fs=FS, nperseg=8192, axis=0, scaling="spectrum")
                m = (ff >= lo) & (ff < hi); vals.append(np.sqrt(np.sum(P[m], axis=0)))
            r[ad] = np.mean(vals, axis=0)
        s.append(f"{lo}-{hi}: {r['motor3'][0]:.0f}/{r['motor3'][2]:.0f} [x{r['motor3'][0] / r['sağlam'][0]:.1f}/x{r['motor3'][2] / r['sağlam'][2]:.1f}]")
    print(f"  {yuk:9s} " + "  ".join(s))

# zarf spektrumu
sos = butter(4, (1000, 4500), btype="bandpass", fs=FS, output="sos")
print("\nZarf spektrumu (1–4,5 kHz) 5–400 Hz en büyük 6 tepe (Hz, ×1x, genlik), motor3:")
for yuk in YUK:
    P = []
    for d, f, A, fr in V[("motor3", yuk)]:
        e = np.abs(hilbert(sosfiltfilt(sos, d, axis=0), axis=0))
        fz, s = welch(e, fs=FS, nperseg=2 ** 15, noverlap=2 ** 14, scaling="spectrum", axis=0, detrend="constant"); P.append(np.sqrt(2 * s))
    Z = np.mean(P, axis=0); fr = np.mean([x[3] for x in V[("motor3", yuk)]])
    for k in KAN:
        m = (fz > 5) & (fz < 400); pk, _ = find_peaks(Z[m, k], distance=10)
        en = pk[np.argsort(Z[m, k][pk])[::-1][:6]]
        print(f"  {yuk:9s} {'XYZ'[k]}: taban {np.median(Z[m, k]):.1f} | " + ", ".join(f"{fz[m][i]:.1f} ({fz[m][i] / fr:.2f}x) {Z[m, k][i]:.0f}" for i in sorted(en)))

print("\nSenkron olmayan güçlü tepeler (5–600 Hz, motor3, sağlamda olmayan; Hz, ×1x, ×50Hz, genlik X/Z):")
for yuk in YUK:
    d, f, A, fr = V[("motor3", yuk)][0]
    _, fs_, As, frs = V[("sağlam", yuk)][0]
    for k in KAN:
        m = (f > 5) & (f < 600)
        pk, _ = find_peaks(A[m, k], distance=int(0.5 / (f[1] - f[0])))
        en = pk[np.argsort(A[m, k][pk])[::-1][:10]]
        sat = []
        for i in sorted(en):
            fx = f[m][i]; a = A[m, k][i]; a_s = tp(fs_, As, fx, 0.4)[k]
            sat.append(f"{fx:.1f} ({fx / fr:.2f}x, {fx / 50:.2f}×50) {a:.0f} [sağlam {a_s:.0f}]")
        print(f"  {yuk:9s} {'XYZ'[k]}: " + "; ".join(sat))

# grafik: 0-500 Hz spektrum, saglam vs motor3, X ve Z
fig, ax = plt.subplots(2, 3, figsize=(17, 8), sharex=True)
for j, yuk in enumerate(YUK):
    for i, k in enumerate(KAN):
        for ad, renk in (("sağlam", "#2ca02c"), ("motor3", "#9467bd")):
            d, f, A, fr = V[(ad, yuk)][0]
            m = (f > 2) & (f < 520)
            ax[i, j].semilogy(f[m], A[m, k], color=renk, lw=0.7, label=f"{ad} (1× {fr:.1f} Hz)")
        fr3 = V[("motor3", yuk)][0][3]
        for h in range(1, 11): ax[i, j].axvline(h * fr3, color="gray", ls=":", lw=0.5)
        ax[i, j].set_ylim(0.05, 300); ax[i, j].grid(alpha=0.3, which="both"); ax[i, j].legend(fontsize=7, loc="upper right")
        ax[i, j].set_ylabel(f"{'XYZ'[k]}\ngenlik (LSB)")
    ax[0, j].set_title(f"{yuk} (gri: motor3'ün 1×…10× katları)"); ax[1, j].set_xlabel("frekans (Hz)")
fig.suptitle("Motor3 (arızası bildirilmedi) ve sağlam motor: 0–520 Hz spektrum, X ve Z (Y bu motorda geçersiz)")
fig.tight_layout(); fig.savefig(K / "arizali_motor3_bilinmeyen" / "motor3_saglam_0-520Hz.png", dpi=110)
print("grafik kaydedildi")
