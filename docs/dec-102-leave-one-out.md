# DEC-102: Sınıflandırma ayırıyor mu? Leave-one-out testi

Durum: **taslak** (26 Aralık 2026, Burcu, agent yardımıyla). Yöntem: W4A 2020 STA kodunun [1] Python 3 uyarlaması.

## Sonuç

İki kodda ve iki üst kenar kuralında yöntemin şanstan **tutarlı biçimde** iyi olduğu gösterilemedi.

| Kod | Üst kenar | Doğru / toplam (experienced + novice) | Kararsız | Tek yönlü binom p |
|---|---|---|---|---|
| A | atıldı | 25/36 (15 + 10) | 0 | 0,014 |
| A | üst satıra | 17/36 (7 + 10) | 1 | 0,691 |
| B | atıldı | 15/34 (7 + 8) | 2 | 0,804 |
| B | üst satıra | 18/34 (9 + 9) | 0 | 0,432 |

- Code A / atıldı satırı şanstan ayrılıyor, ama aynı kodun diğer kuralında ve Code B'de tekrarlanmıyor; baseline'lardan da anlamlı farklı değil (`docs/dec-109-significance.md`).
- Zaman kaydırma testinde bu sonuç kararlı değil (`docs/dec-109-robustness.md`).
- **Sonuç toleransa çok duyarlı:** sabit toleransla doğru sayısı 3 ile 32 arasında değişiyor. Tablodan en yükseği seçip doğruluk diye raporlamak test verisine bakarak ayar yapmak olur.

## Yöntem

- `experiments/dec-63/sta_w4a.py`: [1]'in Python 3 uyarlaması; adımlar ve eşitlik kuralları aynı (tek kişinin yaptığı ziyaretin ilk geçişte elenmemesi dahil).
- `experiments/dec-102/tolerance_sweep.py`: her seferinde 1 Developer ayrılır. [1]'deki rastgele 5 test kişisi × 100 tekrar **uygulanmadı**. Eşit benzerlik `kararsız` sayılır ([1]'de ilk grup kazanır).
- İki çıktı: her tolerans (0,01–1,00) için [1]'in sütunlarıyla bir tablo; ve tek sonuç. Tek sonuçta tolerans, her grup ve her ayrılan kişi için, eğitim kişilerine medyan benzerliği en yüksek yol olarak seçilir (eşitlikte yüksek olan). Bu kural [1]'de yok; `STA_withToleranceLevel.py`'den [2] alındı.
- Girdi: DEC-104 converter çıktısı, `--merge` **olmadan** (fixation başına bir satır, [1]'in kendi verisindeki gibi). STA art arda aynı AOI'yi kendisi birleştirir ve fixation sayısını da kullanır.
- Kontrol: aynı girdi ve toleransta `sta_w4a.py` ile `dec-109/fast_sta.py` 14 800 yolun hepsinde aynı sonucu verdi (birleştirilmiş girdi, tolerans 0,01–1,00). [1]'in kendisi (Python 2) çalıştırılmadı.

```
python experiments/dec-104/convert.py experiments/dec-104/rec/out/fixations.csv --size "Code A=747x435" --out <tsv klasörü>
python experiments/dec-102/tolerance_sweep.py <tsv klasörü> Code_A --out <çıktı klasörü>
python experiments/dec-102/tolerance_sweep.py --test
```

Üst satıra sayma için `convert.py` komutuna `--snap-top 100` eklenir. Code B için önce `batch_fixations.py --snippet InsertSort --code-letter B --code-name "Code B"`, boyut `"Code B=615x385"`.

### Ekibe sorulanlar (26 Aralık 2026)

DEC-102 issue'suna öneri olarak yazıldı; **henüz onaylanmadı**.

1. Tolerans 0,01–1,00 aralığında aranır.
2. STA girdisi birleştirilmez.
3. Her tolerans için sonuç tablosu yazılır.
4. Tek tolerans: eğitim kişilerine medyan benzerliği en yüksek yol, eşitlikte yüksek tolerans.
5. Açık karar: görselin üstündeki fixation'lar atılır (şimdiki durum) ya da üst satıra sayılır (Burcu'nun önerisi, en çok 100 px).

## Ölçümler

**Veri.** Fixation: I-DT 3°. İki varyant: görsel dışındaki fixation'lar atılır, ya da görselin en çok 100 px üstündekiler üst satıra sayılır (100 px kaynaksız bir seçim).

- Code A (LengthOfLast, 747×435): 36 Developer (19 experienced, 17 novice; P09'un göz verisi OSF'te yok). 7790 fixation; atma varyantında 688, üst satır varyantında 58 fixation atılır.
- Code B (InsertSort, 615×385): 34 Developer (18 experienced, 16 novice; P61 eksik, OSF indirmede HTTP 500). 7746 fixation; atma varyantında 974, üst satır varyantında 77 fixation atılır.
- Code B'nin veri kalitesi Code A'dan düşük: görsel içindeki örnek payının medyanı 0,891 (Code A 0,941); 34 kişinin 27'si 0,95 eşiğinin altında, 9'u 0,80'in altında.

Seçilen toleranslar %26–55, yollar 43–104 harf (`docs/dec-67-trending-path.md`).

Kayıt: 26 Aralık 2026, Burcu Baran'ın isteğiyle agent; Dell G15 5510, Intel Core i7-10870H, Windows 11 Home, Python 3.14.0. Süre bu girdiyle ölçülmedi. Ham çıktı yerelde: `experiments/dec-104/rec/out/w4a/`.

## Sınırlamalar

- İki kod, 34–36 kişi; 1–2 Developer'lık farklar yorumlanamaz.
- Üst kenar kuralı ekip kararı bekliyor; sonuç kurala göre değişiyor.
- QC'de işaretli Developer'lar dahil; kalibrasyon kayması düzeltilmedi.
- Eşitlik durumunda sıralama Python 2'deki sözlük sırasına bağlı olabilir; [1]'in özgün çıktısıyla küçük farklar mümkün.
- InsertSort için kodun ekranda kaldığı zaman aralığı ayrıca doğrulanmadı.
- DEC-62, DEC-103, DEC-110 ve DEC-115 sonuçları bu koda geçmeden alındı (STA-DS) ve yeniden çalıştırılmadı.
- Makineye bağlı değil: saf Python, rastgelelik yok.

## Todo

- [ ] Ekip kararı: üst kenar kuralı.
- [ ] Code B için permütasyon ve zaman kaydırma testleri.
- [ ] P61 eklenip Code B yeniden çalıştırılacak.
- [ ] DEC-62, DEC-103, DEC-110 ve DEC-115 için yeniden çalıştırma gerekip gerekmediği.
- [ ] Ek kodlar (ArrayAverage, DumpSorting) için fixation dosyaları üretilmedi.

## SRS için cümle

> Classification accuracy is estimated with leave-one-out cross-validation: for each Developer, both trending paths are built without that Developer's scanpath, which is then assigned to the more similar path.

## Kaynaklar

1. Eraslan, S., Yesilada, Y., Yaneva, V., & Harper, S. (2020). *Autism detection based on eye movement sequences on the web: A scanpath trend analysis approach* [kod ve veri]. Zenodo. https://doi.org/10.5281/zenodo.3668740 (CC BY 4.0; `Autism_Detection_With_STA.py`, md5 `b413ccad6510acfdf5fc65f0137977b2`). Makalenin özeti için bkz. `docs/dec-68-string-matching.md`.
2. Eraslan, S. *STA* [yazılım]. https://github.com/SukruEraslan/sta, commit `8c3939e`, `STA_withToleranceLevel.py`.
3. Eraslan, S., Yesilada, Y., & Harper, S. (2016). Scanpath trend analysis on web pages: Clustering eye tracking data. *ACM Transactions on the Web, 10*(4), Article 20. https://doi.org/10.1145/2970818
