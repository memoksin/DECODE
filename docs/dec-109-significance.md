# DEC-109: İstatistik testi, doğruluk şans düzeyinden ve baseline'dan anlamlı farklı mı?

Durum: **taslak** (26 Aralık 2026, Burcu Baran'ın isteğiyle agent çalıştırdı). Hakem sorusu: "Bu fark şans eseri olabilir mi?" Cevap: **STA hiçbir baseline'dan tutarlı biçimde ayrılmıyor; dört koşunun hiçbirinde şanstan ayrılmıyor.**

## Sonuç

> Code A sayıları 26 Aralık 2026'da güncel I-DT girdisiyle (7799 fixation) yenilendi (Mehmet onayı, DEC-54). Eski 7790 girdisine dayanan sayılar tarihseldir: `docs/dec-102-leave-one-out.md`, "Code A yeniden üretilebilirlik".

STA tahminleri W4A kodunun uyarlamasından (birleştirilmemiş girdi, seçilen tolerans); baseline tahminleri DEC-108'in dosyaları. "A" görsel dışı atılmış, "B" üst satıra sayılmış (en çok 100 px).

| Kod | Varyant | STA doğru | p (iki yönlü, şansa karşı) | p (tek yönlü) | McNemar p: majority / dwell_share / forward_share |
|---|---|---|---|---|---|
| Code A (36) | A | 18 | 1,000 | 0,566 | 1,000 / 1,000 / 1,000 |
| Code A (36) | B | 16 | 0,618 | 0,797 | 0,648 / 0,344 / 0,332 |
| Code B (34) | A | 15 | 0,608 | 0,804 | 0,648 / 0,424 / 0,405 |
| Code B (34) | B | 18 | 0,864 | 0,432 | 1,000 / 0,008 / 1,000 |

- Code A'da STA iki varyantta da şans düzeyinde ve hiçbir baseline'dan anlamlı farklı değil. Çoklu karşılaştırma düzeltmesi yapılmadı.
- Code B / B'deki p = 0,008, `dwell_share` baseline'ı şans altında (6/34) olduğu için STA lehine kanıt sayılmaz (`docs/dec-108-baseline.md`).

## Yöntem

- Betik: `experiments/dec-109/significance.py` (`--test` ile kendini sınar, yalnız Python standart kütüphanesi: `math`, `csv`). Girdi: DEC-102 ve DEC-108'in kişi bazlı tahminleri (`pred_sta_drop.csv`, `pred_sta_snap100.csv`, `pred_baseline_drop.csv`, `pred_baseline_snap100.csv`; sütunlar `code, method, developer, group, predicted`), yerelde (git'e girmiyor). STA dosyaları `tolerance_sweep.py`'nin `<kod>_predictions.csv` çıktısıdır.
- **Şans testi:** kesin (exact) iki terimli test, p = 0,5. Simetrik olduğu için iki yönlü p = 2 × küçük kuyruk. 0,5 şans düzeyi iki grubun tahmin edilirken rastgele seçilmesi demek; sınıflar dengeli değil (19 / 17), bu yüzden "hep experienced" demek de 19/36 (%52,8) verir ve tabloda `majority` olarak ayrıca duruyor.
- **McNemar:** iki yöntemin aynı Developer'larda doğru/yanlış sonuçları eşleştirilir; yalnız biri doğru olan Developer'lar (uyumsuz çiftler) bilgi taşır. Boş hipotezde bunlar 50/50 bölünür, yani uyumsuz çiftlere kesin binom testi. Sürekli düzeltme yok (kesin test).
- Doğrulama: betiğin içindeki `--test` değerleri `scipy.stats.binomtest` ile hesaplandı (scipy 1.17.1, yalnız bu kontrol için; betik scipy kullanmaz). McNemar'ın `(5, 0)` örneği için elle p = 0,0625.
- Komut:

```powershell
python experiments/dec-109/significance.py <pred_*.csv klasörü>
```

- Permütasyon testi `docs/dec-109-robustness.md` içinde.

## Ölçümler

Kayıt: 26 Aralık 2026, Burcu Baran'ın isteğiyle agent; Dell G15 5510, Intel Core i7-10870H, Windows 11 Home, Python 3.14.0. Betik saniyeden kısa sürer. Ham değerler yukarıdaki tabloda.

## Sınırlamalar

- **Çok az kişi:** toplam 36, grup başına 19 ve 17. Bu örnek büyüklüğünde küçük ve orta farklar anlamlı çıkmaz; "fark yok" ile "fark var ama göremedik" ayrılamaz. Bu sonuç "STA işe yaramıyor" değil, "bu veriyle işe yaradığı gösterilemedi" demek.
- İki kod; tek eşik (100 px), I-DT 3°, kalibrasyon kayması düzeltilmedi, QC'de işaretli Developer'lar dahil (DEC-104).
- Esas kural şimdilik A (görsel dışı atılır; 26 Aralık 2026 kararı). Sonuç kurala duyarlı.
- Şans düzeyi 0,5 alındı; sınıf dengesizliği nedeniyle gerçek taban %52,8 (`majority`). İki ayrı satır olarak verildi.
- Leave-one-out tahminleri birbirinden bağımsız değil (her eğitim kümesi 34/35 ortak), oysa binom ve McNemar bağımsız gözlem varsayar. Bu yüzden p-değerleri biraz iyimser olabilir; permütasyon testi bunu gideriyor; sonuçları `docs/dec-109-robustness.md` içinde.
- Makine: Windows, saniyelik deterministik hesap; sonuç makineye bağlı değil.

## Todo

- [ ] Üst kenar: **26 Aralık 2026 kararı (Burcu bildirdi): şimdilik atılır** (A); sonuçlar tek varyanta indirilsin.
- [ ] Daha çok Developer ile aynı testi tekrar et.
- [ ] DEC-110: aynı testi grid boyutu taramasındaki doğruluklara uygula (istenirse).

## SRS için cümle

> With 36 Developers (19 experienced, 17 novice), the leave-one-out accuracy of STA with string matching was 50.0% when gaze above the code image was discarded (exact binomial test against chance, two-sided p = 1.000) and 44.4% when it was assigned to the top row (p = 0.618); in neither case did it differ significantly from the majority-class, fixation-time-share or forward-move-share baselines (exact McNemar test, p between 0.332 and 1.000).
