# -*- coding: utf-8 -*-
# 02.12.2026 motor kayitlari icin ortak tanimlar: kayit listesi, okuma, 1x tahmini, zarf spektrumu.
# Diger betikler: from ortak import *
from pathlib import Path
import numpy as np
from scipy.signal import butter, sosfiltfilt, hilbert

FS = 10000
F1 = 50.0                      # inverter frekansi
# Kayitlar: depodaki 02.12 klasorunun kayitlar/ alt klasoru. Ciktilar bu klasorun yanindaki sonuclar/ klasorune yazilir.
K = Path(__file__).resolve().parents[2] / "02 12 26 Cf 3,3-3,9nF motor dört durum" / "kayitlar"
OUT = Path(__file__).resolve().parents[1] / "sonuclar"
OUT.mkdir(exist_ok=True)

# durum -> [(klasor, desen)], tur sirasiyla. "T[0-9]_" deseni tahta_vurus dosyalarini dislar.
DURUM = {
    "sağlam": [(K / "saglam_motor", "saglam_[0-9]"), (K / "saglam_motor_tekrar", "saglam_T[0-9]")],
    "rulman": [(K / "arizali_motor1", "arizali_[0-9]"), (K / "arizali_motor1_tekrar", "arizali_T[0-9]")],
    "kırık çubuk": [(K / "arizali_motor2_rotor_cubugu", "rotor_[0-9]"), (K / "arizali_motor2_rotor_cubugu_tekrar", "rotor_T[0-9]")],
    "eksantrik": [(K / "arizali_motor3_rotor_eksantrik", "eksantrik_[0-9]"), (K / "arizali_motor3_rotor_eksantrik_tekrar", "eksantrik_T[0-9]")],
}
RENK = {"sağlam": "#2ca02c", "rulman": "#d62728", "kırık çubuk": "#1f77b4", "eksantrik": "#9467bd"}
YUK = {"yuksuz": "yüksüz", "yarimyuk": "yarım yük", "tamyuk": "tam yük"}
ISARET = {"yüksüz": "o", "yarım yük": "s", "tam yük": "^"}
EKSEN = {0: "X: fan kapağı, düşey", 1: "Y: etiket, yatay", 2: "Z: ön kapak, eksenel"}

# Rulman (9 bilye, d/D ~ 0,20) karakteristik frekanslari, 1x katlari
RULMAN = {"BPFI": 5.41, "2×BSF": 4.76, "BPFO": 3.59, "FTF": 0.40}


def kayitlar():
    """[(durum, yuk, tur, Path)] - tahta vurus kayitlari haric, 49 kayit."""
    L = []
    for durum, liste in DURUM.items():
        for tur, (kl, desen) in enumerate(liste, 1):
            for on, yuk in YUK.items():
                for p in sorted(kl.glob(f"{on}_{desen}_*.BIN")):
                    L.append((durum, yuk, tur, p))
    return L


def oku(p):
    """(N,3) float, ortalamasi cikarilmis X,Y,Z ve Y'nin gecerli olup olmadigi."""
    d = np.fromfile(p, dtype="<u2"); d = d[: len(d) // 3 * 3].reshape(-1, 3).astype(float)
    y_gecerli = np.median(d[:, 1]) > 1800 and abs(np.corrcoef(d[:, 0], d[:, 1])[0, 1]) < 0.4
    return d - d.mean(axis=0), y_gecerli


def genlik_spektrumu(d, nfft=None):
    """Hann pencereli tek FFT, genlik (LSB). d: (N,) ya da (N,k)."""
    n = len(d); nfft = nfft or n
    w = np.hanning(n)
    if d.ndim == 1:
        A = np.abs(np.fft.rfft(d * w, n=nfft)) * 2 / w.sum()
    else:
        A = np.abs(np.fft.rfft(d * w[:, None], n=nfft, axis=0)) * 2 / w.sum()
    return np.fft.rfftfreq(nfft, 1 / FS), A


def bir_x(d, alt=44.0, ust=49.8, nfft=2 ** 21):
    """Donus frekansi: X ve Z genlik toplaminin 44-49,8 Hz'teki tepesi (50,0 Hz elektriksel cizgiyi disarida birakir)."""
    f, A = genlik_spektrumu(d[:, [0, 2]], nfft=nfft)
    m = (f > alt) & (f < ust)
    return float(f[m][np.argmax(A[m].sum(axis=1))])


def zarf(d, bant, derece=4):
    """Bant geciren + Hilbert zarfi (ortalamasi cikarilmis)."""
    sos = butter(derece, bant, btype="bandpass", fs=FS, output="sos")
    e = np.abs(hilbert(sosfiltfilt(sos, d, axis=0), axis=0))
    return e - e.mean(axis=0)


def tepe_snr(f, A, f0, arama=None, taban_g=8.0, haric=1.5):
    """f0 cevresindeki en buyuk tepe (genlik) ve yerel tabana orani (dB).
    50 Hz katlarinin +-0,7 Hz'i hem aramadan hem tabandan cikarilir (elektriksel cizgiler).
    A: (nf,) ya da (nf,k)."""
    arama = arama if arama is not None else max(0.007 * f0, 0.4)
    elek = np.abs(f - 50 * np.round(f / 50)) < 0.7
    m = (np.abs(f - f0) <= arama) & ~elek
    if not m.any():
        m = np.abs(f - f0) <= arama
    t = (np.abs(f - f0) <= taban_g) & (np.abs(f - f0) > haric) & ~elek
    tp = A[m].max(axis=0)
    tb = np.median(A[t], axis=0)
    return tp, 20 * np.log10(tp / tb)
