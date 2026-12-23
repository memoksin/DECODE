# DEC-67: STA ile trending path (experienced ve novice)

Durum: **taslak** (16 Aralık 2026, Burcu, agent yardımıyla; gerçek veri sonuçları 21 Aralık 2026'da eklendi). Gerçek veriyle çalıştırıldı, varyant seçimi ekip kararı bekliyor.

> **Not (21 Aralık 2026):** gerçek veriyle (36 Developer) çalıştırıldı, sonuçlar "Gerçek veri" bölümünde. Bu belgenin sentetik bölümleri 16 Aralık'tan kalma ve "sentetik" etiketiyle duruyor. Üstteki fixation'ların atılması ya da sayılması ekip kararı bekliyor (`docs/dec-104-converter.md`), bu yüzden gerçek sonuçlar iki varyantla verildi.

## Gerçek veri (21 Aralık 2026)

**Veri ve koşullar.** Code A (LengthOfLast), 36 Developer (19 experienced, 17 novice; P09'un göz verisi OSF'te yok, bkz. `docs/dec-104-converter.md`). Fixation: I-DT 3°, art arda aynı AOI birleştirilmiş. İki varyant: **A** görsel dışındaki fixation'lar atıldı (688 / 7790); **B** görselin en çok 100 px üstündeki fixation'lar üst satıra sayıldı (`convert.py --snap-top 100`, 58 fixation atıldı). 100 px kaynaksız bir seçim. Hangi varyantın doğru olduğu ekip kararı bekliyor.
Araç: STA-DS `sta-ds-custom-participantbased.py`, commit `8c3939e` (Windows klonunda 16.330 B; satır sonları dışında DEC-63'teki 15.882 B'lık dosyayla aynı). Kayıt: 21 Aralık 2026, Burcu Baran'ın isteğiyle agent çalıştırdı. Dell G15 5510, Intel Core i7-10870H, Windows 11 Home (10.0.26300), Python 3.14.0, numpy 2.3.3.

| Varyant | Grup | Yol uzunluğu | Tolerance | Benzerlik medyan / min / max (%) |
|---|---|---|---|---|
| A (atıldı) | experienced | 51 | 0,52 | 44,00 / 22,97 / 54,90 |
| A (atıldı) | novice | 42 | 0,52 | 46,75 / 11,54 / 61,90 |
| B (üst satıra sayıldı) | experienced | 53 | 0,52 | 43,48 / 21,30 / 52,83 |
| B (üst satıra sayıldı) | novice | 47 | 0,52 | 46,67 / 13,46 / 62,26 |

Trending path'ler:

- A, experienced: `ABACBABABCABACABDBADBACBAEABDCDEBEDBDCADEGEDEDAEBDG`
- A, novice: `ABABACBACBABABABABECADEBEDADEDBDBEBDEBGDGE`
- B, experienced: `BACBABCABACBABCBADBDABAEBACDADADEBAECAEDEGABEDEDAEBDG`
- B, novice: `ABCABABABCABCACABABABEABDEBAEDAEAEDBDEDEGADADGE`

- Yollar sentetik verideki 6–11 adımdan çok uzun (42–53 adım). Dört yolda da seçilen tolerance 0,52, yani denenen aralığın (0,50–0,99) en altına yakın.
- Bireysel dizilerin yola benzerliği düşük: medyan %43–47, en düşük %11,5 (P41; dizisi görselin sol altına kaymış, bkz. `docs/dec-104-converter.md`).
- İki grubun yolları da `AB…` ile başlıyor ve aynı harflerle dolu; farkı gözle söylemek zor. Farkın sınıflandırmaya yetip yetmediğini ölçen iş DEC-102 (sonuç: şans düzeyinden anlamlı farklı değil).
- Çalışma süresi: STA, bir grup için 9–16 s (ölçüldü). Çıktı dosyaları yerelde: `experiments/dec-104/rec/out/results/` (git'e girmiyor).
- Sınırlamalar: tek kod (Code A); yollar 19 ve 17 Developer'dan kuruldu; 19 Developer QC'de işaretli (özellikle üst kenar sorunu) ve hepsi dahil; seçilen tolerance aralığın kenarında; benzerlik ölçüsü ve STA'nın tekrar bakışları ayrı saymasının etkisi incelenmedi.

## Sonuç (sentetik veri, 16 Aralık 2026)

| Grup | Trending path | Tolerance | Benzerlik medyan / min / max (%) |
|---|---|---|---|
| experienced (sentetik) | `AEHEDI` | 0.50 | 75,00 / 50,00 / 83,33 |
| novice (sentetik) | `ABDEFGAHEGI` | 0.99 | 63,64 / 54,55 / 72,73 |

- Sonuçlar DEC-63'ün (Mehmet, 24 Kasım, macOS) çıktısıyla satır satır aynı.
- Fark (yalnız uydurma dizilerin özelliği): experienced yolu kısa (6 adım), ortadaki ve alttaki hücreler arasında gidip geliyor (`E`, `H`); novice yolu uzun (11 adım) ve hücreleri çoğunlukla sırayla geziyor. **Gerçek geliştiriciler hakkında bir bulgu değil.**

## Yöntem

Gerçek veri adımları `docs/dec-104-converter.md` içindeki "Gerçek veriyle DEC-67 / 68 / 102 çalıştırma sırası" bölümünde. Aşağısı 16 Aralık'taki sentetik denemedir. 23 Aralık 2026'da A varyantının iki yolu `experiments/dec-68/predict.py --save` ile yeniden kuruldu ve aynı çıktı.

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

Gerçek veri (21 Aralık 2026):

- Tek kod (Code A); yollar 19 ve 17 Developer'dan kuruldu. QC'de işaretli 19 Developer dahil.
- Üst kenar kuralı (A / B) ekip kararı bekliyor; yollar kurala göre değişiyor.
- Art arda aynı AOI birleştirildi; STA, bir hücreye geri dönüşleri yine ayrı sayıyor (DEC-63).
- Seçilen tolerance aralığın kenarında; benzerlik ölçüsü ve tekrar bakışların etkisi incelenmedi.

Sentetik deneme (16 Aralık 2026):

- Elle yazılmış diziler ve yapay süreler; deneyim farkı veya doğruluk hakkında bir şey söylemez. Art arda aynı AOI bu denemede birleştirilmedi.

Genel:

- Makineye bağlı olmaması beklenir ve olmamalı (saf Python, rastgelelik yok). Sentetik dosyalarda macOS (DEC-63) ve Windows aynı sonucu verdi; gerçek veri yolları yalnız Windows'ta kuruldu.
- Upstream script 13 ve 14 numaralı AOI'leri birleştiriyor; 3×3 grid (0–8) bundan etkilenmiyor.

## Todo

- [x] Gerçek Code A dosyalarıyla iki yol üretildi (21 Aralık 2026); farkın yorumu ekip kararına bağlı.
- [x] Art arda aynı AOI birleştirilir (Burcu Baran, 20 Aralık 2026); sentetik çalıştırmalar birleştirmesizdi.

## SRS için cümle

> Trending paths are produced with the participant-based STA-DS implementation of Scanpath Trend Analysis, separately for the experienced and novice groups of each code snippet.

## Kaynaklar

1. Eraslan, S. (2025). *STA: Scanpath trend analysis* [Computer software]. GitHub. https://github.com/SukruEraslan/sta (commit 8c3939e, 21 Oct 2025)
2. Eraslan, S., Yesilada, Y., & Harper, S. (2016). Scanpath trend analysis on web pages: Clustering eye tracking data. *ACM Transactions on the Web, 10*(4), Article 20. https://doi.org/10.1145/2970818
