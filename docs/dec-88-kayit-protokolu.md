# DEC-88 — Demo kaydı: protokol, onay metni, kayıt planı

Kayıt: 24 Aralık 2026, Sude (agent yardımıyla). Güncelleme 26 Aralık 2026 (DEMO-25 S1): metin, kodun gerçek davranışıyla karşılaştırıldı (`main` `a1cc6de8`).

## Sonuç

- **Kapsam:** bu protokol ve metin, sunucusuz kayıt sayfası (`decode-session.html`) içindir. MiroTalk içindeki oturumun ayrı bir onay ekranı ve otomatik silmesi var; karşılaştırma aşağıda ("MiroTalk oturumu").
- Kayıt adımları, geçerlilik şartları, yazılı onay metni (Türkçe ve İngilizce) ve kayıt planı bu dosyada.
- **Bu dosya ilk kayıtlardan sonra yazıldı.** Sude'ye kayıttan önce neyin kaydedildiği ve videonun kime gideceği anlatıldı, kabul etti; kayıt sayfasında da onay ekranı var. Diğerlerinin onayı: not recorded. Kayıt veren herkes aşağıdaki metni sonradan okuyup kabul etmeli; kabul etmeyenin kaydı silinir.
- **Saklama kararı (Mehmet, 26 Aralık 2026, DEC-54):**

| Video | Ne kadar kalır | Durum |
|---|---|---|
| Ekip videoları (bu protokol) | Süresiz | Karar; kayıt sahiplerinin onayı gerekiyor |
| Gerçek görüşme videoları (MiroTalk) | Kayıt bittikten sonra en çok 90 dakika; analiz başarılıysa hemen silinir | Karar; **sistem 90 dakikayı henüz garanti etmiyor** |

  "Kayıt bittikten sonra" başlangıcı koordinatör agent'ın yorumudur. Karar yalnız videolar içindir; rapor, sonuç ve olay listesinin (JSON) süresi belli değil.
- **Eski metin:** 24 Aralık'ta Sude'nin seçtiği tarih 30 Haziran 2027 idi. 26 Aralık kararıyla geçersiz oldu. Bu sürümü yazılı kabul eden olmadı.

## Yöntem

### Kayıt adımları

Kaynak: Mehmet'in DEC-70 yorumu (22 Aralık 2026). Bir kayıt yaklaşık 100 saniye, hazırlıkla 5–10 dakika sürer.

1. **Onay:** Kişi onay metnini okur ve kabul eder. İstemezse kayıt alınmaz.
2. **Sayfa:** DEC-70'e ekli "Kayıt sayfası (22 Aralık)" indirilir, ZIP ayıklanır, `decode-session.html` Chrome veya Edge ile açılır. Yakınlaştırma %100 (Ctrl + 0).
3. **Kayıt:** Kişi sayfadaki onayı işaretler, kameraya izin verir, bilgileri doldurur ve başlatır.
   - 13 nokta, 26 saniye.
   - Java kodu, 60 saniye.
   - Sonda 4 nokta.
4. **İndirme:** Tek bir `decode-….zip` iner. İnmeden sayfa kapatılmaz.
5. **Teslim:** Kişi ZIP'i Mehmet'e özelden, belge olarak gönderir. Gruba, Linear'a veya Git'e konmaz.
6. **Adı kodla değiştirme:** JSON'daki `person.name` alanı bir kodla değiştirilir. Sayfa ve analiz bunu kendiliğinden yapmaz; onay metnindeki "adınız olmadan" sözü ancak bu adımla tutulur. Kimin yapacağı belli değil (Todo).

### Ortam koşulları

| Koşul | Değer |
|---|---|
| Mesafe | Ekrana yaklaşık 60 cm |
| Işık | Yüzü önden aydınlatır, arkadan gelmez |
| Kamera | En az 1280×720, 30 fps (PR-01); yüzün tamamı ve iki göz görünür |
| Gözlük | Kodu gözlüksüz rahat okuyan gözlüksüz, okuyamayan gözlükle |
| Baş | Kayıt boyunca sabit |
| Bilgisayar | Zoom ve Teams kapalı, bildirimler susturulmuş, tam ekran |

### Kayıt ne zaman geçerli

- ZIP içinde aynı adlı bir `.webm` ve bir `.json` var.
- JSON'da `issue` = `DEC-70` ve `events` 17 kayıt.
- `code.offset_ms − code.onset_ms` yaklaşık 60000.
- Kayıt sırasında Esc'ye basılmadı, sekme değişmedi.

Uymayan kayıt kullanılmaz, yenisi alınır.

### Onay metni (Türkçe)

> **DECODE göz izleme kaydı: bilgilendirme ve onay**
>
> DECODE, ODTÜ Kuzey Kıbrıs Kampusu CNG 491/492 bitirme projesidir. Kod okurken göz hareketlerinin programlama deneyimiyle ilişkisini araştırıyoruz.
>
> - **Ne kaydediliyor:** Yüzünüzün videosu; noktaların ve kodun ekranda göründüğü zamanlar; adınız veya baş harfleriniz, ekrana mesafeniz, gözlük ve ışık bilgisi; kameranızın adı, tarayıcı ve bilgisayar bilgisi. Ses ve ekran kaydı yoktur.
> - **Ne için kullanılıyor:** Bakış noktalarını ve kod okuma sırasını çıkarmak için. Sonuçlar proje raporunda, demoda ve bildiride kullanılabilir.
> - **Kim görüyor:** Videoyu yalnız DECODE ekibi görür. Yüzünüz raporda, demoda veya bildiride gösterilmez. Bunun için ayrıca izniniz istenir.
> - **Ne kadar saklanıyor:** Videoyu Mehmet'e özel mesajla (ör. WhatsApp) siz gönderirsiniz. Ekibin bilgisayarında tutulur, herkese açık bir yere konmaz. **Bir silme tarihi yoktur, video süresiz saklanır.** Siz istediğinizde silinir. Bakış noktaları ve sonuçlar adınız olmadan, bir kodla saklanır.
> - **Bu bir beceri testi değildir.** Sonuç işe alımda veya notlandırmada kullanılmaz.
> - **Gönüllüdür.** Neden göstermeden vazgeçebilirsiniz. İsterseniz videonuzu ve bakış verinizi sileriz. Yayımlanmış sonuçlar geri alınamaz.
>
> Soru ve silme isteği için: kaydı isteyen DECODE ekip üyesi.
>
> ☐ Metni okudum, 18 yaşından büyüğüm ve kaydın alınmasını kabul ediyorum.
>
> ☐ (İsteğe bağlı) Yüzümün göründüğü bölümler demoda gösterilebilir.
>
> Ad, tarih:

### Consent text (English)

> **DECODE eye-tracking recording: information and consent**
>
> DECODE is a CNG 491/492 graduation project at METU Northern Cyprus Campus. We study how eye movements during code reading are related to programming experience.
>
> - **What is recorded:** A video of your face; the times when the dots and the code are on the screen; your name or initials, your distance to the screen, glasses and lighting; the name of your camera, and browser and computer details. There is no sound and no screen recording.
> - **What it is used for:** To find your gaze points and your reading order. The results may appear in the project report, the demo and a paper.
> - **Who sees it:** Only the DECODE team sees the video. Your face is not shown in the report, the demo or the paper. We ask for separate permission for that.
> - **How long it is kept:** You send the video to Mehmet in a private message (e.g. WhatsApp). It stays on the team's computers, and is not put in any public place. **There is no deletion date: the video is kept without a time limit.** We delete it when you ask. Gaze points and results are kept under a code, without your name.
> - **This is not a skill test.** The result is not used for hiring or grading.
> - **It is voluntary.** You can stop without giving a reason. If you ask, we delete your video and gaze data. Published results cannot be withdrawn.
>
> For questions or deletion: the DECODE team member who asked you for the recording.
>
> ☐ I have read this text, I am over 18 and I agree to the recording.
>
> ☐ (Optional) Parts that show my face may be shown in the demo.
>
> Name, date:

### Kayıt planı

Kayıt günü: 22 Aralık 2026 (Mehmet'in isteği, DEC-70). Herkes kendi bilgisayarında kaydeder. PE-III: 28 Aralık 2026.

| Kişi | Kayıt | Mehmet'e gönderildi | Dosya kontrolü | Yazılı onay (26 Aralık metni) |
|---|---|---|---|---|
| Sude | 22–24 Aralık arası, tam tarih not recorded | Evet, WhatsApp (kendi beyanı) | Yapılmadı | Yok |
| İrem | 23 Aralık (DEC-70 yorumu) | not recorded | not recorded | Yok |
| Burcu | not recorded | not recorded | not recorded | Yok |
| Mehmet | not recorded | – | not recorded | Yok |

Durum 26 Aralık 2026: hiç kimse yazılı onay vermedi. Sude kayıttan önce yalnız şunu kabul etti: neyin kaydedildiği ve videonun Mehmet'e gideceği, "yalnız bu araştırma için" saklanacağı. Süresiz saklama ona o zaman söylenmedi.

### Kayıt sayfasındaki onay ekranı ile fark

Karşılaştırılan: `experiments/dec-70/build_standalone.py` ve `experiments/dec-90/consent.html`, 22 Aralık (`3f4abca`) ve güncel `main`. Linear'daki ek dosyanın kendisi açılmadı.

| Konu | Sayfadaki ekran | Bu metin |
|---|---|---|
| Video nerede | Kişinin bilgisayarında, Mehmet'e elle gönderilir | Aynı |
| Kullanım | "only for this research" | Rapor, demo ve bildiri açıkça yazıyor |
| Silme tarihi | Yok | Yok; süresiz saklandığı açıkça yazıyor |
| Yüzün gösterilmesi | Geçmiyor | Ayrı izin |
| Gaze noktaları ve sonuç | 22 Aralık sürümünde geçmiyor | Adsız, kodla saklanır |

Bu yüzden ekrandaki onay, bu metnin yerine geçmez.

### MiroTalk oturumu: onay ekranı ile davranış

Onay ekranı (`src/web/consent.js`): "The video is deleted after analysis. Your gaze points, reading path and result are kept."

| Durum | Video | Onay ekranıyla uyum |
|---|---|---|
| Developer reddeder | Hiç kaydedilmez | Uyumlu |
| Analiz başarılı | Silinir. Silme hata verirse yalnız sunucu günlüğüne yazılır, yeniden denenmez | Uyumlu; hata durumunda değil |
| Analiz başarısız | Süresiz kalır | **Uyumsuz**; 90 dakika kararına da |
| Analiz kapalı (`DECODE_ANALYSIS=false`) | Süresiz kalır; komut satırı analizi videoyu silmez | **Uyumsuz**; 90 dakika kararına da |
| Developer'ın bağlantısı kopar, kamera kaybolur veya Interviewer durdurur | O ana kadar yüklenen her şey silinir | Uyumlu |
| Interviewer'ın bağlantısı kopar | Kayıt sürer | Ekranda geçmiyor |
| Bitiş mesajının yanıtı kaybolur | Sunucu videoyu analiz eder, Developer ise "silindi" yazısını görür | **Uyumsuz** (dar bir an) |
| Sunucu kayıt sırasında kapanır | Yarım video kalır, yeni sunucu ona dokunmaz | **Uyumsuz**; 90 dakika kararına da |

Ekranda geçmeyenler: olay listesinde ve dosya adında Developer'ın **adı** kalıyor; kamera, tarayıcı ve ekran bilgisi de saklanıyor; rapor Interviewer'a e-postayla gidebiliyor; saklanan dosyaların süresi yok; onayın verildiği an kaydedilmiyor.

## Ölçümler

26 Aralık 2026, agent, bulut ortamı (Linux, Node.js 22.23.5). `src/server/Decode.js` değiştirilmeden, sahte dosya, sahte e-posta ve sahte analizle çalıştırıldı: yukarıdaki durumlar için 9 deneme, 9'u da tablodaki davranışı verdi. Reddetme, kamera kaybı ve Interviewer'ın durdurması kod okunarak kontrol edildi. Tarayıcı, gerçek kamera, gerçek ağ ve gerçek analiz denenmedi.

## Sınırlamalar

- Katılımcılar ekip üyeleri: kodu ve projeyi biliyorlar. Kayıtlar hattın çalıştığını gösterir, sınıflandırma doğruluğunu göstermez.
- Linear'daki kayıt sayfasının kendisi açılmadı; karşılaştırma onu üreten koda dayanıyor.
- Dosyalar WhatsApp'tan gönderildi; telefonlarda ve sohbette kalan kopyalar da silinmeli.
- KVKK md. 4 ve GDPR md. 5, kişisel verinin amaç için gereken süreden uzun tutulmamasını ister. Süresiz saklama bu ilkeyle çelişebilir; danışmanlara sorulmalı.
- Metin hukuki görüş değildir. Ekip dışından katılımcı alınırsa etik kurul onayı gerekip gerekmediği önce danışmanlara sorulmalı.
- Makineye bağlı: çözünürlük ve fps kameraya bağlıdır.

## Todo

- [x] Saklama süresi: Mehmet'in kararı, 26 Aralık 2026 (Sonuç).
- [ ] Süresiz saklamanın danışmanlara sorulması (Sınırlamalar).
- [ ] Sude, İrem, Burcu, Mehmet: onay metnini okuyup DEC-88'e "kabul ediyorum" yaz.
- [ ] Mehmet: tablodaki eksikleri doldur, dosyaları kontrol et.
- [ ] Silme isteği gelirse bütün kopyaları sil (bilgisayar, WhatsApp, yedekler).

- [ ] Karar: adı kodla kim, ne zaman değiştirecek?
- [ ] Karar (Mehmet, DEC-70): saklanan sonuçlar, rapor ve olay listesi ne zaman silinecek?
- [ ] İrem: onay ekranının ve hata mesajlarının buna göre düzeltilmesi.

## SRS için cümle

> Demo recordings are voluntary and need written consent. The team's face videos stay within the team, without a fixed deletion date, and are deleted on request.
