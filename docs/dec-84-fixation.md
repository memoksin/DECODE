# DEC-84 — Kayıttan fixation listesi (video → gaze → fixation)

Durum: kod hazır, gerçek kayıtta çalıştı (5 Aralık 2026, Mehmet + agent). Doğruluk bilinen ekran noktalarında ölçüldü (en iyi durum: kalibrasyon ve ölçüm aynı kayıtta).

## Sonuç

- `experiments/dec-84/fixations.py`, bir WebM kayıttan iki CSV üretir:
  - `<kayıt>-gaze.csv`: kare başına L2CS bakış açısı.
  - `<kayıt>-fixations.csv`: fixation listesi. Sütunlar: başlangıç, süre, açı. Kalibrasyon verilirse ekrandaki konum da yazılır, ekranın yüzdesi olarak (`x_pct`, `y_pct`).
- Gerçek kamera kaydında (DEC-41, 1080p, 35,6 sn) karelerin %100'ünde yüz bulundu ve 123 fixation çıktı. Medyan süre 201 ms. Metin okumada tipik ortalama ~225–250 ms (Rayner, 1998). Süreler bu aralığa yakın.
- **DEC-66 için koşul:** 3×3 grid'e çevirmek için ekrandaki konum gerekir, bu da aynı kişiden ve aynı ekrandan bir kalibrasyon ister. Kalibrasyon olmadan çıktı yalnızca açıdır.
- **Konum piksel değil ekran yüzdesi olarak tutulur** (Mehmet'in önerisi, 5 Aralık). `fixations.py --calib` ve `accuracy.py` kalibrasyonu doğrudan ekranın %'sine kurar; çıktı çözünürlükten bağımsız olur. Kalibrasyon yine her oturumda gerekir (açı → konum ilişkisi mesafeye ve ekran boyuna bağlı). DEC-66'da yüzde ekran yerine kod paneline göre alınmalı.
- **Doğruluk (en iyi durum):** 8 test noktasının 2 turunda (16 gösterim) fixation'ların ortalama konumu hedeften medyan **%3,1 genişlik, %6,0 yükseklik (1,8°)** uzakta. 16 gösterimin 12'si doğru 3×3 hücrede. Kaçan 4'ü hücre sınırına %3,3 uzaklıktaki noktalar (0,3 / 0,7); hücre ortasındaki noktalarda hata hücreyi değiştirecek kadar büyük değil.

## Yöntem

1. **Gaze:** L2CS-Net (Gaze360, ResNet50). DEC-39'da MediaPipe'tan ~4 kat daha doğru çıktı. Kare başına pitch/yaw (°) alınır. Yüz bulunamayan kare boş bırakılır.
2. **Yumuşatma:** 5 karelik kayan medyan. L2CS'in tek kare gürültüsü yüksek (DEC-39: medyan 1,3°).
3. **Fixation:** I-DT (dispersion-threshold; Salvucci ve Goldberg, 2000). Pencere en az 100 ms sürmeli, dağılımı ((max−min) yaw + (max−min) pitch) en fazla 3° olmalı. Eşikler komut satırından değişir (`--dispersion`, `--min-dur`).
4. **Ekran konumu (isteğe bağlı):** `--calib pilot-X.webm`. Bu kayıt DEC-39 `pilot.html` ile alınır. 9 kalibrasyon noktasında, DEC-39'daki ridge'li ikinci derece regresyon kurulur. Fixation merkezi bu eşlemeyle ekran yüzdesine çevrilir.
5. **Doğruluk ölçümü (`accuracy.py`):** `pilot.html` kaydının 9 `calib` noktasında kalibrasyon kurulur (ekran %'si). Fixation'lar, kalibrasyona girmeyen 8 `eval` noktasında puanlanır. Her gösterim için: ortası noktanın penceresine (ilk 0,5 sn atılır) düşen fixation'lar alınır, süreye göre ağırlıklı ortalama konum hedefle karşılaştırılır. Ölçüler: % genişlik/yükseklik, derece (ekran köşegeni ve kayıttaki göz–ekran mesafesiyle), doğru 3×3 hücre. Ekranın tamamı 3×3'e bölünür.
6. Self-check (sadece numpy, model gerekmez): `python fixations.py --test` ve `python accuracy.py --test`. Sentetik veriyle üç şeyi sınar: 3 fixation doğru açıda bulunuyor mu, sürekli hareket fixation sayılmıyor mu, ekran eşlemesi uygulanıyor mu.

Çalıştırma (DEC-45 ortamı ve ağırlıklarıyla):

```
cd experiments/dec-84
uv run --project ../../src/analysis --python 3.12 python fixations.py rec/kayit.webm [--calib rec/pilot-X.webm] [--step 2]
```

## Ölçümler

5 Aralık 2026'da Mehmet'in makinesinde çalıştırıldı.

| Kayıt | Kare | Yüz | Fixation | Süre medyanı / en uzun | Fixation'da geçen süre | L2CS ms/kare |
|---|---|---|---|---|---|---|
| DEC-41 `Rec_2026-11-24-10_13_21.webm` (Mehmet, 1920×1080, 30 fps, 35,6 sn) | 1069 | %100 | 123 | 201 / 624 ms | 27,0 sn (%76) | 344 |
| DEC-82 test kaydı (Chrome sahte kamerası, 1280×720, 20 fps, 12 sn) | 240 | %0 | 0 | – | – | 169 |

- DEC-82 kaydında yüz yok. Beklenen sonuç bu, çünkü sahte kamera test deseni gösteriyor. Kod çökmeden boş liste yazdı.
- DEC-41 kaydında kişi belirli bir göreve bakmıyordu (MiroTalk denemesi). Bu yüzden fixation'ların **doğruluğu** ölçülmedi, sadece sayı ve süreler var.

### Doğruluk testi (5 Aralık 2026, Mehmet)

Kayıt `pilot-2026-12-05T16-26-22` (yerel, git'e girmez). Kişi: Mehmet, gözlüklü. Işık arkadan geliyor, yüz olabildiğince aydınlık; ekranın yansıması gözlükte görünüyor. Kamera kişiyi aşağıdan görüyor (laptop ekran açısı). Göz–ekran mesafesi ~59 cm (karışla ölçüldü). MacBook Pro 16" (görüntü alanı 1728×1084 CSS px, köşegen 16,2" alındı), dahili kamera 1920×1080, 30 fps, 71 sn, 2133 kare, %100 yüz. 192 fixation. Kalibrasyon 812 kareden.

```
cd experiments/dec-84
uv run --project ../../src/analysis --python 3.12 python fixations.py ../dec-39/rec/pilot-X.webm
uv run --project ../../src/analysis --python 3.12 python accuracy.py ../dec-39/rec/pilot-X.webm --diag-in 16.2
```

| Noktalar | Gösterim | Fixation olan | Medyan hata x (% genişlik) | Medyan hata y (% yükseklik) | Medyan hata (°) | Doğru 3×3 hücre | Doğru hücrede geçen süre (medyan) |
|---|---|---|---|---|---|---|---|
| eval (kalibrasyona girmedi) | 16 | 16 | 3,1 | 6,0 | 1,8 | 12/16 | %100 |
| calib (kalibrasyon bunlarla kuruldu) | 18 | 18 | 2,0 | 1,9 | 1,1 | 18/18 | %100 |

- Karşılaştırma: DEC-39'da L2CS kare düzeyinde eval hatası medyan 1,3° (İrem, normal ışık, gözlük notu yok). Burada fixation düzeyinde 1,8°, daha zor koşullarda (gözlük, arkadan ışık, alttan kamera). Farklı kişi ve koşul olduğu için doğrudan karşılaştırılamaz.
- Hata y yönünde x'ten büyük (%6 vs %3).
- Kaçan 4 gösterim: (0,7, 0,3) 1. tur, (0,7, 0,7) iki tur, (0,3, 0,7) 2. tur. Bu noktalar hücre sınırına (1/3, 2/3) yalnızca %3,3 uzakta; hatanın büyük kısmı y yönünde.
- Sayfa `fullscreen_ok: false` yazdı: ekran yüksekliği 1117, görüntü alanı 1084 (MacBook çentiği). Noktalar görüntü alanına göre konduğu için sonucu etkilemez.
- L2CS bu kayıtta 232 ms/kare (Apple M4 Max, CPU).

**Zamanla dikey kayma (5 Aralık, aynı kayıt).** Yatay hata iki turda da düşük; dikey hata 2. turda (~35 sn sonra) yaklaşık iki katına çıkıyor:

| Dikey hata, medyan (% yükseklik) | 1. tur | 2. tur |
|---|---|---|
| eval (8 nokta) | 3,5 | 7,6 |
| calib (9 nokta) | 1,9 | 5,1 |

- Kaçan 4 hücrenin 3'ü 2. turda; hepsinde hata çoğunlukla dikey.
- Olası nedenler: duruş değişimi, gözlüğün kayması, kameranın alttan bakması (göz kapağı dikey bakışı örter). Tek kayıtla ayrılamaz.
- Kod satırları dikey dizildiği için kod okumada dikey hata daha önemli.

**Tekrar kaydı (5 Aralık, 18:12 UTC, aynı kişi/ekran/koşullar, ~1 saat 45 dk sonra; `pilot-2026-12-05T18-12-48`).** Sayfa önbellekten açıldığı için yalnız eski 8 eval noktası var. Görüntü alanı 1728×1028 (tam ekran değildi). 2133 kare, 219 fixation.

| Kayıt | eval hata x / y (%) | eval hata (°) | Doğru 3×3 hücre | 1. tur ° | 2. tur ° |
|---|---|---|---|---|---|
| 16:26 | 3,1 / 6,0 | 1,8 | 12/16 | 1,5 | 2,0 |
| 18:12 | 4,0 / 3,4 | 2,2 | 13/16 | 1,6 | 2,5 |

- İki kayıtta da 2. tur 1. turdan kötü: kalibrasyondan ~35 sn sonra hata artıyor. Ama kaymanın **yönü aynı değil**: ilk kayıtta dikey, ikincide yatay (2. tur x hatası %1,6 → %6,0). Yani "dikey kayma" genel bir kural değil; genel kural "zamanla kayma".
- Hücre isabeti iki kayıtta 12–13/16.

**Kenar ve köşeler test edilmedi.** 8 eval noktasının hepsi %25–%75 aralığında. Kenarda (%10, %90) yalnızca kalibrasyon noktaları var ve model onlarla kurulduğu için hata iyimser. Yine de üst sırada (%10) 2. turda dikey hata %5–12. `pilot.html`'e 8 kenar/köşe eval noktası eklendi (%5 ve %95). Bunlar kalibrasyon karesinin (%10–%90) **dışında**: oradaki hata "webcam kenarda kötü" değil, büyük ölçüde "kalibrasyon oraya uzanmıyor" (dışa kestirim) anlamına gelir. Raporda böyle yazılmalı. Üründe çözüm: kalibrasyon noktalarını kod panelinin köşelerine koymak. `accuracy.py` artık iç / kenar / tur satırlarını ayrı yazar.

**Kare düzeyinde model karşılaştırması (aynı kayıt, `analyze.py`).** eval, medyan: L2CS 2,2°, MediaPipe 5,9°. Ayrıntı: `experiments/dec-39/results-pilot-2026-12-05T16-26-22.md`. DEC-39'da (İrem) L2CS 1,3° idi; kişi ve koşullar farklı.

**Magnetic gaze ilk deneme: sabit kayma düzeltmesi (7 Aralık 2026, agent, `magnetic.py`).** 3×3 grid'de "en yakın hücreye yapıştırma" tek başına bir şey değiştirmez: fixation zaten en yakın hücrededir. Kazanç ancak hücre bakılmadan önce öğrenilmiş bir kayma çıkarılırsa gelir. Pilot kayıtlarda hedefler bilindiği için kayma diğer eval noktalarından öğrenildi: `loo` = diğer tüm noktaların medyan hatası (sonraki noktaları da kullanır; gerçekte elde olmayan bilgi); `online` = yalnız önceki noktaların medyan hatası (ara kalibrasyon noktası varmış gibi).

| Kayıt | Puanlanan | Ham | loo | online |
|---|---|---|---|---|
| 16:26 | 16 | 12 | 13 | 11 |
| 18:12 | 16 | 13 | 12 | 13 |

- Sabit kayma düzeltmesi kazanç vermiyor (±1 nokta, gürültü düzeyinde). Neden: kaymanın yönü kayıttan kayda ve turdan tura değişiyor (yukarıda). 2. turda `loo` ham sonuçtan kötü (6 → 4, iki kayıtta da).
- STA etkisi bu kayıtlarla ölçülemez: pilotta kod okuma yok.

**Donanım ve sürümler:** Apple M4 Max (MacBook Pro, 36 GB), macOS 27.2.1, yalnızca CPU (L2CS `torch.device("cpu")`). Kamera MacBook Pro dahili kamerası (DEC-41). Python 3.12.14, torch 2.5.1, opencv-python 4.11.0, numpy 1.26.4, L2CS-Net `edavalosanaya/L2CS-Net@main`, ağırlık `l2cs_gaze360_resnet50.safetensors` (huggingface.co/py-feat/l2cs).

## Sınırlamalar

- **Doğruluk en iyi durumda ölçüldü:** kalibrasyon ve ölçüm aynı ~70 sn'lik kayıtta, baş sabit. Gözlük, baş hareketi ve kalibrasyondan sonra geçen süre etkisi ölçülmedi: DEC-113.
- **Tek kişi, tek kayıt, tek makine.** 16 gösterimle hata yüzdeleri kaba bir tahmindir.
- **3×3 grid ekranın tamamına kuruldu.** Gerçek kullanımda grid kod paneline kurulur; panel ekrandan küçükse hücreler de küçülür ve aynı hata daha çok hücre kaçırır.
- Mesafe karışla ölçüldü (~59 cm); derece değerleri buna bağlı. Yüzde değerleri bağlı değil.
- **Eşikler L2CS gürültüsüne göre seçildi.** Literatürdeki ~1° yerine 3° kullanıldı. 3°'den küçük hareketler aynı fixation'a girer; bir kod satırı ~0,5° olduğu için satır düzeyi zaten mümkün değil (DEC-39). Grid hücresi ~11°×6°, bu eşikten büyük.
- **Yavaş hareket bölünür:** ~30°/s'den yavaş sürekli hareket (ör. satır boyunca kayan göz) birkaç kısa fixation'a bölünebilir. Bu I-DT'nin bilinen sınırı. Ardışık aynı AOI'leri STA-DS kendisi birleştirir (`getNumberedSequence`: aynı numara, süreler toplanır).
- **Kalibrasyondan sonra baş hareketi:** kişi kalibrasyondan sonra yerini değiştirirse ekran eşlemesi kayar. Bu, DEC-39'daki MediaPipe 2. tur kötüleşmesiyle aynı tür bir risk.
- **Makineye bağımlı:** L2CS süresi tamamen bu CPU'ya bağlı. Burada 344 ms/kare; İrem'in i7-1355U'sunda 745 ms/kare (DEC-39). 1 dakikalık bir kayıt burada ~10 dk, orada ~22 dk sürer. Gerçek zamanlı değil, ama analiz kayıttan sonra yapılıyor (DEC-44). `--step 2` süreyi yarıya indirir.
- Kare zamanı OpenCV'nin WebM zaman damgasından alınır. MediaRecorder kaydı değişken kare hızlı olabilir; I-DT gerçek zamanı kullandığı için bundan etkilenmez.

## Todo

- [x] `fixations.py`: gaze, I-DT, isteğe bağlı kalibrasyon, `--test`.
- [x] Gerçek kamera kaydında uçtan uca çalıştır (DEC-41 1080p).
- [x] Doğruluğu bilinen noktalarda ölç (`accuracy.py`, Mehmet'in kaydı, 5 Aralık).
- [ ] Kenar/köşe noktalarıyla yeni kayıt (`pilot.html` güncel): kenarda hata artıyor mu?
- [ ] Gürültü koşulları (gözlük, baş hareketi, zaman): DEC-113.
- [x] Magnetic gaze, sabit kayma düzeltmesi: pilot kayıtlarında kazanç yok (`magnetic.py`, 7 Aralık).
- [ ] Magnetic gaze: zamanla değişen kayma (HMM / Warp); STA'ya etkisi kod okuma kaydı gelince. Kod bloğu AOI'si için Al Madi (2024) Warp + Attach yöntemi aday (Mehmet, 5 Aralık).
- [ ] DEC-66: fixation konumlarını (kod paneline göre %) 3×3 grid'e çevir.

## Fikir: "magnetic gaze" (Mehmet, 5 Aralık; araştırıldı, denenmedi)

Fikir: fixation'ı ham nokta yerine en olası 3×3 hücreye "yapıştır"; sınıra yakınsa yakın tarafı seç; sistematik kaymayı sonraki hareketlerden zamanla öğren.

- Parçaları literatürde var, birleşimi (webcam + 3×3 grid) bulunamadı (sınırlı arama, web scout + ajan, 5 Aralık):
  - En yakın hedefe yapıştırma = *Attach* (Carr et al., 2022; okuma ve kod için satıra yapıştırma).
  - Olasılıklı hedef atama = HMM ile *fixation tracing* (Salvucci & Anderson, 2001): hücreler durum olur.
  - Sonraki hareketlerden kaymayı öğrenme = SacCalib (Huang & Bulling, 2019; sakkadlardan kalibrasyon düzeltme) ve WebGazer tarzı tıklamayla örtük kalibrasyon.
- Kod okumada en iyi sonuç (Al Madi, 2024; EMIP, 47 Java denemesi, 250 Hz): Warp %38,7, Warp + Attach %69,5 doğru satır ataması. Bu satır düzeyinde; 3×3 grid çok daha kaba, dolayısıyla daha kolay.
- SacCalib'in kazancı küçük: 1,79° → 1,75° (Tobii TX300, çene desteği). Webcam'de denenmemiş.
- **Risk (kaynak bulunamadı):** yapıştırma, STA trending path'lerini ve novice/experienced farkını yapay olarak değiştirebilir. Denemek için: aynı analizi ham, yapıştırılmış ve kayma düzeltilmiş veride çalıştır; bilinen kayma eklenmiş sentetik veride farkı ölç.
- İlk denenecek: (1) en yakın hücreye yapıştırma + Carr'ın Warp düzeltmesi (açık kod: github.com/jwcarr/drift); (2) 3×3 hücreli HMM + yavaş değişen dikey kayma terimi.
- Doğrulanmamış (yalnız arama özeti): Palmer & Sharif (2016) yöntem ayrıntıları; Guarnera et al. (ETRA 2025) sözdizimine duyarlı kod fixation düzeltmesi; Shamy & Feitelson (2023).

## SRS için cümle

Developer'ın kaydedilen webcam videosunda her kare için L2CS-Net ile bakış açısı tahmin edilir. 5 karelik medyan yumuşatmadan sonra fixation'lar I-DT algoritmasıyla çıkarılır (en az 100 ms, en fazla 3° dağılım). Tek bir 35 saniyelik kayıtta (MacBook Pro dahili kamera, 1080p) 123 fixation bulunmuş, medyan fixation süresi 201 ms ölçülmüştür. Bilinen 8 ekran noktasına bakılan bir kayıtta (tek katılımcı, gözlüklü, kalibrasyonla aynı oturum) fixation konumu hedeften medyan 1,8° uzakta kalmış, 16 gösterimin 12'si doğru 3×3 hücreye düşmüştür.

## Kaynaklar

- Al Madi, N. (2024). Advancing dynamic-time warp techniques for correcting eye tracking data in reading source code. *Journal of Eye Movement Research, 17*(1). https://doi.org/10.16910/jemr.17.1.4
- Carr, J. W., Pescuma, V. N., Furlan, M., Ktori, M., & Crepaldi, D. (2022). Algorithms for the automated correction of vertical drift in eye-tracking data. *Behavior Research Methods, 54*(1), 287–310. https://doi.org/10.3758/s13428-021-01554-0 (makale açılmadı, künye arama özetinden)
- Huang, M. X., & Bulling, A. (2019). SacCalib: Reducing calibration distortion for stationary eye trackers using saccadic eye movements. arXiv:1903.04047
- Palmer, C., & Sharif, B. (2016). Towards automating fixation correction for source code. *ETRA '16*. https://doi.org/10.1145/2857491.2857544 (yalnız künye)
- Salvucci, D. D., & Anderson, J. R. (2001). Automated eye-movement protocol analysis. *Human-Computer Interaction, 16*(1), 39–86. https://doi.org/10.1207/S15327051HCI1601_2 (tam metin açılmadı)

- Rayner, K. (1998). Eye movements in reading and information processing: 20 years of research. *Psychological Bulletin, 124*(3), 372–422. https://doi.org/10.1037/0033-2909.124.3.372
- Salvucci, D. D., & Goldberg, J. H. (2000). Identifying fixations and saccades in eye-tracking protocols. *Proceedings of the 2000 Symposium on Eye Tracking Research & Applications (ETRA '00)*, 71–78. https://doi.org/10.1145/355017.355028
- Abdelrahman, A. A., Hempel, T., Khalifa, A., Al-Hamadi, A., & Dinges, L. (2023). L2CS-Net: Fine-grained gaze estimation in unconstrained environments. *2023 8th International Conference on Frontiers of Signal Processing (ICFSP)*, 98–102. https://doi.org/10.1109/ICFSP59764.2023.10372944
