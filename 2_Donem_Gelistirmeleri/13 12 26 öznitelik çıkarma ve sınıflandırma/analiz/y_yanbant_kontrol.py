# -*- coding: utf-8 -*-
# Denetim: Y'deki 1x +- Fp yan bandi gercek bir cizgi mi? Mutlak genlik (LSB), yerel taban, yanlis-frekans kontrolu, rulmanli motor kontrolu.
import sys
from ortak import *
sys.stdout.reconfigure(encoding="utf-8")
print("Y kanalı, yalnız geçerli kayıtlar. Genlik LSB. taban = 1×'in ±(1,5–12) Hz çevresinin medyanı (50 Hz ±0,4 ve yan bantlar hariç)")
print("kontrol = aynı tepe araması 1× ± q·Fp'de, q = 0,6 / 0,8 / 1,25 / 1,5 (fiziksel anlamı yok), en büyüğü")
print(f"{'durum':12s} {'yük':9s} tur   1× Hz   Fp    1×gen   alt    üst   taban  kontrol | alt/üst tepe konumu (Fp'ye göre)")
for durum, yuk, tur, p in kayitlar():
    d, g = oku(p)
    if not g or durum == "eksantrik": continue
    fr = bir_x(d); Fp = 2 * (F1 - fr)
    f, A = genlik_spektrumu(d[:, 1], 2 ** 20)
    elek = np.abs(f - 50) < 0.4
    def tp(f0, ar=0.2):
        m = np.abs(f - f0) <= ar
        return A[m].max(), f[m][A[m].argmax()]
    (a1, _), (al, fa), (us, fu) = tp(fr, 0.15), tp(fr - Fp), tp(fr + Fp)
    u = np.abs(f - fr)
    m = (u > 1.5) & (u < 12) & ~elek & (np.abs(u - Fp) > 0.5)
    kon = max(tp(fr + s * q * Fp)[0] for s in (-1, 1) for q in (0.6, 0.8, 1.25, 1.5) if abs(fr + s * q * Fp - 50) > 0.6)
    print(f"{durum:12s} {yuk:9s}  {tur}  {fr:6.2f} {Fp:5.2f} {a1:7.1f} {al:6.2f} {us:6.2f} {np.median(A[m]):6.2f} {kon:7.2f}  | {(fa - fr) / Fp:+.2f} {(fu - fr) / Fp:+.2f}  (süre {len(d) / FS:.1f} s)")
