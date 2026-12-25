# DEC-77 — SDD 3.2.3 Data Flow Diagram (level-0)

Kayıt: 26 Kasım 2026, Sude (agent yardımıyla).

## Sonuç

- Tek level-0 DFD çizildi: `docs/sdd/dfd-level-0.drawio` + `docs/sdd/dfd-level-0.png`.
- 4 dış varlık: Interviewer, Candidate, MiroTalk, Eye-Tracking Dataset.
- 7 süreç: 1.0 Open Session, 2.0 Get Consent & Calibrate, 3.0 Estimate Gaze, 4.0 Generate Scanpath, 5.0 Classify Experience, 6.0 Report Results, 7.0 Build Trending Paths (offline).
- 5 veri deposu: D1 Sessions, D2 Candidates, D3 Code Stimuli, D4 Trending Paths, D5 Gaze Data.
- Ana veri yolu: webcam recording → gaze points → scanpath (AOI dizisi) → trending paths ile karşılaştırma → predicted class → classification report.

## Yöntem

- Kaynak: SRS 1.4.1 (context diagram, MiroTalk ve dataset arayüzleri), 1.4.2 (F1–F9), 2.2 (Run Analysis Session, View Classification Report), 2.5 (ERD varlıkları).
- Süreçler F1–F9'dan türetildi: F1 → 1.0, F2+F3 → 2.0, F5 → 3.0 ve 4.0, F6 → 4.0, F7 → 5.0, F8 → 6.0, F9 → 7.0 + D4. F4 (Webcam Recording) MiroTalk varlığından gelen "Live Webcam Frames" akışı olarak gösterildi.
- 22 Aralık 2026 düzeltme (Mehmet, DEC-93 yorumu): Eye-Tracking Dataset → 7.0 akışı "Labelled Scanpaths" değil **"Raw Gaze Data"**; dataset ham göz verisi veriyor, fixation ve scanpath 7.0'da üretiliyor (DEC-104).
- 23 Aralık 2026 güncelleme (DEC-95): rapor Interviewer'a PDF olarak e-postayla gidiyor; e-posta adresi 1.0 → D1 → 6.0. Dataset akışına "Experience Years" ve "Code Images" eklendi. Context ve level-1: `docs/dec-95-dfd.md`.
- Saklama kararı (27 Kasım 2026, Sude: "ekibe uyalım"; Mehmet DEC-76/77 yorumları, SDD Intro, `docs/sdd/sdd-inatci-sorular.md` S8): video analizden sonra silinir; gaze noktaları (D5), scanpath ve sonuç (D2) saklanır. Daha önce DFD "gerçek zamanlı, video hiç kaydedilmez" gösteriyordu (26 Kasım); bu geri alındı, akış yine "Webcam Recording".
- Bileşen eşleşmesi (component diagram, DEC-72): 1.0 → Interviewer Screen + Session Controller; 2.0 → Candidate Screen + Session Controller; 3.0, 4.0, 5.0 → Analysis Service; 6.0 → Report Screen + Report Controller; 7.0 → offline script (çalışan sistemin parçası değil); D1–D5 → Database.
- Depolar ERD'den: Session → D1, Candidate (consent, calibration error, predicted class) → D2, CodeStimulus (AOI'ler) → D3, trending path → D4.
- Gösterim: Gane–Sarson tarzı, ekibin önceki bir dersteki raporuyla aynı kutu yapısı (süreç = üstte numara + kesikli çizgi + büyük harf isim, yuvarlak köşeli kutu; dış varlık = düz kutu; depo = "Dn | AD" kutusu). İlk taslak Yourdon/DeMarco (daire) idi; Sude'nin isteğiyle değiştirildi (26 Kasım 2026). Kurallar `.claude/skills/diagramming/SKILL.md` DFD bölümü: numaralı fiil süreçleri, isim akışları, depoya akış sadece süreç üzerinden, varlıktan varlığa akış yok.
- Düzen (27 Kasım 2026, Sude'nin draw.io taslağı): süreçler ortada tek sütun, varlık/depolar iki yanda, dik açılı akışlar; tüm yazılar 20 punto (raporda okunurluk). Sude'nin taslağındaki 1.0 → 2.0 akışı korundu, etiketi "Session Info" (taslakta "Session Record").
- Diyagramda aday için "Candidate" kullanıldı (takım kararı, 26 Kasım 2026).
- Çizim aracı: draw.io dosyası `experiments/dec-77/dfd.py` ile üretildi; PNG aynı koordinatlardan SVG → Chromium (Playwright) ile alındı, çünkü bulut oturumunda draw.io CLI yoktu. draw.io'da açınca düzenlenebilir.

## Ölçümler

Ölçüm yok (tasarım çalışması).

## Sınırlamalar

- Makine/sisteme bağlı değil (diyagram).
- Kodun adaya gösterilmesi (code view) veri akışı olarak çizilmedi; level-0'ı sade tutmak için.
- Oturum listesi/rapor isteği gibi tetikleyici akışlar çizilmedi.
- PNG draw.io'nun kendi export'u değil; draw.io'da açıp "Export as PNG" ile yeniden alınabilir (görünüm biraz farklı olabilir).

## Todo

- Bileşen eşleşmesi yazıldı (Yöntem); component diagram çizimiyle son kontrol Mehmet'te.

## SRS için cümle (SDD 3.2.3 metni)

Figure X shows the level-0 data flow diagram of DECODE. The Candidate's webcam recording from MiroTalk is used only by Estimate Gaze (3.0) and is deleted after the analysis, while the gaze points (D5), the scanpath and the result (D2) are stored in the database. Processes 3.0–5.0 run in the Analysis Service after the session, and the trending paths are built once offline (7.0), so the interview never reads the public dataset.
