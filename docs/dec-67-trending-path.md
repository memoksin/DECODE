# DEC-67: STA ile trending path (experienced ve novice)

Durum: **taslak** (26 Aralık 2026, Burcu, agent yardımıyla). Üst kenar kuralı: **26 Aralık 2026 kararı (Burcu bildirdi): şimdilik atılır**.

## Sonuç

> Code A sayıları 26 Aralık 2026'da güncel I-DT girdisiyle (7799 fixation) yenilendi (Mehmet onayı, DEC-54). Eski 7790 girdisine dayanan sayılar tarihseldir: `docs/dec-102-leave-one-out.md`, "Code A yeniden üretilebilirlik".

| Kod | Üst kenar | Grup | Yol uzunluğu | Tolerance | Benzerlik medyan / min / max (%) |
|---|---|---|---|---|---|
| A | atıldı | experienced | 78 | 0,36 | 45,53 / 29,67 / 56,41 |
| A | atıldı | novice | 53 | 0,41 | 46,75 / 11,32 / 55,22 |
| A | üst satıra | experienced | 92 | 0,31 | 47,37 / 31,30 / 54,35 |
| A | üst satıra | novice | 84 | 0,29 | 50,00 / 19,05 / 58,33 |
| B | atıldı | experienced | 50 | 0,50 | 43,74 / 24,08 / 58,00 |
| B | atıldı | novice | 72 | 0,37 | 44,44 / 16,67 / 50,00 |
| B | üst satıra | experienced | 50 | 0,55 | 46,81 / 21,72 / 58,00 |
| B | üst satıra | novice | 88 | 0,37 | 44,89 / 21,59 / 54,55 |


Kayıtlı yollar (görsel dışı atılmış; `src/sta/trending_paths_code_a.json` ve `trending_paths_code_b.json`):

- A, experienced: `ABCABABABCBABACABABDADBACBAEABCDEBDEDEDBCDADAGEAEDCEFDEADBECDAEBEGBDEGDBABDBFG`
- A, novice: `ABABACBACBABABABECADEBEAEDEDCDBDEDBEBGBDEADABDAGABDED`
- B, experienced: `CBCBCBCBCBABFBEBCBAEFECEABEBEAEGAFABCDBCBFHECEBCEG`
- B, novice: `BCBCBCBCABCEBCBCAEBACBEBCGCDEBAECFBCFBEBABFHEAFEGBGBFBEBCHBCACFEBEBFHBDE`

"Üst satıra" yolları repoda değil, yerelde `experiments/dec-104/rec/out/w4a/unmerged_snap100/`.

- Bireysel dizilerin yola benzerliği düşük: medyan %44–50.
- Farkın sınıflandırmaya yetip yetmediğini ölçen iş DEC-102 (sonuç: tutarlı biçimde şanstan iyi değil).

## Yöntem

`STA_withToleranceLevel.py`'nin Python 3 uyarlaması (`src/sta/sta_tolerance.py`; W4A STA uyarlamasıyla aynı yolları verdi). Girdi birleştirilmemiş; tolerans 0,00–1,00 arasında, eğitim kişilerine medyan benzerliği en yüksek yol olarak seçilir (`src/sta/tolerance_sweep.py`). Ayrıntı `docs/dec-102-leave-one-out.md`.

```
python src/sta/predict.py --save <tsv klasörü>
```

## Ölçümler

- Code A: 36 Developer (19 experienced, 17 novice). Code B: 34 Developer (18 experienced, 16 novice). Fixation: I-DT 3°.
- 26 Aralık 2026, Burcu Baran'ın isteğiyle agent; Dell G15 5510, Intel Core i7-10870H, Windows 11 Home, Python 3.14.0. Süre ölçülmedi.

## Sınırlamalar

- Yollar o kodun bütün Developer'larından kurulur; QC'de işaretli olanlar dahil.
- Üst kenar kuralı şimdilik "atılır" (26 Aralık 2026); yollar kurala göre değişiyor.
- Benzerlik ölçüsünün ve tekrar bakışların etkisi incelenmedi.
- Makineye bağlı değil: saf Python, rastgelelik yok. Gerçek veri yolları yalnız Windows'ta kuruldu.

## Todo

- [x] Üst kenar kuralı: **26 Aralık 2026 kararı (Burcu bildirdi): şimdilik atılır**; kayıtlı yollar bu kuralla kurulu.

## SRS için cümle

> Trending paths are produced with a Python 3 port of the Scanpath Trend Analysis code of Eraslan et al. (2020), separately for the experienced and novice groups of each code snippet.

## Kaynaklar

1. Eraslan, S., Yesilada, Y., Yaneva, V., & Harper, S. (2020). *Autism detection based on eye movement sequences on the web: A scanpath trend analysis approach* [kod ve veri]. Zenodo. https://doi.org/10.5281/zenodo.3668740 (CC BY 4.0)
2. Eraslan, S., Yesilada, Y., & Harper, S. (2016). Scanpath trend analysis on web pages: Clustering eye tracking data. *ACM Transactions on the Web, 10*(4), Article 20. https://doi.org/10.1145/2970818
