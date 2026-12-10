# DEC-62: Makine/sistem bağımlılığı ve donanım

Durum: önceki ölçümler toplandı, iki makinede karşılaştırıldı (7 Aralık 2026, Mehmet + agent). Yeni ölçüm yapılmadı; PR-02 ve kalibrasyon süresi hiç ölçülmedi.

## Sonuç

- **PR-01 (kamera ≥ 720p, 30 fps): bağımlı, olmalı.** İki makinede de 720p @ ~30 fps sağlandı (Mac dahili kamera 30,0 fps; HP dahili kamera 29,83 fps). DEC-45'te bir Windows kaydı (Windows Kamera uygulaması) ~16 fps'e düştü. Gereksinim zaten cihaz sınıfı olarak yazılı (≥ 720p / 30 fps kamera).
- **PR-02 (ağ gecikmesi < 200 ms): makineye değil ağa ve sunucuya bağlı olmalı; ölçülmedi.** DEC-41 tek katılımcı ve yerel ağdı.
- **PR-03 (analiz süresi): bağımlı, ölçülen hızla gereksinim karşılanmıyor.** L2CS-Net kare başına 232 ms (Apple M4 Max, CPU) ve 745 ms (Intel i7-1355U, CPU) sürdü: 3,2 kat fark. 30 dk'lık bir kaydın (54 000 kare, 30 fps) gaze çıkarımı bu hızla ~3,5 saat (M4 Max) ve ~11,2 saat (i7-1355U) sürer. Hesap, ölçülen ms/kare × kare sayısı; tam 30 dk'lık kayıt denenmedi.
- **PR-03, GPU ile (10 Aralık):** Aynı Mac'te L2CS MPS'de (Apple GPU) kare başına 73–78 ms sürdü, CPU'da 229–270 ms: ~3 kat hızlı. Açılar CPU ile aynı (en büyük fark 0,00005°). 30 dk'lık kayıt MPS ile ~70 dk sürer; gaze çıkarımı yine 60 sn'ye sığmaz. Sürenin çoğu yüz bulmada (RetinaFace): CPU'da %87, MPS'de %69.
- **PR-03, STA kısmı (10 Aralık):** Developer'ın yolunu novice ve experienced trending path ile karşılaştırmak 40 ms'nin altında (500 AOI'lik yolda bile). "5 sn" sürümü bu adım için karşılanıyor. Trending path'i kurmak ise uzun: 20 katılımcı × 200 AOI'de 21 sn, 40 × 500'de 253 sn. Bu adım oturumdan önce, veri setinden bir kez yapılır.
- **Kalibrasyon süresi: kullanıcıya bağlı, donanıma bağlı olmamalı; ölçülmedi.** Akış sabit süreli: 9 nokta × 2 sn (DEC-69, DEC-39 pilotu) + geçişler.
- **Açık soru (Mehmet):** PR-03 ve UR-02'nin son SRS metni repoda farklı iki sürümde geçiyor (aşağıda). Hangisinin geçerli olduğuna bakılmalı.

## Yöntem

1. DEC-22, DEC-39, DEC-41, DEC-45, DEC-84 bulgu dosyalarından donanım ve süre bilgisi toplandı (Haiku scout + elle kontrol, 7 Aralık 2026). Yazılmamış olan "not recorded" bırakıldı.
2. Aynı ölçümün iki makinede olduğu yerler karşılaştırıldı: kamera çözünürlüğü/fps (PR-01) ve L2CS kare süresi (PR-03).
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
| PR-03 | L2CS-Net kare başına süre (CPU) | 232 ms (pilot, 720p) ve 344 ms (DEC-41 kaydı, 1080p), 5 Ara, Mehmet | 745 ms, 2 Ara, İrem | DEC-84, DEC-39 |
| PR-03 | L2CS-Net kare başına süre, MPS (GPU) | 77,6 ms (pilot 18-12-48, 1080p) ve 73,1 ms (DEC-41, 1080p), 10 Ara, Claude | Apple GPU yok | Bu dosya |
| PR-03 | L2CS-Net kare başına süre, CPU, aynı oturumda | 228,9 ms (pilot 18-12-48) ve 269,7 ms (DEC-41), 10 Ara, Claude | — | Bu dosya |
| PR-03 | MediaPipe kare başına süre (CPU) | not recorded | 42 ms | DEC-39 |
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

İki PR-03 sürümünde de gaze çıkarımı (L2CS) sayılırsa süre karşılanmaz. Yalnız STA + sınıflandırma sayılırsa "5 sn" sürümü karşılanır: oturum anında çalışan sınıflandırma 40 ms'nin altında. Trending path veri setinden önceden kurulur.

## Sınırlamalar

- Her makinede tek kayıt, tek kişi. Ölçümler farklı günlerde ve farklı kayıtlarla yapıldı (aynı video iki makinede çalıştırılmadı).
- L2CS Makine B'de yalnız CPU'da çalıştı. MPS ölçümü yalnız Makine A'da; NVIDIA GPU (CUDA) denenmedi.
- Aynı videonun CPU süresi 5 Aralık'ta 344 ms, 10 Aralık'ta 270 ms ölçüldü. Fark, makinedeki diğer yükten olabilir; sebebi ölçülmedi.
- STA girdileri rastgele dizi, gerçek kod okuma verisi değil. Gerçek dizilerde ortak örüntü olduğu için süre farklı olabilir. Gerçek yol uzunluğu (bir kod görevinde kaç AOI geçişi) not recorded.
- 30 dk süreleri hesap, ölçüm değil. Kareler atlanarak (ör. 10 fps) süre üçte bire iner; bunun doğruluğa etkisi ölçülmedi.
- Makine bağımlılığı beklenen bir şey: L2CS süresi CPU/GPU'ya, kamera fps'i kamera ve kayıt uygulamasına bağlı. Gereksinimler cihaz sınıfıyla yazılmalı (ör. "Apple M-serisi veya eşdeğer CPU").

## Todo

- [ ] Mehmet: son SRS'teki PR-03 ve UR-02 metnini kontrol et; hangisi geçerli?
- [ ] Aynı videoyu (ör. `pilot-2026-12-05T18-12-48.webm`) iki makinede çalıştır: adil L2CS süre karşılaştırması.
- [x] Mac'te L2CS'yi MPS ile dene, ms/kare ölç (10 Aralık).
- [x] STA + string matching süresini ölç (10 Aralık, rastgele dizilerle).
- [ ] STA süresini gerçek kod okuma dizileriyle tekrar ölç (DEC-87 verisi gelince).
- [ ] PR-02: iki kişilik MiroTalk görüşmesinde gecikme ölç (farklı ağlardan).
- [ ] Slayt 8 donanım satırı ve slayt 7 "HR staff" düzeltmesi (SRS sunumu geçti; final rapora taşınacak).

## SRS için cümle

> Gaze estimation runs offline after the session, so its duration depends on the analysis machine: L2CS-Net took 232 ms per frame on an Apple M4 Max CPU (macOS 27.2.1) and 745 ms per frame on an Intel Core i7-1355U CPU (Windows 11), a 3.2× difference; both laptops' built-in cameras delivered 1280×720 at about 30 fps in Chrome, which meets PR-01. On the Apple M4 Max GPU (MPS) L2CS-Net took 73–78 ms per frame, about 3× faster than its CPU, so a 30-minute recording still needs about 70 minutes; the per-Developer STA comparison itself takes under 40 ms.
