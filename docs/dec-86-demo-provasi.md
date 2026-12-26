# DEC-86 — Demo provası ve sorun giderme notu

Kayıt: 26 Aralık 2026, İrem + agent (DEMO-25, görev I1). İki cihazlı canlı prova henüz yapılmadı.

## Sonuç

- MiroTalk kaydı → son kontrol → analiz → güvenilirlik uyarısı → PDF zinciri sentetik oturumlarla baştan sona çalışıyor. Zincir parça parça denendi; tarayıcılı uçtan uca test bu turda koşulmadı.
- Altı hata bulundu ve yerelde düzeltildi (aşağıda). İlk beşi için testler önce düzeltmesiz kodda kaldı, düzeltmeden sonra geçti.
- Beş konu ekip kararı bekliyor (Sınırlamalar).

### Bulunan ve düzeltilen hatalar

| Sorun | Düzeltme | Dosya |
|---|---|---|
| Sunucu kaydı aldıktan sonra yanıt kaybolursa Developer "silindi" okuyordu, oysa video analiz ediliyordu | Metin artık kaydın ulaşıp ulaşmadığının doğrulanamadığını söylüyor; hiçbir hata metni silmeyi kesin bildirmiyor | `src/web/session.js` |
| Video silinemezse Interviewer bunu görmüyordu | 10 saniye sonra bir kez daha deneniyor; sonuç panelde yazıyor | `src/server/Decode.js`, `src/web/interviewer.js` |
| Önceki oturumun raporu yeni oturumun okuması sırasında gelirse *End analysis* düğmesi kayboluyordu | Eski oturumun durumu yalnız metin olarak gösteriliyor | aynı iki dosya |
| Interviewer koptuğunda MiroTalk Developer'ı presenter yapıyor. Developer paneli açarsa durum mesajları kalıcı olarak ona gidiyordu | Oturumun Developer'ı bu mesajların alıcısı olamıyor | `src/server/Decode.js` |
| Kod yüklenirken oturum durdurulursa kod, bitiş ekranının üstüne açılıyordu | Kapanan oturumda kod gösterilmiyor | `src/web/code.js` |
| Raporda 2,04° hata "2.0°, above the 2.0° limit" diye yazılıyordu | Hata iki ondalıkla yazılıyor | `src/analysis/analyze_session.py`, `report.html` |

## Yöntem

- Sunucu kuralları: `app/mirotalk/tests/test-Decode.js`. Ekran metinleri: `app/mirotalk/tests/test-DecodeScreens.js` (jsdom; kamera, kayıt ve ağ sahte).
- Analiz → PDF: `analyze_session.py` içindeki sentetik oturumdan sekiz durum üretildi. Bakış açıları hazır verildi (`--reuse`), yani L2CS modeli bu turda çalışmadı. Oturum kuralları, analiz ve Chrome ile PDF gerçek koddu; e-posta yalnız kaydedildi, gönderilmedi.
- Sunucu: MiroTalk'ın ayrı bir kopyası yalnız `127.0.0.1` üzerinde açıldı; ekran dosyalarının sunulduğu kontrol edildi.

## Ölçümler

26 Aralık 2026, İrem'in bilgisayarı, agent çalıştırdı. HP ProBook 450 G10, Intel Core i7-1355U, Windows 11 Pro 10.0.26300, Node.js 24.14.1, MiroTalk SFU 2.8.68, Python DEC-45 ortamı. Taban commit: `6a575e7` + yerel değişiklik.

| Sentetik durum | Raporda | Video |
|---|---|---|
| Sorunsuz oturum | Sonuç, uyarı yok | Silindi |
| Okuma sırasında baş kaydı (+8°) | Unreliable: son hata 6,58° | Silindi |
| Son 4 nokta yok | Unreliable: son hata ölçülemedi | Silindi |
| Pencere boyutu değişti | Unreliable: pencere değişti | Silindi |
| Bakış hep kodun dışında | "No result" | Silindi |
| Hiç yüz yok | Rapor yok, `analysis_failed` | **Sunucuda kaldı** |
| Okumanın çoğunda yüz yok (61 karenin 9'u) | Sonuç, **uyarı yok** | Silindi |
| Developer okurken başka sekmeye geçti | Sonuç, **uyarı yok** | Silindi |

Testler: DECODE testleri 24/24. MiroTalk'ın bütün testleri, LF kopyada: 1189 geçti, 3 kaldı. Aynı 3 hata bu değişiklikten önce de vardı (`docs/dec-70-mirotalk-entegrasyon.md`).

## Sınırlamalar

Ekip kararı bekleyenler:

1. **90 dakika kuralı** (Mehmet kararı, 26 Aralık: gerçek görüşme videosu en çok 90 dakika, ekip videosu süresiz). Kodda karşılığı yok. Video üç durumda süresiz kalıyor: analiz başarısız, analiz kapalı (`DECODE_ANALYSIS=false`), sunucu yeniden başladı.
2. **Ekip videosu ayırt edilemiyor.** Dosya adında ve olay listesinde ekip/gerçek işareti yok; yalnız oda ve kişi adı var. İşaret eklenmeden otomatik silme ekip kaydını da siler.
3. **90 dakika analize yetmeyebilir.** Bu bilgisayarda 113 saniyelik video 29,5 dakika sürdü (`docs/dec-70-mirotalk-entegrasyon.md`); bu hızla yaklaşık 5,7 dakikadan uzun videonun analizi 90 dakikada bitmez. Süre makineye bağlı; sırada başka analiz varsa daha da kısalır.
4. **Güvenilirlik kuralı eksik olabilir.** Yüzün çoğunlukla görünmediği ve başka sekmeye geçilen okumalar "reliable" çıkıyor. Hangi oranda uyarı verileceği yöntem kararı.
5. **Kısa okuma kuralı ana uygulamada yok** (Sude'nin incelemesi, 26 Aralık). Bağımsız demo, dizi iki yolun kısasından kısaysa sonucu "unreliable" sayıyor (`experiments/dec-70/analyze_video_demo.py`); `src/analysis/analyze_session.py` saymıyor. Sentetik "A" ve "AEI" dizileri uyarısız "novice" çıktı (benzerlik %2,33 ve %4,65). Kural girerse sınır Code A yollarına bağlı: bugün 43 harf (104/43), yollar yenilenince değişir.

Interviewer koparsa:

- Kayıt sürer. Süre sınırı yok; okumayı ancak bir presenter bitirebilir ya da Developer çıkınca video silinir.
- Varsayılan ayarda (`PRESENTER_JOIN_FIRST=true`) MiroTalk presenter rolünü odada kalan Developer'a verir. Presenter girişi ayarlı değilse geri dönen Interviewer rolü kendiliğinden almaz; Developer'ın vermesi gerekir. Bu sırada Developer'ın kendisi okumayı bitirebilir veya oturumu durdurabilir. Rolün kimde kalacağı karar bekliyor.

Denenmeyenler: gerçek kamera, iki cihaz, gerçek ağ, gerçek posta sunucusu, ekran paylaşımı açıkken oturum. Tarayıcılı test (`experiments/dec-70/session-test.js`) `playwright-core` kurulu olmadığı için bu turda koşulmadı. Test sonuçları makineye bağlı değildir; analiz süresi bağlıdır.

## Todo

İki cihazda insan kontrolü:

- [ ] Interviewer odaya **önce** girer; DECODE düğmesi yalnız onda görünür
- [ ] Developer onay verir; görüşme görüntüsü kayıt sırasında donmaz
- [ ] 9 + 4 nokta, kod tam ekran, Interviewer *End analysis* → 4 nokta → "Thank you"
- [ ] Rapor gelince uyarı metni, sınıf ve hata değeri birlikte okunur
- [ ] Interviewer okuma sırasında sayfayı yeniler: rol kimde, okuma bitirilebiliyor mu?
- [ ] Developer'ın ağı kesilir: iki tarafın mesajı ve sunucudaki dosya karşılaştırılır
- [ ] Gerçek posta sunucusuyla tek deneme (Mehmet'in kurulumu)

## SRS için cümle

The system shall tell the Interviewer when a recording could not be deleted, and shall not tell the Developer that a recording is deleted unless the deletion is confirmed.
