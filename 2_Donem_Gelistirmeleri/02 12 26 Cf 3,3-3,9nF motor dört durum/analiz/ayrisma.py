# -*- coding: utf-8 -*-
# 02.12: dort motor durumu (saglam, rulman, kirik cubuk, eksantrik) ayrisiyor mu?
# 1) Her durumun ortalama spektrumu ust uste (X ve Z, uc yuk)
# 2) Her kayit icin bant enerjisi oznitelikleri (X ve Z, dB) -> PCA haritasi
# 3) Birini disarida birak (leave-one-out) en yakin merkez siniflandirma dogrulugu
import sys
from pathlib import Path
import numpy as np
from scipy.signal import welch
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
sys.stdout.reconfigure(encoding="utf-8")
FS = 10000
K = (Path(__file__).resolve().parents[1] / "kayitlar")
DURUM = {
    "sağlam": [(K / "saglam_motor", "saglam_[0-9]"), (K / "saglam_motor_tekrar", "saglam_T[0-9]")],
    "rulman": [(K / "arizali_motor1", "arizali_[0-9]"), (K / "arizali_motor1_tekrar", "arizali_T[0-9]")],
    "kırık çubuk": [(K / "arizali_motor2_rotor_cubugu", "rotor_[0-9]"), (K / "arizali_motor2_rotor_cubugu_tekrar", "rotor_T[0-9]")],
    "eksantrik": [(K / "arizali_motor3_rotor_eksantrik", "eksantrik_[0-9]"), (K / "arizali_motor3_rotor_eksantrik_tekrar", "eksantrik_T[0-9]")],
}
RENK = {"sağlam": "#2ca02c", "rulman": "#d62728", "kırık çubuk": "#1f77b4", "eksantrik": "#9467bd"}
YUK = {"yuksuz": "yüksüz", "yarimyuk": "yarım yük", "tamyuk": "tam yük"}
ISARET = {"yüksüz": "o", "yarım yük": "s", "tam yük": "^"}
BANT = [(20, 45), (45, 90), (90, 180), (180, 355), (355, 710), (710, 1400), (1400, 2000), (2000, 2800), (2800, 4000), (4000, 4900)]

kayit = []   # (durum, yuk, tur, f, A)
for durum, liste in DURUM.items():
    for tur, (kl, desen) in enumerate(liste, 1):
        for on, yuk in YUK.items():
            for p in sorted(kl.glob(f"{on}_{desen}_*.BIN")):
                d = np.fromfile(p, dtype="<u2"); d = d[: len(d) // 3 * 3].reshape(-1, 3).astype(float); d -= d.mean(axis=0)
                f, P = welch(d, fs=FS, nperseg=4096, noverlap=2048, scaling="spectrum", axis=0)
                kayit.append((durum, yuk, tur, f, np.sqrt(2 * P)))
print("kayıt sayısı:", {d: sum(1 for k in kayit if k[0] == d) for d in DURUM})

# ---------- 1) ortalama spektrumlar ----------
fig, ax = plt.subplots(2, 3, figsize=(18, 8.5), sharex=True, sharey=True)
for j, yuk in enumerate(YUK.values()):
    for i, kan in enumerate((0, 2)):
        for durum in DURUM:
            A = [k[4] for k in kayit if k[0] == durum and k[1] == yuk]
            f = kayit[0][3]
            ax[i, j].semilogy(f, np.mean(A, axis=0)[:, kan], color=RENK[durum], lw=1.0, label=durum)
        ax[i, j].set_xlim(0, 5000); ax[i, j].set_ylim(0.05, 100); ax[i, j].grid(alpha=0.3, which="both")
        if j == 0: ax[i, j].set_ylabel(f"{'X: ön kapak, eksenel' if kan == 0 else 'Z: fan kapağı, düşey'}\ngenlik (LSB)")
    ax[0, j].set_title(yuk); ax[1, j].set_xlabel("frekans (Hz)")
ax[0, 0].legend(loc="upper right")
fig.suptitle("02.12.2026, Cf ~3,5 nF: dört motor durumunun spektrumları (her biri iki turun ortalaması; Y güvenilmez olduğu için yok)")
fig.tight_layout(); fig.savefig(K / "dort_durum_spektrum.png", dpi=110); plt.close(fig)

# ---------- 2) oznitelikler ve PCA ----------
def oznitelik(f, A):
    v = []
    for kan in (0, 2):
        for lo, hi in BANT:
            m = (f >= lo) & (f < hi); v.append(10 * np.log10(np.sum(A[m, kan] ** 2) + 1e-9))
    return np.array(v)

X = np.array([oznitelik(k[3], k[4]) for k in kayit])
etiket = np.array([k[0] for k in kayit]); yukler = np.array([k[1] for k in kayit])
Xs = (X - X.mean(axis=0)) / X.std(axis=0)
U, Sv, Vt = np.linalg.svd(Xs, full_matrices=False)
pc = Xs @ Vt[:2].T
acik = Sv ** 2 / np.sum(Sv ** 2)
fig, ax = plt.subplots(figsize=(9, 7))
for durum in DURUM:
    for yuk in YUK.values():
        m = (etiket == durum) & (yukler == yuk)
        ax.scatter(pc[m, 0], pc[m, 1], c=RENK[durum], marker=ISARET[yuk], s=60, edgecolor="k", lw=0.4,
                   label=f"{durum}, {yuk}")
ax.set_xlabel(f"1. temel bileşen (%{100 * acik[0]:.0f})"); ax.set_ylabel(f"2. temel bileşen (%{100 * acik[1]:.0f})")
ax.grid(alpha=0.3); ax.legend(fontsize=7, ncol=2, loc="best")
ax.set_title("Her nokta bir kayıt: X ve Z'nin 10 frekans bandındaki enerjisi (dB) → 2 boyuta indirgenmiş")
fig.tight_layout(); fig.savefig(K / "dort_durum_ayrisma_haritasi.png", dpi=120); plt.close(fig)

# ---------- 3) leave-one-out en yakin merkez ----------
def loo(Xs, et, grup=None):
    dogru = 0; karis = {}
    for i in range(len(Xs)):
        m = np.ones(len(Xs), bool); m[i] = False
        if grup is not None: m &= grup != grup[i]   # ayni turu (ayni gunun ikiz kaydi) disarida birak
        merk = {d: Xs[m & (et == d)].mean(axis=0) for d in np.unique(et)}
        tahmin = min(merk, key=lambda d: np.linalg.norm(Xs[i] - merk[d]))
        dogru += tahmin == et[i]; karis[(et[i], tahmin)] = karis.get((et[i], tahmin), 0) + 1
    return dogru / len(Xs), karis

acc, karis = loo(Xs, etiket)
print(f"\nBirini dışarıda bırak, en yakın merkez: doğruluk %{100 * acc:.0f} ({len(Xs)} kayıt)")
tur = np.array([f"{k[0]}{k[2]}" for k in kayit])
acc2, karis2 = loo(Xs, etiket, tur)
print(f"Bir turu tamamen dışarıda bırak (öbür turla eğitip bu turu tahmin et): doğruluk %{100 * acc2:.0f}")
print("Karışıklık (gerçek → tahmin), tur dışarıda:")
for (g, t), n in sorted(karis2.items()):
    print(f"  {g:12s} → {t:12s} {n}")
# durum merkezleri arasi uzaklik
print("\nDurum merkezleri arası uzaklık (standart birim):")
mer = {d: Xs[etiket == d].mean(axis=0) for d in DURUM}
ic = {d: np.mean(np.linalg.norm(Xs[etiket == d] - mer[d], axis=1)) for d in DURUM}
for a in DURUM:
    print(f"  {a:12s} (iç yayılım {ic[a]:.1f}) " + "  ".join(f"{b}: {np.linalg.norm(mer[a] - mer[b]):.1f}" for b in DURUM if b != a))
