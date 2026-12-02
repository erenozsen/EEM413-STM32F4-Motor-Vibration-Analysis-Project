# -*- coding: utf-8 -*-
# 02.12 arizali motor1: (1) tahta vuruslu kayit ile normal yuksuz kayitlarin spektrum karsilastirmasi
# (2) sabah turu ile ikinci tur kayitlarinin spektral benzerligi (log-spektrum korelasyonu, bant dB farki)
import sys
from pathlib import Path
import numpy as np
from scipy.signal import welch, butter, sosfiltfilt, hilbert
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
sys.stdout.reconfigure(encoding="utf-8")
FS = 10000
K = (Path(__file__).resolve().parents[1] / "kayitlar")
SAB, TEK = K / "arizali_motor1", K / "arizali_motor1_tekrar"
OUT = TEK
EKSEN = ["X: fan kapağı, düşey", "Y: etiket, yatay", "Z: ön kapak, eksenel"]


def oku(p):
    d = np.fromfile(p, dtype="<u2"); d = d[: len(d) // 3 * 3].reshape(-1, 3).astype(float)
    return d - np.median(d, axis=0), np.median(d, axis=0)


def spek(d, nps=2 ** 13):
    f, s = welch(d, fs=FS, nperseg=nps, noverlap=nps // 2, scaling="spectrum", axis=0, detrend="constant")
    return f, np.sqrt(2 * s)


# ---------- kayit listesi ----------
liste = []
for on, ad in (("yuksuz_", "yüksüz"), ("yarimyuk_", "yarım"), ("tamyuk_", "tam")):
    for i, p in enumerate(sorted(SAB.glob(on + "arizali_[0-9]*.BIN")), 1):
        liste.append((f"S {ad} {i}", p))
for on, ad in (("yuksuz_", "yüksüz"), ("yarimyuk_", "yarım"), ("tamyuk_", "tam")):
    for i, p in enumerate(sorted(TEK.glob(on + "arizali_T[0-9]_*.BIN")), 1):
        liste.append((f"T {ad} {i}", p))
liste.append(("T yüksüz tahta", next(TEK.glob("*tahta*.BIN"))))

S = {}; YMED = {}
for ad, p in liste:
    d, med = oku(p); f, A = spek(d); S[ad] = A; YMED[ad] = med[1]
etiket = [f"{ad}{' (Y↓)' if YMED[ad] < 1800 else ''}" for ad, _ in liste]
m = (f >= 20) & (f <= 4800)
L = {ad: 20 * np.log10(S[ad][m] + 1e-3) for ad, _ in liste}

# ---------- (2) benzerlik matrisi ----------
adlar = [a for a, _ in liste]
fig, ax = plt.subplots(1, 3, figsize=(20, 7))
for k in range(3):
    M = np.array([[np.corrcoef(L[a][:, k], L[b][:, k])[0, 1] for b in adlar] for a in adlar])
    im = ax[k].imshow(M, vmin=0.6, vmax=1.0, cmap="viridis")
    ax[k].set_xticks(range(len(adlar))); ax[k].set_yticks(range(len(adlar)))
    ax[k].set_xticklabels(etiket, rotation=90, fontsize=8); ax[k].set_yticklabels(etiket, fontsize=8)
    for i in range(len(adlar)):
        for j in range(len(adlar)):
            ax[k].text(j, i, ("1" if M[i, j] >= 0.995 else f"{M[i, j]:.2f}".replace("0.", ".")), ha="center", va="center", fontsize=6,
                       color="w" if M[i, j] < 0.85 else "k")
    ax[k].axhline(5.5, color="w", lw=1.5); ax[k].axvline(5.5, color="w", lw=1.5)
    ax[k].set_title(EKSEN[k])
    # ozet
    def ort(sec_a, sec_b, ayni_yuk):
        v = []
        for i, a in enumerate(adlar):
            for j, b in enumerate(adlar):
                if j <= i or "tahta" in a or "tahta" in b: continue
                if sec_a(a) and sec_b(b) and ((a.split()[1] == b.split()[1]) == ayni_yuk):
                    v.append(M[i, j])
        return np.mean(v) if v else np.nan
    print(f"{'XYZ'[k]}: aynı tur aynı yük {ort(lambda a: True, lambda b: True, True):.3f} "
          f"(sabah içi {ort(lambda a: a[0]=='S', lambda b: b[0]=='S', True):.3f}, ikinci tur içi {ort(lambda a: a[0]=='T', lambda b: b[0]=='T', True):.3f}); "
          f"sabah↔ikinci tur aynı yük {np.mean([M[i, j] for i, a in enumerate(adlar) for j, b in enumerate(adlar) if a[0]=='S' and b[0]=='T' and 'tahta' not in b and a.split()[1]==b.split()[1]]):.3f}; "
          f"farklı yük {ort(lambda a: True, lambda b: True, False):.3f}")
fig.colorbar(im, ax=ax, shrink=0.7, label="log-spektrum korelasyonu (20–4800 Hz)")
fig.suptitle("Arızalı motor, 02.12: kayıtların spektral benzerliği (S = sabah turu, T = ikinci tur; Y↓ = Y'nin orta noktası kaymış)")
fig.savefig(OUT / "benzerlik_matrisi.png", dpi=110, bbox_inches="tight"); plt.close(fig)

# bant dB farki: sabah ortalamasi vs ikinci tur ortalamasi, ayni yuk
print("\nAynı yükte sabah ↔ ikinci tur, oktav bantlarında ortalama genlik farkı (dB, ikinci tur − sabah), X/Y/Z:")
kenar = [45, 90, 180, 355, 710, 1400, 2800, 4800]
for yuk in ("yüksüz", "yarım", "tam"):
    sa = np.mean([S[a] for a in adlar if a.startswith("S " + yuk)], axis=0)
    te = np.mean([S[a] for a in adlar if a.startswith("T " + yuk) and "tahta" not in a], axis=0)
    satir = []
    for lo, hi in zip(kenar[:-1], kenar[1:]):
        mm = (f >= lo) & (f < hi)
        r = 10 * np.log10(np.sum(te[mm] ** 2, axis=0) / np.sum(sa[mm] ** 2, axis=0))
        satir.append(f"{lo}-{hi}: " + "/".join(f"{x:+.1f}" for x in r))
    print(f"  {yuk:7s} " + " | ".join(satir))

# ---------- ust uste spektrum: sabah vs ikinci tur ----------
fig, ax = plt.subplots(3, 3, figsize=(17, 10), sharex=True, sharey=True)
for j, yuk in enumerate(("yüksüz", "yarım", "tam")):
    for k in range(3):
        for a in adlar:
            if "tahta" in a or a.split()[1] != yuk: continue
            ax[k, j].semilogy(f, S[a][:, k], lw=0.6, color="#1f77b4" if a[0] == "S" else "#d62728", alpha=0.6,
                              label=("sabah turu" if a[0] == "S" else "ikinci tur") if a.endswith(" 1") else None)
        ax[k, j].set_xlim(0, 5000); ax[k, j].set_ylim(0.1, 300); ax[k, j].grid(alpha=0.3, which="both")
        if j == 0: ax[k, j].set_ylabel(f"{EKSEN[k]}\ntepe genlik (LSB)")
    ax[0, j].set_title({"yüksüz": "yüksüz", "yarım": "yarım yük", "tam": "tam yük"}[yuk]); ax[2, j].set_xlabel("frekans (Hz)")
ax[0, 0].legend(loc="upper right")
fig.suptitle("Arızalı motor, 02.12: sabah turu ve ikinci turun spektrumları üst üste (her çizgi bir kayıt)")
fig.tight_layout(); fig.savefig(OUT / "sabah_ikinci_tur_spektrum.png", dpi=110); plt.close(fig)

# ---------- (1) tahta vurus vs normal yuksuz ----------
dt, _ = oku(next(TEK.glob("*tahta*.BIN")))
dn = [oku(p)[0] for p in sorted(TEK.glob("yuksuz_arizali_T[0-9]_*.BIN"))]
f2, At = spek(dt, 2 ** 14)
An = np.mean([spek(d, 2 ** 14)[1] for d in dn], axis=0)
fig, ax = plt.subplots(3, 2, figsize=(16, 10), gridspec_kw={"width_ratios": [1.6, 1]})
kenar3 = np.geomspace(10, 4800, 28)
print("\nTahta vuruşlu kayıt − normal yüksüz (ikinci tur T1+T2), 1/3 oktav civarı bantlarda dB, en büyük farklar:")
for k in range(3):
    ax[k, 0].semilogy(f2, An[:, k], color="gray", lw=0.8, label="yüksüz, normal (T1+T2 ort.)")
    ax[k, 0].semilogy(f2, At[:, k], color=["#1f77b4", "#d62728", "#2ca02c"][k], lw=0.7, alpha=0.8, label="yüksüz, tezgâha tahta vuruşu")
    ax[k, 0].set_xlim(0, 5000); ax[k, 0].set_ylim(0.1, 300); ax[k, 0].grid(alpha=0.3, which="both")
    ax[k, 0].set_ylabel(f"{EKSEN[k]}\ntepe genlik (LSB)"); ax[k, 0].legend(loc="upper right", fontsize=8)
    orta, fark = [], []
    for lo, hi in zip(kenar3[:-1], kenar3[1:]):
        mm = (f2 >= lo) & (f2 < hi)
        if mm.sum() < 2: continue
        orta.append(np.sqrt(lo * hi)); fark.append(10 * np.log10(np.sum(At[mm, k] ** 2) / np.sum(An[mm, k] ** 2)))
    orta, fark = np.array(orta), np.array(fark)
    ax[k, 1].bar(orta, fark, width=np.diff(np.r_[orta, orta[-1] * 1.25]) * 0.8, color=["#1f77b4", "#d62728", "#2ca02c"][k])
    ax[k, 1].set_xscale("log"); ax[k, 1].axhline(0, color="k", lw=0.7); ax[k, 1].set_ylim(-6, 16)
    ax[k, 1].set_ylabel("tahta − normal (dB)"); ax[k, 1].grid(alpha=0.3)
    sira = np.argsort(fark)[::-1][:4]
    print(f"  {'XYZ'[k]}: " + ", ".join(f"{orta[i]:.0f} Hz {fark[i]:+.1f} dB" for i in sorted(sira)) + f"  (tüm bant {10 * np.log10(np.sum(At[:, k] ** 2) / np.sum(An[:, k] ** 2)):+.1f} dB)")
ax[0, 0].set_title("Spektrum (kaydın tamamı)"); ax[0, 1].set_title("Bantlara göre fark")
ax[2, 0].set_xlabel("frekans (Hz)"); ax[2, 1].set_xlabel("frekans (Hz)")
fig.suptitle("Arızalı motor yüksüz: normal kayıt ve tezgâha tahtayla vurulan kayıt")
fig.tight_layout(); fig.savefig(OUT / "tahta_normal_spektrum.png", dpi=110); plt.close(fig)

# rulman cizgileri tahtali kayitta etkileniyor mu
sos = butter(4, (1000, 4500), btype="bandpass", fs=FS, output="sos")
def zarf(d):
    e = np.abs(hilbert(sosfiltfilt(sos, d, axis=0), axis=0))
    return welch(e, fs=FS, nperseg=2 ** 15, noverlap=2 ** 14, scaling="spectrum", axis=0, detrend="constant")
fz, Zt = zarf(dt); Zt = np.sqrt(2 * Zt)
Zn = np.mean([np.sqrt(2 * zarf(d)[1]) for d in dn], axis=0)
def tp(Z, f0): mm = (fz > f0 - 0.8) & (fz < f0 + 0.8); return Z[mm].max(axis=0)
f1 = 49.44
print("\nZarf spektrumu, normal yüksüz | tahtalı (X/Y/Z):")
for e, r in (("BPFI 5,40x", 5.40), ("2xBSF 4,74x", 4.745), ("FTF 0,40x", 0.40)):
    print(f"  {e:12s} {'/'.join(f'{x:.0f}' for x in tp(Zn, r * f1)):>12s} | {'/'.join(f'{x:.0f}' for x in tp(Zt, r * f1))}")
print("grafikler:", OUT)
