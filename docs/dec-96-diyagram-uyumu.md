# DEC-96 — SRS ve SDD diyagramlarını prototiple uyumla

Kayıt: 25 Aralık 2026, İrem + agent. 28 Aralık 2026'da güncellendi (İrem + agent): Sequence 2, component diyagramı ve metinler.

## Sonuç

- **Yer (İrem kararı, 25 Aralık):** güncel diyagram, metin ve ekranlar `docs/final/` altında (`diagrams/`, `ui/`). `docs/srs/` ve `docs/sdd/` teslim edilmiş eski halleriyle duruyor.
- **UI-1 ve UI-2** artık çalışan Liquid Glass ekranlarının görüntüsü (DEC-116). UI-3 de Liquid Glass (`experiments/dec-116/interviewer-live.html`), ama yalnız tasarım. Developer'ın kod okuma ekranı rapora konmadı: üzerindeki *Finish reading* düğmesi, okumayı Interviewer'ın bitirdiği ekip kararıyla çelişiyor (İrem, 25 Aralık). Developer ekranını paylaşıyor, Interviewer paylaşılan ekranı izliyor ve yalnız *End analysis* düğmesi var (İrem, 25 Aralık). Kod paneli, 3×3 grid, canlı değerler ve *Recalibrate* çıkarıldı; grid yalnız analizde kullanılıyor. UI-4 artık e-postayla giden PDF raporun görüntüsü (`experiments/dec-85/sample-report.pdf`, demo verisi).
- **28 Aralık, prototip ekranları:** UI-1, UI-2 ve UI-3 `src/web` kodundan yeniden alındı. UI-3 artık Developer'ın gerçek okuma ekranı ve Interviewer'ın DECODE paneli; eski tasarım görüntüsünde kod gerçekte olduğundan küçüktü. Eski itiraz (*Finish reading* düğmesi) geçersiz, prototipte o düğme yok.
- Final metinleri: `1-5-product-overview.md`, `2-2-use-cases.md` (yalnız değişen kısımlar), `4-2-1-activity-diagrams.md`, `4-2-2-sequence-diagrams.md`.

| Dosya | Düzeltme | Dayanak |
|---|---|---|
| Activity 1 (kalibrasyon) | Tek doğrulama noktası → noktalar (4) | DEC-116 |
| Activity 2 (kayıt) | Kayıt onaydan sonra başlar; 4 sn'lik parçalar paralel yüklenir; okumadan sonra doğrulama noktaları; Interviewer'a bilgi, sonra analiz | DEC-82, 85, 116 |
| Activity 3 (analiz) | Sona "Create PDF report" ve "Send report by e-mail" | DEC-95 |
| Sequence 1 | Activity 2 ile aynı farklar (`par` çerçevesi); `saveResult(class, confidence)` → `saveResult(result)`, çünkü güven yüzdesi hesaplanmıyor | DEC-82, 85, 116 |
| Sequence 1 (28 Aralık) | Yükleme Session Controller yerine yeni MiroTalk SFU yaşam çizgisine gidiyor | DEC-82 (`/recSync`) |
| Sequence 2 (28 Aralık) | Yeniden çizildi: sonuç → PDF → posta sunucusu → Interviewer; posta kabul edilmezse rapor sunucuda kalır | Mehmet kararı (DEC-86); DEC-70 |
| Component + deployment (28 Aralık) | Report Screen çıktı; Mail Server ve Video recording eklendi; Upload MiroTalk SFU'da; Candidate Screen Session arayüzünü kullanıyor | DEC-70, DEC-82, DEC-86 |
| Sequence 1, Activity 1, Activity 3 (28 Aralık) | Prototiple aynı yapıldı: kod başlatırken seçiliyor; model kurma ve hata ölçümü analizde; canlı yüz uyarısı çıktı; kısa okumada sınıf yok | `src/web/session.js`, `src/analysis/analyze_session.py` |
| Context diagram | "labelled scanpaths" → "raw gaze data" | DEC-104, Mehmet'in notu |
| Onay metni (UI-1; eski sayfa `experiments/dec-90/consent.html` de düzeltildi) | Video parça parça yüklenir; gaze noktaları, okuma yolu ve sonuç saklanır | Mehmet'in notu; DEC-116 metni |
| Final metinleri | F4, F8, UI-1, UI-2, UI-3, Run Analysis Session adımları | Yukarıdakiler |

Mehmet'in DEC-96'daki dört notu (22 Aralık) karşılandı.

## Yöntem

- Kaynaklar: `experiments/dec-116/`, DEC-82, 84, 85, 95 bulguları ve Mehmet'in Linear yorumu.
- `.drawio` dosyaları betikle düzenlendi, PNG'ler draw.io masaüstü ile alındı (`-x -f png -s 2 -b 10`), gözle kontrol edildi. UI-1, UI-2 ve UI-3: `experiments/dec-96/ui_shots.py` (Playwright, Google Chrome, sahte kamera, 1536×864, 2×). Görüntüler bu bilgisayarda açılan gerçek bir MiroTalk görüşmesinden: Interviewer ve Developer iki Chrome penceresiyle, çizilmiş sahte kameralarla katılıyor. Analiz kapalı; oturum sonunda kayıt siliniyor. Bu, iki bilgisayarla yapılmış bir deneme değildir. draw.io sürümü: not recorded.

## Ölçümler

Kod paneli (LengthOfLast), 1536×864 sayfada: 1331×775 px, ekranın %78'i. 28 Aralık 2026, İrem + agent. Ekran boyutuna bağlı; öyle olması gerekir, çünkü kod ekrana sığdığı kadar büyütülüyor.

## Sınırlamalar

Diyagramlarda duran, prototipte henüz olmayan adımlar:

- **Veri tabanı:** prototip sonuçları dosyada tutuyor.
- Upload'ın MiroTalk SFU'da gösterilmesi prototipe göre çizildi; Mehmet'e 25 Aralık'ta sorulan soru henüz cevaplanmadı.
- Context diyagramında posta sunucusu yok; component diyagramında var.
- DFD (Sude, 4.2.3) hâlâ modeli kalibrasyon sırasında kuruyor: 2.0 süreci "Gaze Model" ve "Calibration Error" veriyor. Prototipte ikisi de analizde (3.0).

## Todo

- [x] Sequence 2, UI-4 ve View Classification Report: uygulamadaki rapor ekranı kalktı, rapor e-postayla PDF (Mehmet kararı, DEC-86).
- [x] Component diagram: Upload MiroTalk SFU'da.
- [x] Prototipte okumayı Interviewer bitiriyor (DEC-70).
- [ ] Mehmet'in component diyagramı onayı.

## SRS için cümle

> The webcam recording starts right after consent and is uploaded in 4-second parts while the session runs.
