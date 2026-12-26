# DEC-110: Grid boyutu taraması, 2×2, 3×3 ve 4×4 ile doğruluk

Durum: **taslak** (22 Aralık 2026, Burcu Baran'ın isteğiyle agent çalıştırdı; 26 Aralık'ta W4A STA koduyla yeniden çalıştırıldı). Soru: "3×3 grid doğru seçim mi, doğruluk grid boyutuyla nasıl değişiyor?" Cevap bu veride: **hiçbir grid boyutu kodlar ve üst kenar kuralları arasında tutarlı biçimde önde değil; veri tek başına bir boyut seçtirmiyor. 4×4 webcam hatası için küçük.**

## Sonuç

DEC-102 ile aynı leave-one-out ve W4A STA hattı, yalnız grid boyutu değişti. İki varyant: **A** (görsel dışı fixation atıldı) ve **B** (görselin en çok 100 px üstü üst satıra sayıldı); tanımlar `docs/dec-104-converter.md`. p: şansa (0,5) karşı kesin binom, iki yönlü; "kararsız" yanlış sayıldı.

### Code A (LengthOfLast), 36 Developer (19 experienced, 17 novice)

| Grid | Varyant | Experienced | Novice | Toplam | Kararsız | Dengeli doğruluk | p |
|---|---|---|---|---|---|---|---|
| 2×2 | A | 16/19 (%84,2) | 7/17 (%41,2) | 23/36 (%63,9) | 0 | %62,7 | 0,132 |
| **3×3** | A | 15/19 (%78,9) | 10/17 (%58,8) | 25/36 (%69,4) | 0 | %68,9 | 0,029 |
| 4×4 | A | 15/19 (%78,9) | 7/17 (%41,2) | 22/36 (%61,1) | 0 | %60,1 | 0,243 |
| 2×2 | B | 14/19 (%73,7) | 8/17 (%47,1) | 22/36 (%61,1) | 1 | %60,4 | 0,243 |
| **3×3** | B | 7/19 (%36,8) | 10/17 (%58,8) | 17/36 (%47,2) | 1 | %47,8 | 0,868 |
| 4×4 | B | 12/19 (%63,2) | 8/17 (%47,1) | 20/36 (%55,6) | 1 | %55,1 | 0,618 |

### Code B (InsertSort), 34 Developer (18 experienced, 16 novice; P61 indirilemedi)

| Grid | Varyant | Experienced | Novice | Toplam | Kararsız | Dengeli doğruluk | p |
|---|---|---|---|---|---|---|---|
| 2×2 | A | 9/18 | 8/16 | 17/34 | 0 | %50,0 | 1,000 |
| 3×3 | A | 7/18 | 8/16 | 15/34 | 2 | %44,4 | 0,608 |
| 4×4 | A | 9/18 | 4/16 | 13/34 | 3 | %37,5 | 0,229 |
| 2×2 | B | 9/18 | 3/16 | 12/34 | 1 | %34,4 | 0,121 |
| 3×3 | B | 9/18 | 9/16 | 18/34 | 0 | %53,1 | 0,864 |
| 4×4 | B | 10/18 | 8/16 | 18/34 | 2 | %52,8 | 0,864 |

- **Tek p < 0,05 Code A, A, 3×3** (0,029). 12 koşudan biri, çoklu karşılaştırma düzeltmesi yapılmadı; diğer varyantta ve Code B'de tekrarlanmıyor.
- **En iyi boyut değişiyor:** Code A'da A varyantında 3×3, B varyantında 2×2; Code B'de 2×2 (A) ya da 3×3 ve 4×4 (B).
- Sonuca bakıp grid seçmek test verisine göre ayar yapmak olur.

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
- **Girdi:** DEC-104'ün I-DT fixation çıktısı (Code A `rec/out/fixations.csv`, 747×435; Code B `rec/out/codeb/fixations.csv`, 615×385), `--merge` olmadan.
- **Komutlar** (her kod, varyant ve boyut için; üst satır varyantında `--snap-top 100`):

```powershell
python experiments/dec-104/convert.py experiments/dec-104/rec/out/fixations.csv --size "Code A=747x435" --grid 2 --out <tsv klasörü>
python experiments/dec-102/tolerance_sweep.py <tsv klasörü> Code_A --out <çıktı klasörü>
python experiments/dec-110/cell_vs_error.py
```

- **Hücre tabloları:** `experiments/dec-110/cells/LengthOfLast_grid2x2.csv` ve `LengthOfLast_grid4x4.csv` (DEC-64 biçimi: `cell, x1, y1, x2, y2`) ile örtü PNG'leri, aynı klasörde. Görsel: `experiments/dec-83/code/LengthOfLast.png`.
- **STA:** `tolerance_sweep.py` (W4A kodunun uyarlaması, DEC-102); tolerans 0,01–1,00 arasında eğitimde seçiliyor.
- Ham çıktı yerelde: `experiments/dec-104/rec/out/w4a/g{2,4}_{A,B}_{drop,snap100}/` ve 3×3 için `unmerged_{drop,snap100}/` (git'e girmiyor).

## Ölçümler

Kayıt: 26 Aralık 2026, Burcu Baran'ın isteğiyle agent; Dell G15 5510, Intel Core i7-10870H, Windows 11 Home, Python 3.14.0. 2×2 ve 4×4 koşuları (8 koşu aynı anda): 2×2 5–8 s, 4×4 14–18 s. 3×3 sonuçları DEC-102'den alındı, yeniden koşulmadı.

## Sınırlamalar

- İki kod, 34–36 kişi. 1–2 Developer'lık farklar yorumlanamaz.
- Her koşu bir kez yapıldı.
- A ve B ayrı raporlandı; hangisinin esas olduğu ekip kararı bekliyor. Grid boyutunun etkisi varyanta göre değişiyor.
- QC'de işaretli Developer'lar dahil; kalibrasyon kayması düzeltilmedi (DEC-104).
- Webcam hücre tablosu yalnız bir ekran ve mesafe için ve DEC-84'ün iki fixation hatasını kullanıyor; gerçek webcam verisiyle doğrulanmadı (DEC-103 gürültü testi ayrı).
- Baseline'lar (DEC-108) grid boyutuyla yeniden koşulmadı.

## Todo

- [ ] Ekip kararı: grid 3×3 kalsın mı? (Bu veri tek başına bir boyut seçtirmiyor; 4×4 webcam hatası için küçük.)
- [ ] Ekip kararı: üst kenar (A mı B mi); sonuçlar buna göre tek varyanta indirilsin.
- [ ] İstenirse ek kodlarla aynı taramayı tekrarla.
- [ ] İstenirse baseline'ları (DEC-108) 2×2 ve 4×4 ile tekrar koş.

## SRS için cümle

> We repeated the leave-one-out test on 2×2, 3×3 and 4×4 grids over two code images (36 and 34 Developers): no grid size was consistently best across codes and fixation-processing variants, and only one of twelve runs differed from chance (3×3, two-sided p = 0.029, not corrected for multiple comparisons); at 4×4 the half-cell height (1.8°) is no larger than the measured webcam gaze error (1.8–2.2°), so 4×4 cells are too small for webcam gaze.
