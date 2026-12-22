# DEC-109: Doğruluk şanstan ve basit yöntemlerden anlamlı farklı mı?

Tarih: 22 Aralık 2026 (Mehmet, agent yardımıyla). Yöntemler ve veri: [DEC-108](dec-108-baseline.md).

## Sonuç

- **Şanstan anlamlı farklı değil.** Etiket karıştırma testinde en küçük p, STA A varyantında 0,055; B varyantında 0,802.
- **STA ile basit yöntemler arasında anlamlı fark yok** (McNemar p 0,180–0,481).
- **STA'nın A varyantındaki 24/36 sonucu sağlam değil.** Pencere en çok ±0,5 saniye kayınca 10 ile 24 arasında değişiyor. 24, denenen 21 konumun en yükseği; ortanca 19/36.

## Yöntem

| Test | Soru | Ayrıntı |
|---|---|---|
| Permütasyon (ana test) | Etiketler rastgele olsaydı bu kadar doğru çıkar mıydı? | 2000 karıştırma, grup sayıları sabit, bütün leave-one-out her seferinde baştan. Tohum 109 |
| Binom, tek yönlü | Yazı-tura (%50) ya da hep büyük grubu söyleme (19/36) bu kadar doğru verir miydi? | Kesin hesap |
| McNemar, iki yönlü | STA ve basit yöntem farklı kişileri mi doğru biliyor? | Kesin hesap, yalnız birinin bildiği kişiler |

Kararsız sonuç yanlış sayıldı. Permütasyon ana test, çünkü leave-one-out'ta şans düzeyi tam %50 değil: karıştırılmış etiketlerde ortalama 17,6–17,9 doğru çıktı (%49–50).

Zaman duyarlılığı testi baştan planlanmadı. DEC-102 ile fark görülünce eklendi. Nedeni: kodun ekrana geldiği an yalnız kesrine kadar biliniyor; DEC-104 penceresi ile yazarların olay zamanları arasında Participant01'de yaklaşık 0,4 saniye fark var.

```
python experiments/dec-109/significance.py experiments/dec-108/rec/out/fixations.csv
python experiments/dec-109/sensitivity.py
```

## Ölçümler

Apple M4 Max, macOS 27.3, Python 3.12, numpy 1.26.4 (testler yalnız standart kütüphane). Permütasyon yaklaşık 2 dakika sürdü.

| Varyant | Yöntem | Doğru | Karıştırma ortalaması | p permütasyon | p, %50'ye karşı | p, büyük gruba karşı |
|---|---|---|---|---|---|---|
| A: atıldı | STA | 24/36 | 17,6 | 0,055 | 0,033 | 0,065 |
| A: atıldı | dwell | 19/36 | 17,7 | 0,482 | 0,434 | 0,567 |
| A: atıldı | forward | 18/36 | 17,7 | 0,703 | 0,566 | 0,692 |
| B: üst satıra | STA | 15/36 | 17,9 | 0,802 | 0,879 | 0,934 |
| B: üst satıra | dwell | 21/36 | 17,7 | 0,279 | 0,203 | 0,309 |
| B: üst satıra | forward | 11/36 | 17,8 | 0,869 | 0,994 | 0,998 |

A varyantındaki 0,033 tek başına kullanılmamalı: altı sonuçtan biri, çoklu test düzeltmesi yapılmadı ve pencere kayınca kayboluyor.

| McNemar | Yalnız STA doğru | Yalnız diğeri doğru | p |
|---|---|---|---|
| A: STA ve dwell | 12 | 7 | 0,359 |
| A: STA ve forward | 10 | 4 | 0,180 |
| B: STA ve dwell | 4 | 10 | 0,180 |
| B: STA ve forward | 11 | 7 | 0,481 |

### Pencere kayınca doğru sayısı (36 kişide)

| Kayma (s) | A dropped, STA | A dropped, dwell | A dropped, forward | B top row, STA | B top row, dwell | B top row, forward |
|---|---|---|---|---|---|---|
| -0,50 | 22 | 19 | 21 | 27 | 21 | 19 |
| -0,45 | 18 | 19 | 21 | 15 | 21 | 18 |
| -0,40 | 20 | 19 | 19 | 19 | 21 | 19 |
| -0,35 | 21 | 19 | 19 | 17 | 21 | 15 |
| -0,30 | 12 | 19 | 19 | 16 | 22 | 17 |
| -0,25 | 20 | 19 | 19 | 22 | 22 | 14 |
| -0,20 | 18 | 19 | 19 | 25 | 22 | 8 |
| -0,15 | 21 | 19 | 19 | 19 | 22 | 14 |
| -0,10 | 10 | 19 | 18 | 18 | 21 | 13 |
| -0,05 | 20 | 19 | 19 | 15 | 21 | 16 |
| +0,00 | 24 | 19 | 18 | 15 | 21 | 11 |
| +0,05 | 18 | 19 | 18 | 16 | 21 | 6 |
| +0,10 | 19 | 19 | 18 | 19 | 21 | 17 |
| +0,15 | 18 | 19 | 18 | 23 | 21 | 8 |
| +0,20 | 18 | 19 | 18 | 18 | 21 | 14 |
| +0,25 | 18 | 19 | 17 | 22 | 21 | 14 |
| +0,30 | 21 | 20 | 18 | 22 | 21 | 16 |
| +0,35 | 18 | 19 | 17 | 19 | 21 | 11 |
| +0,40 | 20 | 19 | 16 | 16 | 20 | 4 |
| +0,45 | 20 | 19 | 17 | 19 | 21 | 16 |
| +0,50 | 19 | 19 | 17 | 18 | 20 | 4 |

| | STA | dwell | forward |
|---|---|---|---|
| A: en düşük / ortanca / en yüksek | 10 / 19 / 24 | 19 / 19 / 20 | 16 / 18 / 21 |
| B: en düşük / ortanca / en yüksek | 15 / 19 / 27 | 20 / 21 / 22 | 4 / 14 / 19 |

## Sınırlamalar

- 36 kişi az: gerçek ama küçük bir farkı bu testler büyük olasılıkla göremez. "Fark yok" değil, "fark gösterilemedi" denmeli.
- Tek kod, göz izleyici verisi. Webcam sonucu değil.
- Kaydırmalar aynı kişilerin verisi; bağımsız tekrar sayılmaz.
- Makineye bağlı değil: tohum sabit.

## Todo

- [ ] Code B (InsertSort) ile aynı testler.
- [ ] Makalede ana karşılaştırmayı ve pencere kuralını sonuçlara bakmadan sabitle.

## SRS için cümle

> Accuracy is compared with chance by a label permutation test that repeats the full leave-one-out run, and with simple methods by an exact McNemar test. The test is repeated with slightly shifted time windows to check that the result is stable.
