# DEC-95 — Final rapor 4.2.3: context, level-0 ve level-1 DFD

Kayıt: 23 Aralık 2026, Sude (agent yardımıyla).

## Sonuç

- Dört yeni DFD çizildi, level-0 güncellendi. Hepsi `docs/sdd/` altında, `.drawio` + `.png`:

| Diyagram | Dosya | İçerik |
|---|---|---|
| Context | `dfd-context` | DECODE tek süreç, 4 dış varlık |
| Level-0 | `dfd-level-0` | 7 süreç (DEC-77), e-posta eklendi |
| Level-1 analiz | `dfd-level-1-analysis` | 3.0, 4.0, 5.0 |
| Level-1 rapor | `dfd-level-1-report` | 6.0: rapor → PDF → e-posta |
| Level-1 offline | `dfd-level-1-offline` | 7.0: dataset → trending path |

- **Karar (Mehmet, 23 Aralık 2026, WhatsApp, Sude'ye):** rapor eş zamanlı çıkmıyor, Interviewer'a PDF olarak e-postayla gidiyor. Neden: "30 dakikalık video 4 saatte işleniyor". Ölçülen değer 3,5 saat (Apple M4 Max, CPU; `docs/final/conclusion.md`).
- Rapor metni: `docs/final/4-2-3-data-flow-diagrams.md`.

## Yöntem

- Level-0 değişiklikleri: e-posta adresi 1.0'dan D1'e yazılıyor, 6.0 oradan okuyor; 6.0 → Interviewer akışı "Classification Report (PDF, E-mail)". Dataset akışına "Experience Years" (gruplar anketten kuruluyor, DEC-87) ve "Code Images" (3×3 grid görselden çıkıyor, DEC-64) eklendi.
- Alt süreçler prototip adımlarından alındı: 3.x ve 4.1 DEC-84, 4.2 DEC-66, 5.x DEC-68, 7.x DEC-64, 87, 104 ve 67.
- 1.0 ve 2.0 açılmadı; adımları activity ve sequence diyagramlarında var.
- E-posta sunucusu dış varlık olarak çizilmedi: yalnız taşıyıcı, veriyi değiştirmiyor.
- Çizim: `experiments/dec-95/dfd_levels.py`, `experiments/dec-77/dfd.py` fonksiyonlarını kullanır. PNG, SVG'den Chromium (Playwright) ile alındı. `--test`, her diyagramın dış akışlarını level-0 ile karşılaştırır (balancing).

## Ölçümler

Ölçüm yok (tasarım çalışması).

## Sınırlamalar

- PDF ve e-posta prototipte yok; yalnız tasarım.
- Prototip fixation'ı bakış açısı üzerinde bulup merkezini sonra ekrana çeviriyor (DEC-84). Diyagramda sıra ters: önce ekran konumu (3.3), sonra fixation (4.1). Level-0 ile uyum için böyle bırakıldı.
- 3.0 her oturumda saklanan gaze noktalarını D5'e yazar; prototipte veri tabanı yok, çıktı CSV.
- Makineye bağlı değil (diyagram); 3,5 saat süresi makineye bağlı.

## Todo

- [ ] E-posta kararının diğer yerlere işlenmesi: SRS F8, UI-4, View Classification Report, 2.1 dış arayüzler; sequence 2, activity 3, component ve class diyagramları; onay metni (DEC-96, İrem ve Mehmet). 25 Aralık: F8, activity 3, sequence 1 ve onay metni tamam; kalanlar `docs/dec-96-diyagram-uyumu.md` içinde.
- [ ] Rapor ekranı (UI-4) kalıyor mu, yalnız e-posta mı? Karar Mehmet'te.

## SRS için cümle

> The analysis runs after the session, and the Interviewer receives the classification report as a PDF by e-mail when it is ready.
