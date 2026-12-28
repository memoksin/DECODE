# DEC-96 — SRS ve SDD diyagramlarını prototiple uyumla

Kayıt: 25 Aralık 2026, İrem + agent. 28 Aralık 2026'da güncellendi (İrem + agent): Sequence 2, component diyagramı ve metinler.

## Sonuç

- **Yer (İrem kararı, 25 Aralık):** güncel diyagram, metin ve ekranlar `docs/final/` altında (`diagrams/`, `ui/`). `docs/srs/` ve `docs/sdd/` teslim edilmiş eski halleriyle duruyor.
- **UI-1 ve UI-2** artık çalışan Liquid Glass ekranlarının görüntüsü (DEC-116). UI-3 de Liquid Glass (`experiments/dec-116/interviewer-live.html`), ama yalnız tasarım. Developer'ın kod okuma ekranı rapora konmadı: üzerindeki *Finish reading* düğmesi, okumayı Interviewer'ın bitirdiği ekip kararıyla çelişiyor (İrem, 25 Aralık). Developer ekranını paylaşıyor, Interviewer paylaşılan ekranı izliyor ve yalnız *End analysis* düğmesi var (İrem, 25 Aralık). Kod paneli, 3×3 grid, canlı değerler ve *Recalibrate* çıkarıldı; grid yalnız analizde kullanılıyor. UI-4 artık e-postayla giden PDF raporun görüntüsü (`experiments/dec-85/sample-report.pdf`, demo verisi).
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
| Context diagram | "labelled scanpaths" → "raw gaze data" | DEC-104, Mehmet'in notu |
| Onay metni (UI-1; eski sayfa `experiments/dec-90/consent.html` de düzeltildi) | Video parça parça yüklenir; gaze noktaları, okuma yolu ve sonuç saklanır | Mehmet'in notu; DEC-116 metni |
| Final metinleri | F4, F8, UI-1, UI-2, UI-3, Run Analysis Session adımları | Yukarıdakiler |

Mehmet'in DEC-96'daki dört notu (22 Aralık) karşılandı.

## Yöntem

- Kaynaklar: `experiments/dec-116/`, DEC-82, 84, 85, 95 bulguları ve Mehmet'in Linear yorumu.
- `.drawio` dosyaları betikle düzenlendi, PNG'ler draw.io masaüstü ile alındı (`-x -f png -s 2 -b 10`), gözle kontrol edildi. UI-1, UI-2 ve UI-3: `experiments/dec-96/ui_shots.py` (Playwright, Google Chrome, sahte kamera, 1280×800, 2×). draw.io sürümü: not recorded.

## Ölçümler

Ölçüm yok (tasarım çalışması). Makineye bağlı değil.

## Sınırlamalar

Diyagramlarda duran, prototipte henüz olmayan adımlar:

- **Kalibrasyon hatasını oturum sırasında ölçmek** ve tekrar döngüsü. Prototipte hata, oturumdan sonraki analizde ölçülüyor.
- **Yüz kaybı uyarısı** (Sequence 1, `opt`).
- **Kod seçimi:** Sequence 1'de kalibrasyondan sonra; prototipte Interviewer kodu başlatırken seçiyor.
- **Veri tabanı:** prototip sonuçları dosyada tutuyor.
- **UI-3 bir tasarım görüntüsü** ve üzerinde "Not connected to a session yet" yazıyor. Prototipte *End analysis*, görüşmenin üstündeki DECODE panelinde.
- Upload'ın MiroTalk SFU'da gösterilmesi prototipe göre çizildi; Mehmet'e 25 Aralık'ta sorulan soru henüz cevaplanmadı.
- Context diyagramında posta sunucusu yok; component diyagramında var.
- Activity 3'te sıra "önce ekran konumu, sonra fixation"; prototip tersini yapıyor. DFD ile aynı kalsın diye değiştirilmedi (DEC-95).

## Todo

- [x] Sequence 2, UI-4 ve View Classification Report: uygulamadaki rapor ekranı kalktı, rapor e-postayla PDF (Mehmet kararı, DEC-86).
- [x] Component diagram: Upload MiroTalk SFU'da.
- [x] Prototipte okumayı Interviewer bitiriyor (DEC-70).
- [ ] Mehmet'in component diyagramı onayı.

## SRS için cümle

> The webcam recording starts right after consent and is uploaded in 4-second parts while the session runs.
