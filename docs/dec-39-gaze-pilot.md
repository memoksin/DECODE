# DEC-39 — Gaze pilot: MediaPipe vs L2CS-Net, bilinen ekran noktaları

Durum: ilk pilot kaydı alındı ve analiz edildi (1 Aralık 2026, İrem). Kapsam: tek cihazlık pilot (Mehmet'in 10 Kasım yorumu). Tam model karşılaştırması bu pilotla bitmiş sayılmaz.

## Sonuç

- **L2CS-Net, MediaPipe'tan yaklaşık 3–4 kat daha doğru.** Değerlendirme noktalarında nokta başına medyan hata: L2CS **~55 px / 0.9°**, MediaPipe **~202 px / 3.4°**.
- **MediaPipe kararsız:** 2. turda hatası 1. turun iki katına çıktı (124 → 274 px). L2CS'te turlar arasında fark yok (51 → 57 px).
- **İki model de yüzü karelerin %100'ünde buldu.**
- **Göz kırpma sonucu değiştirmiyor:** karelerin %1.3'ü kırpma. Bunlar çıkarılınca nokta başına medyan hata aynı kalıyor. Sadece tek kare hatasının üst ucu (p95) düşüyor: L2CS'te 206 → 180 px.
- **Hız:** bu laptopta (CPU) L2CS kare başına 745 ms, MediaPipe 42 ms. L2CS gerçek zamanlı çalışmaz, ama analiz zaten kayıttan sonra yapılıyor (DEC-44).
- **Karar (öneri, ekip onayı gerekli):** analiz için yerel Python servisinde L2CS kullanılmalı. MediaPipe sadece yüz bulma ya da kırpma tespiti için kalabilir.
- **Ölçek:** 3×3 grid hücresi bu ekranda 640×360 px, yani ~11°×6°. L2CS hatası (~1°) bu hücreden çok küçük. Ayrıntılı karşılaştırma DEC-101'de yapılacak. Bir kod satırı ise ~0.5°, yani satır düzeyinde AOI için iki model de yeterli değil.

## Neden bu pilot

- DEC-45 titreme ve sapmayı ölçtü. Ekran noktasına göre **doğruluk** ölçülmedi, çünkü ground truth yoktu.
- Bu pilotta ground truth var: kişi ekranda yeri bilinen noktalara bakar.
- Issue açıklamasındaki DEC-37/Meet kaydı eski yaklaşım. DEC-44 kararına göre aday kamerası tarayıcıda yerel kaydedilir; pilot da böyle kaydedilir.

## Yöntem (plan)

### Kayıt düzeni

- Tek sayfa (`experiments/dec-39/pilot.html`) hem noktaları gösterir hem kamerayı kaydeder. Böylece noktalar ve video aynı saatle zamanlanır.
- Kamera: `getUserMedia` 1920×1080 @ 30 fps istenir, `MediaRecorder` ile WebM kaydedilir (DEC-44'teki yol). Gerçekte verilen çözünürlük ve fps `track.getSettings()` ile kaydedilir.
- Sayfa tam ekran, beyaz arka plan, siyah nokta (çap ~20 px, ortasında küçük kırmızı merkez).
- Sayfa sonunda iki dosya indirir: `pilot-<tarih>.webm` ve `pilot-<tarih>.json` (nokta konumları, zamanlar, ekran ve tarayıcı bilgisi).

### Noktalar

Konumlar ekran genişliği/yüksekliğinin yüzdesi olarak verilir.

| Küme | Noktalar | Sayı | Amaç |
|---|---|---|---|
| Kalibrasyon | 3×3 ızgara: x, y ∈ {%10, %50, %90} | 9 | Modeli kişiye/ekrana eşlemek |
| Değerlendirme | x, y ∈ {%30, %70} + (%50, %25), (%50, %75), (%25, %50), (%75, %50) | 8 | Doğruluk ölçmek; kalibrasyonda hiç kullanılmaz |

- Her nokta **2 sn** gösterilir. İlk **0.5 sn** atılır (göz noktaya gidiyor), kalan 1.5 sn ölçülür.
- Sıra: önce 9 kalibrasyon noktası, sonra 8 değerlendirme noktası karışık sırada (sabit seed, JSON'a yazılır). Sonra aynı 17 nokta bir tur daha (tekrarlanabilirlik).
- Başta 3 sn geri sayım. Toplam ~75 sn.

### Ortam

- Kişi ekrandan ~60 cm uzakta, mezura ile ölçülür ve yazılır.
- Normal oda ışığı, pencere arkada değil. Gözlük takılıyorsa not edilir.
- Baş serbest, ama mümkün olduğunca sabit tutulur.

### Analiz (`experiments/dec-39/analyze.py`)

Aynı video, aynı kareler, iki model:

1. **MediaPipe Face Landmarker:** iris merkezi ve göz köşeleri → normalize iris konumu. Kalibrasyon noktalarında ikinci derece polinom + ridge regresyonu ile ekran koordinatına eşlenir.
2. **L2CS-Net (Gaze360, ResNet50, DEC-45'teki ağırlıklar):** pitch/yaw → aynı kalibrasyon noktalarında aynı regresyonla ekran koordinatına eşlenir.

Her iki model de yalnızca 9 kalibrasyon noktasıyla eşlenir, 8 değerlendirme noktasında ölçülür.

### Ölçülecekler

| Ölçüm | Nasıl |
|---|---|
| Hata (px) | Değerlendirme noktasında tahmin ile gerçek nokta arası mesafe: ort. / medyan / p95 |
| Hata (°) | px → cm (ekran fiziksel boyutu) → açı (göz–ekran mesafesi) |
| Yüz bulma | Karelerin yüzde kaçında yüz bulundu |
| İşlem süresi | Kare başına ms, aynı cihazda, CPU |
| Tekrar farkı | 1. tur ile 2. tur hatası arasındaki fark |

Karşılaştırma ölçütü: kod bloğu AOI'si model hatasından büyük olmalı (DEC-22, DEC-45). Bir satır ≈ 0.5°.

## Cihaz (pilotun yapılacağı makine)

19 Kasım 2026'da Windows'tan okundu (İrem).

| | |
|---|---|
| Bilgisayar | HP ProBook 450 G10 (15.6") |
| CPU | Intel Core i7-1355U |
| GPU | Intel Iris Xe (entegre). NVIDIA yok → L2CS CPU'da çalışır |
| OS | Windows 11 Pro 10.0.26200 |
| Kamera | HP HD Camera (dahili; tam model not edilmedi) |
| Ekran | 1920×1080, 15.6" (~34.5 × 19.4 cm, hesaplanan) |
| Kamera kimliği | HP HD Camera (USB 30c9:006d) |
| Tarayıcı | Google Chrome 158, Windows |
| Gerçek kayıt çözünürlüğü / fps | 1280×720 (1920×1080 istendi, kamera en fazla 720p veriyor), 29.83 fps, VP9 WebM, 8 Mbit/s |
| Windows ölçekleme | %125 (`devicePixelRatio` 1.25, tarayıcıda okundu): CSS 1536×864 = 1920×1080 fiziksel px |
| Göz–ekran mesafesi | ~60 cm, 30 cm'lik cetvel iki kez art arda konarak ölçüldü (tahmini belirsizlik ±3 cm) |
| Gözlük / ışık | yok / normal oda ışığı |

## Ölçümler

**Kayıt:** 1 Aralık 2026, ~23:43 (Bükreş saati), kaydı yapan ve kayıttaki kişi İrem. Dosyalar: `experiments/dec-39/rec/pilot-2026-12-01T21-43-00.webm` + `.json` (yerelde, git'e girmez). Kayıt 71 sn sürdü ve yarıda kesilmedi. 2 turda toplam 34 nokta gösterildi. Analiz `analyze.py` ile 2 Aralık 2026'da yapıldı. Tam tablo: `experiments/dec-39/results-pilot-2026-12-01T21-43-00.md`.

- Dosyada 2130 kare var; nokta pencerelerinde analiz edilen 1524 kare.
- Ekran 1920×1080 fiziksel px, 15.6" → 55.6 px/cm.
- Kalibrasyon: 9 nokta. Değerlendirme: 8 nokta, kalibrasyonda kullanılmadı.

| Model | Küme | Kare hatası medyan (px / °) | Kare hatası p95 (px / °) | Nokta başına medyan (px / °) |
|---|---|---|---|---|
| MediaPipe | kalibrasyon (fit) | 181 / 3.0 | 474 / 7.9 | 136 / 2.3 |
| MediaPipe | değerlendirme | 201 / 3.4 | 448 / 7.6 | 202 / 3.4 |
| MediaPipe | değ. 1. tur | 154 / 2.6 | 471 / 8.0 | 124 / 2.1 |
| MediaPipe | değ. 2. tur | 256 / 4.3 | 445 / 7.6 | 274 / 4.7 |
| MediaPipe | değ., kırpma yok | 199 / 3.4 | 436 / 7.4 | 202 / 3.4 |
| L2CS | kalibrasyon (fit) | 83 / 1.4 | 229 / 3.8 | 56 / 0.9 |
| L2CS | değerlendirme | 74 / 1.3 | 207 / 3.5 | 55 / 0.9 |
| L2CS | değ. 1. tur | 77 / 1.3 | 221 / 3.7 | 51 / 0.9 |
| L2CS | değ. 2. tur | 72 / 1.2 | 180 / 3.1 | 57 / 1.0 |
| L2CS | değ., kırpma yok | 73 / 1.2 | 180 / 3.1 | 55 / 0.9 |

| Diğer | MediaPipe | L2CS |
|---|---|---|
| Yüz bulma | %100 | %100 |
| Kare başına süre (bu CPU) | 42 ms | 745 ms |

- **Kırpma tespiti:** MediaPipe'ın göz kapağı açıklığı, kaydın medyan açıklığının %60'ının altına düşen kareler kırpma sayıldı. 1524 karenin 20'si (%1.3) kırpma çıktı. Kırpma kareleri sadece hata hesabından çıkarıldı; kalibrasyon (fit) aynı.
- Kare başına süre, 19 Kasım'daki yüzsüz testten yüksek çıktı (14 / 316 ms). Gerçek yüz olunca iki model de daha fazla iş yapıyor.

## Sınırlamalar

- Tek kişi, tek cihaz, tek ışık koşulu, 71 sn. Sonuç genellenemez; sadece yöntemi ve hatanın kabaca büyüklüğünü gösterir.
- **Makineye bağımlı:** px hatası ekran boyutuna ve kameraya bağlı; derece hatası ise daha taşınabilir. İşlem süresi tamamen bu CPU'ya bağlı (i7-1355U, GPU yok). Olması gereken de bu; başka cihazlarda tekrar ölçülmeli.
- Kamera en fazla 720p veriyor (`getCapabilities` en fazla 1280×720 gösteriyor). 1080p kamerada sonuç farklı olabilir.
- Mesafe cetvelle ölçüldü (±3 cm). Bu belirsizlik derece hatasını ~±%5 değiştirir, px hatasını etkilemez. Baş serbest bırakıldı, kayıt sırasında mesafe birkaç cm oynamış olabilir.
- MediaPipe'ın 2. turda kötüleşmesinin nedeni bilinmiyor. Baş hareketi olabilir; regresyon baş yönünü de kullanıyor ama tek kalibrasyon bunu yakalayamamış olabilir. Tek kayıtla ayırt edilemez.
- Kişi kayıt sırasında birkaç kez göz kırptı (kendi notu). Analizde bu karelerin %1.3 olduğu ölçüldü ve sonucu değiştirmediği görüldü.
- `pilot.html` v1 hatası: ekran boyutu (`inner_w/h`, `fullscreen_ok`) tam ekrandan çıkıldıktan sonra okunuyordu. Bu yüzden JSON'da `fullscreen_ok: false` ve 1536×695 yazıyor. Nokta konumları ise tam ekranda hesaplanmış (1536×864). `analyze.py` artık sayfa boyutunu noktaların kendisinden alıyor; `pilot.html` artık `view_w/h` değerini kayıt sırasında yazıyor (2 Aralık).
- `MediaRecorder` kaydı değişken kare hızlı olabilir (DEC-45'te Windows Kamera ~16 fps vermişti). Gerçek fps kare sayısından hesaplanır.
- Noktaya bakmak kod okumak değildir. Kod okurken göz hareketi farklı.
- Video ile nokta zamanlaması arasında onlarca ms kayma olabilir. İlk 0.5 sn atıldığı için etkisi küçük.
- İşlem süresi yalnızca bu CPU için geçerli; GPU'lu makinede L2CS çok daha hızlı olur. Bu laptopta L2CS kare başına ~316 ms (yüz yokken ölçüldü), yani gerçek zamanlı değil; analiz zaten kayıttan sonra (DEC-44).

## Todo

- [x] `pilot.html` yaz (nokta gösterimi + kamera kaydı + JSON). 19 Kasım'da sahte kamerayla denendi: 34 nokta, ~71 sn, webm + JSON indi. Gerçek kamerayla denenmedi.
- [x] Mesafeyi ölç, pilot kaydını al, cihaz tablosunu tamamla. 1 Aralık 2026.
- [x] `analyze.py` yaz (DEC-45 kodunu ve ağırlıklarını kullan). 19 Kasım: matematik kısmı `--test` ile sınandı (sentetik veri). Model kısmı gerçek kayıtla henüz çalışmadı.
- [x] Bu makineye DEC-45 ortamını kur (`uv`, ffmpeg, model ağırlıkları). 19 Kasım: kuruldu, sentetik (yüzsüz) videoyla uçtan uca çalıştı. Kare başına MediaPipe 14 ms, L2CS 316 ms (CPU); bir pilot ~10 dk. Ayrıntı: `experiments/dec-39/README.md`.
- [x] İki modeli gerçek pilot kaydında çalıştır. 2 Aralık 2026; kırpma tespiti eklendi.
- [x] Ölçümler ve Sonuç bölümlerini doldur.
- [x] Linear'a kısa özet yaz. 2 Aralık 2026.
- [ ] Karar ekipte: L2CS (yerel Python) mi? DEC-101 bu hatayı (0.9°) grid hücresiyle karşılaştıracak.
- [ ] Sonra (pilot dışı): daha fazla kişi ve cihaz, kod okuma görevi.

## SRS için cümle

Tek kişi ve tek cihazla yapılan bir pilotta (HP ProBook 450 G10, dahili 720p kamera, ~60 cm), 9 noktalı kalibrasyondan sonra L2CS-Net'in kalibrasyonda kullanılmayan noktalardaki medyan hatası 0.9° (~55 px), MediaPipe iris tabanlı yöntemin hatası ise 3.4° (~202 px) ölçülmüştür. (Ekip kararı verilince eklenecek: "bu nedenle göz takibi analizinde L2CS-Net tercih edilmiştir.")
