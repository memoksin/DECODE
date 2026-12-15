# DEC-67: STA ile trending path (experienced ve novice)

Durum: **taslak** (16 Aralık 2026, Burcu, agent yardımıyla). Yalnız sentetik veriyle çalıştırıldı.

> **Uyarı:** bu iş yalnız **uydurma (sentetik) veriyle** denendi. Fixation çıkarma işi bittikten sonra gerçek veriyle tekrar denenmeli; buradaki sonuçlar bulgu olarak kullanılmaz.

## Sonuç

| Grup | Trending path | Tolerance | Benzerlik medyan / min / max (%) |
|---|---|---|---|
| experienced (sentetik) | `AEHEDI` | 0.50 | 75,00 / 50,00 / 83,33 |
| novice (sentetik) | `ABDEFGAHEGI` | 0.99 | 63,64 / 54,55 / 72,73 |

- Sonuçlar DEC-63'ün (Mehmet, 24 Kasım, macOS) çıktısıyla satır satır aynı.
- Fark (yalnız uydurma dizilerin özelliği): experienced yolu kısa (6 adım), ortadaki ve alttaki hücreler arasında gidip geliyor (`E`, `H`); novice yolu uzun (11 adım) ve hücreleri çoğunlukla sırayla geziyor. **Gerçek geliştiriciler hakkında bir bulgu değil.**

## Yöntem

1. Araç: STA-DS `sta-ds/sta-ds-custom-participantbased.py`, commit `8c3939e` [1]. Tek dosya indirildi (15.882 B), repoya konmadı (depoda lisans görünmüyor). Yalnız stdlib kullanıyor.
2. Girdi: DEC-63'ün sentetik dosyaları (`experiments/dec-63/synthetic_experienced.tsv`, `synthetic_novice.tsv`), her grupta 4 dizi. Biçim DEC-104 converter'ının çıktısıyla aynı.
3. `experiments/dec-63/run_sta.py` ile çalıştırıldı (tolerance 0.50–0.99 arasında en iyisi seçilir):
   ```
   cd experiments/dec-63
   python run_sta.py <sta-ds-custom-participantbased.py> synthetic_experienced.tsv
   python run_sta.py <sta-ds-custom-participantbased.py> synthetic_novice.tsv
   ```
4. Çıktılar: `experiments/dec-67/out_experienced.txt`, `out_novice.txt`.

## Ölçümler

- 16 Aralık 2026. Dell G15 5510, Intel Core i7-10870H, Windows 11 Home (10.0.26300), Python 3.14.0. Süre ölçülmedi.

### Zincirin tamamı tek seferde (16 Aralık 2026, sentetik)

1. `experiments/dec-67/fixations_synthetic.csv`: DEC-63 dizileri, 747×435 görselde hücre merkezleri (x, y) olarak; süreler sırayla 200/250/300 ms.
2. DEC-104 converter → `experiments/dec-67/out/Code_A_{experienced,novice}.tsv`; iki dosya da DEC-63'ün sentetik dosyalarıyla aynı.
3. STA → experienced `AEHEDI`, novice `ABDEFGAHEGI`.
4. DEC-68 karşılaştırması, yeni dizi `AEI` → experienced (%50,00; novice %27,27).

```
python experiments/dec-104/convert.py experiments/dec-67/fixations_synthetic.csv --size "Code A=747x435" --out experiments/dec-67/out
python experiments/dec-63/run_sta.py <sta-ds-custom-participantbased.py> experiments/dec-67/out/Code_A_experienced.tsv
python experiments/dec-63/run_sta.py <sta-ds-custom-participantbased.py> experiments/dec-67/out/Code_A_novice.tsv
python experiments/dec-68/compare.py AEI --novice ABDEFGAHEGI --experienced AEHEDI
```

## Sınırlamalar

- Veri sentetik (elle yazılmış diziler, yapay süreler); deneyim farkı veya doğruluk hakkında bir şey söylemez.
- Gerçek veri için fixation listesi gerekiyor (DEC-104).
- Makineye bağlı değil: saf Python, rastgelelik yok; macOS (DEC-63) ve Windows aynı sonucu verdi. Böyle olması da gerekir.
- Art arda aynı AOI birleştirilmiyor; STA tekrar bakışları ayrı sayıyor (DEC-63).
- Upstream script 13 ve 14 numaralı AOI'leri birleştiriyor; 3×3 grid (0–8) bundan etkilenmiyor.

## Todo

- [ ] Gerçek Code A dosyaları gelince (DEC-104) iki yolu yeniden üret ve farkı yorumla.
- [ ] Art arda aynı AOI birleştirilsin mi, karar.

## SRS için cümle

> Trending paths are produced with the participant-based STA-DS implementation of Scanpath Trend Analysis, separately for the experienced and novice groups of each code snippet.

## Kaynaklar

1. Eraslan, S. (2025). *STA: Scanpath trend analysis* [Computer software]. GitHub. https://github.com/SukruEraslan/sta (commit 8c3939e, 21 Oct 2025)
2. Eraslan, S., Yesilada, Y., & Harper, S. (2016). Scanpath trend analysis on web pages: Clustering eye tracking data. *ACM Transactions on the Web, 10*(4), Article 20. https://doi.org/10.1145/2970818
