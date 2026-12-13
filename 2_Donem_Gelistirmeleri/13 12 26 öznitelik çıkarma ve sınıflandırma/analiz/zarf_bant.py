# -*- coding: utf-8 -*-
# Analiz 2: zarf (envelope) analizinde bant secimi.
# - 500 Hz genislikli bant 300 Hz - 4,9 kHz arasinda kaydiriliyor; her bantta zarf spektrumunda
#   BPFI / 2xBSF / FTF / BPFO tepelerinin yerel tabana orani (dB) olculuyor (X ve Z, 49 kayit).
# - Spektral basiklik (STFT tabanli spectral kurtosis): hangi frekansta darbeli enerji var.
# - Eski genis bant (1-4,5 kHz) ile tahta vurusundan onceden secilen dar bant (2-2,5 kHz) karsilastirmasi.
import sys
import numpy as np
from scipy.signal import stft
from scipy.stats import kurtosis
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from ortak import *
sys.stdout.reconfigure(encoding="utf-8")

GEN = 500
MERKEZ = np.arange(550, 4701, 100)            # bant = merkez +- 250 Hz
BANTLAR = {"geniş 1–4,5 kHz": (1000, 4500), "dar 2–2,5 kHz": (2000, 2500)}
KAN = (0, 2)

L = kayitlar()
print("kayıt:", len(L))
snr = np.zeros((len(L), len(MERKEZ), len(RULMAN), 2))     # kayit, bant, cizgi, kanal (X,Z): tepe/taban dB
amp = np.zeros_like(snr)                                  # ayni, tepe genligi dB (1 LSB'ye gore)
sk = []                                                   # spektral basiklik
ozet = {}                                                 # (bant adi) -> kayit x cizgi x kanal (genlik, snr)
zs = {}                                                   # ornek zarf spektrumlari cizim icin
frx = []
for i, (durum, yuk, tur, p) in enumerate(L):
    d, _ = oku(p); d = d[:, KAN]
    fr = bir_x(np.column_stack([d[:, 0], d[:, 0], d[:, 1]])); frx.append(fr)
    for j, c in enumerate(MERKEZ):
        e = zarf(d, (c - GEN / 2, c + GEN / 2))
        f, A = genlik_spektrumu(e)
        for k, (ad, kat) in enumerate(RULMAN.items()):
            g, s = tepe_snr(f, A, kat * fr)
            snr[i, j, k] = s; amp[i, j, k] = 20 * np.log10(g)
    for bad, bant in BANTLAR.items():
        e = zarf(d, bant)
        f, A = genlik_spektrumu(e)
        r = [tepe_snr(f, A, kat * fr) for kat in RULMAN.values()]
        ozet.setdefault(bad, []).append(np.array([[g, s] for g, s in r]))   # cizgi x 2(genlik,snr) x kanal
        if tur == 1 and yuk == "yarım yük" and (durum, bad) not in zs:
            zs[(durum, bad)] = (f / fr, A)
    fs_, ts_, Z = stft(d, fs=FS, nperseg=256, noverlap=192, axis=0)
    sk.append(kurtosis(np.abs(Z), axis=-1, fisher=True))          # (frek, kanal)
fsk = fs_
sk = np.array(sk); frx = np.array(frx)
durumlar = np.array([l[0] for l in L]); yukler = np.array([l[1] for l in L])

# ---------- tablo: bant karsilastirmasi ----------
print("\nZarf spektrumunda rulman çizgileri, tepe/yerel taban (dB), durum × yük ortalaması.")
print("Taban ±8 Hz'in medyanı; çizgi yoksa bile pencerenin en büyük gürültü tepesi ~+6–9 dB verir.")
for bad in BANTLAR:
    R = np.array(ozet[bad])     # kayit, cizgi, (genlik,snr), kanal
    for sutun, baslik, bc in ((1, "tepe / yerel taban (dB)", "5.1f"), (0, "tepe genliği (LSB)", "5.1f")):
        print(f"\n--- {bad}: {baslik} ---")
        print(f"{'durum':12s} {'yük':9s} | " + " | ".join(f"{c:^13s}" for c in RULMAN) + "   (X / Z)")
        for durum in DURUM:
            for yuk in YUK.values():
                m = (durumlar == durum) & (yukler == yuk)
                s = R[m, :, sutun, :].mean(axis=0)
                print(f"{durum:12s} {yuk:9s} | " + " | ".join(f"{s[k,0]:{bc}} / {s[k,1]:{bc}}" for k in range(len(RULMAN))))

# Ayirt etme payi: rulmanli kayitlarin EN KUCUK degeri - saglam ve kirik cubuk kayitlarinin EN BUYUK degeri.
# (eksantrik motorun etiketinde de rulman arizasi var -> negatif sinifa konmadi)
print("\nAyırt etme payı (dB) = rulmanlı kayıtların en küçüğü − sağlam/kırık çubuk kayıtlarının en büyüğü; >0 → eşikle tam ayrım.")
neg = np.isin(durumlar, ["sağlam", "kırık çubuk"]); poz = durumlar == "rulman"
for olcu, M in (("genlik", amp), ("tepe/taban", snr)):
    for k, cad in enumerate(RULMAN):
        for kan, kad in enumerate("XZ"):
            pay = M[poz, :, k, kan].min(axis=0) - M[neg, :, k, kan].max(axis=0)
            j = int(np.argmax(pay))
            jg = list(MERKEZ).index(2250)
            print(f"  {olcu:10s} {cad:6s} {kad}: en iyi bant {MERKEZ[j]-250}–{MERKEZ[j]+250} Hz pay {pay[j]:+5.1f} dB | 2–2,5 kHz pay {pay[jg]:+5.1f} dB")
for bad in BANTLAR:
    R = np.array(ozet[bad])
    for k, cad in enumerate(RULMAN):
        g = 20 * np.log10(R[:, k, 0, :]); s = R[:, k, 1, :]
        print(f"  {bad:16s} {cad:6s} pay X: genlik {g[poz,0].min()-g[neg,0].max():+5.1f} dB, tepe/taban {s[poz,0].min()-s[neg,0].max():+5.1f} dB | Z: genlik {g[poz,1].min()-g[neg,1].max():+5.1f}, tepe/taban {s[poz,1].min()-s[neg,1].max():+5.1f}")

# ---------- grafik 1: bant taramasi + spektral basiklik ----------
fig, ax = plt.subplots(3, 2, figsize=(15, 11), sharex=True)
for kan, kad in enumerate(("X", "Z")):
    for k, (cad, satir) in enumerate((("BPFI", 0), ("2×BSF", 1))):
        a = ax[satir, kan]
        for durum in DURUM:
            v = amp[durumlar == durum, :, k, kan]
            a.plot(MERKEZ, v.mean(axis=0), color=RENK[durum], lw=1.8, label=durum)
            a.fill_between(MERKEZ, v.min(axis=0), v.max(axis=0), color=RENK[durum], alpha=0.12)
        a.axvspan(2000, 2500, color="orange", alpha=0.15)
        a.set_ylabel(f"{cad} zarf tepesi (dB, 1 LSB'ye göre)"); a.grid(alpha=0.3)
        a.set_title(f"{EKSEN[KAN[kan]]}: zarf spektrumunda {cad} ({RULMAN[cad]}×1×)")
    a = ax[2, kan]
    for durum in DURUM:
        a.plot(fsk, sk[durumlar == durum, :, kan].mean(axis=0), color=RENK[durum], lw=1.5)
    a.axvspan(2000, 2500, color="orange", alpha=0.15)
    a.set_ylabel("spektral basıklık"); a.set_xlabel("frekans / bant merkezi (Hz)"); a.grid(alpha=0.3)
    a.set_title(f"{EKSEN[KAN[kan]]}: spektral basıklık (darbeli enerji)")
ax[0, 0].legend(loc="upper right")
fig.suptitle("Zarf bandı seçimi: 500 Hz'lik bant kaydırıldı (çizgi = ortalama, gölge = kayıtların en az–en çok). Turuncu: tahta vuruşundan seçilen 2–2,5 kHz")
fig.tight_layout(); fig.savefig(OUT / "zarf_bant_taramasi.png", dpi=110); plt.close(fig)

# ---------- grafik 2: genis vs dar bant zarf spektrumu (X, yarim yuk, 1. tur) ----------
fig, ax = plt.subplots(4, 2, figsize=(15, 12), sharex=True)
for i, durum in enumerate(DURUM):
    for j, bad in enumerate(BANTLAR):
        o, A = zs[(durum, bad)]
        a = ax[i, j]
        a.plot(o, A[:, 0], color=RENK[durum], lw=0.8)
        for cad, kat in RULMAN.items():
            a.axvline(kat, color="k", ls="--", lw=0.7, alpha=0.6)
            a.text(kat, 1.0, cad, transform=a.get_xaxis_transform(), fontsize=7, ha="center", va="bottom")
        m = (o > 0.2) & (o < 7.5)
        a.set_xlim(0, 7.5); a.set_ylim(0, A[m, 0].max() * 1.1); a.grid(alpha=0.3)
        if j == 0: a.set_ylabel(f"{durum}\nzarf genliği (LSB)")
        if i == 0: a.set_title(f"X, yarım yük, 1. tur: {bad}", pad=14)
for a in ax[-1]: a.set_xlabel("frekans (× dönüş frekansı 1×)")
fig.suptitle("Zarf spektrumu: geniş bant ile dar (2–2,5 kHz) bant")
fig.tight_layout(); fig.savefig(OUT / "zarf_genis_dar.png", dpi=110); plt.close(fig)
np.savez(OUT / "zarf_bant_sonuc.npz", snr=snr, amp=amp, merkez=MERKEZ, durum=durumlar, yuk=yukler, fr=frx)
print("\nkaydedildi:", OUT)
