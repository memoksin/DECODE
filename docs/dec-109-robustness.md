# DEC-109 eki: etiket karıştırma ve zaman kaydırma testleri

Tarih: 22 Aralık 2026 (Mehmet, agent yardımıyla); STA sonuçları 26 Aralık 2026'da yenilendi (Burcu, agent yardımıyla). [DEC-108](dec-108-baseline.md) ve [DEC-109](dec-109-significance.md) sonuçlarına ek.

## Sonuç

### Code A (26 Aralık 2026)

`permutation.py` artık W4A kodunun uyarlamasını seçilen toleransla ve birleştirilmemiş girdiyle çalıştırıyor. 36 Developer, 2000 karıştırma.

| Varyant | Yöntem | Doğru | Karıştırma ortalaması | p |
|---|---|---|---|---|
| drop | STA | 18/36 | 17,6 | 0,529 |
| drop | dwell_share | 17/36 | 17,7 | 0,679 |
| drop | forward_share | 18/36 | 17,7 | 0,703 |
| snap100 | STA | 16/36 | 17,5 | 0,705 |
| snap100 | dwell_share | 20/36 | 17,7 | 0,395 |
| snap100 | forward_share | 11/36 | 17,8 | 0,869 |

Zaman kaydırma (−0,5 ile +0,5 s, 0,05 s adım), STA doğru sayısı:

| Varyant | En düşük | Ortanca | En yüksek | Kaydırmasız |
|---|---|---|---|---|
| drop | 14 | 20 | 23 | 18 |
| snap100 | 12 | 16 | 24 | 16 |

- Code A'da hiçbir yöntem iki varyantta da şanstan ayrılmıyor (en küçük p = 0,395). Tablo güncel 7799 fixation girdisiyle 27 Aralık 2026'da yenilendi; eski 7790 girdisindeki STA sonucu (25/36, p = 0,036) artık geçerli değil.
- Kayıt: kaydırma 26 Aralık 2026; permütasyon 27 Aralık 2026, Burcu Baran'ın isteğiyle agent. Dell G15 5510, Intel Core i7-10870H, Windows 11 Home, Python 3.14.0; süre ölçülmedi. Girdi SHA-256 başı `9b84bf463c46` (CRLF → LF sonrası). Ham çıktı yerelde: `experiments/dec-104/rec/out/w4a/permutation_A.txt`, `sensitivity_A.txt`.
- Code B sonuçları aşağıda ("Code B (InsertSort), STA ile").

### Code B (InsertSort), STA ile (26 Aralık 2026)

34 Developer, 2000 karıştırma, `sta_tolerance.py`.

| Varyant | Yöntem | Doğru | Karıştırma ortalaması | p |
|---|---|---|---|---|
| drop | STA | 15/34 (2 kararsız) | 16,3 | 0,699 |
| drop | dwell_share | 11/34 | 16,8 | 0,904 |
| drop | forward_share | 20/34 | 16,9 | 0,328 |
| snap100 | STA | 18/34 | 16,3 | 0,376 |
| snap100 | dwell_share | 6/34 | 16,8 | 0,979 |
| snap100 | forward_share | 19/34 | 17,1 | 0,392 |

Zaman kaydırma (−0,5 ile +0,5 s, 0,05 s adım), STA doğru sayısı:

| Varyant | En düşük | Ortanca | En yüksek | Kaydırmasız |
|---|---|---|---|---|
| drop | 9 | 16 | 20 | 15 |
| snap100 | 10 | 17 | 21 | 18 |

- Code B'de de STA iki varyantta şanstan ayrılmıyor ve zamanlamaya duyarlı.
- Baseline'ların değerleri 23 Aralık koşusuyla aynı (aşağıda).
- Kayıt: 26 Aralık 2026, Burcu Baran'ın isteğiyle agent; Dell G15 5510, Intel Core i7-10870H, Windows 11 Home. Kaydırma (Python 3.12 + numpy 1.26.4) yaklaşık 4 dakika, permütasyon (Python 3.14.0, 16 işlem) yaklaşık 24 dakika; süreler makineye bağlı. Ham çıktı yerelde: `experiments/dec-104/rec/out/w4a/permutation_B.txt`, `sensitivity_B.txt`.

## Yöntem

- **Permütasyon:** grup etiketleri karıştırılır (grup sayıları sabit), bütün leave-one-out baştan çalışır. 2000 karıştırma, tohum 109. Tahminlerin bağımsız olduğunu varsaymaz (DEC-109 Sınırlamalar'daki eksik).
- **Zaman kaydırma:** bütün pencereler birlikte −0,5 ile +0,5 saniye arasında, 0,05 saniye adımla kayar. Neden: kodun ekrana geldiği an kesin bilinmiyor, Participant01'de DEC-104 penceresi ile yazarların olay zamanı arasında yaklaşık 0,4 saniye fark var.
- **Hızlı benzerlik** (`fast_sta.py`): bit-paralel Levenshtein [3][4]; `sta_w4a.similarity` ile aynı değeri verir.
- **Veri indirme** (`fetch_windows.py`): OSF `4hjbd` kayıtlarının yalnız gereken kısmı, yaklaşık 220 MB (tam dosyalar yaklaşık 13 GB).

```
python experiments/dec-109/fetch_windows.py
python src/dataset/batch_fixations.py --rec experiments/dec-109/rec --out experiments/dec-109/rec/out
python experiments/dec-109/permutation.py experiments/dec-109/rec/out/fixations.csv
python experiments/dec-109/sensitivity.py
```

## Ölçümler

### Code B (InsertSort), yalnız baseline'lar (23 Aralık 2026)

34 Developer (18 experienced, 16 novice; P61 indirilemedi), 7746 fixation. Dell G15 5510, Windows 11, Python 3.14.0; süre ölçülmedi. Baseline'lar STA kullanmaz.

| Varyant | Yöntem | Doğru | p (permütasyon) | Kaydırmada en düşük / ortanca / en yüksek |
|---|---|---|---|---|
| drop | dwell_share | 11/34 | 0,904 | 8 / 11 / 12 |
| drop | forward_share | 20/34 | 0,328 | 19 / 22 / 23 |
| snap100 | dwell_share | 6/34 | 0,979 | 5 / 6 / 7 |
| snap100 | forward_share | 19/34 | 0,392 | 17 / 20 / 21 |

```
python experiments/dec-109/permutation.py experiments/dec-104/rec/out/codeb/fixations.csv --code B
python experiments/dec-109/sensitivity.py --rec experiments/dec-104/rec --code B
```

### Tek kişinin ziyareti elenmiyor

Makaleye göre herkesçe paylaşılmayan bir ziyaret, ancak paylaşılanların en azı kadar fixation ve süre almışsa kalır [1]. W4A kodunda (ve uyarlamamızda) yalnız bir kişinin yaptığı ziyaret hep kalıyor: kişi sayısının tutulduğu alan "önemli" işareti olarak okunuyor ve Python'da `1 == True`. `sta_tolerance.py` özgün kodla aynı kalmak için davranışı koruyor. Şükrü Hoca'ya sorulmalı.

## Sınırlamalar

- STA testleri iki kodda, 36 ve 34 kişi. Küçük bir farkı bu testler büyük olasılıkla göremez: "fark yok" değil, "fark gösterilemedi".
- Kaydırmalar aynı kişilerin verisi; bağımsız tekrar sayılmaz.
- Göz izleyici verisi, webcam sonucu değil.
- Rastgelelik yalnız karıştırmada, tohum sabit.

## Todo

- [x] Code B permütasyon ve zaman kaydırma testleri (26 Aralık 2026).
- [x] Code A permütasyonu güncel 7799 girdisiyle yeniden çalıştırıldı (27 Aralık 2026).
- [x] 25/36 ile 18/36 farkının nedeni: eski fixation girdisi (DEC-102).
- [ ] STA neden küçük zaman farklarına bu kadar duyarlı?
- [ ] `== True` davranışını Şükrü Hoca'ya sor.

## SRS için cümle

> Accuracy is compared with chance by a label permutation test that repeats the full leave-one-out run, and the run is repeated with slightly shifted time windows to check that the result is stable.

## Kaynaklar

1. Eraslan, S., Yesilada, Y., & Harper, S. (2017). Less users more confidence: How AOIs don't affect scanpath trend analysis. *Journal of Eye Movement Research, 10*(4). https://doi.org/10.16910/jemr.10.4.6
2. Peitek, N., et al. (2022). *Raw data* [Data set]. OSF. https://osf.io/4hjbd
3. Myers, G. (1999). A fast bit-vector algorithm for approximate string matching based on dynamic programming. *Journal of the ACM, 46*(3), 395–415. https://doi.org/10.1145/316542.316550
4. Hyyrö, H. (2003). A bit-vector algorithm for computing Levenshtein and Damerau edit distances. *Nordic Journal of Computing, 10*(1), 29–39.
