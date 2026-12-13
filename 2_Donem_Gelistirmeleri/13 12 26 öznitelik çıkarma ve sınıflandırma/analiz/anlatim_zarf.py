# -*- coding: utf-8 -*-
# Anlatim icin: zarf analizinin adimlari, gercek veriyle (sagam ve rulmanli motor, yuksuz, 2. tur, X kanali).
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from scipy.signal import butter, sosfiltfilt, hilbert
from ortak import *

L = kayitlar()
sec = {}
for durum in ("sağlam", "rulman"):
    sec[durum] = [p for (d, y, t, p) in L if d == durum and y == "yüksüz" and t == 2][0]

BANT = (1000, 4500)
sos = butter(4, BANT, btype="bandpass", fs=FS, output="sos")
fig, ax = plt.subplots(4, 1, figsize=(11, 13))
t0, sure = 2.0, 0.1                       # gosterilen zaman araligi (s)
i0, i1 = int(t0 * FS), int((t0 + sure) * FS)
tt = (np.arange(i0, i1) - i0) / FS * 1000

for durum, p in sec.items():
    d, _ = oku(p)
    x = d[:, 0]
    r = bir_x(d)
    renk = RENK[durum]
    ax[0].plot(tt, x[i0:i1], color=renk, lw=0.8, label=f"{durum} ({p.name[:24]}…)",
               zorder=3 if durum == "sağlam" else 2)
    f, A = genlik_spektrumu(x)
    ax[1].semilogy(f, np.convolve(A, np.ones(50) / 50, "same"), color=renk, lw=0.9, label=durum)
    s = sosfiltfilt(sos, x)
    e = np.abs(hilbert(s))
    if durum == "rulman":
        ax[2].plot(tt, s[i0:i1], color="0.6", lw=0.6, label="1–4,5 kHz süzülmüş sinyal")
        ax[2].plot(tt, e[i0:i1], color=renk, lw=1.5, label="zarf (Hilbert)")
    fe, Ae = genlik_spektrumu(e - e.mean())
    ax[3].plot(fe / r, Ae, color=renk, lw=1.0, label=f"{durum} (1× = {r:.2f} Hz)")

ax[0].set(title="1) Ham sinyal (X kanalı, 100 ms): sağlamda düzgün, rulmanlıda büyük ve 'pürüzlü'",
          xlabel="zaman (ms)", ylabel="LSB")
ax[1].set(title="2) Doğrudan spektrum: rulmanlıda enerji 1–4,5 kHz'te yükselmiş (darbelerin uyardığı rezonanslar)",
          xlabel="frekans (Hz)", ylabel="genlik (LSB, yumuşatılmış)", xlim=(0, 5000))
ax[1].axvspan(*BANT, color="orange", alpha=0.15, label="zarf bandı 1–4,5 kHz")
ax[2].set(title="3) Rulmanlı: bandı süz (gri), zarfını çıkar (kırmızı). Gözle düzenli tekrar seçilmiyor; tekrar ancak 4. panelde görünür",
          xlabel="zaman (ms)", ylabel="LSB")
ax[3].set(title="4) Zarfın spektrumu: tümseklerin tekrar frekansı = rulman arıza frekansları",
          xlabel="frekans (dönme frekansının katı, ×1×)", ylabel="genlik (LSB)", xlim=(0, 7), ylim=(0, None))
for ad, k in {"FTF": 0.40, "1×": 1.0, "2×": 2.0, "2×BSF": 4.76, "BPFI": 5.386}.items():
    ax[3].axvline(k, color="k", ls=":", lw=0.8)
    ax[3].text(k, ax[3].get_ylim()[1] * 0.95, " " + ad, fontsize=9, va="top")
for a in ax:
    a.legend(loc="upper right", fontsize=8)
    a.grid(alpha=0.3)
fig.tight_layout()
fig.savefig(OUT / "anlatim_zarf_adim_adim.png", dpi=110)
print("kaydedildi")
