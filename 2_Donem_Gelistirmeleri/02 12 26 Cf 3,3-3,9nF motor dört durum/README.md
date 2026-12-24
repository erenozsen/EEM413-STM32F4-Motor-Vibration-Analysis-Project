# 02.12.2026, Cf 3,3–3,9 nF: sağlam motor ve üç arızalı motor

Aynı gün, aynı düzenekle dört motor durumu ölçüldü: **sağlam**, **rulman arızalı** (motor1), **kırık rotor çubuğu** (motor2, 18 çubuğun 5'i kırık) ve **rotor eksantrikliği** (motor3). Her motorda yüksüz, yarım yük ve tam yük, her durumdan iki kayıt; her motor iki tur ölçüldü. İkinci turların sonunda motor yüksüz çalışırken tezgâha tahtayla üç yönde vuruldu.

Arızalı motorların klemens kutusundaki laboratuvar etiketleri (`fotograflar/*_etiket_ve_X.jpg`):

| Bu klasördeki ad | Laboratuvar etiketi | Etikette yazan |
|---|---|---|
| motor1 (rulman) | -1- | "Rulman arızalı, ses" |
| motor2 (kırık çubuk) | -4- | "5 tane rotor çubuğu kırık" |
| motor3 (eksantrik) | -2- | "Rulman arızası, Ekzantrik" |

Motor3'ün etiketi eksantrikliğin rulman arızasından kaynaklandığını söylüyor; bu, aşağıdaki analizde motor3'te hem rulman frekanslarının hem de eksantriklik işaretinin görülmesiyle uyumlu.

## Düzenek

- **Motorlar:** GAMAK 3 fazlı asenkron, 2 kutuplu, inverterle 50 Hz. Rulmanlar 9 bilyeli.
- **AFE (01.12'de değişti):** TL074, 9 V pil, Rf 8 MΩ. Anti-alias filtresi yeniden 2 × 1 nF film (~3,6 kHz).

  | Kanal | Pin | ADC jumper | Cf (film, ölçülen) | 26.11'e (2 nF) göre | 470 pF'a göre | Alt köşe |
  |---|---|---|---|---|---|---|
  | X | PA3 | gri | 3,46 nF | −4,8 dB | −17,3 dB | ~5,8 Hz |
  | Y | PA1 | beyaz | 3,27 nF | −4,3 dB | −16,8 dB | ~6,1 Hz |
  | Z | PA2 | sarı | 3,88 nF | −5,8 dB | −18,3 dB | ~5,1 Hz |

- **Montaj (26.11 ile aynı yerler):** X ön kapak, kaplin / yük tarafı (bant, eksenel), Y gövde yanındaki etiket plakası (bant, yatay), Z arka fan kapağının üstü (mıknatıs, düşey). **Düzeltme (24.12.2026):** X ile Z'nin yeri önceki sürümde ters yazılmıştı; metin, grafik etiketleri ve fotoğraf adları düzeltildi. Kayıtlar, kanal–pin eşleşmesi ve sayılar değişmedi. Fotoğraflar `26 11 26 Cf 2nF motor sağlam ve rulman arızalı/fotograflar/`.
- **Firmware:** butonla başlatma, `OLAYLAR.TXT`, hata kodlu kırmızı LED. Bütün kayıtlar butonla başlayıp durdu, blok kaybı ve reset yok. Kart motordan ayrı masada, powerbank'ten beslendi.

## Kayıtlar (`kayitlar/`)

Biçim: `uint16` X,Y,Z,X,Y,Z… (10 kHz). Her klasörde o turun `OLAYLAR.TXT`'si var. Dosya adları: `{yuksuz,yarimyuk,tamyuk}_<durum>_<tekrar>_XYbant_Zmiknatis_Cf3nF_PIEZOnnn.BIN`.

| Klasör | Durum | Kayıt | Y |
|---|---|---|---|
| `saglam_motor/` | sağlam, 1. tur | 6 | **geçersiz** |
| `saglam_motor_tekrar/` | sağlam, 2. tur | 6 + tahta | geçerli |
| `arizali_motor1/` | rulman, 1. tur | 6 | geçerli |
| `arizali_motor1_tekrar/` | rulman, 2. tur | 7 (tam yük 3) + tahta | 5 kayıtta geçersiz |
| `arizali_motor2_rotor_cubugu/` | kırık çubuk, 1. tur | 6 | 3 kayıtta geçersiz |
| `arizali_motor2_rotor_cubugu_tekrar/` | kırık çubuk, 2. tur | 6 + tahta | geçerli |
| `arizali_motor3_rotor_eksantrik/` | eksantrik, 1. tur | 6 | **geçersiz** |
| `arizali_motor3_rotor_eksantrik_tekrar/` | eksantrik, 2. tur | 6 + tahta | **geçersiz** |

**Y kanalı sorunu:** "geçersiz" kayıtlarda Y'nin orta noktası ~1880 yerine ~1660'a kayıyor ve Y, X'in ~0,4–0,5 katı bir kopyası oluyor (X–Y korelasyonu 0,7–0,9; normalde ~0). Y piezosu op-amp girişine ulaşmıyor, boşta kalan giriş X'i kapasitif olarak alıyor: aralıklı bir temas. Analizlerde bu kayıtların Y'si kullanılmadı.

**Kırpılma:** pratikte yok. Rulmanlı motorda X kayıt başına 0–40 örnek (≤ %0,04), tahta vuruşlarında birkaç örnek.

**WAV (`wav/`):** motor başına bir zip (`wav_saglam.zip`, `wav_rulman.zip`, `wav_kirik_cubuk.zip`, `wav_eksantrik.zip`). Her kaydın X/Y/Z kanalı, hepsinde aynı kazanç (1 LSB = 14,58; önceki klasörlerle aynı), motorlar kulakla karşılaştırılabilir.

## Sonuçlar

Dönüş frekansı (1×) ve kayma, sağlam motor: yüksüz 49,5 Hz (%0,9), yarım yük 48,2 Hz (%3,5), tam yük 46,6 Hz (%6,8).

### Rulman arızası: açık (`grafikler/rulman/`)

- Toplam titreşim (RMS) sağlama göre X'te 5–7 kat, Y'de 2–4 kat, Z'de 1–2 kat. En büyük artış 2–3 kHz'te (X 13–14 kat, Z 6–12 kat).
- Zarf spektrumunda yalnız arızalıda: iç bilezik **BPFI 5,40 × 1×** (ve ±1× yan bantları), bilye **2×BSF 4,75×**, kafes **FTF 0,40×**. 9 bilyeli rulman için hesaplanan değerlerle (d/D ≈ 0,20) uyumlu. 26.11'deki (Cf 2 nF) sonuçla aynı.
- Aynı gün iki tur: aynı yükteki kayıtların spektral benzerliği X'te 0,69–0,91, Z'de 0,74–0,94; farklı yüklerde 0,44 / 0,58.
- Tahta vuruşları kaydın toplam enerjisini değiştirmiyor (+0,1 dB); yalnız < 100 Hz'i büyütüyor. Rulman çizgileri etkilenmiyor.

### Kırık rotor çubuğu: zayıf ama tekrarlanabilir (`grafikler/kirik_cubuk/`)

- **Rotor çubuğu geçiş frekansı 18 × 1×** X'te yükle büyüyor: 3 → 11 → 22 LSB (sağlam 1 → 2 → 3,5); Z'de tam yükte ~47 (sağlam 7). İki turda aynı.
- Kayma biraz yüksek: tam yük %7,2–7,4 (sağlam %6,8).
- Klasik 1× ± kutup geçiş (2·s·50 Hz) yan bantları sağlamdan ayırt edilemedi. Kırık çubuk için akım ölçümü (MCSA) daha uygun.

### Rotor eksantrikliği: özgün bir işaret var (`grafikler/eksantrik/`)

- Arıza bildirilmeden kör analiz edildi; tahmin "rulman, iç bilezik, motor1'den hafif" oldu. Zarf spektrumunda motor1'deki iç bilezik frekansı **5,40×** ve ±1× yan bantları ile kafes frekansı **0,40×** bu motorda da iki turda görülüyor. Etiket ("Rulman arızası, Ekzantrik") eksantrikliğin rulmandan kaynaklandığını gösterdiği için bu tahmin arızanın kaynağını yakalamış, eksantrikliği ise kaçırmıştı.
- **Ayırt edici işaret:** X'te **36 × 1× (2 × 18 çubuk, rotor oluk geçişinin 2. harmoniği)** yalnız bu motorda büyük: yüksüz 35–53, yarım yük 25–86 LSB (sağlam ve diğer arızalarda ≤ 4). Yanında **±1× yan bantları (35×, 37×)** 11–30 LSB: dinamik eksantrikliğin beklenen işareti. Yüklüyken X'te ~36,6 × 1× (1,70–1,77 kHz) 79–182 LSB'lik bir çizgi daha.
- 2·f1 = 100 Hz (statik eksantriklik) biraz yüksek (X 4–6, sağlam 1–2) ama diğer arızalı motorlarda da yükselmiş; özgün değil.

### Dört durum birlikte (`grafikler/genel/`)

- X ve Z'nin 10 frekans bandındaki enerjisiyle (dB) 49 kayıt: en yakın merkez sınıflandırma, birini dışarıda bırakınca **%100**, bir turu tamamen dışarıda bırakınca da **%100** doğru. Eksantrik en çok rulmanlıya yakın.
- **Sınır:** her durum ayrı bir fiziksel motor. Sınıflandırıcı arızayı değil motoru da tanıyor olabilir; kesin sınama için aynı arızanın başka bir motorda tanınması gerekir.

### Tahta vuruşu (`grafikler/*/..._tahta_vurus.png`)

Sağlam ve rulmanlı motorda en çok uyarılan frekans ~332 Hz (tezgâh/motor rezonansı); kırık çubuklu motorda X ~742 Hz, Z ~508 Hz. Rulman darbelerinin uyardığı ~2,2 kHz bölgesi zarf analizinde bant seçimi için aday.

## Fotoğraflar ve videolar

**`fotograflar/`:** her arızalı motorun genel görünümü (`*_genel.jpg`; Z fan kapağı üstünde, Y etiket plakasında) ve klemens kutusu etiketiyle X'in ön kapaktaki bantlı montajı (`*_etiket_ve_X.jpg`). Sağlam motorun montaj fotoğrafları `26 11 26 Cf 2nF motor sağlam ve rulman arızalı/fotograflar/`.

**`videolar/`:** telefon videoları, sesli. Tarayıcıda oynasın ve GitHub'ın 25 MB sınırına sığsın diye H.264 720p'ye dönüştürüldü (asıllar HEVC, 9–39 MB). Motor eşleşmesi çekim saatine göre yapıldı (fotoğraf saatleri: rulman 14:01, kırık çubuk 14:58, eksantrik 15:25).

| Dosya | Çekim | İçerik |
|---|---|---|
| `1_rulman_calisirken.mp4` | 14:13 | rulmanlı motor çalışırken (sesli) ve kayıt düzeneği |
| `2_rulman_tahta_vurusu_a.mp4`, `3_rulman_tahta_vurusu_b.mp4` | 14:15 | rulmanlı motorda tezgâha tahta vuruşu |
| `4_saglam_calisirken.mp4`, `5_saglam_calisirken_ve_duzenek.mp4` | 14:33–14:34 | sağlam motor çalışırken, düzenek |
| `6_saglam_tahta_vurusu.mp4` | 14:40 | sağlam motorda tahta vuruşu |
| `7_kirik_cubuk_tahta_vurusu.mp4` | 15:05 | kırık çubuklu motorda tahta vuruşu |
| `8_eksantrik_tahta_vurusu.mp4` | 15:36 | eksantrik motorda tahta vuruşu |

## Sınırlar ve sıradakiler

- **Y kanalı aralıklı kopuyor;** breadboard girişi ve piezo lehimi kalıcı olarak düzeltilmeli.
- Sensör yerleri ideal değil (fan kapağı ve etiket plakası ince parçalar). Günler arasında piezolar yeniden yapıştırılınca bant genlikleri 0,13–4,3 kat değişti; karşılaştırmalar aynı gün yapılmalı.
- Anti-alias filtresi tek kutuplu; 5 kHz üstü (rulman gürültüsü, inverter anahtarlaması) katlanabilir.
- Kırık çubuk ve eksantriklik için akım ölçümü (MCSA) ve daha uzun kayıtlar (~60 s) önerilir.

## Analiz betikleri (`analiz/`)

Kayıt yolları bu klasörün `kayitlar/` klasörüne göre ayarlı. Bazı betikler grafiklerini kayıt klasörlerine yazar.

| Betik | Ne yapar |
|---|---|
| `motor_ozet.py <BIN>…`, `kirp2.py <klasör>`, `pay2.py <klasör>` | süre, kırpılma, ADC payı, 1× ve harmonikler |
| `ykontrol3.py <klasör>` | Y'nin geçerliliği (X–Y korelasyonu, orta nokta) |
| `spektrum_yuk2.py <klasör> <çıktı> <başlık> <png>` | bir motorun yüke göre spektrumu |
| `saglam_arizali.py <sağlam> <arızalı> <çıktı>` | RMS, bant enerjileri, harmonikler, zarf spektrumu ve grafikler |
| `tekrar_karsilastir.py`, `benzerlik.py` | iki tur arasındaki benzerlik, tahta ↔ normal |
| `vurus.py <BIN> <çıktı>` | tahta darbelerini bulur, darbe sonrası spektrum |
| `rotor2.py` | kayma, 1× ± Fp, 18 × 1× ve yan bantları |
| `teshis.py`, `eksantrik.py`, `eks_zarf.py`, `eks_oluk.py` | eksantrik motorun kör ve hedefli analizi |
| `ayrisma.py` | dört durumun spektrumu, PCA haritası, sınıflandırma |
