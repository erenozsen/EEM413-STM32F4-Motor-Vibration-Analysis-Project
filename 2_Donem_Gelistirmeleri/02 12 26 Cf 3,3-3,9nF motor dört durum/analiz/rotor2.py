# -*- coding: utf-8 -*-
# Kirik rotor cubugu analizi: kayma, 1x/2x cevresinde kutup gecis (Fp = 2*s*f1) yan bantlari,
# rotor cubugu gecis frekansi (18*fr) ve +-100/200 Hz yan bantlari. Saglam motor (2. tur) ile karsilastirma.
import sys
from pathlib import Path
import numpy as np
from scipy.signal import butter, sosfiltfilt, hilbert
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
sys.stdout.reconfigure(encoding="utf-8")
FS = 10000; F1 = 50.0; NCUBUK = 18
K = (Path(__file__).resolve().parents[1] / "kayitlar")
SAG, ROT = K / "saglam_motor_tekrar", K / "arizali_motor2_rotor_cubugu_tekrar"
OUT = ROT
EK = "XYZ"


def oku(p):
    d = np.fromfile(p, dtype="<u2"); d = d[: len(d) // 3 * 3].reshape(-1, 3).astype(float)
    y_gecerli = np.median(d[:, 1]) > 1800 and abs(np.corrcoef(d[:, 0], d[:, 1])[0, 1]) < 0.4
    return d - d.mean(axis=0), y_gecerli


def ince_spektrum(d, nfft=2 ** 21):
    w = np.hanning(len(d))
    A = np.abs(np.fft.rfft(d * w[:, None], n=nfft, axis=0)) * 2 / w.sum()
    return np.fft.rfftfreq(nfft, 1 / FS), A


def tepe(f, A, f0, g):
    m = (f > f0 - g) & (f < f0 + g); i = np.argmax(A[m], axis=0)
    return f[m][i], A[m][i, range(A.shape[1])]


def taban(f, A, f0, g=4.0, haric=0.6):
    m = (f > f0 - g) & (f < f0 + g) & (np.abs(f - f0) > haric)
    return np.median(A[m], axis=0)


sonuc = {}
for durum, kl, onekler in (("sağlam", SAG, ("yuksuz_saglam_T", "yarimyuk_saglam_T", "tamyuk_saglam_T")),
                           ("rotor", ROT, ("yuksuz_rotor_T", "yarimyuk_rotor_T", "tamyuk_rotor_T"))):
    for yuk, on in zip(("yüksüz", "yarım yük", "tam yük"), onekler):
        for p in sorted(kl.glob(on + "[0-9]_*.BIN")):
            d, yok = oku(p)
            f, A = ince_spektrum(d)
            fr, _ = tepe(f, A, 47.5, 3.5)
            fr = float(np.median(fr[[0, 2]]))        # X ve Z'nin 1x tepesi
            Fp = 2 * (F1 - fr)                        # kutup gecis frekansi = 2 * kayma frekansi
            sonuc.setdefault((durum, yuk), []).append((p.name, yok, f, A, fr, Fp))

print("Dönüş frekansı ve kayma (her kayıt):")
for (durum, yuk), L in sonuc.items():
    for ad, yok, f, A, fr, Fp in L:
        print(f"  {durum:6s} {yuk:9s} {ad[:22]:22s} fr={fr:6.2f} Hz  kayma=%{100 * (F1 - fr) / F1:4.2f}  Fp=2sf1={Fp:4.2f} Hz  Y {'geçerli' if yok else 'GEÇERSİZ'}")

print("\nYan bantlar (tepe genlik LSB, X/Y/Z; Y geçersizse '-'). 'oran' = yan bant / yerel taban:")
for yuk in ("yüksüz", "yarım yük", "tam yük"):
    for durum in ("sağlam", "rotor"):
        for ad, yok, f, A, fr, Fp in sonuc[(durum, yuk)]:
            satir = []
            for etk, merk in (("1x", fr), ("2x", 2 * fr)):
                _, a0 = tepe(f, A, merk, 0.15)
                _, al = tepe(f, A, merk - Fp, 0.15); _, au = tepe(f, A, merk + Fp, 0.15)
                tb = taban(f, A, merk, g=max(4.0, 2.5 * Fp), haric=0.3)
                txt = "/".join("-" if (k == 1 and not yok) else f"{a0[k]:.0f}:{al[k]:.1f},{au[k]:.1f}(x{max(al[k], au[k]) / tb[k]:.1f})" for k in range(3))
                satir.append(f"{etk}±Fp {txt}")
            print(f"  {yuk:9s} {durum:6s} {ad[:20]:20s} " + "  |  ".join(satir))

print("\nRotor çubuğu geçiş frekansı RBPF = 18*fr ve ±100 / ±200 Hz yan bantları (LSB, X/Y/Z):")
for yuk in ("yüksüz", "yarım yük", "tam yük"):
    for durum in ("sağlam", "rotor"):
        for ad, yok, f, A, fr, Fp in sonuc[(durum, yuk)]:
            rb = NCUBUK * fr
            vals = []
            for df in (-200, -100, 0, 100, 200):
                _, a = tepe(f, A, rb + df, 0.6)
                vals.append("/".join("-" if (k == 1 and not yok) else f"{a[k]:.0f}" for k in range(3)))
            print(f"  {yuk:9s} {durum:6s} {ad[:20]:20s} RBPF={rb:6.1f} Hz  -200:{vals[0]:>11s}  -100:{vals[1]:>11s}  0:{vals[2]:>11s}  +100:{vals[3]:>11s}  +200:{vals[4]:>11s}")

# 1x bandinin genlik modulasyonu (Fp'de vuru) - zarf
print("\n1x bandının zarfında Fp'de modülasyon (zarf tepe / ortalama, X/Y/Z):")
for yuk in ("yüksüz", "yarım yük", "tam yük"):
    for durum, kl in (("sağlam", SAG), ("rotor", ROT)):
        for ad, yok, f, A, fr, Fp in sonuc[(durum, yuk)]:
            p = next(kl.glob(ad))
            d, _ = oku(p)
            sos = butter(2, (fr - max(3, 2 * Fp), fr + max(3, 2 * Fp)), btype="bandpass", fs=FS, output="sos")
            e = np.abs(hilbert(sosfiltfilt(sos, d, axis=0), axis=0))
            E = np.abs(np.fft.rfft((e - e.mean(axis=0)) * np.hanning(len(e))[:, None], n=2 ** 20, axis=0)) * 2 / np.hanning(len(e)).sum()
            fe = np.fft.rfftfreq(2 ** 20, 1 / FS)
            _, m = tepe(fe, E, Fp, 0.2)
            print(f"  {yuk:9s} {durum:6s} {ad[:20]:20s} Fp={Fp:4.2f} Hz  modülasyon derinliği " + "/".join("-" if (k == 1 and not yok) else f"%{100 * m[k] / e[:, k].mean():.0f}" for k in range(3)))

# ---------------- grafik ----------------
fig, ax = plt.subplots(3, 3, figsize=(17, 10))
renk = {"sağlam": "#2ca02c", "rotor": "#d62728"}
for j, yuk in enumerate(("yüksüz", "yarım yük", "tam yük")):
    for k, kanal in enumerate((0, 2, 1)):
        for durum in ("sağlam", "rotor"):
            for i, (ad, yok, f, A, fr, Fp) in enumerate(sonuc[(durum, yuk)]):
                if kanal == 1 and not yok: continue
                m = (f > fr - 12) & (f < fr + 12)
                ax[k, j].semilogy(f[m] - fr, A[m, kanal], color=renk[durum], lw=0.8, alpha=0.8,
                                  label=f"{durum} (kayma %{100 * (F1 - fr) / F1:.1f})" if i == 0 else None)
                if durum == "rotor" and i == 0:
                    for s_ in (-1, 1):
                        ax[k, j].axvline(s_ * Fp, color=renk[durum], ls=":", lw=0.8)
        ax[k, j].set_xlim(-12, 12); ax[k, j].grid(alpha=0.3, which="both")
        ax[k, j].set_ylabel(f"{EK[kanal]}\ngenlik (LSB)"); ax[k, j].legend(fontsize=7, loc="upper right")
    ax[0, j].set_title(f"{yuk}: 1× çevresi (noktalı: 1× ± Fp, rotorlu motor)")
    ax[2, j].set_xlabel("frekans − 1× (Hz)")
fig.suptitle("Kırık rotor çubuğu (5/18) ve sağlam motor: dönüş frekansı çevresinde kutup geçiş yan bantları, 02.12.2026")
fig.tight_layout(); fig.savefig(OUT / "rotor_1x_yanbant.png", dpi=110); plt.close(fig)

fig, ax = plt.subplots(3, 3, figsize=(17, 10))
for j, yuk in enumerate(("yüksüz", "yarım yük", "tam yük")):
    for k, kanal in enumerate((0, 2, 1)):
        for durum in ("sağlam", "rotor"):
            for i, (ad, yok, f, A, fr, Fp) in enumerate(sonuc[(durum, yuk)]):
                if kanal == 1 and not yok: continue
                m = (f > 600) & (f < 1200)
                ax[k, j].semilogy(f[m], A[m, kanal], color=renk[durum], lw=0.6, alpha=0.7, label=durum if i == 0 else None)
                if durum == "rotor" and i == 0:
                    for df in (-200, -100, 0, 100, 200):
                        ax[k, j].axvline(NCUBUK * fr + df, color="purple", ls=":" if df else "--", lw=0.8)
        ax[k, j].grid(alpha=0.3, which="both"); ax[k, j].set_ylabel(f"{EK[kanal]}\ngenlik (LSB)"); ax[k, j].legend(fontsize=7)
    ax[0, j].set_title(f"{yuk}: 18 × 1× (kesikli) ve ±100/200 Hz (noktalı)")
    ax[2, j].set_xlabel("frekans (Hz)")
fig.suptitle("Rotor çubuğu geçiş frekansı bölgesi (600–1200 Hz)")
fig.tight_layout(); fig.savefig(OUT / "rotor_cubuk_gecis.png", dpi=110); plt.close(fig)
print("grafikler:", OUT)
