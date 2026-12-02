# -*- coding: utf-8 -*-
# Tahta vurus kaydi: darbeleri bul, hangi kanalda ne kadar, darbe sonrasi spektrum (rezonanslar)
import sys
from pathlib import Path
import numpy as np
from scipy.signal import butter, sosfiltfilt, find_peaks
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
sys.stdout.reconfigure(encoding="utf-8")
FS = 10000
p = Path(sys.argv[1]); OUT = Path(sys.argv[2])
d = np.fromfile(p, dtype="<u2"); d = d[: len(d) // 3 * 3].reshape(-1, 3).astype(float)
med = np.median(d, axis=0); x = d - med
t = np.arange(len(x)) / FS
# darbe tespiti: 10 ms kayan pencerede tepe / calisma halindeki tipik tepe
W = 100
blok = np.abs(x[: len(x) // W * W]).reshape(-1, W, 3).max(axis=1)   # 10 ms tepe
taban = np.median(blok, axis=0)
oran = (blok / taban).max(axis=1)
pk, _ = find_peaks(oran, height=2.5, distance=30)   # en az 300 ms arayla
print(f"{len(x) / FS:.1f} s, calisirken tipik 10 ms tepe X/Y/Z: {'/'.join(f'{v:.0f}' for v in taban)} LSB")
print(f"{len(pk)} darbe bulundu (10 ms tepe, tabanin 2,5 katindan buyuk):")
olay = []
for i in pk:
    s = slice(i * W, i * W + 300)   # darbeden sonraki 30 ms
    tepe = np.abs(x[s]).max(axis=0)
    kirp = ((d[s] >= 4095) | (d[s] <= 25)).sum(axis=0)
    baskin = "XYZ"[np.argmax(tepe / taban)]
    olay.append((i * W, baskin))
    print(f"  t={i * W / FS:5.2f} s  tepe X/Y/Z {'/'.join(f'{v:4.0f}' for v in tepe)}  (taban katı {'/'.join(f'{v:3.1f}' for v in tepe / taban)})  baskın {baskin}  kırpık {'/'.join(str(v) for v in kirp)}")

# darbe spektrumu: darbeden sonraki 51,2 ms (512 ornek) ve rastgele calisma pencereleri
N = 512
w = np.hanning(N); f = np.fft.rfftfreq(N, 1 / FS)
def spek(bas):
    return np.abs(np.fft.rfft((x[bas:bas + N] - x[bas:bas + N].mean(axis=0)) * w[:, None], axis=0)) * 2 / w.sum()
D = np.mean([spek(b) for b, _ in olay if b + N < len(x)], axis=0)
darbe_anlari = np.array([b for b, _ in olay])
rng = np.random.default_rng(0); arka = []
while len(arka) < 200:
    b = rng.integers(0, len(x) - N)
    if np.all(np.abs(darbe_anlari - b) > 3000): arka.append(spek(b))
B = np.mean(arka, axis=0)
print("\nDarbe sonrasi spektrumda calismaya gore en cok artan frekanslar (Hz, darbe/calisma orani):")
for k, e in enumerate("XYZ"):
    r = D[:, k] / B[:, k]; m = f > 100
    idx = np.argsort(r[m])[::-1]
    sec = []
    for j in idx:
        fj = f[m][j]
        if all(abs(fj - s0) > 150 for s0, _ in sec): sec.append((fj, r[m][j]))
        if len(sec) == 5: break
    print(f"  {e}: " + ", ".join(f"{fj:.0f} (x{v:.1f})" for fj, v in sorted(sec)))

fig, ax = plt.subplots(4, 1, figsize=(13, 11))
renk = ["#1f77b4", "#d62728", "#2ca02c"]; ad = ["X: fan kapağı, düşey", "Y: etiket, yatay", "Z: ön kapak, eksenel (mıknatıs)"]
for k in range(3):
    ax[0].plot(t, d[:, k], lw=0.3, color=renk[k], label=ad[k], alpha=0.8)
for b, e in olay:
    ax[0].text(b / FS, 4150, e, ha="center", fontsize=8)
ax[0].axhline(4095, color="k", ls="--", lw=0.7); ax[0].axhline(0, color="k", ls="--", lw=0.7)
ax[0].set_ylim(-150, 4300); ax[0].set_xlabel("zaman (s)"); ax[0].set_ylabel("ADC kodu")
ax[0].set_title("Motor yüksüz çalışırken tezgâha tahtayla vuruş (harfler: darbeyi en çok alan kanal)")
ax[0].legend(loc="lower right", markerscale=20, fontsize=8)
for k in range(3):
    ax[k + 1].semilogy(f, B[:, k], color="gray", lw=1, label="motor çalışıyor (darbesiz)")
    ax[k + 1].semilogy(f, D[:, k], color=renk[k], lw=1.2, label="darbeden sonraki 51 ms")
    ax[k + 1].set_xlim(0, 5000); ax[k + 1].grid(alpha=0.3, which="both"); ax[k + 1].set_ylabel(f"{ad[k]}\ngenlik (LSB)")
    ax[k + 1].legend(loc="upper right", fontsize=8)
ax[3].set_xlabel("frekans (Hz)")
fig.tight_layout(); fig.savefig(OUT / "tahta_vurus.png", dpi=120)
print("grafik:", OUT / "tahta_vurus.png")
