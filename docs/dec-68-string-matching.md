# DEC-68: Yeni bir bakış dizisi hangi modele yakın (string matching)

Durum: **taslak** (16 Aralık 2026, Burcu, agent yardımıyla; gerçek veri sonuçları 21 Aralık 2026'da eklendi). Script gerçek veriyle çalıştı; doğruluk DEC-102'de ölçülüyor.

> **Not (21 Aralık 2026):** gerçek veriyle (36 Developer) çalıştırıldı, sonuçlar "Gerçek veri" bölümünde. Bu belgenin sentetik bölümleri 16 Aralık'tan kalma ve "sentetik" etiketiyle duruyor. Üstteki fixation'ların atılması ya da sayılması ekip kararı bekliyor (`docs/dec-104-converter.md`), bu yüzden gerçek sonuçlar iki varyantla verildi.

## Gerçek veri (21 Aralık 2026)

**Veri ve koşullar.** Code A (LengthOfLast), 36 Developer (19 experienced, 17 novice; P09'un göz verisi OSF'te yok, bkz. `docs/dec-104-converter.md`). Fixation: I-DT 3°, art arda aynı AOI birleştirilmiş. İki varyant: **A** görsel dışındaki fixation'lar atıldı (688 / 7790); **B** görselin en çok 100 px üstündeki fixation'lar üst satıra sayıldı (`convert.py --snap-top 100`, 58 fixation atıldı). 100 px kaynaksız bir seçim. Hangi varyantın doğru olduğu ekip kararı bekliyor.
Araç: STA-DS `sta-ds-custom-participantbased.py`, commit `8c3939e` (Windows klonunda 16.330 B; satır sonları dışında DEC-63'teki 15.882 B'lık dosyayla aynı). Kayıt: 21 Aralık 2026, Burcu Baran'ın isteğiyle agent çalıştırdı. Dell G15 5510, Intel Core i7-10870H, Windows 11 Home (10.0.26300), Python 3.14.0, numpy 2.3.3.

Her Developer'ın birleştirilmiş AOI dizisi, DEC-67'nin gerçek trending path'leriyle `compare.py --table` ile karşılaştırıldı.

| Varyant | Experienced (doğru / yanlış / kararsız) | Novice (doğru / yanlış / kararsız) | Toplam |
|---|---|---|---|
| A (atıldı) | 12 / 4 / 3 | 6 / 10 / 1 | 18 / 14 / 4 |
| B (üst satıra sayıldı) | 11 / 5 / 3 | 7 / 7 / 3 | 18 / 12 / 6 |

- **Bu bir doğruluk ölçümü değil:** yollar bu 36 Developer'ın hepsinden kurulduğu için her Developer kendi verisini içeren bir yolla karşılaştırılıyor (sızıntı). Doğru ölçüm leave-one-out, DEC-102'de.
- Script gerçek dizilerle (12–230 harf) hatasız çalışıyor; eşit benzerlikte `undecided` veriyor (A'da 4, B'de 6).
- Benzerlikler düşük ve yakın: çoğu Developer için iki yola benzerlik arasındaki fark birkaç puan.
- Dizi uzunlukları çok değişken (A'da 12–209, B'de 23–230 harf); normalize edilmiş Levenshtein benzerliği çok kısa ve çok uzun dizilerde farklı davranır, bu incelenmedi.
- Çıktı tabloları yerelde: `experiments/dec-104/rec/out/results/sta_drop_dec68.txt`, `sta_snap100_dec68.txt` (git'e girmiyor).

## Kayıtlı yollar ve yeni Developer için sınıflandırma (23 Aralık 2026, Burcu Baran'ın isteğiyle agent yazdı)

- `experiments/dec-68/predict.py`, iki trending path'i bir kez STA ile kurup `trending_paths.json` dosyasına yazar; yeni bir dizi için STA çalıştırmadan bu dosyayı okuyup sonucu JSON olarak verir (`prediction`, iki yola benzerlik yüzdesi, dizi uzunluğu). Uygulamanın (sonuç ekranı, DEC-85) okuyabileceği biçim budur; uygulamaya henüz bağlanmadı.
- Kayıtlı yollar: Code A, 3×3, 19 experienced ve 17 novice, varyant A (görsel dışı fixation atıldı; ekip kararı bekliyor). DEC-67'deki A yollarıyla aynı.
- `--tsv` girdisi DEC-66 `to_aoi.py` çıktısıdır; art arda aynı hücre, yollar kurulurken olduğu gibi birleştirilir.
- Sınırlamalar: yalnız Code A; yöntem şans düzeyinden ayrılmıyor (DEC-102, DEC-109), bu yüzden çıktı bir kişi hakkında karar için kullanılmaz. Güven yüzdesi ve "unreliable" uyarısı yok. Webcam verisiyle denenmedi.
- Donanım: Dell G15 5510, Intel Core i7-10870H, Windows 11 Home, Python 3.14.0; STA-DS commit `8c3939e`.

```
python experiments/dec-68/predict.py --save experiments/dec-104/rec/out/sta --sta <STA>
python experiments/dec-68/predict.py ABACBADEDB
python experiments/dec-68/predict.py --tsv out.tsv
```

## Sonuç (sentetik veri, 16 Aralık 2026)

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

Code B'nin yolları `experiments/dec-68/trending_paths_code_b.json` dosyasında (A varyantı, 18 experienced ve 16 novice; `predict.py --code Code_B --paths ...`). Code B'de yöntem şanstan iyi çıkmadığı için (DEC-102) bu yollarla yapılan tahmin güvenilir değil.

## Sınırlamalar

- Gerçek veri yalnız Code A; 36 Developer'ın karşılaştırmasında yollar kendi verilerini içerir, doğruluk DEC-102'de ölçüldü (şans düzeyinden anlamlı farklı değil).
- 16 Aralık'taki sentetik denemede diziler elle yazıldı (E2 yolun aynısı); 6/6 yalnız script'in beklendiği gibi çalıştığını gösterir.
- Benzerlik ölçüsü seçimi henüz ekip kararı değil (`docs/sdd/sdd-inatci-sorular.md`, T7).
- Güven yüzdesi ve güvenilirlik uyarısı (SRS F8) bu script'te yok.
- Makineye bağlı değil: saf Python, rastgelelik yok, aynı girdi aynı çıktıyı verir. Böyle olması da gerekir.

## Todo

- [x] DEC-67'nin gerçek trending path'leriyle çalıştırıldı (21 Aralık 2026), iki varyantla.
- [x] 36 Developer'la denendi; yollar kendi verisini içerdiği için doğru/yanlış sayısı doğruluk değil, doğruluk DEC-102'de.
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
