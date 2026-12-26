# DEC-108: Baseline, STA'sız basit sınıflandırıcılarla karşılaştırma

Durum: **taslak** (22 Aralık 2026, Burcu Baran'ın isteğiyle agent çalıştırdı; STA satırları 26 Aralık'ta W4A STA koduyla yenilendi). Hakem sorusu: "STA basit bir yöntemden iyi mi?" Cevap bu veride: **iyi olduğu gösterilemedi.**

## Sonuç

> Code A sayıları 26 Aralık 2026'da güncel I-DT girdisiyle (7799 fixation) yenilendi (Mehmet onayı, DEC-54). Eski 7790 girdisine dayanan sayılar tarihseldir: `docs/dec-102-leave-one-out.md`, "Code A yeniden üretilebilirlik".

Code A (LengthOfLast), 36 Developer (19 experienced, 17 novice), DEC-102 ile aynı leave-one-out düzeni. İki varyant: **A** (görsel dışı fixation atıldı) ve **B** (görselin en çok 100 px üstü üst satıra sayıldı); varyantların tanımı `docs/dec-104-converter.md` ve `docs/dec-102-leave-one-out.md`.

| Yöntem | A: toplam doğru | B: toplam doğru |
|---|---|---|
| Çoğunluk sınıfı (hep experienced) | 19/36 (%52,8) | 19/36 (%52,8) |
| Hücre başına bakış süresi payı | 17/36 (%47,2) | 20/36 (%55,6) |
| İleri geçiş payı (doğrusal okuma) | 18/36 (%50,0) | 11/36 (%30,6) |
| **STA + string matching (DEC-102)** | **18/36 (%50,0)** | **16/36 (%44,4)** |

- **STA iki varyantta da şanstan ayrılmıyor** (iki yönlü p = 1,000 ve 0,618) ve **hiçbir baseline'dan anlamlı farklı değil** (McNemar, `docs/dec-109-significance.md`). İki varyantta da çoğunluk sınıfının gerisinde.
- Sonuç üst kenar kuralına ve kod penceresinin zamanlamasına duyarlı (`docs/dec-109-robustness.md`).
- **İleri geçiş payının %30,6'sı hata değil, leave-one-out'un bilinen etkisi:** özellikte grup farkı yok (experienced %51,8, novice %51,0 A'da ve %51,7 B'de), bu yüzden bir Developer'ı çıkarınca kendi grubunun ortalaması ondan uzaklaşır ve sınıflandırıcı onu sistematik olarak diğer gruba atar. Yani %30,6 "ters ayırıyor" demek değil, "hiç sinyal yok" demek. Şans altı değerler bu yüzden yorumlanmaz.
- Çoğunluk sınıfı experienced'ı hep bilir, novice'i hiç bilemez (19/19 ve 0/17); bu yüzden 52,8 bir taban, yöntem değil.

## Yöntem

- Betik: `experiments/dec-108/baseline.py` (`--test` ile kendini sınar, stdlib). Girdi: DEC-104 converter'ın `Code_A_experienced.tsv` ve `Code_A_novice.tsv` dosyaları, `sta_drop` ve `sta_snap100` klasörleri. İki baseline da art arda aynı hücrenin birleştirilmesinden etkilenmez (süre toplamı ve hücre değiştiren geçişler aynı kalır); STA ise birleştirilmemiş girdiyle çalışır (DEC-102).
- **Yöntemler baseline sonuçlarına bakılmadan, çalıştırmadan önce seçildi** (üçünü de tabloya koyduk, iyi çıkanı seçmedik):
  1. *Çoğunluk sınıfı:* eğitimdeki büyük grup.
  2. *Hücre başına bakış süresi payı:* her Developer için 9 sayı (A–I hücrelerinde geçirilen sürenin toplama oranı). Sıra bilgisini kullanmaz. DEC-108 issue'sundaki "AOI başına toplam bakış süresi" önerisi.
  3. *İleri geçiş payı:* iki farklı hücre arasındaki geçişlerin kaçı okuma sırasında (A, B, C, D … I) sonraki hücreye gidiyor. Tek sayı. Issue'daki "doğrusal okuma oranı" önerisinin 3×3 karşılığı; Busjahn vd. (2015) novice ve experienced'ın okuma doğrusallığının farklı olduğunu bildiriyor (`docs/dec-33-proposal-paper-summaries.md`). Aynı hücrede kalan fixation geçiş sayılmaz; hiç geçişi olmayan Developer 0,5 alır.
- **Sınıflandırıcı:** iki özellik için de "eğitim grubunun ortalamasına daha yakın olan" grup (Öklid). Tek sayı için bu, iki grup ortalamasının tam ortasında bir eşik demek. **Hiçbir şey ayarlanmadı**, eşik yalnız eğitim verisinden çıkıyor (DEC-102'de tolerance'ın eğitimde seçilmesiyle aynı ilke). Eşitlik "kararsız" sayılır.
- Leave-one-out: her Developer sırayla çıkarılır, kalan 35 ile sınıflandırıcı kurulur, çıkan Developer sınıflanır. STA ile aynı 36 kişi, aynı iki varyant, aynı `accuracy_row` biçimi.
- **Kişi bazlı tahminler** (DEC-109 McNemar için): `baseline.py --predictions` ve `tolerance_sweep.py` (`<kod>_predictions.csv`) aynı sütunlarla yazar: `code, method, developer, group, predicted`. Yerelde `experiments/dec-104/rec/out/pred_baseline_drop.csv`, `pred_baseline_snap100.csv`, `pred_sta_drop.csv`, `pred_sta_snap100.csv`.
- Komutlar:

```powershell
python experiments/dec-108/baseline.py experiments/dec-104/rec/out/sta_drop --predictions experiments/dec-104/rec/out/pred_baseline_drop.csv
python experiments/dec-108/baseline.py experiments/dec-104/rec/out/sta_snap100 --predictions experiments/dec-104/rec/out/pred_baseline_snap100.csv
```

## Ölçümler

Kayıt: 22 Aralık 2026, Burcu Baran'ın isteğiyle agent çalıştırdı. Dell G15 5510, Intel Core i7-10870H, Windows 11 Home (10.0.26300), Python 3.14.0. Baseline'lar saniyeler sürer. STA satırları 26 Aralık 2026, aynı makine.

**Varyant A (görsel dışı atıldı):**

| Yöntem | Experienced | Novice | Toplam | Kararsız |
|---|---|---|---|---|
| majority | 19/19 (%100,0) | 0/17 (%0,0) | 19/36 (%52,8) | 0 |
| dwell_share | 9/19 (%47,4) | 8/17 (%47,1) | 17/36 (%47,2) | 0 |
| forward_share | 9/19 (%47,4) | 9/17 (%52,9) | 18/36 (%50,0) | 0 |
| STA (DEC-102) | 11/19 (%57,9) | 7/17 (%41,2) | 18/36 (%50,0) | 0 |

**Varyant B (üst satıra sayıldı, `--snap-top 100`):**

| Yöntem | Experienced | Novice | Toplam | Kararsız |
|---|---|---|---|---|
| majority | 19/19 (%100,0) | 0/17 (%0,0) | 19/36 (%52,8) | 0 |
| dwell_share | 9/19 (%47,4) | 11/17 (%64,7) | 20/36 (%55,6) | 0 |
| forward_share | 4/19 (%21,1) | 7/17 (%41,2) | 11/36 (%30,6) | 0 |
| STA (DEC-102) | 8/19 (%42,1) | 8/17 (%47,1) | 16/36 (%44,4) | 0 |

**Özellik ortalamaları** (Developer ortalamasının grup ortalaması; tanımlayıcı):

| | experienced A | novice A | experienced B | novice B |
|---|---|---|---|---|
| İleri geçiş payı | 0,518 | 0,510 | 0,518 | 0,517 |
| Bakış süresi payı, hücre A | 0,241 | 0,305 | 0,235 | 0,285 |
| Bakış süresi payı, hücre B | 0,325 | 0,332 | 0,342 | 0,370 |

Bakış süresi paylarında novice en üst-sol hücrede (A) biraz daha çok, D ve E hücrelerinde biraz daha az zaman geçiriyor (A varyantında A hücresi 0,305 ve 0,241; E hücresi 0,072 ve 0,128); fark küçük. İleri geçiş payında grup farkı yok.

## Sınırlamalar

- Tek kod (Code A), 36 Developer; 1–2 Developer'lık farklar yorumlanamaz.
- Baseline'lar 3×3 AOI bilgisini kullanıyor (STA ile aynı bilgi, adil karşılaştırma için). Piksel koordinatı ya da satır numarası kullanan bir yöntem daha iyi olabilir; denenmedi.
- Aynı üst-kenar belirsizliği burada da var: A ve B ayrı raporlandı, hangisi doğru ekip kararı bekliyor (`docs/dec-104-converter.md`). `dwell_share` ile `forward_share` varyanta çok duyarlı (örneğin `dwell_share` 17/36 → 20/36); bu da sonucun fixation işleme seçimine bağlı olduğunu gösteriyor.
- Nearest-mean sınıflandırıcı (özellikle bakış süresinde, 9 boyut ve 35 örnek) basit tutuldu; ayarlanmış bir sınıflandırıcı (ör. lojistik regresyon) farklı çıkabilir. Eraslan vd. (2020) STA yanında lojistik regresyonu da raporlamış (`docs/dec-68-string-matching.md`).
- Leave-one-out'ta grup farkı olmayan bir özellik şans altı (%30,6) doğruluk verebilir (yukarıdaki açıklama).
- QC'de işaretli 19 Developer dahil; kalibrasyon kayması düzeltilmedi.
- Makine: Windows, saniyeler süren hesap; sonuçlar makineye bağlı değil (aynı girdi, deterministik).

## Todo

- [x] DEC-109: McNemar ve şans düzeyi testleri yapıldı.
- [ ] Üst kenar: **26 Aralık 2026 kararı (Burcu bildirdi): şimdilik atılır** (A); sonuçlar buna göre tek varyanta indirilsin.
- [ ] İstenirse ayarlanmış baseline (lojistik regresyon) ve satır numarasıyla özellik.

## SRS için cümle

> As a reference, we compared STA with string matching against majority-class prediction and two simple features (share of fixation time per cell, share of forward moves in reading order) under the same leave-one-out test on 36 Developers; STA did not differ significantly from any of them.
