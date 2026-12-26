# Sprint 2 — toplantı öncesi küçük iş önerileri

Hedef kitle: DECODE ekibi; 18 Kasım 2026 hoca toplantısı öncesinde iş dağılımı.
Aktörler: Developer, görüşmeye katılan geliştirici; Interviewer, görüşmeyi yürüten kişi (HR olmak zorunda değil).

## Sonuç

Üç küçük iş paketi yeterli: Sude veri uygunluğunu doğrulasın, İrem etiketli gaze pilotunu hazırlasın, Burcu mevcut karşılaştırmaları ve kaynaklarını toparlasın. Bunlar mevcut issue'lar üzerinden yürüyebilir; yeni issue açmak şart değil. Mehmet'in mevcut iki geri bildirim işi zaten 4 saatlik plan içeriyor.

Bu belge öneridir. Linear'da durum, süre, atama veya kapsam değiştirilmedi; ekibe mesaj gönderilmedi.

## Güncel durum — 10 Kasım 2026

Linear canlı kontrolü: Sprint 2'de 13 issue, 3 Done, 10 açık. Açık işlerin toplam tahmini 33 saat; bunlar kalan süre ölçümü değildir. Kimsenin işi In Progress değil; Burcu'nun iki işi Paused. DEC-54 mesaj kanalı iş yüküne dahil edilmedi.

| Kişi | Açık işler | Mevcut tahmin |
|---|---|---|
| Sude | DEC-28 deneyim sınıflandırma taraması; DEC-46 veri birleştirme/sentetik veri; DEC-56 Peitek kontrolü | 6 + 2 + 2 = 10 sa. |
| Burcu | DEC-32 webcam literatürü (Paused); DEC-57 üç karşılaştırma tablosu (Paused); DEC-60 References | 6 + 2 + 1 = 9 sa. |
| İrem | DEC-21 altı makale; DEC-39 gaze karşılaştırması | 6 + 4 = 10 sa. |
| Mehmet | DEC-61 FP tabanlı COCOMO; DEC-62 donanım/sistem bağımlılığı | 2 + 2 = 4 sa. |

Sprint 2'de tamamlananlar: DEC-55 toplantı kaydı, DEC-58 MiroTalk gerekçesi, DEC-59 estimation incelemesi. Sprint 1 raporunda 36 tamamlanan iş ve Sprint 2'ye devreden 24 saatlik beş iş var.

Backlog: DEC-40 koddan bağımsız AOI ve DEC-41 video okuma testi; ikisinin de tahmini yok. DEC-56 ve DEC-57'nin 8 Kasım son tarihi geçmiş; bu, işin gerçekte yapılmadığını tek başına kanıtlamaz. İkisinde de sonuç yorumu yok.

Linear cycle 2 bitişi 26 Kasım 21:00 UTC: Bucharest saatiyle 23:00; repo kuralı 23:59 diyor. Gün doğru, saat arasında 59 dakika fark var. Sonraki cycle 26 Kasım 21:00 UTC'de başlıyor. Toplantı tarihi, 4 Kasım notlarında 18 Kasım; saati kesinleşmemiş.

## Toplantıya kadar önerilen üç paket

| Kişi / issue | Sınırlandırılmış çıktı | Önerilen süre |
|---|---|---|
| Sude / DEC-56 | Peitek paketinden bir katılımcı ve bir kod örneği: sıralı gaze/fixation verisi, zaman bilgisi, AOI/stimulus bağlantısı, deneyim bilgisinin alanı. Dosya ve alan adlarıyla uygun / eksik / belirsiz kararı; erişilemiyorsa engeli kaydet. | 2 sa. |
| İrem / DEC-39 ilk adım | Bilinen ekran noktaları için tek cihazda pilot kayıt ve kalibrasyon/test ayrımı; donanım, ekran, kamera, gerçek çözünürlük/fps kaydı. Çıktı: karşılaştırmada kullanılabilir kayıt ve kısa test planı. | 1–2 sa. |
| Burcu / DEC-57, ardından DEC-60 | Var olan kaynaklarla video, dataset, STA/ML tabloları; her ilgili çalışmada yöntem, sonuç ve sınırlama; kaynağı belirsiz sayıyı işaretle. References eşleşmesini kontrol et. | 2–3 sa. |

Toplam hedef 5–7 saat ekip işi; mevcut 33 saate otomatik olarak eklenmez. Bu paketler issue'ların tamamını bitirmiş sayılmaz. Özellikle İrem'in pilotu DEC-39'un tam model karşılaştırması değildir. Burcu'nun ilk çıktısı hazırsa tekrar üretmek yerine kalan eksikleri kapatır.

Mehmet için ek iş önermiyorum: DEC-61 mevcut 2 saat; DEC-62 mevcut 2 saat. DEC-62'nin dört gereksinimi iki cihazda ölçme kapsamı hafif bir başlangıç işi değil; önce mevcut donanım kayıtları ve hangi ölçümlerin henüz yapılamadığı çıkarılabilir. Bu hazırlık tam testin tamamlanması değildir.

## Eklenebilecek iki küçük iş — alternatif, mevcut paketlere ilave değil

1. **DEC-40 altında tek kod için AOI eşleme örneği — Sude, 1 saat.** DEC-56'da veri erişimi doğrulanırsa, tek kodun satır/token AOI'lerini birkaç kod bloğuna elle eşle. Bir kısa dizinin önce/sonra örneğini ve kaybolan bilgiyi göster. Genel code-agnostic çözüm vaat etmez; hocalara somut örnek sağlar.
2. **DEC-41'i MiroTalk'a göre güncelleyecek kayıt deneyi hazırlığı — Mehmet, 1 saat.** Mevcut karar belgesi ile eski Meet testini karşılaştır; yerel Developer kamerası → kayıt → analiz girdisi akışının test adımlarını ve kabul ölçütlerini yaz. Çıktı test planıdır; kurulum veya çalışan MiroTalk demosu değildir.

İlk dağıtımda bunları ayrıca yüklemem. Önce üç paket seçilir; boşluk kalırsa biri mevcut bir paketin yerine alınır.

## Bulgular ve sınırlar

- DEC-39 hâlâ iptal edilmiş DEC-37 Meet kayıtlarına dayanıyor; DEC-41 açıklaması da Meet DOM testi. Oysa DEC-44 kararı yerel Developer kamerasının kaydını öngörüyor. Test kapsamları işe başlamadan buna göre güncellenmeli.
- DEC-45'teki mevcut sayılar titreme ve referans videodan sapma ölçüyor; bilinen ekran noktasına göre doğruluk ölçmüyor. Bu yüzden İrem'in etiketli pilotu yeni ve gerekli kanıt üretir.
- Peitek için hazır novice/expert etiketi olduğu varsayılamaz: repo notu grupları ekibin oluşturması gerektiğini söylüyor. Önce gerçek dosyalarla doğrulanmalı.
- DEC-28/32'nin geniş taramaları, DEC-46'nın sentetik veri kısmı, genel code-agnostic AOI çözümü ve tam platform entegrasyonu toplantı öncesi hafif pakete alınmamalı.
- Ekip üyelerinin yerel dosyaları, ortak Google Doc ve sunumun son hali kontrol edilmedi. Linear'da açık olması işin hiç yapılmadığını kanıtlamaz.
- Donanım üzerinde yeni deney yapılmadı; bu rapor planlama incelemesidir, makine/sistem bağımsızlığı sonucu üretmez.

## Kaynaklar

- Linear DECODE, 10 Kasım 2026 canlı issue, cycle, proje ve yorum sorguları: https://linear.app/decode2026/team/DEC/all
- Issue bağlantıları: https://linear.app/decode2026/issue/DEC-56, https://linear.app/decode2026/issue/DEC-39, https://linear.app/decode2026/issue/DEC-57, https://linear.app/decode2026/issue/DEC-60, https://linear.app/decode2026/issue/DEC-61, https://linear.app/decode2026/issue/DEC-62, https://linear.app/decode2026/issue/DEC-40, https://linear.app/decode2026/issue/DEC-41
- [Sprint 1 kaydı](../srs/5.2-sprint-1.md)
- [4 Kasım toplantı kararları](2026-11-04-toplanti-3.md)
- [Dataset ve literatür notları](../Dec%2033%20on%20calısma%20dec%2031%20ve%20dec%2036.md)
- [Kamera ölçümleri ve sınırlamalar](../dec-45-kamera-cozunurlugu.md)
- [MiroTalk kararı ve açık konular](../dec-44-video-platformu.md)
- Kişisel wiki bağlamı: `/Users/memoksin/Developer/brain/wiki/decode.md` (10 Kasım 2026); durumlar canlı Linear verisiyle yeniden kontrol edildi.
