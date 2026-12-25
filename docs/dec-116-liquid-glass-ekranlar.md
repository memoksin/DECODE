# DEC-116 — Onaylanan Liquid Glass tasarımını ekranlara uygula

Durum: 4/5 ekran hazır (23 Aralık 2026, İrem + agent). Developer akışı (Consent, Calibration, Code) baştan sona çalışıyor; Replay sırada. Canlı sonuç ekranı yapılmıyor; yerine Interviewer bitiş ekranı ve örnek PDF rapor var (25 Aralık, `docs/dec-85-sonuc-raporu.md`).

## Sonuç

- **Tasarım:** `docs/ui/liquid-glass/` önizlemesi. Ekip onayı: İrem'in aktardığı karar (23 Aralık 2026); Burcu'nun onayı DEC-23'te yazılı.
- **Developer ekranları tek sayfada:** `experiments/dec-116/session.html`. Ayrı sayfaya geçmek kamerayı kapatır ve onayda başlayan kaydı keserdi. Ekran sırası `session.js`, ortak görünüm `glass.css`, arka plan `wall.svg`. Eski sayfalar (DEC-90 vb.) değişmedi.
- **Consent (`consent.js`):** DEC-90'ın davranışı korunuyor; kamera yalnız *Accept* sonrası istenir.
- **Calibration (`calibration.js`):** DEC-69'un akışı korunuyor (9 nokta, en fazla 3 deneme). Kayıt başlayınca kendiliğinden açılır. Hata değeri hâlâ simüle; ekranda yazıyor.
- **Kontrol noktaları (İrem kararı, 23 Aralık):** DEC-70 kayıt sayfasıyla aynı: okumadan önce 4, okumadan sonra aynı 4 nokta (0,3 / 0,7). İki tur arasındaki fark, okuma sırasındaki kaymayı ölçmek için. DEC-69'da yalnız önce 1 nokta vardı.
- **Code (`code.js`):** DEC-83'ün orijinal görselleri değişmeden, düz beyaz zeminde. Yalnız çerçeve yeni. MiroTalk çubukları olmadığı için panel DEC-83'tekinden büyük.
- **Okumanın sonu (yeni):** *Finish reading* düğmesi kaydı durdurur, kamerayı kapatır, "Thank you" ekranını açar. DEC-83'te bitiş yoktu.
- **Kayıt dosyası (yeni, `recording.js`):** Her nokta, kod ekranı ve pencere değişikliği videonun zamanına göre (ms) yazılır. Sonda *Download recording* tek ZIP indirir: `.webm` + `.json`. Hiçbir şey gönderilmez.
- **Tam ekran (yeni, `fullscreen.js`):** Kalibrasyonla başlar, okuma bitince kapanır. Esc ile çıkılırsa kayıt sürer ve olay yazılır. Tarayıcı izin vermezse oturum tam ekransız devam eder.
- **Kayıt saati:** Sıfır noktası `recorder.start()` çağrısı. `MediaRecorder`'ın `start` olayı geç geliyor ve gecikme değişken: gerçek kamerada 0,64 sn, penceresiz test Chrome'unda 3,6 sn, uygulamanın tarayıcısında 0,13 sn. Onu sıfır almak zamanları o kadar kaydırır. DEC-70 kayıt sayfası sıfırı zaten `start()` çağrısından alıyor: 22 Aralık kaydında son nokta 99,371 sn, videonun son karesi 99,251 sn. Eski `experiments/dec-39/pilot.html` `start` olayını kullanıyor; DEC-115'te yazılı dört Mac kaydında süre ile son video damgası arasındaki fark 13–24 ms.
- **Düzeltme:** Kamera izni beklenirken *Accept* ve *Decline* kilitli. DEC-90'da iki kez *Accept*'e basmak ikinci bir kayıt başlatabilirdi.
- **Önizlemeden farklar:**
  - Cam efekti WebGL + React yerine düz CSS (`backdrop-filter`); kütüphane ve build adımı yok.
  - Kalibrasyon noktaları küçük bir kutuda değil, tüm pencerede: noktalar, kodun sonra görüneceği alanı kapsamalı. Arka plan düz, dikkat dağıtan dalga yok.
  - Üstteki sekmeler yok: önizlemede ekranlar arasında gezmek içindi. Gerçek akışta ekranlar sırayla açılır (İrem isteği, 23 Aralık).

## Yöntem

- Renk ve ölçüler önizlemenin HTML'inden alındı.
- Yerel sunucu: `.claude/launch.json` içinde `dec-116-screens` (port 8116), sayfa `/session.html`. URL seçenekleri: `?fake=1`, `?sim=retry|fail`, `?fast=1` (`session.html` başında açıklı).
- Test: 23 Aralık 2026, agent, Claude masaüstü uygulamasının tarayıcısı (Chromium tabanlı), HP ProBook 450 G10, Windows 11 Pro 10.0.26300. Gerçek kamera kullanılmadı: `?fake=1` veya sahte `getUserMedia`.

## Ölçümler

| Senaryo | `getUserMedia` çağrısı | Kayıt | `decodeConsent.answer` |
|---|---|---|---|
| İşaretlemeden *Accept*, sonra *Decline* | 0 | yok | `declined` |
| *Accept* iki kez + *Decline*, izin reddedildi (sahte hata) | 1 | yok | `accepted` |
| İşaretle + *Accept* (`?fake=1`) | canvas | `recording` | `accepted` |

| Kalibrasyon senaryosu | Sonuç ekranı |
|---|---|
| Normal hız (nokta başına 2 sn) | "Calibration done", 1 of 3; Code'a geçince kayıt sürüyor (`recording`) |
| `?sim=retry` (hızlı) | "Let's try again" → "Calibration done", 2 of 3 |
| `?sim=fail` (hızlı) | iki kez "Let's try again" → "Calibration not accurate", 3 of 3 |
| Ortada *Restart* (hızlı) | Eski deneme duruyor, sayaç 1 of 3'ten başlıyor |

Code paneli (`window.decodeCodeView`, tarayıcı penceresi CSS px, ölçek %125):

| Kod | Pencere | Panel | Pencere payı | DEC-83'teki pay |
|---|---|---|---|---|
| A `LengthOfLast` | 1536×864 | 1312×764 | %85 × %88 | %76 × %78 |
| B `InsertSort` | 1536×864 | 1220×764 | %79 × %88 | %70 × %78 |
| A `LengthOfLast` | 1536×730 | 1083×630 | %70 × %86 | ölçülmedi |

- Hepsi %60 sınırının üstünde (DEC-101). Pencere boyutu değişince sınırlar yeniden hesaplanıyor.
- *Finish reading* sonrası kayıt `inactive`, kamera akışı `ended`; okuma başlangıç ve bitişi kayıt dosyasında (`code_start`, `code_end`).
- 1536×730 görüntü alanında iki ekran da kaydırma olmadan sığıyor (Consent, Calibration). Consent 1360×850 ve 375×812'de de denendi.

Kayıt dosyası (23 Aralık, Chrome 159.0.8154.113 penceresiz mod, aynı bilgisayar, sahte kamera, ekran 800×600):

| Ölçüm | Sonuç |
|---|---|
| `start` olayının `start()` çağrısından gecikmesi (canvas, 4 sn ve 1 sn parça) | 3610 ms, 3657 ms |
| Beyaz karenin videodaki yeri ile `start()`'a göre gerçek zamanı (aynı iki kayıt) | 6044 / 6029 ms, 6029 / 6043 ms |
| Tam oturum, `code_start` kaydı ile koda geçişin videodaki yeri | A: 9252 / 9234 ms, B: 9345 / 9263 ms (en fazla 82 ms fark) |
| Nokta olayları (ortada bir *Restart*) | 16 `dot_start`, 16 `dot_end` |
| Nokta yerleri, 9 + 4 + 4 (uygulamanın tarayıcısı, 1536×864) | Pencerenin tam 0,1 / 0,5 / 0,9 ve 0,3 / 0,7'si; iki kontrol turunda piksel piksel aynı |
| ZIP bütünlüğü (Python `zipfile.testzip`) | 4 kayıtta hatasız |

Gerçek kamera denemesi (23 Aralık, İrem, HP HD Camera, HP ProBook 450 G10, Chrome 159, tam ekran 1536×864, ölçek %125; mesafe, gözlük ve ışık: not recorded):

| Ölçüm | Sonuç |
|---|---|
| Video | 1280×720 VP9, 3390 kare, 29,3 fps, en uzun kare aralığı 133 ms |
| Kayıt süresi / videonun son karesi | 115,761 / 115,677 sn (84 ms fark) |
| `start` olayının gecikmesi | 640 ms |
| Kalibrasyon (eski düzen, 9 + 1 nokta) | 10/10 nokta, nokta başına yaklaşık 2,0 sn |
| Kod okuma | 81,4 sn, panel 1312×764 (%85 × %88) |
| Dosya | 116 MB ZIP, hatasız |

## Sınırlamalar

- Gerçek kamerayla tek deneme var (bir kişi, tek bilgisayar), 9 + 4 + 4 düzeninden önce. Analiz bu kayıtla henüz çalıştırılmadı.
- Bu bilgisayarın kamerası en fazla 1280×720 verdi; sayfa 1080p istiyor. Dosya boyutu yaklaşık 60 MB/dakika.
- Gaze modeli bağlı değil. Eşik (2.0°) ve deneme sayısı (3) yer tutucu; ekip henüz karar vermedi (DEC-69).
- Saat farkı yalnız Windows + Chrome 159'da ölçüldü; Mac'te ölçülmedi. Gerçek kamerada kamera ve sürücü gecikmesi ayrıca ölçülmedi.
- Kayıt dosyasında kişi, mesafe, gözlük ve ışık bilgisi yok (DEC-70 kayıt sayfasında var).
- Sayfa indirmeden kapatılırsa video kaybolur; tarayıcı önce uyarır.
- Kod paneli, en dıştaki kalibrasyon noktalarının biraz dışına taşıyor; kenar satırlarda gaze hatası ölçülmedi.
- Okumayı kimin bitireceği (Developer, süre veya Interviewer) kararlaştırılmadı; DEC-70 kayıt sayfası 60 sn sonra kendisi geçiyor.
- Okumadan sonraki kontrol noktalarının sonucu hesaplanmıyor, yalnız kaydediliyor (gaze modeli yok).
- MiroTalk'a bağlı değil; kayıt yerel, yükleme yok (DEC-90 ile aynı).
- Onay metni SRS UI-1'den farklı: video oturum sırasında parça parça yüklenir; gaze noktaları, okuma yolu ve sonuç saklanır (DEC-96 yorumu; metni İrem onayladı, 23 Aralık). `experiments/dec-90/consent.html` ve UI-1 hâlâ eski metinde.
- Metin gerçek sistemi anlatır; bu sayfa henüz yükleme veya silme yapmıyor.

## Todo

- [x] Consent
- [x] Onay metnini düzelt
- [x] Calibration
- [x] Code View: yalnız çerçeve; kod paneli opak, veri setinin orijinal görseli
- [x] Tam ekran, zaman kaydı, ZIP indirme
- [x] Interviewer bitiş ekranı, canlı sonuç ekranı yerine (DEC-85)
- [ ] Replay

## SRS için cümle

The consent, calibration and code screens will share one visual style; the consent screen requests the webcam only after the developer ticks "I have read and agree" and clicks Accept.
