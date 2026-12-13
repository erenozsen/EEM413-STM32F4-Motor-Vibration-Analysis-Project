# 13.12.2026: öznitelik çıkarma ve sağlam/arızalı sınıflandırma

02.12.2026 veri seti (`../02 12 26 Cf 3,3-3,9nF motor dört durum/`) üzerinde öznitelik çıkarma ve sınıflandırma:

- **mel spektral** öznitelikler (log-mel, MFCC)
- **FFT güç yoğunluğu** (Welch PSD) öznitelikleri
- karşılaştırma için arıza mekanizmasından gelen **fiziksel** öznitelikler
- zarf analizi için bant seçimi

Veri: 49 kayıt, tahta vuruşu kayıtları hariç. Dört durum var: sağlam (12), rulman (13), kırık çubuk (12) ve eksantrik (12). Her durum üç yükte ve iki turda ölçüldü.

Yalnız **X ve Z** kanalları kullanıldı. Y eksantrik motorun hiçbir kaydında geçerli değil; diğer motorlarda da kısmen geçersiz (bkz. 02.12 README).

## Yöntem

**Pencereler:** Her kayıt 2 s'lik pencerelere bölündü, kaydırma 1 s. Toplam 434 pencere var ve her pencere bir örnek.

**Doğrulama:** Aynı kaydın pencereleri hiçbir zaman hem eğitimde hem testte yer almıyor. İki şema kullanıldı:

- **Tur dışarıda:** bir turla eğit, öbür turu tahmin et.
- **Yük dışarıda:** iki yükle eğit, hiç görülmemiş üçüncü yükü tahmin et.

Kayıt düzeyindeki sonuç, pencerelerin çoğunluk oyudur.

**Permütasyon testi:** Etiketler kayıt düzeyinde karıştırıldı ve aynı doğrulama 200 kez tekrarlandı.

**Modeller:** Lojistik regresyon (C = 0,1, standartlaştırılmış) ve rastgele orman (300 ağaç). İkili görevde sınıflar dengelendi ve dengeli doğruluk raporlandı.

### Öznitelik kümeleri (kanal başına)

| Küme | Nasıl | Sayı |
|---|---|---|
| PSD 100 Hz bant | Welch PSD (nperseg 2048, 4,9 Hz çözünürlük); 0–5 kHz arası 50 eşit bandın log gücü (dB) | 50 |
| PSD şekil | Yukarıdakinden pencerenin ortalama log gücü çıkarılır; piezo kazancından bağımsız | 50 |
| log-mel | STFT (2048 / 512) → 40 üçgen mel süzgeci (0–5 kHz) → log; kareler üzerinde ortalama | 40 |
| MFCC | log-mel'in DCT'si, ilk 13 katsayı; ortalama + std | 26 |
| MFCC c0 hariç | c0 genel seviyedir; c1–c12 yalnız spektral şekli taşır, kazançtan bağımsız | 24 |
| 10 bant | 20 Hz – 4,9 kHz arası 10 oktav benzeri bandın enerjisi (dB); 02.12 `ayrisma.py` ile aynı | 10 |
| Fiziksel | aşağıdaki listeye bakın | 27 (toplam) |

**Fiziksel öznitelikler:**

- kayma
- basıklık, tepe faktörü
- 1×, 2×, 17×, 18×, 36×, 35×+37× ve 100 Hz çizgilerinin kanal RMS'ine oranı
- zarf spektrumunda BPFI, 2×BSF, BPFO ve FTF modülasyon derinliği

Mel süzgeçleri 1 kHz'in altında ~40 Hz, üstünde 150–300 Hz genişliğinde. Bu yüzden 1×, BPFI ya da 18× gibi tek tek çizgileri göremezler; spektrumun yalnız kaba şeklini, yani gövde rezonanslarını görürler.

## Sonuçlar

### 1. Mel ve PSD ile sınıflandırma: %100

Tablodaki değerler dengeli doğruluk; tur dışarıda ve yük dışarıda aynı çıktı. Ayrıntılar `ciktilar/mel_psd_cikti.txt` dosyasında.

| Öznitelik | İkili sağlam/arızalı | Dört durum |
|---|---|---|
| PSD 100 Hz bant | %100 | %100 |
| PSD şekil (kazançsız) | %100 | %100 |
| log-mel 40 | %100 | %100 |
| MFCC 13 | %100 | %100 |
| MFCC c0 hariç (kazançsız) | %100 | %100 |
| 10 bant | %98,5–100 | %100 |
| Fiziksel | %99,4–100 | %98,3–99,8 |

- Kayıt düzeyinde 48–49/49 kayıt doğru.
- **Permütasyon testi:** karıştırılmış etiketlerle ortalama %48–52, en yüksek %74–78 → p ≤ 0,005.

Ortalama profiller `grafikler/mel_psd_profiller.png` dosyasında.

### 2. Görülmemiş arıza

Model sağlam + iki arızayla eğitildi. Test kümesi: üçüncü arıza ve sağlamın öbür turu.

| Öznitelik | Rulman yakalanıyor | Kırık çubuk yakalanıyor | Eksantrik yakalanıyor | Sağlamda yanlış alarm |
|---|---|---|---|---|
| PSD 100 Hz bant | %100 | %96 | %100 | %0 |
| log-mel 40 | %100 | %83 | %100 | %0 |
| MFCC c0 hariç | %100 | %100 | %100 | %0 |
| Fiziksel | %100 | **%1** | %93 | %0–1 |

- Spektral öznitelikler, hiç görmedikleri arızayı da "arızalı" buluyor.
- Fiziksel öznitelikler arızaya özgü oldukları için görülmemiş kırık çubuğu yakalamıyor.

### 3. Yalnız sağlam motorla eğitilen anomali dedektörü

Gerçek bir cihazda elimizde arızalı veri olmaz. Bu yüzden bir de yalnız sağlam veriyle çalışan bir dedektör denendi:

- **Referans:** sağlam motorun bir turu, aynı yük.
- **Skor:** özniteliklerin ortalama z²'si.
- **Eşik:** referansın bir kaydıyla kurulup öbür kaydıyla ölçülen skorların %99'u.

| Öznitelik | AUC | Arıza yakalama | Sağlamın öbür turunda yanlış alarm |
|---|---|---|---|
| PSD, log-mel, MFCC | 1,00 | %100 | **%100** |
| Fiziksel | 0,99 | %100 | %81 |

`grafikler/mel_psd_anomali.png` dosyasında skorlar eşiğe göre gösteriliyor:

- Arızalar eşiğin 100–500 katında.
- **Aynı sağlam motorun öbür turu da eşiğin 5–10 katında.**

Yani bir oturumdan kurulan sağlam referansı, aynı motorun bir saat sonraki ölçümüne bile taşınmıyor. Turlar arasındaki değişim (sensör teması, montaj), tur içindeki değişimden çok büyük. Gerçek uygulamada sağlam referans birçok oturumdan kurulmalı.

### 4. Arızaya özgü tek göstergeyle kural tabanlı teşhis

Her arıza için tek bir gösterge kullanıldı (`analiz/kural.py`, `grafikler/kural_gostergeler.png`):

| Arıza | Gösterge |
|---|---|
| Rulman | X zarfında BPFI modülasyon derinliği |
| Kırık çubuk | X 18×/RMS |
| Eksantrik | X 36×/RMS |

**Karar kuralı:**

- Her gösterge, öbür turun aynı yükteki sağlam pencerelerine göre z-puanına çevrilir.
- Hiçbir z 3'e ulaşmıyorsa sonuç "sağlam"; ulaşanlar varsa z'si en büyük olan arıza.

**Sonuç:** %89,6 doğru; yalnız arıza var/yok sorusunda %92,2.

**Zayıf yerler:**

- Sağlam motorun yüksüz pencerelerinin %31'i "rulman" çıkıyor. Sağlam motorda da küçük bir 5,39× çizgisi var.
- Eksantrik tam yükte %52; 36× tam yükte küçülüyor.

Sağlam referansı bütün yüklerden alınınca doğruluk %64,7'ye düşüyor. Göstergeler yükle kayıyor; yük ise kaymadan bilinebilir.

BPFI teoriden geliyor. 18× ve 36× ise bu veride bulundu; teoriyle uyumlular ama önceden seçilmiş değiller.

### 5. Zarf analizi bandı

`analiz/zarf_bant.py`, `grafikler/zarf_bant_taramasi.png`, `grafikler/zarf_genis_dar.png`

**Yöntem:** 500 Hz'lik bir bant 300 Hz – 4,9 kHz arasında kaydırıldı.

- Rulmanlı motorun BPFI'si 13 kaydın hepsinde 5,385–5,387 × 1× (teorik değer 5,41).
- **Tepe/taban oranı (dB) rulman göstergesi olarak işe yaramıyor.** Sağlam motorun zarf tabanı çok düşük (~0,2 LSB) ve küçük 5,39× çizgisi de 10–26 dB oran veriyor. Bunun yerine mutlak genlik ya da modülasyon derinliği kullanılmalı.
- Tahta vuruşundan seçilen 2–2,5 kHz bandı FTF'yi çok temizliyor (ayırt etme payı X'te −2,6 → +19,9 dB), BPFI'yi ise biraz kötüleştiriyor.
- **Karar:** ana bant 1–4,5 kHz kalıyor; FTF için 2–2,5 kHz ek gösterge.
- Taramanın en iyi bandı (3,7–4,3 kHz) sonradan seçilmiş ve anti-alias köşesinin üstünde olduğu için kullanılmadı.
- Spektral basıklık her yerde küçük. Rulman arızası belirgin darbeli değil; basıklık ve tepe faktörü bu motorlarda ayırt etmiyor.

`grafikler/anlatim_zarf_adim_adim.png` zarf analizinin adımlarını gerçek veriyle gösteriyor: ham sinyal → spektrum → süzme ve zarf → zarf spektrumu.

## Yorum ve sınırlar

- **Her durum tek bir fiziksel motor ve tek bir sağlam motor var** (okulun bilerek bozulmuş arıza setinde her arızadan bir motor). Bu yüzden %100 doğruluk "dört motor birbirinden ayrılıyor" demek; "dört arıza tanınıyor" anlamına gelmiyor.
- Spektral öznitelikler (mel, PSD) büyük olasılıkla "bu sağlam motora benzemiyor"u öğreniyor. Bunun iki göstergesi var:
  - görülmemiş arızanın da yakalanması
  - aynı sağlam motorun öbür turunun bile anomali sayılması
- Aynı sorun literatürde CWRU rulman veri seti için tartışılıyor: tek sağlam rulman olması doğruluğu şişiriyor (Hendriks vd. 2022; [arXiv 2509.22267](https://arxiv.org/abs/2509.22267); [arXiv 2407.14625](https://arxiv.org/abs/2407.14625)).
- **"Arıza tanınıyor" iddiasının dayanağı** bu yüzden sınıflandırıcı değil, şunlar:
  - teoriyle örtüşen arıza frekansları (BPFI 5,386× ↔ teorik 5,41×; 18× ve 36× ile ±1× yan bantları)
  - bunlarla kurulan kural tabanlı teşhis (%90)
- Literatürde mel/MFCC titreşimle rulman teşhisinde kullanılıyor; örneğin [mel-scalogram + YSA (Sensors 2024)](https://www.ncbi.nlm.nih.gov/pmc/articles/PMC11598819/), [MFCC + GMM (Archives of Acoustics 2020)](https://journals.pan.pl//Content/116319/PDF/aoa.2020.133149.pdf). Ancak mel ölçeği kulak için tasarlandı; titreşimde doğrusal PSD bantlarından üstün olduğuna dair bir işaret bu veride yok (ikisi de %100).

## Sıradakiler

1. Y'nin geçerli olduğu kayıtlarla üç eksenli karşılaştırmalar:
   - sağlam ↔ rulman (sağlam 6, rulman 8 kayıt)
   - sağlam ↔ kırık çubuk (kırık çubuk 9 kayıt)
2. Kırık çubuk için ince 1× ± Fp analizi (Y'de 1× zarfının Fp'de modülasyonu).
3. Sağlam referansını birden çok oturumdan kurmak: aynı motoru farklı günlerde ve sensörleri yeniden takarak ölçmek.
4. Günler arası test: 26.11 kayıtlarını (Cf 2 nF, farklı montaj) 02.12 ile eğitilmiş modelle tahmin etmek.

## Dosyalar

| Klasör / dosya | İçerik |
|---|---|
| `analiz/ortak.py` | kayıt listesi, okuma, 1× tahmini, zarf, tepe ölçümü. Kayıtları `../02 12 26 Cf 3,3-3,9nF motor dört durum/kayitlar/`'dan okur; çıktıları `sonuclar/` klasörüne yazar. |
| `analiz/zarf_bant.py` | zarf bandı taraması, geniş ↔ dar bant |
| `analiz/siniflandirma.py` | 10 bant ve fiziksel özniteliklerle sınıflandırma, permütasyon testi, öznitelik önemi. `kural.py` ve `mel_psd.py`'den önce çalıştırılmalı (`oznitelikler.npz` üretir). |
| `analiz/kural.py` | kural tabanlı teşhis |
| `analiz/mel_psd.py` | PSD, log-mel ve MFCC öznitelikleri; ikili, dört durum, görülmemiş arıza, anomali, permütasyon |
| `analiz/anlatim_zarf.py` | zarf analizi adımları grafiği |
| `grafikler/` | yukarıda anılan 8 grafik |
| `ciktilar/` | betiklerin ekran çıktıları (tablolar) |

**Çalıştırma sırası:** `zarf_bant.py`, `siniflandirma.py`, `kural.py`, `mel_psd.py`.

**Gerekenler:** Python 3, numpy, scipy, scikit-learn, matplotlib. Mel süzgeç bankası elle yazıldı, librosa gerekmez.
