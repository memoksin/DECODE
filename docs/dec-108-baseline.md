# DEC-108: STA, STA'sız basit yöntemlerden iyi mi?

Tarih: 22 Aralık 2026 (Mehmet, agent yardımıyla). İş Burcu'dan alındı; kod ve sonuçlar DEC-102 ve DEC-104 üstüne kurulu.

## Sonuç

- **Hayır, bu veriyle gösterilemiyor.** Hiçbir yöntem 36 Developer'ı şanstan anlamlı biçimde iyi ayırmıyor; STA ile basit yöntemler arasında anlamlı fark yok (testler: [DEC-109](dec-109-istatistik.md)).
- **STA sonucu kararsız.** Kod penceresinin başlangıcı 0,1 saniye kayınca doğru sayısı 24'ten 10'a inebiliyor. AOI başına süre yöntemi aynı kaydırmalarda 19–22 arasında kalıyor (DEC-109).
- Bu yüzden DEC-102'deki 23/36 ve 21/36 tek başına bir bulgu gibi sunulmamalı.

## Yöntem

Veri, fixation (I-DT 3°, 100 ms), 3×3 grid, art arda aynı AOI'yi birleştirme ve leave-one-out düzeni DEC-102 ile aynı: Code A (LengthOfLast), 19 experienced, 17 novice. P09'un göz verisi yok.

İki basit yöntem, sonuçlara bakılmadan önce seçildi. Ayarlanacak parametreleri yok:

| Yöntem | Ne ölçer | Karar |
|---|---|---|
| `dwell` | Her AOI'de geçen sürenin payı (9 sayı). Sırayı yok sayar | Ortalama profili daha yakın olan grup (mutlak farkların toplamı) |
| `forward` | AOI geçişlerinin yüzde kaçı okuma yönünde (A → I) | Ortalaması daha yakın olan grup |

Test edilen kişi her seferinde iki grubun ortalamasından ya da trending path'inden çıkarılır. Beraberlik `undecided` sayılır ve yanlış kabul edilir.

STA, `experiments/dec-108/fast_sta.py` ile hesaplandı: DEC-63'teki adımların hızlı yazımı. Gerçek veride 18 eğitim grubunun hepsinde STA-DS (commit `8c3939e`) ile aynı trending path'i verdi. DEC-102'nin özgün koşucusu (`leave_one_out.py`) da aynı fixation'larla aynı STA sonucunu verdi: A 24/36, B 15/36.

Komutlar:

```
python experiments/dec-108/fetch_windows.py
python experiments/dec-104/batch_fixations.py --rec experiments/dec-108/rec --out experiments/dec-108/rec/out
python experiments/dec-108/baseline.py experiments/dec-108/rec/out/fixations.csv
```

`fetch_windows.py`, OSF `4hjbd` kayıtlarının yalnız gereken kısmını indirir: toplam yaklaşık 220 MB (tam dosyalar yaklaşık 13 GB).

## Ölçümler

Apple M4 Max, macOS 27.3, Python 3.12, numpy 1.26.4. 36 Developer, 7799 fixation.

| Görselin üstündeki fixation'lar | Yöntem | Experienced | Novice | Toplam | Dengeli doğruluk | Kararsız |
|---|---|---|---|---|---|---|
| A: atıldı | STA | 17/19 | 7/17 | 24/36 (%66,7) | %65,3 | 0 |
| A: atıldı | dwell | 10/19 | 9/17 | 19/36 (%52,8) | %52,8 | 0 |
| A: atıldı | forward | 9/19 | 9/17 | 18/36 (%50,0) | %50,2 | 0 |
| B: üst satıra sayıldı | STA | 11/19 | 4/17 | 15/36 (%41,7) | %40,7 | 0 |
| B: üst satıra sayıldı | dwell | 10/19 | 11/17 | 21/36 (%58,3) | %58,7 | 0 |
| B: üst satıra sayıldı | forward | 4/19 | 7/17 | 11/36 (%30,6) | %31,1 | 0 |

**DEC-102 ile fark.** Burcu'nun çalıştırmasında (21 Aralık, Windows, numpy 2.3.3) 7790 fixation ve STA için A 23/36, B 21/36 vardı. Burada 7799 fixation, A 24/36, B 15/36. Birleştirilmiş A dizilerinin uzunluğu aynı (1819 ve 1316). 9 fixation'lık farkın nedeni bulunmadı. Sonucun bu kadar küçük bir farkla değişmesi, STA'nın kararsızlığıyla uyumlu.

**P24, P42 ve P60 çıkarılınca** (göz verisi güvenilmez görünen üç novice, DEC-104; 33 kişi):

| | STA | dwell | forward |
|---|---|---|---|
| A: atıldı | 18/33 | 14/33 | 15/33 |
| B: üst satıra sayıldı | 8/33 | 16/33 | 7/33 |

**STA-DS'te bulunan davranış.** Araç, "önemli" işaretini kişi sayısının tutulduğu alana yazıyor ve `== True` ile kontrol ediyor. Python'da `1 == True` olduğu için, yalnız bir kişinin yaptığı ziyaret de hep önemli sayılıyor. Makaledeki kural bu değil gibi görünüyor; Şükrü Hoca'ya sorulmalı. Bu kural kapatılınca A 23/36, B 18/36 (tek seferlik deneme, betiği repoda yok). Sonucu kurtarmıyor. `fast_sta.py` araçla aynı kalmak için davranışı koruyor.

## Sınırlamalar

- Tek kod, 36 kişi; bir kişi yaklaşık 2,8 puan.
- Göz izleyici verisi. Webcam ile kod okuma burada denenmedi.
- Fixation yöntemi, grid ve 100 px kuralı DEC-104'ten alındı; başka ayar denenmedi.
- Makineye bağlı olmamalı: rastgelelik yok. Windows'taki fixation sayısı farkı açıklanmadı.

## Todo

- [ ] STA neden küçük zaman farklarına bu kadar duyarlı? (ör. ziyaretleri süreye göre numaralama)
- [ ] STA-DS'teki `== True` davranışını Şükrü Hoca'ya sor.
- [ ] Code B (InsertSort) ile tekrar.

## SRS için cümle

> STA is compared with two simple methods that use the same fixations and the same leave-one-out split: the share of viewing time per grid cell and the share of forward moves in reading order.

## Kaynaklar

1. Eraslan, S. (2025). *STA: Scanpath trend analysis* [Computer software]. GitHub. https://github.com/SukruEraslan/sta (commit 8c3939e, 21 Oct 2025)
2. Peitek, N., et al. (2022). *Raw data* [Data set]. OSF. https://osf.io/4hjbd
3. Myers, G. (1999). A fast bit-vector algorithm for approximate string matching based on dynamic programming. *Journal of the ACM, 46*(3), 395–415. https://doi.org/10.1145/316542.316550
4. Hyyrö, H. (2003). *A bit-vector algorithm for computing Levenshtein and Damerau edit distances*. Nordic Journal of Computing, 10(1), 29–39.
