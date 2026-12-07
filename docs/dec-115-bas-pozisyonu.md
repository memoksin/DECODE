# DEC-115: Baş pozisyonu ile gaze eşlemesi

Durum: yöntemler hazır, eski pilotlarda (baş sabit) denendi. Baş hareketli kayıt alınmadı. Aşağıdaki "Ön kayıt" bölümü kayıttan önce yazıldı ve dondu (8 Aralık 2026, commit tarihi kanıt).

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
