# DEC-88 — Demo kaydı: protokol, onay metni, kayıt planı

Kayıt: 24 Aralık 2026, Sude (agent yardımıyla).

## Sonuç

- Kayıt adımları, geçerlilik şartları, yazılı onay metni (Türkçe ve İngilizce) ve kayıt planı bu dosyada.
- **Bu dosya ilk kayıtlardan sonra yazıldı.** Sude'ye kayıttan önce neyin kaydedildiği ve videonun kime gideceği anlatıldı, kabul etti; kayıt sayfasında da onay ekranı var. Diğerlerinin onayı: not recorded. Kayıt veren herkes aşağıdaki metni sonradan okuyup kabul etmeli; kabul etmeyenin kaydı silinir.
- **Saklama süresi (Sude, 24 Aralık 2026):** videolar en geç **30 Haziran 2027**'de silinir. Dosyalar Mehmet'te olduğu için onun da onayı gerekiyor (Todo).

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
> - **Ne kaydediliyor:** Yüzünüzün videosu; noktaların ve kodun ekranda göründüğü zamanlar; adınız veya baş harfleriniz, ekrana mesafeniz, gözlük ve ışık bilgisi. Ses ve ekran kaydı yoktur.
> - **Ne için kullanılıyor:** Bakış noktalarını ve kod okuma sırasını çıkarmak için. Sonuçlar proje raporunda, demoda ve bildiride kullanılabilir.
> - **Kim görüyor:** Videoyu yalnız DECODE ekibi görür. Yüzünüz raporda, demoda veya bildiride gösterilmez. Bunun için ayrıca izniniz istenir.
> - **Ne kadar saklanıyor:** Video ekibin bilgisayarında tutulur, internette paylaşılmaz ve en geç 30 Haziran 2027'de silinir. Bakış noktaları ve sonuçlar adınız olmadan, bir kodla saklanır.
> - **Bu bir beceri testi değildir.** Sonuç işe alımda veya notlandırmada kullanılmaz.
> - **Gönüllüdür.** Neden göstermeden vazgeçebilirsiniz. İsterseniz videonuzu ve bakış verinizi daha erken sileriz. Yayımlanmış sonuçlar geri alınamaz.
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
> - **What is recorded:** A video of your face; the times when the dots and the code are on the screen; your name or initials, your distance to the screen, glasses and lighting. There is no sound and no screen recording.
> - **What it is used for:** To find your gaze points and your reading order. The results may appear in the project report, the demo and a paper.
> - **Who sees it:** Only the DECODE team sees the video. Your face is not shown in the report, the demo or the paper. We ask for separate permission for that.
> - **How long it is kept:** The video stays on the team's computers, is not shared online and is deleted by 30 June 2027 at the latest. Gaze points and results are kept under a code, without your name.
> - **This is not a skill test.** The result is not used for hiring or grading.
> - **It is voluntary.** You can stop without giving a reason. If you ask, we delete your video and gaze data earlier. Published results cannot be withdrawn.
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

| Kişi | Kayıt | Mehmet'e gönderildi | Dosya kontrolü | Yazılı onay |
|---|---|---|---|---|
| Sude | 22–24 Aralık arası, tam tarih not recorded | Evet, WhatsApp (kendi beyanı) | Yapılmadı | Bekliyor |
| İrem | 23 Aralık (DEC-70 yorumu) | not recorded | not recorded | Bekliyor |
| Burcu | not recorded | not recorded | not recorded | Bekliyor |
| Mehmet | not recorded | – | not recorded | Bekliyor |

## Ölçümler

Ölçüm yok (protokol).

## Sınırlamalar

- Katılımcılar ekip üyeleri: kodu ve projeyi biliyorlar. Kayıtlar hattın çalıştığını gösterir, sınıflandırma doğruluğunu göstermez.
- Kayıt sayfasındaki onay ekranının metni bu dosyayla karşılaştırılmadı (sayfa Linear eki, repoda yok).
- Dosyalar WhatsApp'tan gönderildi; telefonlarda ve sohbette kalan kopyalar da silinmeli.
- Metin hukuki görüş değildir. Ekip dışından katılımcı alınırsa etik kurul onayı gerekip gerekmediği önce danışmanlara sorulmalı.
- Makineye bağlı: çözünürlük ve fps kameraya bağlıdır.

## Todo

- [ ] Mehmet: 30 Haziran 2027 silme tarihini onayla.
- [ ] Sude, İrem, Burcu, Mehmet: onay metnini okuyup DEC-88'e "kabul ediyorum" yaz.
- [ ] Mehmet: tablodaki eksikleri doldur, dosyaları kontrol et.
- [ ] 30 Haziran 2027: bütün kopyaları sil (bilgisayar, WhatsApp, yedekler).

## SRS için cümle

> Demo recordings are voluntary and need written consent. The face videos stay within the team and are deleted by 30 June 2027 at the latest.
