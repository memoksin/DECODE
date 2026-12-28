# DEC-88 — Demo kaydı: protokol, onay metni, kayıt planı

Kayıt: 24 Aralık 2026, Sude (agent yardımıyla). Güncelleme 26 Aralık 2026 (DEMO-25 S1): metin, kodun gerçek davranışıyla karşılaştırıldı; ekibin saklama, anonimlik ve oturum kapanışı kararları eklendi. 28 Aralık 2026: tablolar `main` `2d166d8` ile yenilendi.

## Sonuç

- **Kapsam:** bu protokol ve metin, sunucusuz kayıt sayfası (`decode-session.html`) içindir. MiroTalk içindeki oturumun ayrı bir onay ekranı ve otomatik silmesi var; karşılaştırma aşağıda ("MiroTalk oturumu").
- Kayıt adımları, geçerlilik şartları, yazılı onay metni (Türkçe ve İngilizce) ve kayıt planı bu dosyada.
- **Bu dosya ilk kayıtlardan sonra yazıldı.** Sude'ye kayıttan önce neyin kaydedildiği ve videonun kime gideceği anlatıldı, kabul etti; kayıt sayfasında da onay ekranı var. Diğerlerinin onayı: not recorded. Kayıt veren herkes aşağıdaki metni sonradan okuyup kabul etmeli; kabul etmeyenin kaydı silinir.
- **Kararlar (Mehmet, 26 Aralık 2026, DEC-54):**

| Konu | Karar | `main` (`2d166d8`, 28 Aralık) |
|---|---|---|
| Gerçek görüşme videosu | Kayıt bittikten sonra en çok 90 dakika; analiz başarılıysa hemen silinir | Var |
| Ekip videosu | Ayrı onayla süresiz; yalnız development ortamında Interviewer'ın debug seçeneğiyle, yayından önce kaldırılır | Var ("Team recording", yalnız `--team` ile) |
| Demo | Kimsenin yüzü ve gerçek adı gösterilmez; yalnız kişi kodu, bakış görseli ve rapor | Kişi kodu elle girilir (aşağıda) |
| Interviewer bilerek çıkar | Oda herkes için hemen kapanır | Var |
| Interviewer'ın bağlantısı kopar | Kayıt hemen durur; aynı kişi 30 saniyede dönmezse oda kapanır | Var; sessiz ağ kopması geç fark edilir |

  Kararların kodu 26 Aralık'ta `main`'e girdi (`f6d2d20`). Rapor, sonuç ve olay listesinin (JSON) süresi için karar yok.
- **Eski metin:** 24 Aralık'ta Sude'nin seçtiği tarih 30 Haziran 2027 idi. 26 Aralık kararıyla geçersiz oldu. Bu sürümü yazılı kabul eden olmadı.

## Yöntem

### Kayıt adımları

Kaynak: Mehmet'in DEC-70 yorumu (22 Aralık 2026). Bir kayıt yaklaşık 100 saniye, hazırlıkla 5–10 dakika sürer.

1. **Onay:** Kişi onay metnini okur. Kaydı kabul etmezse kayıt alınmaz. Süresiz saklama ayrı kutudur; işaretlenmezse videonun analizden sonra silinmesi Sude'nin agent'ının önerisi, ekip kararı değil.
2. **Sayfa:** DEC-70'e ekli "Kayıt sayfası (22 Aralık)" indirilir, ZIP ayıklanır, `decode-session.html` Chrome veya Edge ile açılır. Yakınlaştırma %100 (Ctrl + 0).
3. **Kayıt:** Kişi sayfadaki onayı işaretler, kameraya izin verir, bilgileri doldurur ve başlatır. **"Name or initials" alanına adını değil, kişi kodunu yazar (ör. `K1`).**
   - 13 nokta, 26 saniye.
   - Java kodu, 60 saniye.
   - Sonda 4 nokta.
4. **İndirme:** Tek bir `decode-….zip` iner. İnmeden sayfa kapatılmaz.
5. **Teslim:** Kişi ZIP'i Mehmet'e özelden, belge olarak gönderir. Gruba, Linear'a veya Git'e konmaz.
6. **Eski kayıtlar:** 26 Aralık'tan önceki dosyalarda ad veya baş harf olabilir. JSON'daki `person.name` alanı kodla değiştirilir (Todo).

Kod ile kişi eşleşmesi yalnız Mehmet'te, repo dışında tutulur: silme isteği için gerekir, ama kayıtlarla aynı yerde durmamalı.

### Demoda anonimlik kontrolü

Oturum veya demo başlamadan önce:

- [ ] MiroTalk'a herkes kişi koduyla girer (ör. `K1`, `I1`). Dosya adı, olay listesi, Interviewer paneli ve rapor bu adı kullanır.
- [ ] Oda adında gerçek ad yok: oda adı raporun "Session" satırında ve dosya adında görünür.
- [ ] Görüşmedeki bütün kamera kutuları kapalı veya sahte görüntü. DECODE kaydı ayrı bir kamera akışı açar; görüşme kamerası kapalıyken kaydın çalıştığı **denenmedi**.
- [ ] Panelde e-posta adresi görünür ("The report was sent to …"). Demo için kişisel olmayan adres kullanılır veya panel gösterilmez.
- [ ] Kamera adı kişisel olabilir (ör. "Ayşe's iPhone Camera"). Raporda çıkmaz, ama olay listesinde (JSON) kalır; JSON gösterilmez.
- [ ] Tarayıcı profili, bildirimler, dosya yolu ve e-posta penceresi ekranda değil.
- [ ] Rapor açılıp son kez kontrol edilir: yalnız kişi kodu, oda, tarih, süre, dil ve sonuç.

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
> - **Ne kaydediliyor:** Yüzünüzün videosu; noktaların ve kodun ekranda göründüğü zamanlar; adınız yerine bir kişi kodu, ekrana mesafeniz, gözlük ve ışık bilgisi; kameranızın adı, tarayıcı ve bilgisayar bilgisi. Ses ve ekran kaydı yoktur.
> - **Ne için kullanılıyor:** Bakış noktalarını ve kod okuma sırasını çıkarmak için. Sonuçlar proje raporunda, demoda ve bildiride kullanılabilir.
> - **Kim görüyor:** Videoyu yalnız DECODE ekibi görür. Yüzünüz ve adınız raporda, demoda veya bildiride gösterilmez.
> - **Ne kadar saklanıyor:** Videoyu Mehmet'e özel mesajla (ör. WhatsApp) siz gönderirsiniz. Ekibin bilgisayarında tutulur, herkese açık bir yere konmaz. **Aşağıdaki ikinci kutuyu işaretlerseniz video süresiz saklanır**, siz istediğinizde silinir. İşaretlemezseniz analizden sonra silinir. Bakış noktaları ve sonuçlar adınız olmadan, bir kodla saklanır.
> - **Bu bir beceri testi değildir.** Sonuç işe alımda veya notlandırmada kullanılmaz.
> - **Gönüllüdür.** Neden göstermeden vazgeçebilirsiniz. İsterseniz videonuzu ve bakış verinizi sileriz. Yayımlanmış sonuçlar geri alınamaz.
>
> Soru ve silme isteği için: kaydı isteyen DECODE ekip üyesi.
>
> ☐ Metni okudum, 18 yaşından büyüğüm ve kaydın alınmasını kabul ediyorum.
>
> ☐ (İsteğe bağlı) Videomun süresiz saklanmasını kabul ediyorum.
>
> Ad, tarih:

### Consent text (English)

> **DECODE eye-tracking recording: information and consent**
>
> DECODE is a CNG 491/492 graduation project at METU Northern Cyprus Campus. We study how eye movements during code reading are related to programming experience.
>
> - **What is recorded:** A video of your face; the times when the dots and the code are on the screen; a person code instead of your name, your distance to the screen, glasses and lighting; the name of your camera, and browser and computer details. There is no sound and no screen recording.
> - **What it is used for:** To find your gaze points and your reading order. The results may appear in the project report, the demo and a paper.
> - **Who sees it:** Only the DECODE team sees the video. Your face and name are not shown in the report, the demo or the paper.
> - **How long it is kept:** You send the video to Mehmet in a private message (e.g. WhatsApp). It stays on the team's computers, and is not put in any public place. **If you tick the second box below, the video is kept without a time limit** and deleted when you ask. If you do not, it is deleted after the analysis. Gaze points and results are kept under a code, without your name.
> - **This is not a skill test.** The result is not used for hiring or grading.
> - **It is voluntary.** You can stop without giving a reason. If you ask, we delete your video and gaze data. Published results cannot be withdrawn.
>
> For questions or deletion: the DECODE team member who asked you for the recording.
>
> ☐ I have read this text, I am over 18 and I agree to the recording.
>
> ☐ (Optional) I agree that my video is kept without a time limit.
>
> Name, date:

### Kayıt planı

Kayıt günü: 22 Aralık 2026 (Mehmet'in isteği, DEC-70). Herkes kendi bilgisayarında kaydeder. PE-III: 28 Aralık 2026.

| Kişi | Kayıt | Mehmet'e gönderildi | Dosya kontrolü | Kayıt onayı (yazılı) | Süresiz saklama onayı |
|---|---|---|---|---|---|
| Sude | 22–24 Aralık arası, tam tarih not recorded | Evet, WhatsApp (kendi beyanı) | Yapılmadı | Evet, 26 Aralık | Evet, 26 Aralık |
| İrem | 23 Aralık (DEC-70 yorumu) | not recorded | not recorded | Yok | Yok |
| Burcu | not recorded | not recorded | not recorded | Yok | Yok |
| Mehmet | not recorded | – | not recorded | Yok | Yok |

Durum 26 Aralık 2026: Sude, kendi videosunun kaydını ve süresiz saklanmasını agent'ına yazılı olarak kabul etti ("kabul ediyorum"). Yüzü ve adı gösterilmeyecek; istediğinde silinir. Diğer üç kişinin yazılı onayı yok. Sude kayıttan önce yalnız şunu kabul etti: neyin kaydedildiği ve videonun Mehmet'e gideceği, "yalnız bu araştırma için" saklanacağı. Süresiz saklama ona sonradan soruldu.

### Kayıt sayfasındaki onay ekranı ile fark

Karşılaştırılan: `experiments/dec-70/build_standalone.py` ve `experiments/dec-90/consent.html`, 22 Aralık (`3f4abca`) ve güncel `main`. Linear'daki ek dosyanın kendisi açılmadı.

| Konu | Sayfadaki ekran | Bu metin |
|---|---|---|
| Video nerede | Kişinin bilgisayarında, Mehmet'e elle gönderilir | Aynı |
| Kullanım | "only for this research" | Rapor, demo ve bildiri açıkça yazıyor |
| Saklama | Süre yok | Süresiz saklama ayrı onay; onay yoksa analizden sonra silinir |
| Yüzün ve adın gösterilmesi | Geçmiyor | Gösterilmez |
| Gaze noktaları ve sonuç | 22 Aralık sürümünde geçmiyor | Adsız, kodla saklanır |

Bu yüzden ekrandaki onay, bu metnin yerine geçmez.

### MiroTalk oturumu: onay ekranı ile davranış

Onay ekranı (`src/web/consent.js`): "The video is deleted after analysis, and at the latest 90 minutes after the recording ends. Your gaze points, reading path and result are kept."

| Durum | Video | Onay ekranıyla uyum |
|---|---|---|
| Developer reddeder | Hiç kaydedilmez | Uyumlu |
| Analiz başarılı | Hemen silinir; silme hata verirse her dakika yeniden denenir | Uyumlu |
| Analiz başarısız veya kapalı | En geç 90. dakikada silinir | Uyumlu |
| Sunucu bu sırada yeniden başlar | 90 dakika baştan başlamaz, kalan süre işler | Uyumlu |
| Developer'ın bağlantısı kopar, kamera kaybolur veya Interviewer durdurur | Yüklenen her şey silinir | Uyumlu |
| Interviewer çıkar veya bağlantısı kopar | Kayıt durur, yüklenen her şey silinir. Sessiz ağ kopmasında sunucu fark edene kadar sürer | Uyumlu |
| Sunucu kayıt sırasında kapanır | Yarım video, sunucu yeniden açılınca silinir. Açılmazsa kalır | Uyumlu; sunucu kapalı kalırsa değil |
| Ekip kaydı (yalnız `--team`) | Süresiz kalır | Uyumlu; onay ekranı bunu yazıyor |

Ekranda geçmeyenler: olay listesinde ve dosya adında kişinin görüşmeye girdiği **ad** kalıyor; kamera, tarayıcı ve ekran bilgisi de saklanıyor; rapor Interviewer'a e-postayla gidebiliyor; saklanan dosyaların süresi yok; onayın verildiği an kaydedilmiyor.

gaze-nc hattı (`56333a9`) videodan yüz veya göz görüntüsünü diske yazmıyor. Göz kırpıntıları yalnız bellekte. Videonun yanında kalanlar: olay listesi, `-gaze-nc.csv` (açılar), `-fixations.csv`, `-result.json`, rapor (HTML/PDF).

### Onay ekranı için önerilen metin

90 dakika cümlesi ve ekip kaydı uyarısı 26 Aralık'ta ekrana girdi. Aşağıdaki metinden ekranda hâlâ olmayanlar: saklanan ad, kamera ve tarayıcı bilgisi, raporun e-postayla gitmesi ve ekip kaydı için ayrı kutu.

- **Gerçek görüşme:** "The video is deleted after the analysis, and at the latest 90 minutes after the recording ends. The name you joined with, camera and browser details, your gaze points, reading path and result are kept. The report is sent to the interviewer by e-mail."
- **Ekip kaydı (yalnız development):** "Team test recording: your video is kept without a time limit, until you ask us to delete it." Ayrı bir onay kutusuyla.

## Ölçümler

**28 Aralık 2026**, agent, bulut ortamı (Linux, Node.js 22.24.0), `main` `2d166d8`: `experiments/dec-88/retention-check.js`, simüle saatle 9 durum. Başarısız analiz, kapalı analiz ve hata sonrası yeniden başlatmada video 89. dakikada duruyor, 90. dakikada silinmiş; ekip kaydı kalıyor; diğer beş durumda hemen siliniyor.

**26 Aralık 2026 (eski davranış, tarihsel)**, agent, bulut ortamı (Linux, Node.js 22.23.5). `src/server/Decode.js` değiştirilmeden, sahte dosya, sahte e-posta ve sahte analizle çalıştırıldı: yukarıdaki durumlar için 9 deneme, 9'u da tablonun o günkü halindeki davranışı verdi. `56333a9` ile birleştirdikten sonra videonun kalıp kalmadığı betiğin o günkü sürümüyle yeniden denendi (7 durum), sonuç aynı. Rapor sayfası kişi kodu ve oda adıyla üretildi: içinde kamera adı ve tarayıcı bilgisi çıkmadı. Reddetme, kamera kaybı ve Interviewer'ın durdurması kod okunarak kontrol edildi. Tarayıcı, gerçek kamera, gerçek ağ ve gerçek analiz denenmedi.

## Sınırlamalar

- Katılımcılar ekip üyeleri: kodu ve projeyi biliyorlar. Kayıtlar hattın çalıştığını gösterir, sınıflandırma doğruluğunu göstermez.
- Linear'daki kayıt sayfasının kendisi açılmadı; karşılaştırma onu üreten koda dayanıyor.
- Dosyalar WhatsApp'tan gönderildi; telefonlarda ve sohbette kalan kopyalar da silinmeli.
- 90 dakika uzun kayıtlara yetmez. gaze-nc, Apple M4 Max CPU'da kaydın dakikası başına 377–381 sn sürdü (DEC-115): 90 dakikada en çok yaklaşık 14 dakikalık video. Süre makineye bağlı; sırada bekleyen analiz bu süreyi kısaltır.
- Repo herkese açık. `docs/dec-70-mirotalk-entegrasyon.md` bir ekip üyesinin adını, kaydının sonuç sınıfıyla birlikte yazıyor. Kişi koduna çevrilmesi Mehmet ve İrem'e bildirildi; git geçmişinde yine kalır.
- KVKK md. 4 ve GDPR md. 5, kişisel verinin amaç için gereken süreden uzun tutulmamasını ister. Süresiz saklama bu ilkeyle çelişebilir; danışmanlara sorulmalı.
- Metin hukuki görüş değildir. Ekip dışından katılımcı alınırsa etik kurul onayı gerekip gerekmediği önce danışmanlara sorulmalı.
- Makineye bağlı: çözünürlük ve fps kameraya bağlıdır.

## Todo

- [x] Saklama süresi: Mehmet'in kararı, 26 Aralık 2026 (Sonuç).
- [ ] Süresiz saklamanın danışmanlara sorulması (Sınırlamalar).
- [ ] Sude, İrem, Burcu, Mehmet: onay metnini okuyup iki kutu için ayrı ayrı DEC-88'e yaz.
- [ ] Mehmet: tablodaki eksikleri doldur, dosyaları kontrol et.
- [ ] Silme isteği gelirse bütün kopyaları sil (bilgisayar, WhatsApp, yedekler).

- [ ] Mehmet: eski kayıtlardaki adları kodla değiştir, kişi–kod listesini repo dışında tut.
- [ ] Yayından önce: development'taki ekip kaydı seçeneğini kaldır, ekip videolarının listesini gözden geçir.
- [ ] Karar (Mehmet, DEC-70): saklanan sonuçlar, rapor ve olay listesi ne zaman silinecek?
- [ ] Mehmet, İrem: onay ekranında eksik kalan cümleler (yukarıda).
- [x] Kod `main`'e girince `experiments/dec-88/retention-check.js` ile yeniden kontrol (28 Aralık 2026).

## SRS için cümle

> Demo recordings are voluntary and need written consent. A team member's video is kept without a time limit only with separate consent, and is deleted on request. No face or real name is shown in the demo.
