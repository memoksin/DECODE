# DEC-62: Makine/sistem bağımlılığı ve donanım

Durum: önceki ölçümler toplandı, iki makinede karşılaştırıldı (7 Aralık 2026, Mehmet + agent). Yeni ölçüm yapılmadı; PR-02 ve kalibrasyon süresi hiç ölçülmedi.

## Sonuç

- **PR-01 (kamera ≥ 720p, 30 fps): bağımlı, olmalı.** İki makinede de 720p @ ~30 fps sağlandı (Mac dahili kamera 30,0 fps; HP dahili kamera 29,83 fps). DEC-45'te bir Windows kaydı (Windows Kamera uygulaması) ~16 fps'e düştü. Gereksinim zaten cihaz sınıfı olarak yazılı (≥ 720p / 30 fps kamera).
- **PR-02 (ağ gecikmesi < 200 ms): makineye değil ağa ve sunucuya bağlı olmalı; ölçülmedi.** DEC-41 tek katılımcı ve yerel ağdı.
- **Bakış çıkarımı donanıma bağlı. PR-03 bu işlemden sonra başlar.** L2CS-Net kare başına 232 ms (Apple M4 Max, CPU) ve 745 ms (Intel i7-1355U, CPU) sürdü: 3,2 kat fark. 30 dk'lık bir kaydın (54 000 kare, 30 fps) gaze çıkarımı bu hızla ~3,5 saat (M4 Max) ve ~11,2 saat (i7-1355U) sürer. Hesap, ölçülen ms/kare × kare sayısı; tam 30 dk'lık kayıt denenmedi.
- **Bakış çıkarımı, GPU ile (10 Aralık):** Aynı Mac'te L2CS MPS'de (Apple GPU) kare başına 73–78 ms sürdü, CPU'da 229–270 ms: ~3 kat hızlı. Açılar CPU ile aynı (en büyük fark 0,00005°). 30 dk'lık kayıt MPS ile ~70 dk sürer; gaze çıkarımı yine 60 sn'ye sığmaz. Sürenin çoğu yüz bulmada (RetinaFace): CPU'da %87, MPS'de %69.
- **Yüz aramayı ucuzlatmak (10 Aralık, Mehmet'in fikri) — ön sonuç, tek kişinin iki kaydı:** Üç yol denendi. En iyisi **yeniden kullanma**: yüz 10 karede bir aranıyor, arada son kutu kullanılıyor. Bu kayıtlarda doğruluk tam aramaya yakın (sabit baş: 13/16 ve 13/16 doğru hücre; baş hareketli: 44/80 ve 47/80; bu fark tesadüf olabilir, test edilmedi). Sakin makinede kare başına süre (yüz arama + gaze): MPS 70,5 → 22,9 ms (~3,1 kat), CPU 221,8 → 47,6 ms (~4,7 kat). 30 dk'lık kayıt: MPS ~21 dk, CPU ~43 dk (hesap). Küçültüp arama ve pencerede arama da 3 kat hızlı ama doğruluğu düşürüyor (sabit başta 8/16 ve 10/16). Sebep: bu iki yol kutuyu biraz farklı çiziyor, L2CS de yüz kesitine duyarlı.
- **Arama aralığı ve "değişince ara" (10 Aralık, aynı iki kayıt — ön sonuç):** 5, 10, 20 ve 30 karede bir arama, bu kayıtlarda tam aramaya yakın sonuç veriyor (sabit baş: hepsi 13/16; baş hareketli: 44–45/80, tam arama 47/80). "Değişince ara" (yüz bölgesi değişince yeniden ara) daha iyi çıkmadı (41–43/80; fark tesadüf olabilir). Yüz bölgesi göz hareketi ve kırpmayla da değişiyor, bu yüzden eşik baş hareketini ayırt edemiyor. Seçim: **10 karede bir**. Arama maliyeti artık kare başına ~6 ms; sürenin çoğu gaze modelinde (~19 ms boş makinede). 20 veya 30 kare ancak ~%5–10 daha hızlı.
- **PR-03, STA kısmı (10 Aralık):** Developer'ın yolunu novice ve experienced trending path ile karşılaştırmak 40 ms'nin altında (500 AOI'lik yolda bile). Rapor üretimi dahil süre ölçülmedi. Trending path'i kurmak ise uzun: 20 katılımcı × 200 AOI'de 21 sn, 40 × 500'de 253 sn. Bu adım oturumdan önce, veri setinden bir kez yapılır.
- **Kalibrasyon süresi: kullanıcıya bağlı, donanıma bağlı olmamalı; ölçülmedi.** Akış sabit süreli: 9 nokta × 2 sn (DEC-69, DEC-39 pilotu) + geçişler.
- **Teslim edilen SRS:** PR-03 hazır bakış verisinden rapora 60 saniye, UR-02 doğrulama dahil 45 saniyeden kısa kalibrasyon.

## Yöntem

1. DEC-22, DEC-39, DEC-41, DEC-45, DEC-84 bulgu dosyalarından donanım ve süre bilgisi toplandı (Haiku scout + elle kontrol, 7 Aralık 2026). Yazılmamış olan "not recorded" bırakıldı.
2. Aynı ölçümün iki makinede olduğu yerler karşılaştırıldı: kamera çözünürlüğü/fps (PR-01) ve L2CS kare süresi (PR-03 öncesi).
4. L2CS ve STA süreleri `experiments/dec-62/timing.py` ile ölçüldü (Claude, Mehmet'in Mac'i, 10 Aralık 2026):
   - `gaze`: ilk 5 kare ısınma, sonraki 100 kare. Tam adım (`Pipeline.step`) ve yalnız yüz bulucu ayrı ölçüldü. MPS için L2CS modeli ve RetinaFace ağırlıkları elle `mps` cihazına taşındı (RetinaFace yalnız CPU/CUDA biliyor).
   - CPU/MPS doğruluk kontrolü: aynı videonun 20 karesinde iki cihazın pitch/yaw farkı.
   - `sta`: rastgele AOI dizileri (A–I, aynı harf art arda yok), 10/20/40 katılımcı × 50/200/500 AOI. Trending path aramasında `run_sta.py` ile aynı döngü (tolerans 0,50–0,99). Sınıflandırma = bir Developer yolu ile iki trending path arasında `computeSimilarity`.
3. Mehmet'in makinesinin sürümleri 7 Aralık 2026'da komutla okundu (`sw_vers`, `sysctl`, `system_profiler`, `uv pip list`).

## Ölçümler

### Makineler

| | Makine A (Mehmet) | Makine B (İrem) |
|---|---|---|
| Bilgisayar | MacBook Pro | HP ProBook 450 G10 |
| CPU | Apple M4 Max, 14 çekirdek | Intel Core i7-1355U |
| GPU | Apple M4 Max, 32 çekirdek (L2CS bunu kullanmadı, CPU'da çalıştı) | Intel Iris Xe (entegre), NVIDIA yok |
| RAM | 36 GB | not recorded |
| OS | macOS 27.2.1 | Windows 11 Pro 10.0.26200 |
| Kamera | MacBook Pro Kamerası (dahili) | HP HD Camera (dahili, USB 30c9:006d) |
| Ekran | 3456×2234 Retina (dahili) | 1920×1080, 15.6", %125 ölçekleme |
| Tarayıcı | Google Chrome, sürüm not recorded | Google Chrome 158 |
| Kaynak | `docs/dec-41-mirotalk.md`, `docs/dec-84-fixation.md`, 7 Aralık komut çıktısı | `docs/dec-39-gaze-pilot.md` |

Yazılım (Makine A, `experiments/dec-45` ortamı, 7 Aralık 2026): Python 3.12 (uv 0.13.7), torch 2.5.1, torchvision 0.20.1, l2cs 0.0.1, mediapipe 0.10.21, opencv-python 4.11.0.86, numpy 1.26.4, scipy 1.17.1. Makine B'nin sürümleri: not recorded.

### Karşılaştırma

| Gereksinim | Ölçüm | Makine A | Makine B | Kaynak |
|---|---|---|---|---|
| PR-01 | Tarayıcı kaydı çözünürlük / fps | 1280×720, 30,0 fps (1920×1080 da 30,0 fps), 24 Kas, Mehmet | 1280×720, 29,83 fps (1080p istendi, kamera 720p verdi), 1 Ara, İrem | DEC-41, DEC-39 |
| Bakış çıkarımı | L2CS-Net kare başına süre (CPU) | 232 ms (pilot, 720p) ve 344 ms (DEC-41 kaydı, 1080p), 5 Ara, Mehmet | 745 ms, 2 Ara, İrem | DEC-84, DEC-39 |
| Bakış çıkarımı | L2CS-Net kare başına süre, MPS (GPU) | 77,6 ms (pilot 18-12-48, 1080p) ve 73,1 ms (DEC-41, 1080p), 10 Ara, Claude | Apple GPU yok | Bu dosya |
| Bakış çıkarımı | L2CS-Net kare başına süre, CPU, aynı oturumda | 228,9 ms (pilot 18-12-48) ve 269,7 ms (DEC-41), 10 Ara, Claude | — | Bu dosya |
| Bakış çıkarımı | MediaPipe kare başına süre (CPU) | not recorded | 42 ms | DEC-39 |
| PR-02 | Ağ gecikmesi | ölçülmedi | ölçülmedi | DEC-41 |
| Kalibrasyon | Süre | ölçülmedi | ölçülmedi | — |

DEC-45 (25 Ekim): kamera modelleri, bilgisayar, OS not recorded; L2CS `torch.device("cpu")` ile çalıştı. Bir ekip üyesinin Windows Kamera kaydı 60 fps etiketli ama gerçekte ~16 fps (31,7 sn'de 497 kare).

### L2CS: CPU ve MPS (10 Aralık 2026, Makine A)

Medyan ms/kare, 100 kare (ilk 5 kare ısınma, sayılmadı). "Yüz bulma" = yalnız RetinaFace; tam adım = yüz bulma + gaze modeli.

| Video | Cihaz | Tam adım | Yüz bulma | 30 dk (54 000 kare) |
|---|---|---|---|---|
| pilot-2026-12-05T18-12-48.webm (1920×1080) | CPU | 228,9 | 199,6 | ~3,4 sa |
| pilot-2026-12-05T18-12-48.webm (1920×1080) | MPS | 77,6 | 53,3 | ~70 dk |
| dec41-1080p.webm (1920×1080) | CPU | 269,7 | 232,0 | ~4,0 sa |
| dec41-1080p.webm (1920×1080) | MPS | 73,1 | 52,3 | ~66 dk |

CPU/MPS açı farkı (20 kare): medyan 0°, en büyük 0,000046°.

### Yüz arama yöntemleri (10 Aralık 2026, Makine A)

`experiments/dec-62/face_search.py`. Dört yöntem aynı karede çalışır, hepsi yüzü tam çözünürlüklü kareden keser ve aynı gaze modelini kullanır:

- **tam:** RetinaFace tüm karede (şimdiki yöntem, referans).
- **küçült:** RetinaFace 640 px genişliğe küçültülmüş karede; kutu geri ölçeklenir.
- **pencere:** RetinaFace son kutunun 2 katı penceresinde (320×320'ye küçültülerek; MPS her yeni boyutta yeniden derliyor). Yüz bulunmazsa tam arama.
- **yeniden kullan:** 10 karede bir tam arama, arada son kutu.

Doğruluk: her yöntemin gaze CSV'si `dec-84/accuracy.py` ile puanlandı (`--diag-in 16.2`). Kalibrasyon her yöntemde kendi verisiyle kurulur.

| Kayıt | Ölçü | tam | küçült | pencere | yeniden kullan |
|---|---|---|---|---|---|
| pilot 18-12-48 (sabit baş, 2131 kare) | doğru 3×3 hücre (eval) | 13/16 | 8/16 | 10/16 | 13/16 |
| | medyan hata (°) | 2,2 | 2,5 | 2,8 | 2,2 |
| pilot 17-14-51 (DEC-115, baş hareketli, 7483 kare) | doğru hücre, tüm eval | 47/80 | 36/80 | 43/80 | 44/80 |
| | doğru hücre, 1. tur (baş sabit) | 16/16 | 13/16 | 11/16 | 15/16 |
| | medyan hata (°) | 5,3 | 7,0 | 5,9 | 5,7 |
| her iki kayıt | kare başı açı farkı, tama göre, medyan | 0 | 2,6–3,2° | 3,2–3,8° | 1,3–1,4° |
| her iki kayıt | yüz bulunan kare | %100 | %100 | %100 | %100 |

Süre (pilot 18-12-48, 200 kare, medyan ms/kare, yüz arama + gaze modeli):

| Cihaz | tam | küçült | pencere | yeniden kullan |
|---|---|---|---|---|
| CPU | 333 | — | — | 41 (+ her 10. karede tam arama: ortalama ~70) |
| MPS | 102 | 55–59 | 54–57 | 39 (ortalama ~45) |

Bu süreler başka bir uygulama makineyi kullanırken ölçüldü (load average ~12). Aynı ölçüm boş makinede MPS'de tam 74 ms, gaze modeli 19 ms çıktı (DEC-41 videosu, 100 kare). Mutlak sayılar değil, aynı çalıştırmadaki oranlar karşılaştırılmalı. 30 dk kayıt, yeniden kullanma ile tahmini: MPS ~22–40 dk, CPU ~60 dk (ölçülmedi, hesap).

#### Aralık ve "değişince ara" (ikinci çalıştırma, aynı gün)

`change-T`: son aramadaki yüz bölgesinin 32×32 gri küçük resmi saklanır. Her karede aynı bölgenin ortalama gri farkı (0–255) T'yi geçerse veya 30 kare geçtiyse yeniden aranır. Ölçümde küçük resim `cv2.INTER_AREA` ile yapıldı; kod şimdi aynı işi numpy blok ortalamasıyla yapıyor (self-check numpy ile çalışsın diye). Sonuçlar çok yakın olur ama bit bit aynı değil.

| Yöntem | Arama ms/kare (ort., MPS) | Tam arama sayısı (18-12 / 17-14) | Doğru hücre 18-12 (sabit) | Doğru hücre 17-14 (hareketli) | 17-14 1. tur | Medyan hata 17-14 (°) |
|---|---|---|---|---|---|---|
| tam | 61,4 | 2131 / 7483 | 13/16 | 47/80 | 16/16 | 5,3 |
| 5 karede bir | 12,3 | 427 / 1497 | 13/16 | 45/80 | 16/16 | 5,8 |
| 10 karede bir | 6,2 | 214 / 749 | 13/16 | 44/80 | 15/16 | 5,7 |
| 20 karede bir | 3,1 | 107 / 375 | 13/16 | 45/80 | 16/16 | 5,7 |
| 30 karede bir | 2,0 | 72 / 250 | 13/16 | 45/80 | 12/16 | 5,5 |
| değişince (T=4) | 3,1 / 6,6 | 77 / 740 | 13/16 | 41/80 | 14/16 | 5,8 |
| değişince (T=8) | 2,9 / 5,0 | 72 / 531 | 13/16 | 43/80 | 15/16 | 5,6 |
| değişince (T=16) | 2,9 / 3,7 | 72 / 367 | 13/16 | 42/80 | 12/16 | 5,3 |

Tam aramanın kutusu kaç karede ne kadar kayıyor (kutu merkezinin kayması, kutu genişliğinin %'si, medyan / p95):

| Aralık | 18-12 (sabit) | 17-14 (hareketli) |
|---|---|---|
| 5 kare | 0,9 / 2,5 | 0,7 / 4,9 |
| 10 kare | 1,1 / 2,8 | 1,0 / 7,7 |
| 20 kare | 1,4 / 3,3 | 1,2 / 13,3 |
| 30 kare | 1,4 / 3,7 | 1,3 / 17,4 |

Baş çoğu zaman duruyor (medyan ~%1). Hareketli anlarda (p95) kayma aralıkla büyüyor: 30 karede kutu genişliğinin %17'si. Bu yüzden 10 kare seçildi. 30 karede 1. tur 12/16'ya düştü. Yine de 41–47/80 arasındaki farklar tek kayıtta; anlamlı olup olmadığı test edilmedi.

Bu çalıştırma da yüklü makinede yapıldı (load average ~12, gaze modeli 35–39 ms). Arama süreleri aynı çalıştırmada karşılaştırılabilir.

#### Sakin makinede süre (10 Aralık 2026, 18:21, Makine A)

Diğer yoğun uygulamalar kapalı; load average çalıştırmadan önce ~5–7 (çalıştırma sırasında ~11, ölçümün kendisinden). pilot 18-12-48, 300 kare, medyan ms/kare (yüz arama ortalaması + gaze modeli medyanı).

| Cihaz | Gaze modeli | Tam arama, toplam | 10 karede bir, toplam | Hız | 30 dk kayıt (hesap) |
|---|---|---|---|---|---|
| MPS | 17,6 | 70,5 | 22,9 | ~3,1× | ~63 dk → ~21 dk |
| CPU | 28,5 | 221,8 | 47,6 | ~4,7× | ~3,3 sa → ~43 dk |

Yüklü makinede bulunan "CPU'da ~8 kat" abartılıydı; sakin makinedeki oran ~4,7.

Not: tam yöntem 18-12-48'de 13/16 verdi; DEC-84'teki aynı kayıt 12/16 idi. O ölçüm CPU'daydı ve fixation sayısı farklıydı; fark incelenmedi.

### STA-DS süresi (10 Aralık 2026, Makine A, Python 3, tek çekirdek)

| Katılımcı | AOI / yol | Trending path (sn) | Sınıflandırma (ms) |
|---|---|---|---|
| 10 | 50 | 0,67 | 0,31 |
| 10 | 200 | 10,2 | 5,39 |
| 10 | 500 | 62,3 | 36,8 |
| 20 | 50 | 1,35 | 0,38 |
| 20 | 200 | 20,7 | 5,11 |
| 20 | 500 | 126,3 | 36,2 |
| 40 | 50 | 2,78 | 0,36 |
| 40 | 200 | 41,7 | 5,97 |
| 40 | 500 | 252,8 | 33,6 |

Trending path süresi katılımcı sayısıyla doğrusal, yol uzunluğuyla yaklaşık karesel büyüyor.

### Gereksinim metinleri (repoda iki sürüm)

- DEC-62 issue (SRS sunum slaytı, 9 Kasım): PR-03 "≤ 60 sn (30 dk gaze verisi)", UR-02 "kalibrasyon < 45 sn".
- `docs/dec-25-srs-usability-performance.md`: PR-03 "STA processing and classification … within 5 seconds of task completion", UR-02 "SUS ≥ 75".

16 Aralık 2026, Codex. ODTÜClass’a 27 Ekim’de teslim edilen DECODE, `CNG491-SRS-DECODE.pdf`, §2.3–2.4, s. 26–27 esas alındı. UR-02 dokuz nokta ve doğrulama dahil 45 saniyenin altı. SUS ≥75 hedefi UR-03. PR-03, en fazla 30 dakikalık oturumun bakış verisi hazırken Interviewer analizi tetikledikten sonra 60 saniye içinde rapor üretilmesini ister. Kamera videosundan açı çıkarımı ayrı ölçülmeli. Tek başına 40 ms altındaki karşılaştırma, rapor üretimi dahil süreyi doğrulamaz.

## Sınırlamalar

- Her makinede tek kayıt, tek kişi. Ölçümler farklı günlerde ve farklı kayıtlarla yapıldı (aynı video iki makinede çalıştırılmadı).
- L2CS Makine B'de yalnız CPU'da çalıştı. MPS ölçümü yalnız Makine A'da; NVIDIA GPU (CUDA) denenmedi.
- Aynı videonun CPU süresi 5 Aralık'ta 344 ms, 10 Aralık'ta 270 ms ölçüldü. Fark, makinedeki diğer yükten olabilir; sebebi ölçülmedi.
- Yüz arama karşılaştırması iki kayıt, tek kişi (Mehmet), tek kamera. 80 eval noktasında 47 ve 44 farkı küçük; anlamlı fark var mı test edilmedi.
- Yüz arama süreleri yüklü makinede ölçüldü (yukarıda).
- STA girdileri rastgele dizi, gerçek kod okuma verisi değil. Gerçek dizilerde ortak örüntü olduğu için süre farklı olabilir. Gerçek yol uzunluğu (bir kod görevinde kaç AOI geçişi) not recorded.
- 30 dk süreleri hesap, ölçüm değil. Kareler atlanarak (ör. 10 fps) süre üçte bire iner; bunun doğruluğa etkisi ölçülmedi.
- Makine bağımlılığı beklenen bir şey: L2CS süresi CPU/GPU'ya, kamera fps'i kamera ve kayıt uygulamasına bağlı. Gereksinimler cihaz sınıfıyla yazılmalı (ör. "Apple M-serisi veya eşdeğer CPU").

## Todo

- [x] Teslim edilmiş SRS’te PR-03 ve UR-02 kapsamını doğrula.
- [ ] Aynı videoyu (ör. `pilot-2026-12-05T18-12-48.webm`) iki makinede çalıştır: adil L2CS süre karşılaştırması.
- [x] Mac'te L2CS'yi MPS ile dene, ms/kare ölç (10 Aralık).
- [x] STA + string matching süresini ölç (10 Aralık, rastgele dizilerle).
- [x] Yüz aramayı ucuzlatmanın üç yolu (10 Aralık): yeniden kullanma kazandı.
- [x] Yeniden kullanma aralığı (5/10/20/30) ve "değişince ara" (10 Aralık): 10 kare seçildi.
- [x] Süreleri sakin makinede tekrar ölç (10 Aralık, 300 kare, tam ve 10 karede bir).
- [ ] Yüz arama doğruluğunu başka kişilerin kayıtlarıyla tekrar et (şu an tek kişi, iki kayıt).
- [ ] Yeniden kullanmayı `dec-84/fixations.py`'ye seçenek olarak ekle.
- [ ] STA süresini gerçek kod okuma dizileriyle tekrar ölç (DEC-87 verisi gelince).
- [ ] PR-02: iki kişilik MiroTalk görüşmesinde gecikme ölç (farklı ağlardan).
- [ ] Slayt 8 donanım satırı ve slayt 7 "HR staff" düzeltmesi (SRS sunumu geçti; final rapora taşınacak).

## SRS için cümle

> Gaze estimation runs offline after the session, so its duration depends on the analysis machine: L2CS-Net took 232 ms per frame on an Apple M4 Max CPU (macOS 27.2.1) and 745 ms per frame on an Intel Core i7-1355U CPU (Windows 11), a 3.2× difference; both laptops' built-in cameras delivered 1280×720 at about 30 fps in Chrome, which meets PR-01. On the Apple M4 Max GPU (MPS) L2CS-Net took 73–78 ms per frame, about 3× faster than its CPU, so a 30-minute recording still needs about 70 minutes; the per-Developer STA comparison itself takes under 40 ms. In a preliminary test on two recordings of one person, running the face detector only every 10th frame and reusing its box in between gave similar 3×3 cell accuracy to a search on every frame (13/16 vs 13/16 with a still head, 44/80 vs 47/80 with head movement) and cut the time per frame from 70.5 to 22.9 ms on the Apple M4 Max GPU (MPS) and from 221.8 to 47.6 ms on its CPU, so a 30-minute recording would take about 21 minutes on MPS.
