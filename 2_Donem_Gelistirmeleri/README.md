# 2. Dönem Geliştirmeleri: Üç Eksenli Piezo Titreşim Kara Kutusu (STM32F407)

Asenkron motorlarda titreşim analizi ve arıza teşhisi için kaydedici. Üç piezo kanalı kanal başına 10 kHz ile örneklenir, ham ikili veri olarak SPI üzerinden microSD karta yazılır.

EEM 413 bitirme projesi, Eskişehir Teknik Üniversitesi. Hazırlayan: Eren Özşen. Danışman: Emin Germen.

**Durum (23.12.2026):** Kaydedici çalışıyor; SD yazma çatırtısı SPI kapısıyla giderildi. Kazanç iki adımda düşürüldü (Cf 470 pF → 2 nF → 3,3–3,9 nF) ve motorlar kırpılmadan kaydedildi. 02.12'de sağlam motor ve üç arızalı motor (rulman, kırık rotor çubuğu, rotor eksantrikliği) aynı düzenekle ölçüldü: rulman arızası açıkça (iç bilezik frekansı 5,40 × dönüş frekansı), eksantriklik rotor oluk harmoniğiyle (36 × 1× ve ±1×), kırık çubuk daha zayıf ama tekrarlanabilir bir işaretle (18 × 1×) ayrıştı. 13.12'de mel spektral ve FFT güç yoğunluğu (PSD) öznitelikleriyle sağlam/arızalı sınıflandırma yapıldı: %100, ama her arızadan tek motor olduğu için bu "arıza tanınıyor" kanıtı değil; arızaya özgü frekanslarla kural tabanlı teşhis %90 (rulman için kanıt güçlü, kırık çubuk ve eksantrik için ön bulgu). 16.12'de Y ekseni incelendi: rulman en net Y'de ayrılıyor. Açık sorun: Y kanalında aralıklı temas; eksantrik motorun hiç geçerli Y kaydı yok. Yeniden kayıt yapılmayacak: analiz dört motorda X ve Z ile, Y yalnız geçerli olduğu kayıtlarda.

## Klasör düzeni

Her güncelleme kendi tarihli klasöründe; her klasörde o günü anlatan bir README var.

| Klasör | İçerik |
|---|---|
| [03 11 26 ilk paket ve önceki kayıtlar/](<03 11 26 ilk paket ve önceki kayıtlar/>) | İlk paket: Ekim firmware düzeltmeleri, 18.10 / 21.10 / 01.11 kayıtları, AFE düzenlemeleri, blendajlı kablo; 18.10–16.11 ölçüm tablosu |
| [16 11 26 SPI kapısı güncellemesi/](<16 11 26 SPI kapısı güncellemesi/>) | Danışmanın SPI kapısı: kapı açık/kapalı A/B testi, çatırtının giderilmesi |
| [18 11 26 montaj karşılaştırması/](<18 11 26 montaj karşılaştırması/>) | Hoparlörde eski stil, mıknatıslı ve çift taraflı bantlı montajın karşılaştırması, 100–2500 Hz frekans tepkisi |
| [26 11 26 Cf 2nF hoparlör testi/](<26 11 26 Cf 2nF hoparlör testi/>) | Kazanç düşürüldü (Cf 2 nF), butonla başlayan ve günlük tutan firmware, hoparlörde ses kısma serisi. **Güncel firmware zip'i burada.** |
| [26 11 26 Cf 2nF motor sağlam ve rulman arızalı/](<26 11 26 Cf 2nF motor sağlam ve rulman arızalı/>) | İlk motor veri seti: sağlam ve rulman arızalı motor, üç yük durumu, spektrum ve zarf analizi |
| [02 12 26 Cf 3,3-3,9nF motor dört durum/](<02 12 26 Cf 3,3-3,9nF motor dört durum/>) | Cf ~3,5 nF ile sağlam, rulman arızalı, kırık rotor çubuğu ve rotor eksantrikliği; iki tur, tahta vuruşu, dört durumun ayrışması |
| [13 12 26 öznitelik çıkarma ve sınıflandırma/](<13 12 26 öznitelik çıkarma ve sınıflandırma/>) | 02.12 verisinde mel (log-mel, MFCC) ve PSD öznitelikleri, sağlam/arızalı ve dört durum sınıflandırması, görülmemiş arıza ve yalnız sağlamla anomali testi, kural tabanlı teşhis, zarf bandı seçimi, Y ekseninin katkısı |
| [AFE_DEGISIKLIKLERI.md](AFE_DEGISIKLIKLERI.md) | Analog ön kattaki bütün değişiklikler ve güncel devre |

## Sistem

```
Piezo X/Y/Z → yük yükselteci → ADC1 (PA3, PA1, PA2) → DMA ping-pong tampon → SPI1 → microSD
                                  ↑
                         TIM3, 10 kHz tetik
```

- **Mikrodenetleyici:** STM32F407G-DISC1
- **Örnekleme:** TIM3 ile tetiklenen 3 kanallı ADC taraması, kanal başına 10 kHz, 144 çevrim örnekleme süresi
- **Tampon:** 2 × 4096 çerçeve (48 KB). Her yarı 409,6 ms'de dolar ve SD karta yazılır.
- **Dosya biçimi:** `PIEZOnnn.BIN`, little-endian `uint16`, sıralama `X,Y,Z,X,Y,Z…`
- **Gerilime çevirme:** `V = kod · 2,936 / 4095`. Kartta VDDA = VDD ≈ 2,936 V ölçüldü, 3,3 V değil.
- **Pinler:** X = PA3, Y = PA1, Z = PA2. SD: SCK PA5, MISO PA6, MOSI PA7, CS PA4. PA0 = kaydı başlat/durdur düğmesi.
- **Kullanım (26.11 firmware):** açılışta turuncu LED = hazır; mavi düğme kaydı başlatır ve durdurur. Karttaki `OLAYLAR.TXT` her açılışın reset sebebini, kayıtların başlama/bitişini ve hataları yazar. Hata olunca kırmızı LED hata kodu kadar yanıp söner.

## Zaman çizelgesi

| Tarih | Ne yapıldı | Sonuç |
|---|---|---|
| Ekim | Firmware düzeltmeleri (blok kaybı, tampon, hata algılama) | Veri kaybı yok |
| 18.10 – 03.11 | AFE kapasitörleri, topraklama, blendajlı kablo | SD darbesi X ve Z'de ~10 kat azaldı |
| 16.11 | SPI kapısı | SD yazma çatırtısı tamamen kayboldu |
| 18.11 | Montaj karşılaştırması | Mıknatıs eski stile göre −14…−31 dB, rezonans yok; bant <600 Hz'te −3…−10 dB |
| 25.11 | İlk motor denemesi (Cf 470 pF) | Sinyal ADC sınırlarına dayandı; kart motor çalışırken resetlendi |
| 26.11 | Cf 2 nF (−12,6 dB), firmware: butonla başlatma + günlük + hata kodları | Motorda kırpılma yok; sağlam ve rulman arızalı motor net ayrıldı |
| 02.12 | Cf 3,3–3,9 nF (−17 dB), filtre yine film; dört motor durumu | Rulman açık, kırık çubuk zayıf ama tekrarlanabilir (18×1×), eksantriklik 36×1× ve ±1× yan bantlarıyla ayrıştı; dört durum bant enerjileriyle %100 ayrıştı |
| 10.12 – 13.12 | Öznitelik çıkarma: PSD, log-mel, MFCC, fiziksel; kayıt düzeyinde gruplu doğrulama | Hepsi %100 (p ≤ 0,005); görülmemiş arıza da yakalanıyor, ama yalnız sağlamla eğitilen dedektör aynı sağlam motorun öbür turuna da alarm veriyor → tek sağlam motor sınırı. Kural tabanlı (BPFI, 18×, 36×) %89,6 |
| 16.12 | Y ekseni analizi (Y'si geçerli 23 kayıt) | Rulman en net Y'de ayrılıyor; kırık çubukta Y katkı vermiyor, 18×'in yönü eksene bağlı; bozuk Y'ler kullanılamaz |

## Açık sorunlar

- **Sensör yerleri ideal değil.** Motorda Z fan kapağında, Y etiket plakasında (ince parçalar), X ön kapakta bir silindirin ucunda. (X ile Z'nin yeri 24.12.2026'da düzeltildi; önceki sürümde ters yazılmıştı.) Rulman yatağına yakın sert noktalara taşınması düşünülüyor.
- **5 kHz üstü katlanma.** Anti-alias filtresi tek kutuplu (~2,8 kHz). Arızalı motorda ve inverter anahtarlamasında 5 kHz üstündeki içerik katlanıyor olabilir.
- **Motor kalkışında bir kez tam güç kaybı (POR).** Motor inverterle sürülüyor. Kart motordan ayrı masaya alınıp powerbank'ten beslenince tekrarlanmadı.
- **Kapı açıkken SD yazma süresi ölçülmedi.** Testlerde blok kaybı olmadı.
- **TL074 çalışma noktası.** Kanal çıkışları bias'ın ~120 mV altında; MCP6004'e geçiş henüz yapılmadı.
- **Bilinen firmware hatası.** `fatfs_sd.c:320` satırında `TM_DELAY_Time2()` önünde `!` eksik. SDv1/MMC kartları (≤2 GB) etkiler, SDHC kartları etkilemez.
- **Dosya tarihleri sabit.** Kartta RTC yok; en yeni kaydı numarasından anlayın.

## Sıradaki adımlar

1. Spektrogram grafikleri; 18× ve 36× işaretlerinin her yükte ve iki turda kontrolü
2. Kural ve makine öğrenmesiyle son teşhis sonuçları (X ve Z dört motorda, Y geçerli olduğu yerde)
3. Bitirme tezi

Proje sonrasına kalanlar: Y bağlantısının kalıcı onarımı, birden çok günde alınmış sağlam referansı, MCP6004'e geçiş, daha iyi sensör yerleri.

## Firmware'i kullanma

Güncel proje `26 11 26 Cf 2nF hoparlör testi/Piezo_KaraKutu_2026-11-26.zip` içinde. STM32CubeIDE'de *File → Import → Existing Projects into Workspace* ile `Project_6_uc_Eksen_Piezo_wSPI_eg` klasörünü açıp derleyin. `Debug/` klasörü zip'te yok, CubeIDE derlerken yeniden oluşturur.

## Üçüncü taraf kod

ST HAL/CMSIS ve USB Host kütüphaneleri, Tilen Majerle'nin `tm_stm32` kütüphaneleri ve FatFs kendi lisanslarıyla dosyaların içinde yer alır.
