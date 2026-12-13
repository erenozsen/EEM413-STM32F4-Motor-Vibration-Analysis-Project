# -*- coding: utf-8 -*-
# Analiz 1: oznitelik cikarma ve ariza siniflandirma (02.12.2026, 4 durum, X ve Z; Y eksantrikte gecersiz).
# - Kayitlar 2 s'lik pencerelere bolunur (1 s kaydirma) -> ~450 ornek. Ayni kaydin pencereleri ASLA
#   hem egitimde hem testte olmaz (dogrulama kayit/tur/yuk duzeyinde gruplanir).
# - Oznitelik kumeleri:
#     bant     : X,Z'nin 10 bant enerjisi (dB) - onceki ayrisma.py ile ayni (mutlak genlik, montaja duyarli)
#     fiziksel : arizanin mekanizmasindan gelen, montaj kazancina duyarsiz oranlar: kayma, kurtosis, tepe
#                faktoru, 1x/2x/17x/18x/36x/(35x+37x)/100 Hz cizgileri kanal RMS'ine gore (dB), zarf
#                spektrumunda BPFI/2xBSF/FTF/BPFO modulasyon derinligi (dB)
#     ikisi    : birlesik
# - Dogrulama: (a) tur disarida (1. turla egit, 2. turu tahmin et ve tersi), (b) yuk disarida
#   (iki yukle egit, ucuncusunu tahmin et), (c) permutasyon testi (etiketler kayit duzeyinde karistirilir).
# - Kural tabanli karsilastirma: fiziksel ozniteliklerle derinligi 3 olan karar agaci (kurallar yazdirilir).
import sys
import numpy as np
from scipy.stats import kurtosis
from scipy.signal import butter, sosfiltfilt, hilbert
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.linear_model import LogisticRegression
from sklearn.ensemble import RandomForestClassifier
from sklearn.neighbors import NearestCentroid
from sklearn.tree import DecisionTreeClassifier, export_text
from sklearn.metrics import confusion_matrix
from sklearn.inspection import permutation_importance
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from ortak import *
sys.stdout.reconfigure(encoding="utf-8")
rng = np.random.default_rng(0)

PEN, KAY = 2 * FS, 1 * FS          # 2 s pencere, 1 s kaydirma
NFFT = 2 ** 17                     # 0,076 Hz/bin (sifir doldurma)
ZARF_BANT = (1000, 4500)           # analiz 2'nin sonucu: genis bant (zarf_bant.py)
BANT = [(20, 45), (45, 90), (90, 180), (180, 355), (355, 710), (710, 1400), (1400, 2000), (2000, 2800), (2800, 4000), (4000, 4900)]
KAN = {"X": 0, "Z": 2}
SINIF = list(DURUM)


def cizgi(f, A, f0, g):
    m = (np.abs(f - f0) <= g)
    return A[m].max()


def pencere_oznitelik(x, e, fr):
    """x: (n,) ham kanal penceresi, e: (n,) ayni penceredeki zarf (ortalamasi cikarilmamis). -> (bant, fiziksel)"""
    x = x - x.mean()
    rms = np.sqrt(np.mean(x ** 2))
    f, A = genlik_spektrumu(x, NFFT)
    P = A ** 2
    bant = [10 * np.log10(P[(f >= lo) & (f < hi)].sum() + 1e-9) for lo, hi in BANT]
    db = lambda a: 20 * np.log10(a / rms + 1e-12)
    g = lambda f0: max(0.004 * f0, 1.0)
    fiz = {
        "basıklık": kurtosis(x), "tepe faktörü": np.abs(x).max() / rms,
        "1×": db(cizgi(f, A, fr, 0.4)), "2×": db(cizgi(f, A, 2 * fr, 0.5)),
        "17×": db(cizgi(f, A, 17 * fr, g(17 * fr))), "18×": db(cizgi(f, A, 18 * fr, g(18 * fr))),
        "36×": db(cizgi(f, A, 36 * fr, g(36 * fr))),
        "35×+37×": db(0.5 * (cizgi(f, A, 35 * fr, g(35 * fr)) + cizgi(f, A, 37 * fr, g(37 * fr)))),
        "100 Hz": db(cizgi(f, A, 100.0, 0.4)),
    }
    em = e.mean()
    fe, Ae = genlik_spektrumu(e - em, NFFT)
    for ad, kat in RULMAN.items():
        tp, _ = tepe_snr(fe, Ae, kat * fr)
        fiz[f"zarf {ad}"] = 20 * np.log10(tp / em)          # modulasyon derinligi, kazanctan bagimsiz
    return np.array(bant), fiz


# ---------------- oznitelik tablosu ----------------
satir = []
for durum, yuk, tur, p in kayitlar():
    d, _ = oku(p)
    # zarf, tum kayitta hesaplanip pencerelenir (kenar etkisi yok); ortalamasi modulasyon derinligi icin korunur
    sos = butter(4, ZARF_BANT, btype="bandpass", fs=FS, output="sos")
    E = np.abs(hilbert(sosfiltfilt(sos, d, axis=0), axis=0))
    for b in range(0, len(d) - PEN + 1, KAY):
        w = d[b:b + PEN]
        fr = bir_x(w, nfft=NFFT)
        bv, fz = [], {"kayma %": 100 * (1 - fr / F1)}
        for kad, k in KAN.items():
            bb, ff = pencere_oznitelik(w[:, k], E[b:b + PEN, k], fr)
            bv.append(bb); fz.update({f"{kad} {a}": v for a, v in ff.items()})
        satir.append(dict(durum=durum, yuk=yuk, tur=tur, kayit=p.name, bant=np.concatenate(bv), fiz=fz))
print(f"pencere sayısı: {len(satir)}  (" + ", ".join(f"{s}: {sum(r['durum'] == s for r in satir)}" for s in SINIF) + ")")

FIZ_AD = list(satir[0]["fiz"])
BANT_AD = [f"{k} {lo}-{hi} Hz" for k in KAN for lo, hi in BANT]
Xb = np.array([r["bant"] for r in satir]); Xf = np.array([[r["fiz"][a] for a in FIZ_AD] for r in satir])
y = np.array([SINIF.index(r["durum"]) for r in satir])
tur = np.array([r["tur"] for r in satir]); yuk = np.array([r["yuk"] for r in satir])
kay = np.array([r["kayit"] + str(r["tur"]) + r["durum"] for r in satir])
KUME = {"bant": (Xb, BANT_AD), "fiziksel": (Xf, FIZ_AD), "ikisi": (np.hstack([Xb, Xf]), BANT_AD + FIZ_AD)}
MODEL = {
    "en yakın merkez": lambda: make_pipeline(StandardScaler(), NearestCentroid()),
    "lojistik regresyon": lambda: make_pipeline(StandardScaler(), LogisticRegression(C=0.1, max_iter=5000)),
    "rastgele orman": lambda: RandomForestClassifier(n_estimators=300, min_samples_leaf=3, random_state=0),
    "karar ağacı (d=3)": lambda: DecisionTreeClassifier(max_depth=3, min_samples_leaf=5, random_state=0),
}


def dogrula(X, y, gruplar, model):
    """gruplar: her ornegin dis-katlama etiketi. Dondurur: pencere tahmini dizisi."""
    t = np.empty_like(y)
    for g in np.unique(gruplar):
        m = gruplar == g
        mdl = model(); mdl.fit(X[~m], y[~m]); t[m] = mdl.predict(X[m])
    return t


def kayit_oylamasi(t):
    """Her kaydin pencerelerinde cogunluk oyu -> (dogru kayit, toplam kayit)."""
    dog = 0; ks = np.unique(kay)
    for k in ks:
        m = kay == k
        dog += np.bincount(t[m], minlength=4).argmax() == y[m][0]
    return dog, len(ks)


SEMA = {"tur dışarıda": tur, "yük dışarıda": yuk}
sonuc = {}
print("\nDoğruluk: pencere düzeyi % (kayıt düzeyi çoğunluk oyu doğru/toplam)")
print(f"{'öznitelik':9s} {'model':20s} | " + " | ".join(f"{s:^22s}" for s in SEMA))
for kad, (X, _) in KUME.items():
    for mad, model in MODEL.items():
        hucre = []
        for sad, grp in SEMA.items():
            t = dogrula(X, y, grp, model)
            dk, nk = kayit_oylamasi(t)
            sonuc[(kad, mad, sad)] = t
            hucre.append(f"%{100 * np.mean(t == y):5.1f} ({dk:2d}/{nk})")
        print(f"{kad:9s} {mad:20s} | " + " | ".join(f"{h:^22s}" for h in hucre))

# ---------------- permutasyon testi (lojistik regresyon, tur disarida) ----------------
print("\nPermütasyon testi: durum etiketleri kayıt düzeyinde karıştırılıp aynı doğrulama 200 kez tekrarlandı.")
ks = np.unique(kay); ky = np.array([y[kay == k][0] for k in ks])
for kad in ("bant", "fiziksel"):
    X = KUME[kad][0]
    gercek = np.mean(sonuc[(kad, "lojistik regresyon", "tur dışarıda")] == y)
    perm = []
    for _ in range(200):
        py = rng.permutation(ky); yp = np.empty_like(y)
        for k, v in zip(ks, py): yp[kay == k] = v
        t = dogrula(X, yp, tur, MODEL["lojistik regresyon"]); perm.append(np.mean(t == yp))
    perm = np.array(perm)
    print(f"  {kad:9s}: gerçek %{100 * gercek:.1f}; karıştırılmış ortalama %{100 * perm.mean():.1f}, en yüksek %{100 * perm.max():.1f} → p ≤ {(1 + np.sum(perm >= gercek)) / 201:.3f}")

# ---------------- kural tabanli: karar agaci ----------------
agac = DecisionTreeClassifier(max_depth=3, min_samples_leaf=5, random_state=0).fit(Xf, y)
print("\nKarar ağacı (fiziksel öznitelikler, tüm veriyle eğitildi; kurallar):")
print(export_text(agac, feature_names=FIZ_AD, class_names=SINIF, decimals=1))

# ---------------- oznitelik onemi (rastgele orman, tur disarida ortalama permutasyon onemi) ----------------
onem = np.zeros(len(FIZ_AD))
for g in (1, 2):
    m = tur == g
    rf = MODEL["rastgele orman"](); rf.fit(Xf[~m], y[~m])
    onem += permutation_importance(rf, Xf[m], y[m], n_repeats=10, random_state=0).importances_mean / 2
sira = np.argsort(onem)[::-1]
print("Fiziksel özniteliklerin önemi (rastgele orman, tur dışarıda, doğruluk düşüşü):")
for j in sira[:10]:
    print(f"  {FIZ_AD[j]:16s} {onem[j]:.3f}")

# durum x yuk ortalamalari (en onemli 8 oznitelik)
print("\nEn önemli özniteliklerin durum × yük ortalaması:")
on8 = sira[:8]
print(f"{'durum':12s} {'yük':9s} " + " ".join(f"{FIZ_AD[j][:12]:>12s}" for j in on8))
for s in SINIF:
    for yk in YUK.values():
        m = (y == SINIF.index(s)) & (yuk == yk)
        print(f"{s:12s} {yk:9s} " + " ".join(f"{Xf[m, j].mean():12.1f}" for j in on8))

# ---------------- grafikler ----------------
# 1) karisiklik matrisleri: bant vs fiziksel, tur disarida ve yuk disarida (lojistik regresyon)
fig, ax = plt.subplots(2, 3, figsize=(15, 9.5))
for i, sad in enumerate(SEMA):
    for j, kad in enumerate(KUME):
        t = sonuc[(kad, "lojistik regresyon", sad)]
        C = confusion_matrix(y, t, labels=range(4))
        a = ax[i, j]; a.imshow(C / C.sum(axis=1, keepdims=True), cmap="Blues", vmin=0, vmax=1)
        for r in range(4):
            for c in range(4):
                a.text(c, r, C[r, c], ha="center", va="center", color="white" if C[r, c] > C[r].sum() * 0.6 else "black")
        a.set_xticks(range(4)); a.set_xticklabels(SINIF, rotation=20); a.set_yticks(range(4)); a.set_yticklabels(SINIF)
        a.set_title(f"{kad} öznitelikleri, {sad}: %{100 * np.mean(t == y):.0f}")
        if j == 0: a.set_ylabel("gerçek durum")
        if i == 1: a.set_xlabel("tahmin")
fig.suptitle("Lojistik regresyon, 2 s'lik pencereler (sayılar = pencere adedi). Tur dışarıda: bir turla eğit, öbürünü tahmin et. Yük dışarıda: iki yükle eğit, üçüncüyü tahmin et")
fig.tight_layout(); fig.savefig(OUT / "siniflandirma_karisiklik.png", dpi=110); plt.close(fig)

# 2) oznitelik onemi + en onemli iki ozniteligin dagilimi
fig, ax = plt.subplots(1, 2, figsize=(16, 6.5), gridspec_kw={"width_ratios": [1, 1.3]})
a = ax[0]; on = sira[:12][::-1]
a.barh([FIZ_AD[j] for j in on], onem[on], color="#555")
a.set_xlabel("doğruluk düşüşü (öznitelik karıştırılınca)"); a.set_title("Fiziksel özniteliklerin önemi (rastgele orman, tur dışarıda)"); a.grid(alpha=0.3, axis="x")
a = ax[1]; j1, j2 = sira[0], sira[1]
for s in SINIF:
    for yk in YUK.values():
        m = (y == SINIF.index(s)) & (yuk == yk)
        a.scatter(Xf[m, j1], Xf[m, j2], c=RENK[s], marker=ISARET[yk], s=22, alpha=0.7, edgecolor="k", lw=0.2, label=f"{s}, {yk}")
a.set_xlabel(FIZ_AD[j1] + (" (dB)" if "×" in FIZ_AD[j1] or "zarf" in FIZ_AD[j1] or "Hz" in FIZ_AD[j1] else ""))
a.set_ylabel(FIZ_AD[j2] + (" (dB)" if "×" in FIZ_AD[j2] or "zarf" in FIZ_AD[j2] or "Hz" in FIZ_AD[j2] else ""))
a.legend(fontsize=7, ncol=2); a.grid(alpha=0.3); a.set_title("En önemli iki öznitelik (her nokta 2 s'lik bir pencere)")
fig.tight_layout(); fig.savefig(OUT / "siniflandirma_oznitelik.png", dpi=110); plt.close(fig)

np.savez(OUT / "oznitelikler.npz", Xb=Xb, Xf=Xf, y=y, tur=tur, yuk=yuk, kay=kay, fiz_ad=FIZ_AD, bant_ad=BANT_AD, sinif=SINIF)
print("\nkaydedildi:", OUT)
