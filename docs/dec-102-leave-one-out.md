# DEC-102: Sınıflandırma ayırıyor mu? Leave-one-out testi

Durum: **taslak** (16 Aralık 2026, Burcu, agent yardımıyla). Koşucu hazır; yalnız sentetik veriyle çalıştırıldı.

> **Uyarı:** bu iş yalnız **uydurma (sentetik) veriyle** denendi. Fixation çıkarma işi bittikten sonra gerçek veriyle tekrar denenmeli; buradaki sonuçlar bulgu olarak kullanılmaz.

## Sonuç

- `experiments/dec-102/leave_one_out.py` tek komutla, klasördeki her kod için leave-one-out testini yapar ve doğruluk tablosunu yazar.
- Sentetik Code A verisinde 8/8 doğru çıktı. **Bu bir doğruluk bulgusu değil:** diziler gruplar ayrışacak biçimde elle yazıldı.

## Yöntem

1. Girdi: DEC-104 converter çıktısı (`<kod>_experienced.tsv`, `<kod>_novice.tsv`).
2. Her Developer sırayla dışarıda bırakılır. İki trending path kalanlardan STA ile kurulur (DEC-67; tolerance 0.50–0.99 yalnız eğitim verisinde seçilir).
3. Dışarıdaki dizi iki yolla karşılaştırılır (DEC-68). Eşitlik `kararsız` sayılır ve doğru sayılmaz.

```
python experiments/dec-102/leave_one_out.py experiments/dec-67/out --sta <sta-ds-custom-participantbased.py>
python experiments/dec-102/leave_one_out.py --test
```

## Ölçümler

**Sentetik veri** (`experiments/dec-67/out`, grup başına 4 dizi). 16 Aralık 2026, Dell G15 5510, Intel Core i7-10870H, Windows 11 Home (10.0.26300), Python 3.14.0; STA-DS commit `8c3939e`. Süre ölçülmedi.

| Kod | Experienced | Novice | Toplam | Kararsız |
|---|---|---|---|---|
| Code_A | 4/4 (100,0%) | 4/4 (100,0%) | 8/8 (100,0%) | 0 |

## Sınırlamalar

- Veri sentetik ve çok az; gerçek doğruluk hakkında hiçbir şey söylemez.
- Gerçek veride de örneklem küçük olacak (Code A: 19 experienced, 18 novice; DEC-87), doğruluk yüzdesi geniş bir belirsizlik taşır.
- Makineye bağlı değil: saf Python, rastgelelik yok. Böyle olması da gerekir.
- Art arda aynı AOI birleştirilmiyor (DEC-63).

## Todo

- [ ] Gerçek fixation dosyaları gelince Code A, B ve ek kodlarla çalıştır.
- [ ] DEC-108 (baseline) ve DEC-110 (grid boyutu) aynı koşucuyu kullansın.

## SRS için cümle

> Classification accuracy is estimated with leave-one-out cross-validation: for each Developer, both trending paths are built without that Developer's scanpath, which is then assigned to the more similar path.

## Kaynaklar

1. Eraslan, S. (2025). *STA: Scanpath trend analysis* [Computer software]. GitHub. https://github.com/SukruEraslan/sta (commit 8c3939e, 21 Oct 2025)
2. Eraslan, S., Yesilada, Y., & Harper, S. (2016). Scanpath trend analysis on web pages: Clustering eye tracking data. *ACM Transactions on the Web, 10*(4), Article 20. https://doi.org/10.1145/2970818
