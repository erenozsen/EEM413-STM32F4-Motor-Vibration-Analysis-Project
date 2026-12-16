# -*- coding: utf-8 -*-
# Y kanali (yatay) analize katilirsa ne olur? (16.12.2026; danisman: Y en onemli titresim ekseni)
# A) Y'nin gecerli oldugu 23 kayitta X / Y / Z'nin tek tek ve birlikte ayirt ediciligi (ayni kayitlar, ayni yontem)
# B) Bozuk Y de katilirsa: siniflandirici kopuk kabloyu mu ogreniyor?
# C) Bozuk Y kurtarilabilir mi? (X'in kopyasini cikarinca kalan, gercek Y'ye benziyor mu?)
# D) Kirik cubuk: 1x +- Fp yan bantlari, uc eksende (Fp = 2*(50 - fr), 2 kutup)
import sys
import numpy as np
from scipy.signal import welch, csd, butter, sosfiltfilt, hilbert
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import balanced_accuracy_score, roc_auc_score
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from ortak import *
sys.stdout.reconfigure(encoding="utf-8")

PEN, KAY = 2 * FS, FS
AD = "XYZ"
SINIF = list(DURUM)
KENAR = np.arange(0, 5001, 100)
SOS = butter(4, (1000, 4500), btype="bandpass", fs=FS, output="sos")
CIZ = ["zarf BPFI", "zarf 2×BSF", "zarf FTF", "17×", "18×", "36×"]
KATZ = {"zarf BPFI": 5.386, "zarf 2×BSF": 4.76, "zarf FTF": 0.40}


def tepe(f, A, f0, g):
    return A[np.abs(f - f0) <= g].max()


def psd_sekil(x):
    f, P = welch(x - x.mean(), fs=FS, nperseg=2048)
    b = np.array([10 * np.log10(P[(f >= lo) & (f < hi)].mean() + 1e-12) for lo, hi in zip(KENAR[:-1], KENAR[1:])])
    return b - b.mean()


def gosterge(x, e, fr, nfft=2 ** 17):
    """Oranlar (dB): zarf cizgisi / zarf ortalamasi, dogrudan cizgi / RMS. Kazanctan bagimsiz."""
    f, A = genlik_spektrumu(x - x.mean(), nfft); fe, Ae = genlik_spektrumu(e - e.mean(), nfft)
    r = {a: 20 * np.log10(tepe(fe, Ae, k * fr, max(0.007 * k * fr, 0.4)) / e.mean()) for a, k in KATZ.items()}
    for k in (17, 18, 36):
        r[f"{k}×"] = 20 * np.log10(tepe(f, A, k * fr, max(0.004 * k * fr, 1.0)) / x.std())
    return np.array([r[a] for a in CIZ])


kayit, pen = [], []
for i, (durum, yuk, tur, p) in enumerate(kayitlar()):
    d, gec = oku(p)
    E = np.abs(hilbert(sosfiltfilt(SOS, d, axis=0), axis=0))
    fr = bir_x(d)
    kayit.append(dict(durum=durum, yuk=yuk, tur=tur, gec=bool(gec), fr=fr, rms=d.std(axis=0), d=d,
                      kor=np.corrcoef(d[:, 0], d[:, 1])[0, 1]))
    for b in range(0, len(d) - PEN + 1, KAY):
        w, e = d[b:b + PEN], E[b:b + PEN]
        pen.append(dict(i=i, psd=[psd_sekil(w[:, k]) for k in range(3)], g=[gosterge(w[:, k], e[:, k], fr) for k in range(3)],
                        kor=np.corrcoef(w[:, 0], w[:, 1])[0, 1]))
i_ = np.array([r["i"] for r in pen])
al = lambda a: np.array([kayit[j][a] for j in i_])
y, yuk, tur, gec = np.array([SINIF.index(s) for s in al("durum")]), al("yuk"), al("tur"), al("gec")
PSD = np.array([r["psd"] for r in pen]); G = np.array([r["g"] for r in pen]); KOR = np.array([r["kor"] for r in pen])

print("Y geçerli kayıt sayısı:", {s: sum(k["gec"] for k in kayit if k["durum"] == s) for s in SINIF}, "/", {s: sum(k["durum"] == s for k in kayit) for s in SINIF})

# ---------------- A: gecerli kayitlar, ayni yukte saglama karsi ----------------
print("\n=== A1. RMS (LSB), yalnız Y'si geçerli kayıtlar; yük başına ortalama ve sağlama oran ===")
for yk in YUK.values():
    ref = np.mean([k["rms"] for k in kayit if k["gec"] and k["durum"] == "sağlam" and k["yuk"] == yk], axis=0)
    print(f"  {yk:9s} sağlam X/Y/Z " + "/".join(f"{v:.0f}" for v in ref), end="")
    for s in SINIF[1:3]:
        v = [k["rms"] for k in kayit if k["gec"] and k["durum"] == s and k["yuk"] == yk]
        print(f" | {s} (n={len(v)}) " + "/".join(f"{a:.0f}" for a in np.mean(v, axis=0)) + " → kat " + "/".join(f"{a:.1f}" for a in np.mean(v, axis=0) / ref), end="")
    print()

print("\n=== A2. Tek göstergenin ayırt ediciliği: aynı yükte AUC (sağlam ↔ arıza, 3 yükün ortalaması) ve medyan fark (dB) ===")
auc = {}
for s, gos in ((1, ["zarf BPFI", "zarf 2×BSF", "zarf FTF"]), (2, ["17×", "18×"])):
    for g in gos:
        j = CIZ.index(g); h = []
        for k in range(3):
            a, f = [], []
            for yk in YUK.values():
                m0, m1 = gec & (yuk == yk) & (y == 0), gec & (yuk == yk) & (y == s)
                a.append(roc_auc_score(np.r_[np.zeros(m0.sum()), np.ones(m1.sum())], np.r_[G[m0, k, j], G[m1, k, j]]))
                f.append(np.median(G[m1, k, j]) - np.median(G[m0, k, j]))
            auc[(s, g, k)] = (np.mean(a), f); h.append(f"{AD[k]}: AUC {np.mean(a):.2f}, fark " + "/".join(f"{v:+.0f}" for v in f))
        print(f"  {SINIF[s]:11s} {g:11s} | " + " | ".join(h))
print("  (fark: yüksüz/yarım/tam)")

LR = lambda: make_pipeline(StandardScaler(), LogisticRegression(C=0.1, max_iter=5000, class_weight="balanced"))


def dogrula(X, yy, grp):
    t = np.empty_like(yy)
    for g in np.unique(grp):
        m = grp == g; t[m] = LR().fit(X[~m], yy[~m]).predict(X[m])
    return balanced_accuracy_score(yy, t)


print("\n=== A3. Üç sınıf (sağlam/rulman/kırık çubuk), yalnız Y'si geçerli 23 kayıt, dengeli doğruluk % (yük dışarıda / kayıt dışarıda) ===")
print("    Tur dışarıda yapılamıyor: sağlamın geçerli Y'si yalnız 2. turda.")
kanal = {"X": [0], "Y": [1], "Z": [2], "X+Z": [0, 2], "X+Y+Z": [0, 1, 2]}
m = gec; a3 = {}
for ad, kk in kanal.items():
    h = []
    for oz, F in (("PSD şekil", PSD), ("6 arıza göstergesi", G)):
        X = F[m][:, kk].reshape(m.sum(), -1)
        a3[(ad, oz)] = (dogrula(X, y[m], yuk[m]), dogrula(X, y[m], i_[m]))
        h.append(f"{oz}: {100 * a3[(ad, oz)][0]:5.1f} / {100 * a3[(ad, oz)][1]:5.1f}")
    print(f"  {ad:6s} " + " | ".join(h))

# ---------------- B: bozuk Y katilirsa ----------------
print("\n=== B. Bozuk Y de katılırsa (49 kayıt) ===")
K1 = np.abs(KOR)[:, None]
print(f"  Yalnız |X–Y korelasyonu| (titreşim bilgisi yok, kablo durumu) ile dört durum: {100 * dogrula(K1, y, i_):.0f} % (şans 25 %)")
print(f"  Aynı tek sayı ile eksantrik ↔ diğerleri: AUC {roc_auc_score(y == 3, K1[:, 0]):.2f}")
for s1, ad in ((1, "1. tur (bozuk)"), (2, "2. tur (geçerli)")):
    # eksantrik (bozuk Y) + oteki turun saglami + rulman/kirik ile egit; sagalmin bu turunu tahmin et
    te = (y == 0) & (tur == s1); tr = ~te
    t = LR().fit(PSD[tr][:, 1], y[tr]).predict(PSD[te][:, 1])
    print(f"  Yalnız Y PSD, test = sağlam {ad}: " + ", ".join(f"{SINIF[c]} %{100 * np.mean(t == c):.0f}" for c in range(4)))

# ---------------- C: kurtarma ----------------
print("\n=== C. Bozuk Y'den X'in kopyası çıkarılırsa kalan, gerçek Y mi? (sağlam motor; PSD şekil korelasyonu, aynı yük) ===")
for yk in YUK.values():
    ky = [k for k in kayit if k["durum"] == "sağlam" and k["yuk"] == yk]
    ger = np.mean([psd_sekil(k["d"][:, 1]) for k in ky if k["gec"]], axis=0)
    ayni = np.corrcoef(*[psd_sekil(k["d"][:, 1]) for k in ky if k["gec"]][:2])[0, 1]
    r1, r2, r3, orn = [], [], [], []
    for k in [k for k in ky if not k["gec"]]:
        x, yy = k["d"][:, 0], k["d"][:, 1]
        f, Pxy = csd(x, yy, fs=FS, nperseg=2048); _, Pxx = welch(x, fs=FS, nperseg=2048); _, Pyy = welch(yy, fs=FS, nperseg=2048)
        koh = np.abs(Pxy) ** 2 / (Pxx * Pyy); Pk = Pyy * (1 - koh)            # X ile dogrusal iliskili kisim cikarilmis
        kal = np.array([10 * np.log10(Pk[(f >= lo) & (f < hi)].mean() + 1e-12) for lo, hi in zip(KENAR[:-1], KENAR[1:])])
        r1.append(np.corrcoef(psd_sekil(yy), ger)[0, 1]); r2.append(np.corrcoef(psd_sekil(yy), psd_sekil(x))[0, 1])
        r3.append(np.corrcoef(kal, ger)[0, 1]); orn.append(Pk.sum() / Pyy.sum())
    print(f"  {yk:9s} iki geçerli Y birbirine {ayni:.2f} | bozuk Y ↔ gerçek Y {np.mean(r1):.2f} | bozuk Y ↔ X {np.mean(r2):.2f} | kalan ↔ gerçek Y {np.mean(r3):.2f} (kalan güç %{100 * np.mean(orn):.0f})")

# ---------------- D: kirik cubuk 1x +- Fp ----------------
print("\n=== D. Kırık çubuk: 1× ± Fp yan bandı / 1× (dB), kayıt başına; Y'si geçerli kayıtlar. Alt ve üst bandın güç ortalaması ===")
yb = {}
for k in kayit:
    if not k["gec"] or k["durum"] not in ("sağlam", "kırık çubuk"): continue
    f, A = genlik_spektrumu(k["d"], 2 ** 20); fr = k["fr"]; Fp = 2 * (F1 - fr)
    for c in range(3):
        t1 = tepe(f, A[:, c], fr, 0.15); sb = np.sqrt(np.mean([tepe(f, A[:, c], fr + q * Fp, 0.2) ** 2 for q in (-1, 1)]))
        yb.setdefault((k["durum"], k["yuk"], c), []).append(20 * np.log10(sb / t1))
for yk in YUK.values():
    print(f"  {yk:9s} " + " | ".join(f"{AD[c]}: sağlam {', '.join(f'{v:.0f}' for v in yb[('sağlam', yk, c)])}  kırık {', '.join(f'{v:.0f}' for v in yb[('kırık çubuk', yk, c)])}" for c in range(3)))

# ---------------- grafik ----------------
fig, ax = plt.subplots(2, 3, figsize=(17, 9))
for c in range(3):
    a = ax[0, c]
    for s in (0, 1, 2):
        v = PSD[gec & (y == s)][:, c]; mu, sd = v.mean(0), v.std(0)
        a.plot(KENAR[:-1] + 50, mu, color=RENK[SINIF[s]], label=SINIF[s]); a.fill_between(KENAR[:-1] + 50, mu - sd, mu + sd, color=RENK[SINIF[s]], alpha=0.15)
    a.set(title=f"{EKSEN[c]}: PSD şekli (yalnız Y'si geçerli 23 kayıt)", xlabel="frekans (Hz)", ylabel="dB (ortalamaya göre)"); a.grid(alpha=0.3); a.legend(fontsize=8)
for a, g, s in ((ax[1, 0], "zarf BPFI", 1), (ax[1, 1], "18×", 2)):
    j = CIZ.index(g); n = 0; tk = []
    for c in range(3):
        for q, yk in enumerate(YUK.values()):
            for o, ss in enumerate((0, s)):
                v = G[gec & (y == ss) & (yuk == yk)][:, c, j]
                a.scatter(np.full(len(v), c * 4 + q + (o - 0.5) * 0.3), v, s=10, color=RENK[SINIF[ss]], alpha=0.6, label=SINIF[ss] if c == q == 0 else None)
            tk.append((c * 4 + q, f"{AD[c]}\n{yk.split()[0]}"))
    a.set_xticks([t for t, _ in tk]); a.set_xticklabels([t for _, t in tk], fontsize=8); a.legend(fontsize=8); a.grid(alpha=0.3)
    a.set(title=f"{g} göstergesi, sağlam ↔ {SINIF[s]}", ylabel="dB")
a = ax[1, 2]
for s in range(4):
    v = [k for k in kayit if k["durum"] == SINIF[s]]
    a.scatter(np.full(len(v), s) + np.linspace(-0.25, 0.25, len(v)), [abs(k["kor"]) for k in v], color=RENK[SINIF[s]], s=35, edgecolor="k", lw=0.4)
a.axhline(0.4, color="k", ls="--", lw=1); a.set_xticks(range(4)); a.set_xticklabels(SINIF); a.grid(alpha=0.3)
a.set(title="Y bağlantısı: |X–Y korelasyonu| (çizginin üstü = Y bozuk)", ylabel="|korelasyon|", ylim=(0, 1))
fig.tight_layout(); fig.savefig(OUT / "y_analiz.png", dpi=110)
