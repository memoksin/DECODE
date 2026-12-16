# DEC-68: Yeni bir bakış dizisi hangi modele yakın (string matching)

Durum: **taslak** (16 Aralık 2026, Burcu, agent yardımıyla). Script hazır; yalnız uydurma veriyle denendi.

> **Uyarı:** bu iş yalnız **uydurma (sentetik) veriyle** denendi. Fixation çıkarma işi bittikten sonra gerçek veriyle tekrar denenmeli; buradaki sonuçlar bulgu olarak kullanılmaz.

## Sonuç

- `experiments/dec-68/compare.py` bir Developer'ın AOI dizisini novice ve experienced trending path ile karşılaştırır ve daha yakın olanı söyler: `novice`, `experienced` veya eşitse `undecided`.
- Ölçü: Levenshtein edit distance; benzerlik = 100 × (1 − uzaklık / uzun dizinin boyu).
- DEC-63'ün sentetik novice dizileri ve `ABDEFGAHEGI` yolu için en düşük ve en yüksek benzerlik (54,55 / 72,73) STA-DS'in yazdığı değerlerle aynı.
- Uydurma 6 dizide 6 doğru, 0 yanlış, 0 kararsız. **Bu bir doğruluk ölçümü değil** (bkz. Sınırlamalar).

## Yöntem

1. Trending path'ler DEC-63'ün sentetik çalışmasından: novice `ABDEFGAHEGI`, experienced `AEHEDI`.
2. Denenen 6 dizi elle yazıldı: `experiments/dec-68/synthetic_cases.csv`.
3. Eşit benzerlikte sonuç `undecided`.
4. Art arda veya tekrar eden AOI'ler birleştirilmedi.

```
python experiments/dec-68/compare.py AEHI --novice ABDEFGAHEGI --experienced AEHEDI
python experiments/dec-68/compare.py --table experiments/dec-68/synthetic_cases.csv --novice ABDEFGAHEGI --experienced AEHEDI
python experiments/dec-68/compare.py --test
```

## Ölçümler

**Sentetik veri, gerçek katılımcı değil.** 16 Aralık 2026. Dell G15 5510, Intel Core i7-10870H, Windows 11 Home (10.0.26300), Python 3.14.0, yalnız stdlib. Lint/format: Ruff 0.17.6.

| Developer | Gerçek grup | Dizi | Novice % | Experienced % | Sonuç |
|---|---|---|---|---|---|
| N1 | novice | ABCDEFHI | 54,55 | 37,50 | novice |
| N2 | novice | ABABCDEFGHI | 45,45 | 27,27 | novice |
| N3 | novice | ABCDEGHI | 54,55 | 37,50 | novice |
| E1 | experienced | AEHI | 36,36 | 66,67 | experienced |
| E2 | experienced | AEHEDI | 45,45 | 100,00 | experienced |
| E3 | experienced | ADEHEI | 54,55 | 66,67 | experienced |

## Sınırlamalar

- Diziler, grupların okuma biçimine benzesin diye elle yazıldı (E2 yolun aynısı). 6/6 yalnız script'in beklendiği gibi çalıştığını gösterir.
- Görev "birkaç dataset katılımcısıyla dene" diyor; fixation listesi olmadığı için yapılamadı.
- Benzerlik ölçüsü seçimi henüz ekip kararı değil (`docs/sdd/sdd-inatci-sorular.md`, T7).
- Güven yüzdesi ve güvenilirlik uyarısı (SRS F8) bu script'te yok.
- Makineye bağlı değil: saf Python, rastgelelik yok, aynı girdi aynı çıktıyı verir. Böyle olması da gerekir.

## Todo

- [ ] DEC-67'den gerçek trending path'ler gelince onlarla çalıştır.
- [ ] Gerçek dataset katılımcılarıyla dene, doğru/yanlış sayısını yaz.
- [ ] Ölçü kararı: Levenshtein yeterli mi (alternatifler: ScanMatch, MultiMatch).

## SRS için cümle

> A Developer's scanpath is compared with the novice and experienced trending paths using the Levenshtein edit distance, normalised by the length of the longer sequence, and the Developer is assigned to the more similar class; equal similarities are reported as undecided.

## Kaynaklar

1. Eraslan, S. (2025). *STA: Scanpath trend analysis* [Computer software]. GitHub. https://github.com/SukruEraslan/sta (commit 8c3939e, 21 Oct 2025)
2. Eraslan, S., Yesilada, Y., & Harper, S. (2016). Scanpath trend analysis on web pages: Clustering eye tracking data. *ACM Transactions on the Web, 10*(4), Article 20. https://doi.org/10.1145/2970818
3. Levenshtein, V. I. (1966). Binary codes capable of correcting deletions, insertions, and reversals. *Soviet Physics Doklady, 10*(8), 707–710.

## İlgili çalışma: STA ile otizm tespiti (16 Aralık 2026, Burcu Baran'ın verdiği PDF, agent okudu)

Eraslan, S., Yesilada, Y., Yaneva, V., & Harper, S. (2020). Autism detection based on eye movement sequences on the web: A scanpath trend analysis approach. *W4A '20*. https://doi.org/10.1145/3371300.3383340. Veri ve kod: https://zenodo.org/records/3668740 (CC BY 4.0; indirilmedi).

- Aynı düzen: grup başına STA trending path, sonra Levenshtein benzerliği `100 × (1 − D / uzun yolun boyu)`; `compare.py` ile aynı formül.
- Fark: eşitlikte onlar "autism" sınıfını veriyor, biz `undecided` diyoruz.
- Değerlendirme: 15 + 15 kişi, 6 web sayfası; grup başına 10 eğitim, 5 test, 100 tekrar. Tolerance, en yüksek F1'e göre seçilmiş (bizim DEC-102'de yalnız eğitim verisinde seçiliyor).
- Sonuç: ortalama doğruluk %60,0 (gezinme) ve %58,2 (arama); lojistik regresyon %54,7 ve %56,0.
