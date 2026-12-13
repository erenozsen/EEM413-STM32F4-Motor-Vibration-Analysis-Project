# -*- coding: utf-8 -*-
# Danisman istegi (13.12.2026): mel spektral ozniteliklerle ve dogrudan FFT guc yogunlugu (PSD) ile
# saglam <-> arizali siniflandirma. Ayni 2 s pencereler (1 s kaydirma), X ve Z, ayni kayit/tur/yuk gruplu dogrulama.
# Oznitelik kumeleri (kanal basina):
#   PSD 100 Hz bant : Welch PSD (nperseg 2048, 4,9 Hz), 0-5 kHz 50 esit bantta log guc (dB)
#   log-mel         : STFT (n_fft 2048, hop 512) -> 40 ucgen mel suzgeci (0-5 kHz) -> log, kareler uzerinde ortalama
#   MFCC            : log-mel'in DCT'si, ilk 13 katsayi, kareler uzerinde ortalama + std
#   MFCC (c0 haric) : c0 genel seviyedir (montaj kazanci); c1..c12 spektral SEKIL -> kazanctan bagimsiz
#   PSD sekil       : PSD bantlari - pencerenin ortalama log gucu (yine kazanctan bagimsiz)
# Gorevler: (1) ikili saglam / arizali, (2) dort durum, (3) gorulmemis ariza: iki arizayla egit, ucuncuyu yakala,
#           (4) yalniz saglamla egitilen anomali skoru (gercek uygulamadaki durum: arizali veri yok).
import sys
import numpy as np
from scipy.signal import welch, stft
from scipy.fft import dct
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.decomposition import PCA
from sklearn.linear_model import LogisticRegression
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import balanced_accuracy_score, roc_auc_score, confusion_matrix
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from ortak import *
sys.stdout.reconfigure(encoding="utf-8")
rng = np.random.default_rng(0)

PEN, KAY = 2 * FS, 1 * FS
KAN = {"X": 0, "Z": 2}
SINIF = list(DURUM)
NFFT, HOP, NMEL, NMFCC = 2048, 512, 40, 13


def hz2mel(f): return 2595 * np.log10(1 + f / 700)
def mel2hz(m): return 700 * (10 ** (m / 2595) - 1)


def mel_suzgec(nmel=NMEL, nfft=NFFT, fs=FS, fmin=0.0, fmax=FS / 2):
    """Ucgen mel suzgec bankasi (nmel, nfft/2+1), alan normalize (Slaney tarzi)."""
    f = np.fft.rfftfreq(nfft, 1 / fs)
    mk = mel2hz(np.linspace(hz2mel(fmin), hz2mel(fmax), nmel + 2))
    W = np.zeros((nmel, len(f)))
    for i in range(nmel):
        a, b, c = mk[i], mk[i + 1], mk[i + 2]
        W[i] = np.clip(np.minimum((f - a) / (b - a), (c - f) / (c - b)), 0, None) * 2 / (c - a)
    return W, mk[1:-1]


MELW, MELF = mel_suzgec()
PSD_KENAR = np.arange(0, 5001, 100)


def oznitelik(x):
    x = x - x.mean()
    f, P = welch(x, fs=FS, nperseg=NFFT, noverlap=NFFT // 2)
    psd = np.array([10 * np.log10(P[(f >= lo) & (f < hi)].mean() + 1e-12) for lo, hi in zip(PSD_KENAR[:-1], PSD_KENAR[1:])])
    _, _, Z = stft(x, fs=FS, nperseg=NFFT, noverlap=NFFT - HOP, boundary=None, padded=False)
    S = np.abs(Z) ** 2                                       # (nf, kare)
    lm = 10 * np.log10(MELW @ S + 1e-12)                     # (nmel, kare), dB
    mf = dct(lm, type=2, axis=0, norm="ortho")[:NMFCC]       # (13, kare)
    return dict(psd=psd, psd_sekil=psd - psd.mean(), logmel=lm.mean(1),
                mfcc=np.r_[mf.mean(1), mf.std(1)], mfcc_c0suz=np.r_[mf[1:].mean(1), mf[1:].std(1)])


satir = []
for durum, yuk, tur, p in kayitlar():
    d, _ = oku(p)
    for b in range(0, len(d) - PEN + 1, KAY):
        w = d[b:b + PEN]
        oz = {k: [] for k in ("psd", "psd_sekil", "logmel", "mfcc", "mfcc_c0suz")}
        for kad, k in KAN.items():
            for a, v in oznitelik(w[:, k]).items():
                oz[a].append(v)
        satir.append(dict(durum=durum, yuk=yuk, tur=tur, kayit=p.name + str(tur) + durum, **{a: np.concatenate(v) for a, v in oz.items()}))
y4 = np.array([SINIF.index(r["durum"]) for r in satir]); y2 = (y4 > 0).astype(int)
tur = np.array([r["tur"] for r in satir]); yuk = np.array([r["yuk"] for r in satir]); kay = np.array([r["kayit"] for r in satir])
print(f"pencere: {len(satir)}, kayıt: {len(np.unique(kay))}, sağlam pencere: {np.sum(y2 == 0)}")

# onceki analizin oznitelikleri (ayni pencereler, ayni sira) karsilastirma icin
eski = np.load(OUT / "oznitelikler.npz", allow_pickle=True)
assert np.array_equal(eski["y"], y4) and np.array_equal(eski["tur"], tur), "pencere sirasi tutmuyor"
KUME = {
    "PSD 100 Hz bant": np.array([r["psd"] for r in satir]),
    "PSD şekil (kazançsız)": np.array([r["psd_sekil"] for r in satir]),
    "log-mel 40": np.array([r["logmel"] for r in satir]),
    "MFCC 13 (ort+std)": np.array([r["mfcc"] for r in satir]),
    "MFCC c0 hariç (kazançsız)": np.array([r["mfcc_c0suz"] for r in satir]),
    "önceki: 10 bant": eski["Xb"],
    "önceki: fiziksel": eski["Xf"],
}
MODEL = {
    "lojistik regresyon": lambda: make_pipeline(StandardScaler(), LogisticRegression(C=0.1, max_iter=5000, class_weight="balanced")),
    "rastgele orman": lambda: RandomForestClassifier(n_estimators=300, min_samples_leaf=3, class_weight="balanced", random_state=0, n_jobs=-1),
}
SEMA = {"tur dışarıda": tur, "yük dışarıda": yuk}


def dogrula(X, y, grp, model):
    t = np.empty_like(y)
    for g in np.unique(grp):
        m = grp == g
        mdl = model(); mdl.fit(X[~m], y[~m]); t[m] = mdl.predict(X[m])
    return t


def kayit_dogru(t, y):
    ks = np.unique(kay)
    return sum(np.bincount(t[kay == k], minlength=y.max() + 1).argmax() == y[kay == k][0] for k in ks), len(ks)


sonuc = {}
for gorev, y in (("ikili (sağlam / arızalı)", y2), ("dört durum", y4)):
    print(f"\n=== {gorev}: dengeli doğruluk % (kayıt düzeyi doğru/49) ===")
    print(f"{'öznitelik':28s} {'model':19s} | " + " | ".join(f"{s:^19s}" for s in SEMA))
    for kad, X in KUME.items():
        for mad, model in MODEL.items():
            h = []
            for sad, grp in SEMA.items():
                t = dogrula(X, y, grp, model)
                sonuc[(gorev, kad, mad, sad)] = balanced_accuracy_score(y, t)
                dk, nk = kayit_dogru(t, y)
                h.append(f"%{100 * balanced_accuracy_score(y, t):5.1f} ({dk:2d}/{nk})")
            print(f"{kad:28s} {mad:19s} | " + " | ".join(f"{c:^19s}" for c in h))

# ---- (3) gorulmemis ariza: saglam + iki ariza ile egit; test = ucuncu ariza + saglamin OBUR turu ----
print("\n=== Görülmemiş arıza: sağlam + iki arızayla eğit (bir turun sağlamı), test = üçüncü arıza (iki tur) + sağlamın öbür turu ===")
print("    sonuç: üçüncü arızanın 'arızalı' bulunan pencere %'si / sağlam pencerelerin yanlış alarm %'si (lojistik regresyon)")
gorulmemis = {}
for kad, X in KUME.items():
    h = []
    for ar in (1, 2, 3):
        yak, ya = [], []
        for st in (1, 2):
            test = (y4 == ar) | ((y4 == 0) & (tur == st))
            egit = ~test                                     # saglamin obur turu + diger iki ariza
            mdl = MODEL["lojistik regresyon"](); mdl.fit(X[egit], y2[egit])
            t = mdl.predict(X[test]); yt = y4[test]
            yak.append(np.mean(t[yt == ar] == 1)); ya.append(np.mean(t[yt == 0] == 1))
        gorulmemis[(kad, ar)] = (np.mean(yak), np.mean(ya))
        h.append(f"{SINIF[ar]}: %{100 * np.mean(yak):3.0f} / %{100 * np.mean(ya):3.0f}")
    print(f"  {kad:28s} " + "   ".join(h))

# ---- (4) yalniz saglamla anomali: bir turun saglami + ayni yuk -> standart uzaklik; AUC ve %99 esikte yakalama ----
print("\n=== Yalnız sağlamla eğitilen anomali skoru (sağlamın bir turu referans, aynı yük; skor = özniteliklerin ortalama z²'si) ===")
print("    Eşik: referansın bir kaydıyla kur, öbür kaydını puanla (kayıt dışarıda) → bu puanların %99'u.")
print("    AUC (1 = mükemmel, 0,5 = şans) | arıza yakalama % | öbür tur sağlam yanlış alarm % | öbür tur sağlam skoru / eşik (medyan)")


def z2(ref_X, A):
    mu, sd = ref_X.mean(0), ref_X.std(0)
    sd = np.maximum(sd, np.median(sd) * 0.5 + 1e-9)          # cok kucuk std'ler patlamasin
    return np.mean(((A - mu) / sd) ** 2, axis=1)


anomali, skorlar = {}, {}
for kad, X in KUME.items():
    auc, yak, ya, oran = [], [], [], []
    for st in (1, 2):
        for yk in YUK.values():
            ref = (y4 == 0) & (tur == st) & (yuk == yk)
            rk = np.unique(kay[ref])
            loro = np.concatenate([z2(X[ref & (kay != k)], X[ref & (kay == k)]) for k in rk])
            esik = np.percentile(loro, 99)
            test = (yuk == yk) & (((y4 == 0) & (tur != st)) | (y4 > 0))
            s = z2(X[ref], X[test]); yt = y2[test]
            auc.append(roc_auc_score(yt, s)); yak.append(np.mean(s[yt == 1] > esik)); ya.append(np.mean(s[yt == 0] > esik))
            oran.append(np.median(s[yt == 0]) / esik)
            for i in range(4):
                skorlar.setdefault((kad, i), []).extend(list(s[y4[test] == i] / esik))
            skorlar.setdefault((kad, -1), []).extend(list(z2(X[ref], X[ref]) / esik))
    anomali[kad] = (np.mean(auc), np.mean(yak), np.mean(ya), np.median(oran))
    print(f"  {kad:28s} AUC {anomali[kad][0]:.3f} | yakalama %{100 * anomali[kad][1]:5.1f} | yanlış alarm %{100 * anomali[kad][2]:5.1f} | {anomali[kad][3]:6.1f}")

# ---- permutasyon testi: ikili, lojistik regresyon, tur disarida ----
print("\n=== Permütasyon testi (ikili, lojistik regresyon, tur dışarıda; etiketler kayıt düzeyinde ve tur içinde karıştırılır, 200 kez) ===")
ks = np.unique(kay); ky = np.array([y2[kay == k][0] for k in ks]); kt = np.array([tur[kay == k][0] for k in ks])
for kad in ("log-mel 40", "MFCC c0 hariç (kazançsız)", "PSD 100 Hz bant"):
    X = KUME[kad]; gercek = sonuc[("ikili (sağlam / arızalı)", kad, "lojistik regresyon", "tur dışarıda")]
    perm = []
    for _ in range(200):
        py = ky.copy()
        for g in (1, 2):
            py[kt == g] = rng.permutation(ky[kt == g])
        yp = np.empty_like(y2)
        for k, v in zip(ks, py): yp[kay == k] = v
        perm.append(balanced_accuracy_score(yp, dogrula(X, yp, tur, MODEL["lojistik regresyon"])))
    perm = np.array(perm)
    print(f"  {kad:28s} gerçek %{100 * gercek:.1f}; karıştırılmış ort. %{100 * perm.mean():.1f}, en yüksek %{100 * perm.max():.1f} → p ≤ {(1 + np.sum(perm >= gercek)) / 201:.3f}")

# ---------------- grafikler ----------------
# 1) durumlarin ortalama log-mel ve PSD egrisi (X, Z)
fig, ax = plt.subplots(2, 2, figsize=(15, 9))
LM, PS = KUME["log-mel 40"], KUME["PSD 100 Hz bant"]
pm = 0.5 * (PSD_KENAR[:-1] + PSD_KENAR[1:])
for j, (kad, k) in enumerate(KAN.items()):
    for i, s in enumerate(SINIF):
        m = y4 == i
        a = ax[0, j]; mu, sd = LM[m, j * NMEL:(j + 1) * NMEL].mean(0), LM[m, j * NMEL:(j + 1) * NMEL].std(0)
        a.plot(MELF, mu, color=RENK[s], lw=1.6, label=s); a.fill_between(MELF, mu - sd, mu + sd, color=RENK[s], alpha=0.12)
        a = ax[1, j]; mu, sd = PS[m, j * 50:(j + 1) * 50].mean(0), PS[m, j * 50:(j + 1) * 50].std(0)
        a.plot(pm, mu, color=RENK[s], lw=1.6, label=s); a.fill_between(pm, mu - sd, mu + sd, color=RENK[s], alpha=0.12)
    ax[0, j].set(title=f"{EKSEN[k]}: log-mel (40 süzgeç, noktalar süzgeç merkezleri)", xlabel="frekans (Hz)", ylabel="dB", xscale="symlog")
    ax[0, j].plot(MELF, np.full_like(MELF, ax[0, j].get_ylim()[0] + 1), "k|", ms=8)
    ax[1, j].set(title=f"{EKSEN[k]}: PSD, 100 Hz'lik 50 bant", xlabel="frekans (Hz)", ylabel="dB (LSB²/Hz)")
for a in ax.flat:
    a.grid(alpha=0.3); a.legend(fontsize=8)
fig.suptitle("Dört durumun ortalama spektral profili (gölge: pencereler arası ±1 std; tüm yükler ve turlar)")
fig.tight_layout(); fig.savefig(OUT / "mel_psd_profiller.png", dpi=110); plt.close(fig)

# 2) ozet: gorev x oznitelik kumesi
kadlar = list(KUME)
fig, ax = plt.subplots(1, 3, figsize=(18, 6.5), sharey=True)
yp = np.arange(len(kadlar))
for g, (gorev, baslik) in enumerate((("ikili (sağlam / arızalı)", "İkili sağlam/arızalı"), ("dört durum", "Dört durum"))):
    a = ax[g]
    for o, (sad, c) in enumerate(zip(SEMA, ("#4c72b0", "#dd8452"))):
        v = [100 * sonuc[(gorev, k, "lojistik regresyon", sad)] for k in kadlar]
        a.barh(yp + (o - 0.5) * 0.38, v, height=0.36, color=c, label=sad)
        for yy, vv in zip(yp + (o - 0.5) * 0.38, v): a.text(vv + 0.5, yy, f"{vv:.0f}", va="center", fontsize=8)
    a.axvline(50 if g == 0 else 25, color="k", ls=":", lw=1); a.set(xlim=(0, 108), title=f"{baslik}: dengeli doğruluk % (lojistik reg.)")
    a.legend(fontsize=8, loc="lower right"); a.grid(alpha=0.3, axis="x")
a = ax[2]
v1 = [100 * anomali[k][0] for k in kadlar]
a.barh(yp, v1, height=0.5, color="#55a868")
for yy, vv, k in zip(yp, v1, kadlar): a.text(vv + 0.5, yy, f"AUC {vv / 100:.2f} | yakalama %{100 * anomali[k][1]:.0f}, y.alarm %{100 * anomali[k][2]:.0f}", va="center", fontsize=8)
a.axvline(50, color="k", ls=":", lw=1); a.set(xlim=(0, 140), title="Yalnız sağlamla eğitilen anomali (AUC×100)"); a.grid(alpha=0.3, axis="x")
ax[0].set_yticks(yp); ax[0].set_yticklabels(kadlar); ax[0].invert_yaxis()
fig.tight_layout(); fig.savefig(OUT / "mel_psd_ozet.png", dpi=110); plt.close(fig)
# 3) anomali skor dagilimlari (skor / esik, log)
goster = ["PSD 100 Hz bant", "log-mel 40", "MFCC c0 hariç (kazançsız)", "önceki: fiziksel"]
fig, ax = plt.subplots(1, len(goster), figsize=(18, 5.5), sharey=True)
ad = ["referans\n(sağlam, aynı tur)", "sağlam\nöbür tur"] + SINIF[1:]
rk = ["#999999", RENK["sağlam"]] + [RENK[s] for s in SINIF[1:]]
for a, kad in zip(ax, goster):
    veri = [skorlar[(kad, -1)], skorlar[(kad, 0)]] + [skorlar[(kad, i)] for i in (1, 2, 3)]
    bp = a.boxplot(veri, widths=0.6, patch_artist=True, showfliers=False)
    for b, c in zip(bp["boxes"], rk): b.set_facecolor(c); b.set_alpha(0.6)
    a.axhline(1, color="k", ls="--", lw=1); a.set_yscale("log"); a.set_xticks(range(1, 6)); a.set_xticklabels(ad, fontsize=8)
    a.set_title(f"{kad}\nAUC {anomali[kad][0]:.2f}, yakalama %{100 * anomali[kad][1]:.0f}, yanlış alarm %{100 * anomali[kad][2]:.0f}", fontsize=10)
    a.grid(alpha=0.3, axis="y")
ax[0].set_ylabel("anomali skoru / eşik (1 = eşik)")
fig.suptitle("Yalnız sağlam motorun bir turuyla eğitilen anomali dedektörü (aynı yük): kesikli çizginin üstü 'arızalı' alarmı")
fig.tight_layout(); fig.savefig(OUT / "mel_psd_anomali.png", dpi=110); plt.close(fig)

np.savez(OUT / "mel_psd_oznitelik.npz", y4=y4, tur=tur, yuk=yuk, kay=kay, mel_f=MELF, **{k.split(" ")[0] + str(i): v for i, (k, v) in enumerate(KUME.items())})
print("\nkaydedildi:", OUT)
