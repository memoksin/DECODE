# DEC-85 — Oturum sonu mesajları ve örnek sonuç raporu

Kayıt: 25 Aralık 2026, İrem + agent. Rapor tasarımı 28 ve 29 Aralık 2026'da yenilendi (DEC-118).

## Sonuç

- **Canlı sonuç ekranı yok.** Analiz saatler sürüyor; rapor Interviewer'a PDF olarak e-postayla gidecek (Mehmet kararı, 23 Aralık 2026, `docs/dec-95-dfd.md`). İrem 25 Aralık'ta DEC-85'in kapsamını buna göre değiştirdi.
- Oturum bitince biten şey kayıt, analiz değil. Mesajlar bunu söylüyor:

| Kime | Mesaj | Dosya |
|---|---|---|
| Developer | "The recording is complete and your camera is off. You can return to the interview." | `experiments/dec-116/session.html` |
| Interviewer (oturumu yürüten kişi) | "The analysis has started. The report will be sent to your e-mail in a few hours." | `experiments/dec-116/interviewer-end.html` |

- **Örnek rapor:** `experiments/dec-85/sample-report.pdf`. Her Developer için tahmin edilen sınıf, iki trending path'e benzerlik yüzdesi ve kalibrasyon hatası. Hata sınırın üstündeyse sonuç kalır, "Unreliable result" uyarısı ve nedeni eklenir.
- **Tasarım (DEC-118, 29 Aralık 2026):** hocalar 28 Aralık'taki kartlı tasarımı yapay zekâ işi gibi buldu (İrem). Yenisi düz bir test raporu: çizgili tablolar, siyah çizgiler, Arial, az renk. Yazılar ve iki benzerlik çemberi kaldı; iki ayrı çember, çünkü iki yüzdenin toplamı 100 etmez. Experienced yeşil, novice mavi (İrem kararı). Güvenilir olmayan sonuçta kırmızı çerçeve nedenleri sıralar, sınıf ve çemberler gri olur. Uyarı yoksa tablo yalnız "No reliability warning" der; doğrulanmış eşik olmadığı için "güvenilir" demez. Yalnız `src/analysis/report.html` değişti; veri alanları aynı.
- **Örnek rapor tek kişilik:** ad "Developer 1" (İrem kararı, 29 Aralık 2026; önce "İrem" yazıyordu), veriler sentetik. Süre 8 dakika; 42 dakikalık kayıt 90 dakika sınırı içinde analiz edilemezdi.
- Kalibrasyon hatası iki ondalıkla yazılır (2.04°); tek ondalıkta 2,0° sınırına eşit görünüyordu.
- Rapor ve Interviewer sayfası prototip olduğunu yazıyor: raporda "Demo data, not a real interview", sayfada "No report is sent".

## Yöntem

- `results.py`, `synthetic_sessions.json` verisini DEC-68 `classify` ile sınıflandırıp `results.json` yazar; `report.html` yalnız gösterir.
- Önizleme için önce kökten `python experiments/dec-85/results.py` çalıştırın. Betik güncel şablonu örnek verinin yanına kopyalar. Yerel sunucular: `.claude/launch.json` içinde `dec-85-report` (port 8085, `/report.html`) ve `dec-116-screens` (port 8116, `/interviewer-end.html`).
- PDF, sunucu açıkken Chrome ile alınır:

```
chrome --headless=new --no-pdf-header-footer --virtual-time-budget=5000 --print-to-pdf=<tam yol>/sample-report.pdf "http://localhost:8085/report.html?session=1"
```

- Test: 25 Aralık 2026, agent, Windows 11 Pro 10.0.26300. PDF: Chrome 159.0.8154.113. Ekranlar: Claude masaüstü uygulamasının tarayıcısı.

## Ölçümler

Rapor satırları 28 Aralık 2026'da yeni tasarımla yeniden ölçüldü (DEC-118; İrem + agent, aynı bilgisayar, Chrome 159.0.8154.113). Diğer satırlar 25 Aralık'tan.

| Senaryo | Sonuç |
|---|---|
| Tablolu tasarım (29 Aralık 2026): demo oturumu 1, unreliable (%12,3 ve %100), undecided (%0 ve %0), sonuçsuz ve 126 harfli ad | Her biri 1 sayfa A4; uyarı, nedenler ve çemberler doğru |
| Kartlı tasarım, demo oturumu 1, çemberli (tek Developer) | 1 sayfa A4, 70 KB |
| Çemberli tek sayfada üç uç durum: undecided (%0 ve %0), unreliable (%12,3 ve %100), sonuçsuz | 1 sayfa A4; çemberler, uyarı ve nedenler doğru |
| Demo oturumu 1, çubuklu eski tasarım (3 Developer, biri unreliable) | 1 sayfa A4, 84 KB |
| Demo oturumu 2 (biri undecided; biri tam sınırda, 2,0°) | 1 sayfa A4, 74 KB; sınırdaki sonuç güvenilir sayılıyor |
| Gerçek oturum biçiminde, sahte veriyle tek Developer: experienced, novice, undecided | Her biri 1 sayfa A4, uyarı yok |
| Aynı biçimde unreliable (4 neden, hata 2,04°) | 1 sayfa A4; uyarı ve dört neden görünüyor |
| Aynı biçimde sonuçsuz (kısa okuma, hata ölçülemedi, 126 harften uzun ad) | 1 sayfa A4; "No result", çubuk yok, ad satıra bölünüyor |
| Olmayan oturum (`?session=9`) | "The results could not be loaded." |
| Developer akışı baştan sona (`?fake=1&fast=1`, gerçek kamera yok) | Yeni bitiş metni görünüyor, konsol hatası yok |

## Sınırlamalar

- Rapordaki bütün veriler sentetik. Trending path'ler de örnek; `src/sta/trending_paths_code_a.json` içindeki gerçek veriden kurulanlar değil.
- Örnek PDF elle üretilir. Gerçek oturumda analiz, PDF ve e-posta `src/server/Decode.js` ile otomatik (DEC-70).
- Rapor yalnız Windows'ta Chrome ile basıldı. Yazı tipi Arial, yoksa Helvetica; macOS çıktısı denenmedi.
- Interviewer sayfası Developer'ın oturumuna bağlı değil; elle açılıyor.
- "A few hours" makineye ve kayıt süresine bağlı: 30 dakikalık kayıt Apple M4 Max CPU'da 3,5 saat (`docs/final/conclusion.md`). Başka makinede farklı olur.
- 2,0° kalibrasyon sınırı yer tutucu; ekip karar vermedi (DEC-69).
- SRS UI-4'teki güven yüzdesi yok; nasıl hesaplanacağı kararlaştırılmadı.

## Todo

- [x] Developer ve Interviewer bitiş mesajları
- [x] Örnek rapor (PDF)
- [x] Rapor tasarımının yenilenmesi (DEC-118)
- [x] Uygulamadaki rapor ekranı (UI-4) kalkıyor; rapor yalnız e-postayla PDF (Mehmet kararı, 25 Aralık 2026)
- [ ] SRS F8, UI-4 ve ilgili diyagramlar (DEC-96)

## SRS için cümle

> When the recording is complete, the system shall inform the Interviewer that the analysis has started and that the classification report will be sent by e-mail.
