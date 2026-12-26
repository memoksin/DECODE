# DEC-109 eki: etiket karıştırma ve zaman kaydırma testleri

Tarih: 22 Aralık 2026 (Mehmet, agent yardımıyla); STA sonuçları 26 Aralık 2026'da yenilendi (Burcu, agent yardımıyla). [DEC-108](dec-108-baseline.md) ve [DEC-109](dec-109-significance.md) sonuçlarına ek.

## Sonuç

### Code A (26 Aralık 2026)

`permutation.py` artık W4A kodunun uyarlamasını seçilen toleransla ve birleştirilmemiş girdiyle çalıştırıyor. 36 Developer, 2000 karıştırma.

| Varyant | Yöntem | Doğru | Karıştırma ortalaması | p |
|---|---|---|---|---|
| drop | STA | 25/36 | 17,6 | 0,036 |
| drop | dwell_share | 17/36 | 17,7 | 0,681 |
| drop | forward_share | 18/36 | 17,7 | 0,703 |
| snap100 | STA | 17/36 | 17,5 | 0,603 |
| snap100 | dwell_share | 21/36 | 17,7 | 0,287 |
| snap100 | forward_share | 11/36 | 17,8 | 0,869 |

Zaman kaydırma (−0,5 ile +0,5 s, 0,05 s adım), STA doğru sayısı:

| Varyant | En düşük | Ortanca | En yüksek | Kaydırmasız |
|---|---|---|---|---|
| drop | 14 | 20 | 23 | 18 |
| snap100 | 12 | 16 | 24 | 16 |

- **25/36 kararlı bir sonuç değil.** Kaydırma testinde kaydırmasız satır 18/36 veriyor; ana koşu (25/36, snap100'de 17/36) ile fark incelenmedi. Kaydırma betiği fixation'ları ham örneklerden yeniden çıkarıyor.
- Kayıt: 26 Aralık 2026; Dell G15 5510, Windows 11 Home, Python 3.14.0; süre ölçülmedi. Ham çıktı yerelde: `experiments/dec-104/rec/out/w4a/permutation_A.txt`, `sensitivity_A.txt`.
- Code B'de STA testleri bu kodla çalıştırılmadı.

## Yöntem

- **Permütasyon:** grup etiketleri karıştırılır (grup sayıları sabit), bütün leave-one-out baştan çalışır. 2000 karıştırma, tohum 109. Tahminlerin bağımsız olduğunu varsaymaz (DEC-109 Sınırlamalar'daki eksik).
- **Zaman kaydırma:** bütün pencereler birlikte −0,5 ile +0,5 saniye arasında, 0,05 saniye adımla kayar. Neden: kodun ekrana geldiği an kesin bilinmiyor, Participant01'de DEC-104 penceresi ile yazarların olay zamanı arasında yaklaşık 0,4 saniye fark var.
- **Hızlı benzerlik** (`fast_sta.py`): bit-paralel Levenshtein [3][4]; `sta_w4a.similarity` ile aynı değeri verir.
- **Veri indirme** (`fetch_windows.py`): OSF `4hjbd` kayıtlarının yalnız gereken kısmı, yaklaşık 220 MB (tam dosyalar yaklaşık 13 GB).

```
python experiments/dec-109/fetch_windows.py
python experiments/dec-104/batch_fixations.py --rec experiments/dec-109/rec --out experiments/dec-109/rec/out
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

Makaleye göre herkesçe paylaşılmayan bir ziyaret, ancak paylaşılanların en azı kadar fixation ve süre almışsa kalır [1]. W4A kodunda (ve uyarlamamızda) yalnız bir kişinin yaptığı ziyaret hep kalıyor: kişi sayısının tutulduğu alan "önemli" işareti olarak okunuyor ve Python'da `1 == True`. `sta_w4a.py` özgün kodla aynı kalmak için davranışı koruyor. Şükrü Hoca'ya sorulmalı.

## Sınırlamalar

- STA testleri tek kodda, 36 kişi. Küçük bir farkı bu testler büyük olasılıkla göremez: "fark yok" değil, "fark gösterilemedi".
- Kaydırmalar aynı kişilerin verisi; bağımsız tekrar sayılmaz.
- Göz izleyici verisi, webcam sonucu değil.
- Rastgelelik yalnız karıştırmada, tohum sabit.

## Todo

- [ ] W4A koduyla Code B permütasyon ve zaman kaydırma testleri.
- [ ] W4A ana koşusu (25/36) ile kaydırmasız satır (18/36) farkının nedeni.
- [ ] STA neden küçük zaman farklarına bu kadar duyarlı?
- [ ] `== True` davranışını Şükrü Hoca'ya sor.

## SRS için cümle

> Accuracy is compared with chance by a label permutation test that repeats the full leave-one-out run, and the run is repeated with slightly shifted time windows to check that the result is stable.

## Kaynaklar

1. Eraslan, S., Yesilada, Y., & Harper, S. (2017). Less users more confidence: How AOIs don't affect scanpath trend analysis. *Journal of Eye Movement Research, 10*(4). https://doi.org/10.16910/jemr.10.4.6
2. Peitek, N., et al. (2022). *Raw data* [Data set]. OSF. https://osf.io/4hjbd
3. Myers, G. (1999). A fast bit-vector algorithm for approximate string matching based on dynamic programming. *Journal of the ACM, 46*(3), 395–415. https://doi.org/10.1145/316542.316550
4. Hyyrö, H. (2003). A bit-vector algorithm for computing Levenshtein and Damerau edit distances. *Nordic Journal of Computing, 10*(1), 29–39.
