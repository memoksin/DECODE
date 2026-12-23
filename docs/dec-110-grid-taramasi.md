# DEC-110: Grid boyutu taraması, 2×2, 3×3 ve 4×4 ile doğruluk

Durum: **taslak** (22 Aralık 2026, Burcu Baran'ın isteğiyle agent çalıştırdı). Soru: "3×3 grid doğru seçim mi, doğruluk grid boyutuyla nasıl değişiyor?" Cevap bu veride: **hiçbir boyut şans düzeyinden güvenle ayrılmıyor; 3×3, 2×2'den belirgin kötü değil, 4×4'ten iyi veya eşit. 4×4 webcam'de zaten kullanılamaz.**

## Sonuç

Code A (LengthOfLast), 36 Developer (19 experienced, 17 novice), DEC-102 ile aynı leave-one-out ve STA-DS hattı, yalnız grid boyutu değişti. İki varyant: **A** (görsel dışı fixation atıldı) ve **B** (görselin en çok 100 px üstü üst satıra sayıldı); tanımlar `docs/dec-104-converter.md`.

| Grid | Varyant | Experienced | Novice | Toplam | Kararsız | Dengeli doğruluk | p (şans, iki yönlü) |
|---|---|---|---|---|---|---|---|
| 2×2 | A | 18/19 (%94,7) | 5/17 (%29,4) | 23/36 (%63,9) | 0 | %62,1 | 0,132 |
| **3×3** (DEC-102) | A | 15/19 (%78,9) | 8/17 (%47,1) | 23/36 (%63,9) | 2 | %63,0 | 0,132 |
| 4×4 | A | 15/19 (%78,9) | 6/17 (%35,3) | 21/36 (%58,3) | 0 | %57,1 | 0,405 |
| 2×2 | B | 19/19 (%100,0) | 2/17 (%11,8) | 21/36 (%58,3) | 1 | %55,9 | 0,405 |
| **3×3** (DEC-102) | B | 11/19 (%57,9) | 10/17 (%58,8) | 21/36 (%58,3) | 2 | %58,4 | 0,405 |
| 4×4 | B | 9/19 (%47,4) | 7/17 (%41,2) | 16/36 (%44,4) | 1 | %44,3 | 0,618 |

- **Hiçbir boyut şans düzeyinden ayrılmıyor:** en iyi p = 0,132 (iki yönlü; tek yönlü 0,066). Şans testi: kesin binom, p = 0,5, "kararsız" yanlış sayıldı (`experiments/dec-109/significance.py` içindeki fonksiyonlar, `docs/dec-109-significance.md`). Çoğunluk sınıfı (hep experienced) 19/36 (%52,8).
- **Toplam doğruluk 2×2 ile 3×3'te aynı (A'da 23/36), ama dağılım çok farklı:** 2×2'de sınıflandırıcı neredeyse hep "experienced" diyor (B'de 19/19 experienced, 2/17 novice). Toplam %58,3 çoğunluk sınıfına yakın, yani bu yöntem değil taban. 3×3'te iki grup dengeli (B: %57,9 ve %58,8).
- **4×4'te doğruluk düşüyor** (A'da 21/36, B'de 16/36). 16 hücre ve 36 kişiyle yollar daha seyrek; B'deki 16/36 (%44,4) şans altı, ama bu "ters ayırıyor" demek değil, "sinyal yok" demek (aynı etki DEC-108'de `forward_share` için açıklandı).
- **Fark yorumlanamaz:** 2×2 ve 3×3 arasındaki farklar 0–2 Developer. 36 kişide 1–2 Developer'lık farklar gürültü sınırında (DEC-104).

### Webcam gaze hatası ile hücre boyutu (DEC-101 notu)

DEC-101'in geometrisi (HP ProBook 15.6", 60 cm, Code A görseli ekranın %76 × %78'i, DEC-83):

| Grid | Hücre | Yarım hücre yüksekliği | Hata 1,8° < yarım hücre | Hata 2,2° < yarım hücre |
|---|---|---|---|---|
| 2×2 | 12,5° × 7,2° | 3,6° | evet | evet |
| 3×3 | 8,3° × 4,8° | 2,4° | evet | evet |
| 4×4 | 6,3° × 3,6° | 1,8° | evet (sınırda) | hayır |

- **4×4 webcam'de anlamsız:** L2CS fixation hatası (1,8–2,2°, DEC-84) yarım hücreyi (1,8°) aşıyor veya ona eşit; fixation komşu hücreye kayabilir. 2×2 ve 3×3'te hata yarım hücreden küçük.
- Hata değerleri yeni ölçülmedi, DEC-84'ten alındı. Bu hesap yalnız HP ProBook 15.6" ekranı ve 60 cm mesafe için.

## Code B (InsertSort), 23 Aralık 2026

34 Developer (18 experienced, 16 novice; P61 indirilemedi). Aynı hat, görsel 615×385 px. 3×3 satırları DEC-102'den.

| Grid | Varyant | Experienced | Novice | Toplam | Dengeli doğruluk | p (şans, iki yönlü) |
|---|---|---|---|---|---|---|
| 2×2 | A | 2/18 | 12/16 | 14/34 | %43,1 | 0,392 |
| 3×3 | A | 3/18 | 12/16 | 15/34 | %45,8 | 0,608 |
| 4×4 | A | 6/18 | 3/16 | 9/34 | %26,0 | 0,009 |
| 2×2 | B | 5/18 | 3/16 | 8/34 | %23,3 | 0,003 |
| 3×3 | B | 5/18 | 5/16 | 10/34 | %29,5 | 0,024 |
| 4×4 | B | 5/18 | 11/16 | 16/34 | %48,3 | 0,864 |

- **Hiçbir grid boyutu Code B'de şanstan iyi değil;** en yüksek sonuç 16/34, çoğunluk sınıfının (18/34) altında.
- Küçük p değerleri şans **altı** sonuçlara ait; "ters ayırıyor" diye yorumlanmaz (bkz. `docs/dec-108-baseline.md`).
- En iyi boyut kodlar ve varyantlar arasında değişiyor, yani bu veride bir grid boyutu seçilemiyor.
- Kayıt: Burcu Baran'ın isteğiyle agent çalıştırdı; Dell G15 5510, Windows 11, Python 3.14.0; süre ölçülmedi. Komutlar aşağıdakilerle aynı, `--size "Code B=615x385"` ve `rec/out/codeb/fixations.csv` ile.

## Yöntem

- **Kod değişikliği:** `experiments/dec-104/convert.py` ve `experiments/dec-64/grid.py` grid boyutunu `--grid N` ile alıyor (2, 3 veya 4; varsayılan 3). `--grid 3` çıktısı, DEC-102'de kullanılan dosyalarla bayt bayt aynı (`cmp` ile dört dosyada kontrol edildi), yani önceki sonuçlar değişmedi. Hücre adları: 2×2 A–D, 3×3 A–I, 4×4 A–P, satır satır. Her iki betiğin `--test` self-check'i yeni boyutları da sınıyor.
- **Girdi:** `experiments/dec-104/rec/out/fixations.csv` (DEC-104'ün 36 Developer'lık I-DT fixation çıktısı); görsel boyutu 747×435 px.
- **Komutlar** (her varyant ve boyut için; 4×4 için `--grid 4`):

```powershell
python experiments/dec-104/convert.py experiments/dec-104/rec/out/fixations.csv --size "Code A=747x435" --merge --grid 2 --out experiments/dec-104/rec/out/sta_drop_g2
python experiments/dec-104/convert.py experiments/dec-104/rec/out/fixations.csv --size "Code A=747x435" --merge --snap-top 100 --grid 2 --out experiments/dec-104/rec/out/sta_snap100_g2
python experiments/dec-102/leave_one_out.py experiments/dec-104/rec/out/sta_drop_g2 --sta C:/Users/Dell/sta/sta-ds/sta-ds-custom-participantbased.py --predictions experiments/dec-104/rec/out/pred_sta_drop_g2.csv
python experiments/dec-110/cell_vs_error.py
```

- **Hücre tabloları:** `experiments/dec-110/cells/LengthOfLast_grid2x2.csv` ve `LengthOfLast_grid4x4.csv` (DEC-64 biçimi: `cell, x1, y1, x2, y2`) ile örtü PNG'leri, aynı klasörde. Görsel: `experiments/dec-83/code/LengthOfLast.png`.
- **STA-DS:** commit `8c3939e`, `sta-ds-custom-participantbased.py` (16.330 B, yerel klon `C:\Users\Dell\sta`). Her eğitim kümesinde tolerance 0,50–0,99 aralığında eğitimde seçiliyor (DEC-102 ile aynı).
- Kişi bazlı tahminler yerelde: `experiments/dec-104/rec/out/pred_sta_{drop,snap100}_g{2,4}.csv` (git'e girmiyor).

## Ölçümler

Kayıt: 22 Aralık 2026, Burcu Baran'ın isteğiyle agent çalıştırdı. Windows 11 Home (10.0.26300), Python 3.14.0; işlemci Dell G15 5510, Intel Core i7-10870H (kaynak: `docs/dec-108-baseline.md`, bu oturumda yeniden doğrulanmadı). Doğruluk sayıları makineye bağlı olmamalı (aynı girdi ve araç), ama tekrar koşu denenmedi; koşu süreleri makineye bağlı.

Koşu süreleri (4 koşu aynı anda paralel, aynı makinede, bu yüzden tek koşu daha hızlı olabilir):

| Koşu | Süre (duvar saati) |
|---|---|
| 2×2, A ve B | 19:24:00 → 19:27:23 ve 19:27:58 (yaklaşık 3,5 dk) |
| 4×4, A ve B | 19:24:00 → 19:37:56 ve 19:39:41 (yaklaşık 14–15 dk) |

3×3 sonuçları DEC-102'den alındı (`docs/dec-102-leave-one-out.md`), yeniden koşulmadı. 3×3 dosyaları `--grid 3` ile üretilip karşılaştırıldı, aynı.

## Sınırlamalar

- Tek kod (Code A), 36 Developer; grup başına 19 ve 17. 1–2 Developer'lık farklar yorumlanamaz, hiçbir doğruluk şanstan anlamlı ayrılmıyor.
- Her koşu bir kez yapıldı; tekrar koşu ile aynı sonucun çıktığı denenmedi.
- A ve B ayrı raporlandı; hangisinin esas olduğu ekip kararı bekliyor. Grid boyutunun etkisi varyanta göre değişiyor (3×3'te A ve B aynı toplamı veriyor, 4×4'te ayrılıyor).
- Tolerance kenara yakın seçiliyor (DEC-67); QC'de işaretli 19 Developer dahil; kalibrasyon kayması düzeltilmedi (DEC-104).
- 2×2'deki yüksek "experienced" eğilimi, iki grup arasında STA yollarının çok benzemesinden olabilir; bu incelenmedi.
- Webcam hücre tablosu yalnız bir ekran ve mesafe için ve DEC-84'ün iki fixation hatasını kullanıyor; gerçek webcam verisiyle doğrulanmadı (DEC-103 gürültü testi ayrı).
- Baseline'lar (DEC-108) grid boyutuyla yeniden koşulmadı.

## Todo

- [ ] Ekip kararı: grid 3×3 kalsın mı? (Bu veri 2×2'yi desteklemiyor: toplam eşit ama yöntem bir gruba yaslanıyor; 4×4 daha kötü.)
- [ ] Ekip kararı: üst kenar (A mı B mi); sonuçlar buna göre tek varyanta indirilsin.
- [ ] İstenirse Code B ve ek kodlarla aynı taramayı tekrarla (DEC-102'deki kapsam notu).
- [ ] İstenirse baseline'ları (DEC-108) 2×2 ve 4×4 ile tekrar koş.

## SRS için cümle

> We repeated the leave-one-out test on 2×2, 3×3 and 4×4 grids over the code image (36 Developers, one code): accuracy was 63.9%, 63.9% and 58.3% with one fixation-processing variant, and 58.3%, 58.3% and 44.4% with the other, none significantly different from chance (exact binomial test, smallest two-sided p = 0.132); the 2×2 grid classified almost every Developer as experienced, and at 4×4 the half-cell height (1.8°) is no larger than the measured webcam gaze error (1.8–2.2°), so 4×4 cells are too small for webcam gaze.
