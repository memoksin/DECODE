# DEC-109 eki: etiket karıştırma ve zaman kaydırma testleri

Tarih: 22 Aralık 2026 (Mehmet, agent yardımıyla). Burcu'nun [DEC-108](dec-108-baseline.md) ve [DEC-109](dec-109-significance.md) sonuçlarına ek. Yöntemler ve veri aynı; burada yalnız orada yapılmayan iki test var.

## Sonuç

- **Permütasyon testi aynı cevabı veriyor:** hiçbir yöntem şanstan anlamlı iyi değil (STA p = 0,055 ve 0,802).
- **STA sonucu kararsız.** Kod penceresi en çok ±0,5 saniye kayınca STA'nın doğru sayısı 10 ile 27 arasında değişiyor; iki varyantta da ortanca 19/36. AOI başına süre aynı kaydırmalarda 17–21 arasında kalıyor.
- Bu yüzden tek bir STA doğruluğu (23/36 ya da 24/36) tek başına bulgu gibi sunulmamalı.

## Yöntem

- **Permütasyon:** grup etiketleri karıştırılır (grup sayıları sabit), bütün leave-one-out baştan çalışır. 2000 karıştırma, tohum 109. Tahminlerin bağımsız olduğunu varsaymaz (DEC-109 Sınırlamalar'daki eksik).
- **Zaman kaydırma:** bütün pencereler birlikte −0,5 ile +0,5 saniye arasında, 0,05 saniye adımla kayar. Baştan planlanmadı; bizim STA sonucumuz DEC-102'den farklı çıkınca eklendi. Neden makul: kodun ekrana geldiği an kesin bilinmiyor, Participant01'de DEC-104 penceresi ile yazarların olay zamanı arasında yaklaşık 0,4 saniye fark var.
- **Hızlı STA** (`fast_sta.py`): DEC-63'teki adımların aynısı. Gerçek veride 18 eğitim grubunda STA-DS (commit `8c3939e`) ile aynı yolu verdi. DEC-102'nin özgün koşucusu da aynı fixation'larla aynı sonucu verdi (24/36 ve 15/36).
- **Veri indirme** (`fetch_windows.py`): OSF `4hjbd` kayıtlarının yalnız gereken kısmı, yaklaşık 220 MB (tam dosyalar yaklaşık 13 GB).

```
python experiments/dec-109/fetch_windows.py
python experiments/dec-104/batch_fixations.py --rec experiments/dec-109/rec --out experiments/dec-109/rec/out
python experiments/dec-109/permutation.py experiments/dec-109/rec/out/fixations.csv
python experiments/dec-109/sensitivity.py
```

## Ölçümler

Apple M4 Max, macOS 27.3, Python 3.12, numpy 1.26.4. 36 Developer, 7799 fixation. `drop`: üstteki fixation'lar atıldı; `snap100`: üst satıra sayıldı.

| Varyant | Yöntem | Doğru | Karıştırma ortalaması | p | DEC-102 / DEC-108 (Windows) |
|---|---|---|---|---|---|
| drop | STA | 24/36 | 17,6 | 0,055 | 23/36 |
| drop | dwell_share | 17/36 | 17,7 | 0,679 | 17/36 |
| drop | forward_share | 18/36 | 17,7 | 0,703 | 18/36 |
| snap100 | STA | 15/36 | 17,9 | 0,802 | 21/36 |
| snap100 | dwell_share | 20/36 | 17,7 | 0,395 | 21/36 |
| snap100 | forward_share | 11/36 | 17,8 | 0,869 | 11/36 |

**İki çalıştırmanın farkı.** Windows'ta 7790, burada 7799 fixation var; nedeni bulunmadı. Basit yöntemler en çok 1 kişi, STA ise `snap100`'de 6 kişi değişti.

### Pencere kayınca doğru sayısı (36 kişide)

| Kayma (s) | drop, sta | drop, dwell_share | drop, forward_share | snap100, sta | snap100, dwell_share | snap100, forward_share |
|---|---|---|---|---|---|---|
| -0,50 | 22 | 18 | 21 | 27 | 20 | 19 |
| -0,45 | 18 | 18 | 21 | 15 | 20 | 18 |
| -0,40 | 20 | 18 | 19 | 19 | 20 | 19 |
| -0,35 | 21 | 17 | 19 | 17 | 20 | 15 |
| -0,30 | 12 | 17 | 19 | 16 | 21 | 17 |
| -0,25 | 20 | 17 | 19 | 22 | 21 | 14 |
| -0,20 | 18 | 17 | 19 | 25 | 21 | 8 |
| -0,15 | 21 | 17 | 19 | 19 | 21 | 14 |
| -0,10 | 10 | 17 | 18 | 18 | 21 | 13 |
| -0,05 | 20 | 17 | 19 | 15 | 21 | 16 |
| +0,00 | 24 | 17 | 18 | 15 | 20 | 11 |
| +0,05 | 18 | 17 | 18 | 16 | 20 | 6 |
| +0,10 | 19 | 17 | 18 | 19 | 20 | 17 |
| +0,15 | 18 | 17 | 18 | 23 | 20 | 8 |
| +0,20 | 18 | 17 | 18 | 18 | 20 | 14 |
| +0,25 | 18 | 17 | 17 | 22 | 20 | 14 |
| +0,30 | 21 | 17 | 18 | 22 | 21 | 16 |
| +0,35 | 18 | 17 | 17 | 19 | 21 | 11 |
| +0,40 | 20 | 17 | 16 | 16 | 21 | 4 |
| +0,45 | 20 | 17 | 17 | 19 | 21 | 16 |
| +0,50 | 19 | 17 | 17 | 18 | 21 | 4 |

| En düşük / ortanca / en yüksek | STA | dwell_share | forward_share |
|---|---|---|---|
| drop | 10 / 19 / 24 | 17 / 17 / 18 | 16 / 18 / 21 |
| snap100 | 15 / 19 / 27 | 20 / 21 / 21 | 4 / 14 / 19 |

### STA-DS'te makaleden farklı bir davranış

Makaleye göre herkesçe paylaşılmayan bir ziyaret, ancak paylaşılanların en azı kadar fixation ve süre almışsa kalır [1]. STA-DS "önemli" işaretini kişi sayısının tutulduğu alana yazıp `== True` ile kontrol ediyor. Python'da `1 == True` olduğu için yalnız bir kişinin yaptığı ziyaret hep kalıyor. Bu kural kapatılınca 23/36 ve 18/36 çıktı (tek seferlik deneme, betiği repoda yok). `fast_sta.py` araçla aynı kalmak için davranışı koruyor. Şükrü Hoca'ya sorulmalı.

## Sınırlamalar

- Tek kod, 36 kişi. Küçük bir farkı bu testler büyük olasılıkla göremez: "fark yok" değil, "fark gösterilemedi".
- Kaydırmalar aynı kişilerin verisi; bağımsız tekrar sayılmaz.
- Göz izleyici verisi, webcam sonucu değil.
- Rastgelelik yalnız karıştırmada, tohum sabit. İki makine arasındaki fixation farkı açıklanmadı.

## Todo

- [ ] İki makinenin `fixations.csv` dosyalarını karşılaştır.
- [ ] STA neden küçük zaman farklarına bu kadar duyarlı?
- [ ] `== True` davranışını Şükrü Hoca'ya sor.

## SRS için cümle

> Accuracy is compared with chance by a label permutation test that repeats the full leave-one-out run, and the run is repeated with slightly shifted time windows to check that the result is stable.

## Kaynaklar

1. Eraslan, S., Yesilada, Y., & Harper, S. (2017). Less users more confidence: How AOIs don't affect scanpath trend analysis. *Journal of Eye Movement Research, 10*(4). https://doi.org/10.16910/jemr.10.4.6
2. Peitek, N., et al. (2022). *Raw data* [Data set]. OSF. https://osf.io/4hjbd
3. Myers, G. (1999). A fast bit-vector algorithm for approximate string matching based on dynamic programming. *Journal of the ACM, 46*(3), 395–415. https://doi.org/10.1145/316542.316550
4. Hyyrö, H. (2003). A bit-vector algorithm for computing Levenshtein and Damerau edit distances. *Nordic Journal of Computing, 10*(1), 29–39.

## Code B (InsertSort), 23 Aralık 2026

34 Developer (18 experienced, 16 novice; P61 indirilemedi), 7746 fixation. Kayıt: Burcu Baran'ın isteğiyle agent çalıştırdı; Dell G15 5510, Windows 11, Python 3.14.0; süre ölçülmedi. İki betiğe `--code B` seçeneği eklendi, varsayılan yine Code A.

**Permütasyon (2000 karıştırma):**

| Varyant | Yöntem | Doğru | Karıştırma ortalaması | p |
|---|---|---|---|---|
| drop | STA | 15/34 | 14,7 | 0,522 |
| drop | dwell_share | 11/34 | 16,8 | 0,904 |
| drop | forward_share | 20/34 | 16,9 | 0,328 |
| snap100 | STA | 10/34 | 14,5 | 0,869 |
| snap100 | dwell_share | 6/34 | 16,8 | 0,979 |
| snap100 | forward_share | 19/34 | 17,1 | 0,392 |

**Zaman kaydırma (−0,5 ile +0,5 s, 0,05 s adım), doğru sayısı 34 üzerinden:**

| Varyant | Yöntem | En düşük | Ortanca | En yüksek |
|---|---|---|---|---|
| drop | STA | 10 | 15 | 18 |
| drop | dwell_share | 8 | 11 | 12 |
| drop | forward_share | 19 | 22 | 23 |
| snap100 | STA | 8 | 13 | 20 |
| snap100 | dwell_share | 5 | 6 | 7 |
| snap100 | forward_share | 17 | 20 | 21 |

- Permütasyon DEC-102 ile aynı cevabı veriyor: hiçbir yöntem şanstan anlamlı iyi değil.
- STA Code B'de de kaydırmaya duyarlı (8–20). Code A'daki kararsızlık tek koda özgü değil.
- Karıştırma ortalaması STA'da yaklaşık 14,5; yani bu düzenekte bilgi yokken beklenen doğru sayısı 17'nin altında.
- Kaydırmasız satırdaki STA sonuçları (15 ve 10) STA-DS ile alınan DEC-102 sonuçlarıyla aynı.

```
python experiments/dec-109/permutation.py experiments/dec-104/rec/out/codeb/fixations.csv --code B
python experiments/dec-109/sensitivity.py --rec experiments/dec-104/rec --code B
```

