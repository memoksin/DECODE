# DEC-115: Baş pozisyonu ile gaze eşlemesi

Durum: baş hareketli kayıt alındı ve donmuş kurala göre değerlendirildi (9 Aralık 2026). Sonuç: C ile A **eşit**. Aşağıdaki "Ön kayıt" bölümü kayıttan önce yazıldı ve dondu (8 Aralık 2026, commit tarihi kanıt).

## Ön kayıt (kayıttan önce donduruldu)

**Neden:** Yöntem C ilk olarak affine eşlemeyle denendi, eski pilotlarda A'dan 1–3 hücre kötü çıktı. Aynı kayıtlarla bakılarak ridge'e çevrildi ve A ile eşitlendi. Bu yüzden eski iki pilot (`pilot-2026-12-05T16-26-22`, `T18-12-48`) **ayar verisi** sayılır. Temiz test baş hareketli yeni kayıttır.

**Donmuş yöntemler** (`experiments/dec-115/compare.py`, commit `0ec67771`):
- A: L2CS (yaw, pitch) → ridge quadratic (`dec39.fit`) → ekran %.
- B: (yaw, pitch, göz x, y, z) → aynı ridge.
- C0: göz kalibrasyondaki medyan konumunda sabit; bakış ışını × kamera düzlemi (z = 0) → aynı ridge.
- C: aynı, ama her fixation'da gözün o anki konumu (`head.py`).
- Hepsi yalnız kalibrasyon noktalarıyla (1. tur, baş sabit) kurulur. Fixation'lar bir kez, L2CS açılarında bulunur (DEC-84 ayarları: 5 kare medyan, I-DT 3°, 100 ms).

**Donmuş ayar:** `head.py` görüş açısı varsayılan 70°. Kayıtta cetvelle ölçülen mesafe varsa tek kural şu: görüş açısı, 1. turdaki medyan göz uzaklığı ölçülen mesafeye eşit olacak şekilde seçilir. Bu değişiklik raporda yazılır ve 70° ile sonuç da verilir.

**Ölçüt:** 2–5. turlar (baş hareketli, 4 × 16 = 64 eval noktası): doğru 3×3 hücre sayısı (birincil), medyan hata x / y (% ekran). 1. tur ve tur bazında sonuçlar da verilir. 6. tur (başı ekrandan çevirme): fixation'ların ekran dışı veya yüz yok sayılma oranı.

**Karar kuralı:** C, A'dan "daha iyi" sayılır ancak ve ancak 2–5. turlarda doğru hücre sayısı A'dan en az 6 fazla (64'te ~%10) **ve** medyan hata x ile y'nin ikisi de A'dan düşükse. 6'dan küçük fark "eşit" yazılır (16 noktalık turlarda 1–3 fark gürültü düzeyinde, DEC-84). Kayıttan sonra herhangi bir yöntem değişikliği yapılırsa ayrı satırda "kayıttan sonra değişti" diye raporlanır; donmuş sonuç da yanında kalır.

## Sonuç: baş hareketli kayıt (9 Aralık 2026, kayıt Mehmet, analiz agent)

**Karar (donmuş kural):** 2–5. turlarda C 33/64, A 32/64 doğru hücre. Fark +1, eşik 6. Bu yüzden C, A'dan **daha iyi değil, eşit**. Medyan hata C'de düşük (x 7,3 / y 20,5 %), A'da daha yüksek (x 11,1 / y 22,3 %). Ama hücre şartı sağlanmadığı için karar değişmiyor. HFOV 68° (kural) ve 70° aynı kararı veriyor.

**Kayıt:** `experiments/dec-39/rec/pilot-2026-12-09T17-14-51` (git'te yok). Mesafe 60 cm (cetvel), gözlük var, normal oda ışığı, akşam. Sayfa tam ekran değildi: görüntü alanı 1728×1084 (ekran 1728×1117). Noktalar bu alana göre çizildi, analiz de aynı alanı kullanıyor. 249 sn, 7 483 kare. Yönerge sayfası Boşluk ile onay bekliyor (commit `1e54d992`, kayıttan önce).

**HFOV kuralı:** 1. turda medyan göz uzaklığı 70°'de 57,8 cm çıktı. 60 cm'ye eşitlemek için HFOV = 68,0°.

| Tur (baş) | A | B | C0 | C (68°) | C err x/y (%) | A err x/y (%) |
|---|---|---|---|---|---|---|
| 1 sabit (kalibrasyon turu) | 16/16 | 3/16 | 16/16 | 15/16 | 3,1 / 7,6 | 2,6 / 6,0 |
| 2 sola yaslan | 7/16 | 2/16 | 7/16 | 5/16 | 6,6 / 31,9 | 13,6 / 20,7 |
| 3 yaklaş | 12/16 | 2/16 | 11/16 | 11/16 | 5,6 / 9,7 | 10,3 / 29,0 |
| 4 uzaklaş | 6/16 | 2/16 | 6/16 | 8/16 | 15,6 / 19,2 | 14,9 / 16,7 |
| 5 sağa çevir | 7/16 | 2/16 | 7/16 | 9/16 | 8,2 / 24,1 | 7,4 / 25,9 |
| **2–5 toplam** | **32/64** | – | – | **33/64** | **7,3 / 20,5** | **11,1 / 22,3** |

- Baş hareketi doğruluğu çok düşürüyor: A, 1. turda 16/16, hareketli turlarda 32/64 (%50).
- C, yaklaşma turunda y hatasını 29,0 → 9,7 %'e indiriyor (hücre sayısı aynı). Uzaklaşma ve sağa çevirmede +2 hücre, sola yaslanmada −2. Yön tutarlı değil.
- B yine çöktü (2/16): kalibrasyonda baş sabit, göz konumu katsayısı öğrenilemiyor (eski pilotlarla aynı).
- 6. tur (ekran dışına bakma, yalnızca Boşluk'tan sonraki 8 sn): sola 22 fixation'ın 19'u (%86), sağa 31'in 31'i (%100) ekran dışına düştü (A eşlemesi). Yüz hiçbir karede kaybolmadı.

**Kare kontrolü (agent, video kareleri, 9 Aralık):** En kötü 14 noktanın ve 4. turun tüm noktalarının kareleri gözle incelendi.
- Kişi hatası bulunmadı: gözler her noktada hedefin yönüne bakıyor (aşağı hedefte aşağı, yukarı hedefte yukarı). Hiçbir nokta çıkarılmadı.
- 3. tur (yaklaş): yüz kameraya çok yakın, gözler aşağı hedeflerde belirgin aşağıda. A'nın y hatası (hedef 0,95 → tahmin 1,3–2,0) beklenen baş etkisi: yakında aynı nokta için daha büyük açı gerekiyor. C bunu kısmen düzeltiyor.
- 4. tur (uzaklaş): gözlüğün sol camında (kişinin sağ gözü) ekranın parlak yansıması var ve göz bu turda çoğu karede yansımanın altında. Uzaklaşınca göz görüntüde küçülüyor. 4. turdaki hatanın bir kısmı buna bağlı olabilir; ölçülmedi.
- 6. tur, sola bakma: kişi başını net çevirmedi. Karelerde baş kameraya yakın kalıyor, gözler aşağı ve yana bakıyor. Mehmet'e göre bu sırada klavyede ses tuşunu arıyordu, çünkü ses kısıktı. Bu yüzden "sola bak" ölçümü temiz değil. Sağa bakma temiz: baş net çevrili.

**Ortam:** MacBook Pro (Apple M4 Max), dahili "MacBook Pro Kamerası" 1920×1080 @ 30 fps, macOS 27.2.1, Chrome 159. L2CS-Net CPU'da 336,5 ms/kare. MediaPipe 0.10.21, OpenCV 4.11.0, PyTorch 2.5.1. L2CS süresi makineye bağlı; doğruluk sonuçları bu kamera, gözlük ve oda için geçerli.

**Sınırlamalar:**
- Tek kişi, tek kayıt, gözlüklü. Tur başına 16 nokta; ±2 hücre gürültü düzeyinde (DEC-84).
- 4. turda gözlük yansıması, 6. turda sola bakma kusurlu. İkisi de kayıttan sonra fark edildi; donmuş sonuç değiştirilmedi.
- Kayıt tam ekran değildi (33 px kısa); etkisi beklenmiyor.

## Todo

- [ ] Gözlük yansıması (ileri tarih, DEC-113): 4. turda ekran yansıması gözü kapattı. Aynı protokolü gözlüksüz ya da yansımasız (ekran parlaklığı, açı) tekrar et ve hatayı karşılaştır.
- C `fixations.py`'ye eklenmedi: kazanç eşiği (+6 hücre) tutmadı (karar Mehmet, 9 Aralık 2026).

## Ayar verisi: eski pilotlar (baş sabit, 7–8 Aralık 2026, agent)

| Kayıt | A | B | C0 | C |
|---|---|---|---|---|
| 16:26 | 12/16 | 11/16 | 12/16 | 12/16 |
| 18:12 | 13/16 | 9/16 | 13/16 | 13/16 |

- B aşırı uyuyor: kalibrasyonda baş sabit, göz konumunun katsayısı öğrenilemiyor.
- C, baş sabitken A'yı bozmuyor (sağlamlık kontrolü). Hareketli veride kazanç beklenir; ölçülmedi.
- "Baş sabit" kayıtlarda bile göz konumu 5–95 % aralığında x/y ~1,5–2 cm, z ~6 cm oynadı (`head.py` özeti; z'nin bir kısmı iris ölçüm gürültüsü olabilir).
- `head.py` (MediaPipe 0.10.21, M4 Max CPU): 7,4 ms/kare. Göz arası mesafe 6,5 cm; 16:26 kaydında kamera uzaklığı 59 cm (elle karışla ~59 cm, DEC-84).

## Kaynaklar (web scout'ları, 7 Aralık 2026; kontrol edilecek)

Rapor yazılırken her künye açılıp kontrol edilecek. Scout'un Jung et al. (2014) künyesi bozuk geldi; burada yok.

- Krafka, K., et al. (2016). Eye tracking for everyone. *CVPR*. (yüz konumu/boyutu girdi olarak)
- Falch, C. (2024). Webcam-based gaze estimation for computer screen interaction. *Frontiers in Robotics and AI*. https://doi.org/10.3389/frobt.2024.1369566 (geometrik ışın–ekran izdüşümü, 4 nokta)
- Papoutsaki, A., et al. (2016). WebGazer: Scalable webcam eye tracking using user interactions. *IJCAI-16*, 3839–3844.
- Chen, A., et al. (2021). Webcam-based online eye-tracking for behavioral research. *Judgment and Decision Making, 16*(6), 1485–1505. (yarıda yeniden kalibrasyon)
- Ablavatski, A., et al. (2020). Real-time pupil tracking from monocular video for digital puppetry. arXiv:2006.11341. (iris ~11,7 mm; künye bellekten, kontrol edilecek)
