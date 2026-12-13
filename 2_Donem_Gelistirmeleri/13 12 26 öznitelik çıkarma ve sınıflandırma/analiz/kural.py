# -*- coding: utf-8 -*-
# Analiz 1b: onceden (teoriden) secilmis, her ariza icin TEK gostergeyle kural tabanli teshis.
# Amac: siniflandiricilarin %100'u motor kimligini mi, ariza mekanizmasini mi yakaliyor?
# Gostergeler (siniflandirma.py'nin oznitelik tablosundan, X kanali, kanal RMS'ine / zarf ortalamasina oranli, dB):
#   rulman    : zarf spektrumunda BPFI (5,41x) modulasyon derinligi
#   kırık çubuk: rotor cubugu gecisi 18x
#   eksantrik : oluk gecisinin 2. harmonigi 36x
# Kural: her gosterge egitim turundaki SAGLAM pencerelere gore z-puanina cevrilir. Hepsi < ESIK ise
# "sağlam", degilse z-puani en buyuk olan ariza. Esik ve saglam referansi bir turdan, test obur turda.
import sys
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from ortak import OUT, RENK, YUK, ISARET
sys.stdout.reconfigure(encoding="utf-8")

z = np.load(OUT / "oznitelikler.npz", allow_pickle=True)
Xf, y, tur, yuk = z["Xf"], z["y"], z["tur"], z["yuk"]
FIZ = list(z["fiz_ad"]); SINIF = list(z["sinif"])
GOST = {"rulman": "X zarf BPFI", "kırık çubuk": "X 18×", "eksantrik": "X 36×"}
ESIK = 3.0
G = np.column_stack([Xf[:, FIZ.index(a)] for a in GOST.values()])
AR = list(GOST)

gercek = np.array([SINIF[k] for k in y])


def kural(yuke_gore):
    """yuke_gore=True: saglam referansi ayni yukteki saglam pencerelerden (yuk kaymadan bilinebilir)."""
    zp = np.zeros_like(G); tahmin = np.empty(len(y), dtype=object)
    for test in (1, 2):
        for yk in (YUK.values() if yuke_gore else [None]):
            m = (tur == test) & ((yuk == yk) if yk else True)
            eg = (tur != test) & (y == SINIF.index("sağlam")) & ((yuk == yk) if yk else True)
            mu, sd = G[eg].mean(axis=0), G[eg].std(axis=0)
            zp[m] = (G[m] - mu) / sd
    for i in range(len(y)):
        tahmin[i] = "sağlam" if zp[i].max() < ESIK else AR[int(np.argmax(zp[i]))]
    return zp, tahmin


print(f"Kural tabanlı teşhis (tek gösterge/arıza, eşik z ≥ {ESIK:g}, sağlam referansı öbür turdan):")
print(f"Göstergeler: " + ", ".join(f"{a} → {g}" for a, g in GOST.items()))
for yg, ad in ((False, "tüm yükler birlikte"), (True, "aynı yükteki sağlam")):
    zp, tahmin = kural(yg)
    print(f"  referans = {ad:20s}: doğruluk %{100 * np.mean(tahmin == gercek):.1f}, arıza var/yok %{100 * np.mean((tahmin == 'sağlam') == (gercek == 'sağlam')):.1f}  ({len(y)} pencere)")
print("\nAyrıntı (referans = aynı yükteki sağlam):")
print(f"\n{'durum':12s} {'yük':9s} | z: " + " ".join(f"{a:>12s}" for a in AR) + " | doğru  | en sık tahmin")
for s in SINIF:
    for yk in YUK.values():
        m = (gercek == s) & (yuk == yk)
        t, n = np.unique(tahmin[m], return_counts=True)
        print(f"{s:12s} {yk:9s} | " + " ".join(f"{zp[m, k].mean():12.1f}" for k in range(3)) +
              f" | %{100 * np.mean(tahmin[m] == s):5.1f} | " + ", ".join(f"{a} {c}" for a, c in sorted(zip(t, n), key=lambda q: -q[1])))

# gostergelerin ham degerleri (dB) durum x yuk
print("\nGöstergelerin ortalama değeri (dB; BPFI zarf ortalamasına, 18×/36× kanal RMS'ine göre):")
for s in SINIF:
    print(f"  {s:12s} " + " | ".join(f"{yk}: " + " ".join(f"{G[(gercek == s) & (yuk == yk), k].mean():6.1f}" for k in range(3)) for yk in YUK.values()))

# grafik: uc gosterge, durum x yuk kutu grafigi
fig, ax = plt.subplots(1, 3, figsize=(17, 5.5))
for k, (ar, ad) in enumerate(GOST.items()):
    a = ax[k]; pos = 0; xt = []; xl = []
    for s in SINIF:
        for j, yk in enumerate(YUK.values()):
            m = (gercek == s) & (yuk == yk)
            b = a.boxplot(zp[m, k], positions=[pos], widths=0.7, patch_artist=True, showfliers=False)
            b["boxes"][0].set_facecolor(RENK[s]); b["boxes"][0].set_alpha(0.7)
            xt.append(pos); xl.append(f"{s}\n{yk}" if j == 1 else yk[:4]); pos += 1
        pos += 0.6
    a.axhline(ESIK, color="k", ls="--", lw=1); a.text(0, ESIK, f" eşik z={ESIK:g}", va="bottom", fontsize=8)
    a.set_xticks(xt); a.set_xticklabels(xl, fontsize=7, rotation=0); a.grid(alpha=0.3, axis="y")
    a.set_title(f"{ar} göstergesi: {ad}"); a.set_ylabel("z-puanı (sağlam motora göre)")
    a.set_yscale("symlog", linthresh=5)
fig.suptitle("Teoriden seçilmiş tek gösterge ile kural tabanlı teşhis: her kutu bir durum × yükün 2 s'lik pencereleri (referans: öbür turun aynı yükteki sağlam pencereleri)")
fig.tight_layout(); fig.savefig(OUT / "kural_gostergeler.png", dpi=110); plt.close(fig)
print("\nkaydedildi:", OUT / "kural_gostergeler.png")
