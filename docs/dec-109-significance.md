# DEC-109: İstatistik testi, doğruluk şans düzeyinden ve baseline'dan anlamlı farklı mı?

Durum: **taslak** (22 Aralık 2026, Burcu Baran'ın isteğiyle agent çalıştırdı). Hakem sorusu: "Bu fark şans eseri olabilir mi?" Cevap bu veride: **evet, olabilir. Hiçbir karşılaştırmada p < 0,05 yok (şans altı çıkan `forward_share` B hariç, bu anlamlı bir sonuç sayılmaz).**

## Sonuç

Code A (LengthOfLast), 36 Developer (19 experienced, 17 novice), DEC-102 ve DEC-108'in leave-one-out tahminleri. İki varyant: **A** (görsel dışı fixation atıldı, `drop`) ve **B** (üst satıra en çok 100 px, `snap100`); tanımlar `docs/dec-104-converter.md` ve `docs/dec-102-leave-one-out.md`.

**1. Şans düzeyine karşı** (kesin binom testi, boş hipotez: her Developer 0,5 olasılıkla doğru; "kararsız" yanlış sayılır):

| Varyant | Yöntem | Doğru | p (iki yönlü) | p (tek yönlü, şanstan iyi) |
|---|---|---|---|---|
| A | **STA** | 23/36 (%63,9) | 0,132 | 0,066 |
| A | majority | 19/36 (%52,8) | 0,868 | 0,434 |
| A | dwell_share | 17/36 (%47,2) | 0,868 | 0,691 |
| A | forward_share | 18/36 (%50,0) | 1,000 | 0,566 |
| B | **STA** | 21/36 (%58,3) | 0,405 | 0,203 |
| B | majority | 19/36 (%52,8) | 0,868 | 0,434 |
| B | dwell_share | 21/36 (%58,3) | 0,405 | 0,203 |
| B | forward_share | 11/36 (%30,6) | 0,029 | 0,994 |

**2. STA ve baseline farkı** (kesin McNemar, aynı 36 Developer):

| Varyant | Karşılaştırma | Yalnız STA doğru | Yalnız baseline doğru | p (iki yönlü) |
|---|---|---|---|---|
| A | STA ve majority | 8 | 4 | 0,388 |
| A | STA ve dwell_share | 12 | 6 | 0,238 |
| A | STA ve forward_share | 11 | 6 | 0,332 |
| B | STA ve majority | 10 | 8 | 0,815 |
| B | STA ve dwell_share | 6 | 6 | 1,000 |
| B | STA ve forward_share | 16 | 6 | 0,052 |

- **STA şans düzeyinden anlamlı ayrılmıyor:** A'da p = 0,132 (iki yönlü), 0,066 (tek yönlü); B'de 0,405 ve 0,203. Tek yönlü test de 0,05'in altına inmiyor.
- **STA hiçbir baseline'dan anlamlı farklı değil.** En küçük p = 0,052 (B'de `forward_share`), ama bu baseline'ın kendisi şans altında (11/36); aşağıdaki açıklamaya bakın. Yani "STA, basit yöntemlerden iyi" denemiyor.
- **`forward_share` B'deki p = 0,029 (şans altı) bir bulgu değil:** özellikte grup farkı yok, leave-one-out bir Developer'ı çıkarınca onu sistematik olarak diğer gruba atıyor (`docs/dec-108-baseline.md`). Bu p-değeri "ters ayırıyor" anlamına gelmez, "hiç sinyal yok" anlamına gelir. Aynı nedenle STA ile `forward_share` arasındaki p = 0,052 de STA lehine kanıt olarak okunmamalı.
- **Kaç doğru gerekirdi:** 36 kişide şanstan anlamlı ayrılmak için (p < 0,05) tek yönlü testte en az 24/36 (%66,7), iki yönlü testte en az 25/36 (%69,4) gerekir. STA A'da 23/36 ile bir Developer eksik kaldı. Bu tek kod için bir eşik sayısı; "bir Developer'lık fark" gürültü sınırında (DEC-104).
- **Çoklu karşılaştırma:** 8 binom ve 6 McNemar testi yapıldı, düzeltme uygulanmadı. Düzeltme yalnız p-değerlerini büyütür; hiçbir testte "STA anlamlı" çıkmadığı için sonucu değiştirmez.

## Yöntem

- Betik: `experiments/dec-109/significance.py` (`--test` ile kendini sınar, yalnız Python standart kütüphanesi: `math`, `csv`). Girdi: DEC-102 ve DEC-108'in kişi bazlı tahminleri (`pred_sta_drop.csv`, `pred_sta_snap100.csv`, `pred_baseline_drop.csv`, `pred_baseline_snap100.csv`; sütunlar `code, method, developer, group, predicted`), yerelde `experiments/dec-104/rec/out/` altında (git'e girmiyor).
- **Şans testi:** kesin (exact) iki terimli test, p = 0,5. Simetrik olduğu için iki yönlü p = 2 × küçük kuyruk. 0,5 şans düzeyi iki grubun tahmin edilirken rastgele seçilmesi demek; sınıflar dengeli değil (19 / 17), bu yüzden "hep experienced" demek de 19/36 (%52,8) verir ve tabloda `majority` olarak ayrıca duruyor.
- **McNemar:** iki yöntemin aynı Developer'larda doğru/yanlış sonuçları eşleştirilir; yalnız biri doğru olan Developer'lar (uyumsuz çiftler) bilgi taşır. Boş hipotezde bunlar 50/50 bölünür, yani uyumsuz çiftlere kesin binom testi. Sürekli düzeltme yok (kesin test).
- Doğrulama: betiğin içindeki `--test` değerleri `scipy.stats.binomtest` ile hesaplandı (scipy 1.17.1, yalnız bu kontrol için; betik scipy kullanmaz). McNemar'ın `(5, 0)` örneği için elle p = 0,0625.
- Komut:

```powershell
python experiments/dec-109/significance.py experiments/dec-104/rec/out
```

- **Permütasyon testi yapılmadı.** Issue "binom testi veya permütasyon testi" diyor; binom seçildi, çünkü yalnız tahminlerden hesaplanıyor. Permütasyon için etiketleri karıştırıp DEC-102'nin tüm leave-one-out'unu (STA, yaklaşık 10–15 dk, DEC-102'de ölçülmedi, tahmin) her karıştırmada tekrar çalıştırmak gerekir.

## Ölçümler

Kayıt: 22 Aralık 2026, Burcu Baran'ın isteğiyle agent çalıştırdı. Dell G15 5510, Intel Core i7-10870H, Windows 11 Home (10.0.26300), Python 3.14.0, scipy 1.17.1 (yalnız doğrulama), numpy 2.3.3 (kullanılmadı). Betik saniyeden kısa sürer. Ham değerler yukarıdaki iki tabloda; betik çıktısının aynısı.

Doğru sayıları (23, 19, 17, 18, 21, 11) DEC-102 ve DEC-108 sonuçlarıyla birebir aynı, yani betik aynı tahminleri okuyor.

## Sınırlamalar

- **Çok az kişi:** toplam 36, grup başına 19 ve 17. Bu örnek büyüklüğünde küçük ve orta farklar anlamlı çıkmaz; "fark yok" ile "fark var ama göremedik" ayrılamaz. Bu sonuç "STA işe yaramıyor" değil, "bu veriyle işe yaradığı gösterilemedi" demek.
- Tek kod (Code A); tek eşik (100 px), I-DT 3°, kalibrasyon kayması düzeltilmedi, QC'de işaretli 19 Developer dahil (DEC-104).
- A ve B ayrı raporlandı; hangisinin esas olduğu ekip kararı bekliyor. Sonuç varyanta duyarlı (örneğin `dwell_share` 17/36 → 21/36).
- Şans düzeyi 0,5 alındı; sınıf dengesizliği nedeniyle gerçek taban %52,8 (`majority`). İki ayrı satır olarak verildi.
- Leave-one-out tahminleri birbirinden bağımsız değil (her eğitim kümesi 34/35 ortak), oysa binom ve McNemar bağımsız gözlem varsayar. Bu yüzden p-değerleri biraz iyimser olabilir; permütasyon testi bunu giderirdi, yapılmadı.
- Makine: Windows, saniyelik deterministik hesap; sonuç makineye bağlı değil.

## Todo

- [ ] İstenirse permütasyon testi (etiketleri karıştırıp DEC-102 koşucusunu tekrar çalıştır); yaklaşık 10–15 dk × karıştırma sayısı.
- [ ] Ekip kararı: üst kenar (A mı B mi); sonuçlar tek varyanta indirilsin.
- [ ] Daha çok Developer ya da ikinci kod (Code B) ile aynı testi tekrar et; mevcut veriyle anlamlılığa ulaşılamıyor.
- [ ] DEC-110: aynı testi grid boyutu taramasındaki doğruluklara uygula (istenirse).

## SRS için cümle

> With 36 Developers (19 experienced, 17 novice), the leave-one-out accuracy of STA with string matching (63.9% and 58.3% for the two fixation-processing variants) was not significantly different from chance (exact binomial test, two-sided p = 0.132 and 0.405) nor from majority-class, fixation-time-share and forward-move-share baselines (exact McNemar test, p between 0.238 and 0.388 for the three baselines in the first variant, p between 0.052 and 1.000 in the second); the sample is too small to detect small or medium effects.
