# DEC-89: Prototip kabul testi (kontrol listesi)

Durum: **taslak** (16 Aralık 2026, Burcu, agent yardımıyla). Liste hazır, hiçbir madde henüz denenmedi.

**Okuyan:** 7 danışman ve ekip. **Aktörler:** Developer (kodu okuyan, görüşülen kişi; SRS'te "Candidate"), Interviewer (görüşmeyi yapan; İK olmak zorunda değil), MiroTalk (görüntülü görüşme sunucusu).

## Sonuç

- Teslim edilen SRS'ten 30 kontrol maddesi çıkarıldı: 19 işlev, 3 kullanılabilirlik, 3 performans, 5 veri ve platform kuralı.
- Sonuç yazımı: **geçti** / **kaldı** / **test edilmedi**. Şu an 30 maddenin hepsi test edilmedi.
- SRS ile bugünkü ekip kararları 2 yerde ayrışıyor (bkz. Sınırlamalar). Test öncesi hangisine göre bakılacağı netleşmeli.

## Kontrol listesi

### İşlevler (SRS 1.4.2 ve 2.2)

| No | SRS | Ne denenecek | Beklenen | Sonuç |
|---|---|---|---|---|
| 1 | F1 | Interviewer oturum açar, dil ve kod parçası seçer | Oturum açılır, seçilen kod kaydedilir | test edilmedi |
| 2 | F1 | Oturum linki Developer ile paylaşılır | Developer linkle oturuma girer | test edilmedi |
| 3 | F2 | Developer'dan kayıttan önce onay istenir | Onay verilmeden kayıt başlamaz | test edilmedi |
| 4 | F2, UC Run Analysis (adım 3) | Developer onayı reddeder | Analiz iptal olur, hiçbir şey kaydedilmez | test edilmedi |
| 5 | F2 | Analiz bittikten sonra video aranır | Webcam videosu silinmiş | test edilmedi |
| 6 | F3 | 9 noktalı kalibrasyon yapılır | Noktalar sırayla gösterilir, model uydurulur | test edilmedi |
| 7 | F3, UC (adım 6) | Doğrulama noktasında hata ölçülür | Hata eşiğin içindeyse kabul edilir | test edilmedi |
| 8 | F4 | Developer kodu okurken kayıt alınır | Kayıt Developer'ın tarayıcısında alınır | test edilmedi |
| 9 | F4 | Interviewer analizi bitirir | Kayıt sunucuya yüklenir | test edilmedi |
| 10 | UC (adım 7, alternatif) | Developer'ın yüzü kameradan çıkar | Interviewer uyarılır, yeniden kalibrasyon önerilir | test edilmedi |
| 11 | F5 | Bakış noktaları kod üstündeki alanlara eşlenir | Her nokta bir AOI'ye atanır | test edilmedi |
| 12 | F6 | Fixation'lar çıkarılır | Developer'ın sıralı AOI dizisi (scanpath) oluşur | test edilmedi |
| 13 | F7 | Dizi iki trending path ile karşılaştırılır | Sonuç novice veya experienced | test edilmedi |
| 14 | F8, UC Report (adım 2–4) | Interviewer raporu açıp oturum seçer | Oturum adı, tarih, süre; her Developer için sınıf ve güven | test edilmedi |
| 15 | F8, UC Report (adım 6) | Interviewer bir Developer seçer | İki yola benzerlik ve kalibrasyon hatası görünür | test edilmedi |
| 16 | F8 | Raporda sonucun güvenilirliği aranır | Güvenilirlik bilgisi görünür | test edilmedi |
| 17 | UC Report (adım 6, alternatif) | Kalibrasyon hatası eşiğin üstünde bir oturum açılır | Sonuç "güvenilmez" işaretlenir, nedeni yazar | test edilmedi |
| 18 | UC Report (adım 2, alternatif) | Bitmiş analiz yokken rapor açılır | İşlem iptal olur | test edilmedi |
| 19 | F9 | Her kod için trending path'ler aranır | Novice ve experienced yolu kayıtlı, halka açık veri setinden çevrimdışı üretilmiş | test edilmedi |

### Kullanılabilirlik (SRS 2.3)

| No | SRS | Nasıl ölçülecek | Geçme şartı | Sonuç |
|---|---|---|---|---|
| 20 | UR-01 | Interviewer'lar yardımsız: kod seçer, oturum açar, link gönderir, raporu açar | Katılanların en az %90'ı tamamlar | test edilmedi |
| 21 | UR-02 | 9 noktalı kalibrasyon ve doğrulama noktası kronometreyle ölçülür | 45 saniyenin altında | test edilmedi |
| 22 | UR-03 | Interviewer'lar rapor için SUS anketi doldurur | SUS puanı en az 75 | test edilmedi |

### Performans (SRS 2.4)

| No | SRS | Nasıl ölçülecek | Geçme şartı | Sonuç | Not |
|---|---|---|---|---|---|
| 23 | PR-01 | Kaydın çözünürlük ve fps değeri dosyadan okunur | En az 1280×720, 30 fps (önerilen 1920×1080) | test edilmedi | DEC-41'de sade MiroTalk ile bir MacBook'ta 720p ve 1080p 30 fps ölçüldü; prototipte ölçülmedi |
| 24 | PR-02 | Canlı görüşmede tek yön gecikme ölçülür | 200 ms altında | test edilmedi | |
| 25 | PR-03 | Analiz başlatılır, rapor çıkana kadar süre tutulur | 60 saniye içinde (en çok 30 dk bakış verisi) | test edilmedi | |

### Veri ve platform kuralları

| No | SRS | Ne denenecek | Beklenen | Sonuç |
|---|---|---|---|---|
| 26 | 1.4.1.1 | Sistem kurulum yapmadan web tarayıcısında açılır | MiroTalk görüşmesi ve DECODE paneli çalışır | test edilmedi |
| 27 | 2.5 | Veritabanında video aranır | Webcam videosu veritabanında yok | test edilmedi |
| 28 | 2.5 bütünlük | Onay vermeyen Developer'ın kayıtları aranır | Scanpath ve sonuç yok | test edilmedi |
| 29 | 2.5 bütünlük | Kayıtlı sınıf ve benzerlik değerlerine bakılır | Sınıf yalnız novice/experienced; benzerlik 0–1 | test edilmedi |
| 30 | 1.4.4 | MiroTalk değişiklikleri aranır (AGPL-3.0) | Değişiklikler açık kaynak yayımlanmış | test edilmedi |

## Yöntem

1. Kaynak: `CNG491-SRS-DECODE` PDF'i (Burcu'nun verdiği teslim dosyası; repoda değil). Metin `pdftotext -layout` ile çıkarıldı.
2. SRS 1.4, 2.1–2.5 bölümlerindeki işlevler (F1–F9), iki kritik use case'in adımları ve alternatifleri, UR-01–03, PR-01–03 ve bütünlük kuralları maddeye çevrildi. Şekiller (ekran taslakları, diyagramlar) okunmadı.
3. Her madde prototipte denenir; geçti / kaldı / test edilmedi yazılır. Denenen her madde için tarih, deneyen, cihaz ve tarayıcı Ölçümler'e eklenir.

## Ölçümler

Henüz ölçüm yok.

## Sınırlamalar

- **AOI:** SRS "kod blokları" diyor (F5, 1.5); ekip 19 Kasım toplantısından sonra 3×3 grid kullanıyor. 11. maddede hangisine göre bakılacağı netleşmeli.
- **Veri seti:** SRS hazır fixation listesi verildiğini yazıyor (1.4.1.1, 2.1). SRS Table 2'ye göre bunu yalnız Corrected EMIP (Al Madi vd., 2021) sağlıyor (ayrıca doğrulanmadı). Ekibin kullandığı Peitek vd. (2022) verisinde 16 Aralık'ta hazır fixation görülmedi (`docs/dec-104-converter.md`) ve bu çalışma SRS tablosundaki Peitek vd. (2020) değil. Final raporda netleştirilmeli.
- **Eşik değeri:** kalibrasyon hata eşiği SRS'in okunan bölümlerinde sayı olarak görülmedi (7. ve 17. madde).
- **Katılımcı sayısı:** UR-01 ve UR-03 için kaç Interviewer ile deneneceği görülmedi.
- **Makineye bağlılık:** PR-01, PR-02, PR-03 ve UR-02 cihaza, kameraya ve ağa bağlı; sonuçla birlikte donanım yazılmalı. İşlev maddelerinin bağlı olmaması beklenir.
- Repodaki `docs/dec-25-srs-usability-performance.md` eski taslaktır (PR-01 orada 25 FPS); bu liste teslim edilen SRS'e göredir.

## Todo

- [ ] AOI maddesi (11) için blok mu 3×3 mü, ekiple netleştir.
- [ ] Kalibrasyon eşiği ve UR katılımcı sayısını belirle.
- [ ] Prototip hazır olunca 30 maddeyi dene ve sonuçları yaz.

## SRS için cümle

> The prototype was checked against a 30-item acceptance checklist derived from the SRS functional, usability and performance requirements; each item was marked as passed, failed or not tested.
