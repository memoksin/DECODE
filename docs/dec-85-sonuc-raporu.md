# DEC-85 — Oturum sonu mesajları ve örnek sonuç raporu

Kayıt: 25 Aralık 2026, İrem + agent.

## Sonuç

- **Canlı sonuç ekranı yok.** Analiz saatler sürüyor; rapor Interviewer'a PDF olarak e-postayla gidecek (Mehmet kararı, 23 Aralık 2026, `docs/dec-95-dfd.md`). İrem 25 Aralık'ta DEC-85'in kapsamını buna göre değiştirdi.
- Oturum bitince biten şey kayıt, analiz değil. Mesajlar bunu söylüyor:

| Kime | Mesaj | Dosya |
|---|---|---|
| Developer | "The recording is complete and your camera is off. You can return to the interview." | `experiments/dec-116/session.html` |
| Interviewer (oturumu yürüten kişi) | "The analysis has started. The report will be sent to your e-mail in a few hours." | `experiments/dec-116/interviewer-end.html` |

- **Örnek rapor:** `experiments/dec-85/sample-report.pdf`. Her Developer için tahmin edilen sınıf, iki trending path'e benzerlik yüzdesi ve kalibrasyon hatası. Hata sınırın üstündeyse sonuç kalır, "Unreliable result" uyarısı ve nedeni eklenir.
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

| Senaryo | Sonuç |
|---|---|
| Demo oturumu 1 (3 Developer, biri unreliable) | 1 sayfa A4, 46 KB |
| Demo oturumu 2 (biri undecided; biri tam sınırda, 2,0°) | 1 sayfa A4, 42 KB; sınırdaki sonuç güvenilir sayılıyor |
| Olmayan oturum (`?session=9`) | "The results could not be loaded." |
| Developer akışı baştan sona (`?fake=1&fast=1`, gerçek kamera yok) | Yeni bitiş metni görünüyor, konsol hatası yok |

## Sınırlamalar

- Rapordaki bütün veriler sentetik. Trending path'ler de örnek; `src/sta/trending_paths_code_a.json` içindeki gerçek veriden kurulanlar değil.
- E-posta gönderimi, otomatik PDF üretimi ve analizin kendiliğinden başlaması yok.
- Interviewer sayfası Developer'ın oturumuna bağlı değil; elle açılıyor.
- "A few hours" makineye ve kayıt süresine bağlı: 30 dakikalık kayıt Apple M4 Max CPU'da 3,5 saat (`docs/final/conclusion.md`). Başka makinede farklı olur.
- 2,0° kalibrasyon sınırı yer tutucu; ekip karar vermedi (DEC-69).
- SRS UI-4'teki güven yüzdesi yok; nasıl hesaplanacağı kararlaştırılmadı.

## Todo

- [x] Developer ve Interviewer bitiş mesajları
- [x] Örnek rapor (PDF)
- [x] Uygulamadaki rapor ekranı (UI-4) kalkıyor; rapor yalnız e-postayla PDF (Mehmet kararı, 25 Aralık 2026)
- [ ] SRS F8, UI-4 ve ilgili diyagramlar (DEC-96)

## SRS için cümle

> When the recording is complete, the system shall inform the Interviewer that the analysis has started and that the classification report will be sent by e-mail.
