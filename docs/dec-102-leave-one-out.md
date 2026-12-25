# DEC-102: Sınıflandırma ayırıyor mu? Leave-one-out testi

Durum: **taslak** (16 Aralık 2026, Burcu, agent yardımıyla; Code A gerçek veri sonuçları 21 Aralık, Code B 23 Aralık 2026'da eklendi). İki kodda da yöntemin şanstan iyi olduğu gösterilemedi.

> **Not (21 Aralık 2026):** gerçek veriyle (36 Developer) çalıştırıldı, sonuçlar "Gerçek veri" bölümünde. Bu belgenin sentetik bölümleri 16 Aralık'tan kalma ve "sentetik" etiketiyle duruyor. Üstteki fixation'ların atılması ya da sayılması ekip kararı bekliyor (`docs/dec-104-converter.md`), bu yüzden gerçek sonuçlar iki varyantla verildi.

## Gerçek veri (21 Aralık 2026)

**Veri ve koşullar.** Code A (LengthOfLast), 36 Developer (19 experienced, 17 novice; P09'un göz verisi OSF'te yok, bkz. `docs/dec-104-converter.md`). Fixation: I-DT 3°, art arda aynı AOI birleştirilmiş. İki varyant: **A** görsel dışındaki fixation'lar atıldı (688 / 7790); **B** görselin en çok 100 px üstündeki fixation'lar üst satıra sayıldı (`convert.py --snap-top 100`, 58 fixation atıldı). 100 px kaynaksız bir seçim. Hangi varyantın doğru olduğu ekip kararı bekliyor.
Araç: STA-DS `sta-ds-custom-participantbased.py`, commit `8c3939e` (Windows klonunda 16.330 B; satır sonları dışında DEC-63'teki 15.882 B'lık dosyayla aynı). Kayıt: 21 Aralık 2026, Burcu Baran'ın isteğiyle agent çalıştırdı. Dell G15 5510, Intel Core i7-10870H, Windows 11 Home (10.0.26300), Python 3.14.0, numpy 2.3.3.

| | A: atıldı | B: üst satıra sayıldı |
|---|---|---|
| Experienced doğru | 15/19 (%78,9) | 11/19 (%57,9) |
| Novice doğru | 8/17 (%47,1) | 10/17 (%58,8) |
| **Toplam doğru** | **23/36 (%63,9)** | **21/36 (%58,3)** |
| Kararsız | 2 | 2 |
| Toplam için %95 güven aralığı (Wilson) | %47,6–77,5 | %42,2–72,9 |
| Şansa (%50) karşı tek yönlü binom p | 0,066 | 0,203 |
| Çoğunluk sınıfına (19/36, %52,8) karşı p | 0,121 | 0,309 |

- **İki varyantta da doğruluk şans düzeyinden anlamlı farklı değil** (p > 0,05; güven aralıkları %50'yi ve çoğunluk sınıfını içeriyor). Bu veride "sınıflandırma ayırıyor" demek için yeterli kanıt yok.
- Grup bazında fark büyük: A'da sınıflandırıcı experienced'a kayıyor (%79 ve %47), B'de dengeli (%58 ve %59). A'nın toplamdaki avantajı (2 Developer) gürültü sınırında ve bir gruba yanlılıktan gelebilir. Üst kenarın üstündeki fixation'lar novice'te daha çok (ortalama %14,1, experienced %5,5) ve A'da atılıyor.
- Bağlam (karşılaştırma değil, görev farklı): Eraslan vd. (2020) otizm tespitinde STA + Levenshtein ile ortalama %58–60 doğruluk bildirmiş (15 + 15 kişi, web sayfaları; `docs/dec-68-string-matching.md`).
- Çalışma süresi: yaklaşık 10–15 dk (iki varyant paralel, ölçüldü değil tahmin).
- Sınırlamalar: tek kod; 36 kişi, 1–2 Developer'lık farklar yorumlanamaz; resmî istatistik testi (DEC-109) ve baseline (DEC-108) henüz yok, buradaki p değerleri kaba binom hesabı; QC'de işaretli 19 Developer dahil; kalibrasyon kayması düzeltilmedi; tolerance kenara yakın seçiliyor (DEC-67).
- Ham çıktı yerelde: `experiments/dec-104/rec/out/loo_drop.txt`, `loo_snap100.txt` (git'e girmiyor).

## Gerçek veri: Code B (23 Aralık 2026)

**Veri ve koşullar.** Code B (InsertSort, 615×385 px), 34 Developer (18 experienced, 16 novice). DEC-87'deki 35 kişiden P61 eksik: OSF sunucusu indirme sırasında HTTP 500 verdi. Fixation, birleştirme, STA-DS commit'i ve iki varyant Code A ile aynı. 7746 fixation; A varyantında 974, B varyantında 77 fixation görsel dışında kaldığı için atıldı. Kayıt: 23 Aralık 2026, Burcu Baran'ın isteğiyle agent çalıştırdı; Dell G15 5510, Intel Core i7-10870H, Windows 11 Home, Python 3.14.0.

| Yöntem | A: atıldı | B: üst satıra sayıldı |
|---|---|---|
| **STA + string matching** | **15/34 (%44,1)** | **10/34 (%29,4)** |
| STA: experienced doğru | 3/18 | 5/18 |
| STA: novice doğru | 12/16 | 5/16 |
| STA: kararsız | 3 | 2 |
| STA: %95 güven aralığı (Wilson) | %28,9–60,5 | %16,8–46,2 |
| Çoğunluk sınıfı | 18/34 | 18/34 |
| Hücre başına bakış süresi payı | 11/34 | 6/34 |
| İleri geçiş payı | 20/34 | 19/34 |

- **STA Code B'de şanstan iyi değil** (tek yönlü binom p = 0,804 ve 0,995). Code A'daki 23/36 ve 21/36 ikinci kodda tekrarlanmadı.
- **Şans altı değerler "ters ayırıyor" diye yorumlanmaz** (B varyantında STA iki yönlü p = 0,024; bakış süresi payı 6/34). Grup farkı yokken leave-one-out, çıkarılan kişiyi sistematik olarak diğer gruba atabilir (`docs/dec-108-baseline.md`). Bu açıklama Code B için ayrıca sınanmadı.
- **STA baseline'lardan iyi değil** (McNemar). Tek p < 0,05 (B, ileri geçiş payı, p = 0,049) baseline lehine; 12 McNemar karşılaştırmasından biri olduğu için bulgu sayılmıyor.
- **Veri kalitesi Code A'dan düşük:** görsel içindeki örnek payının medyanı 0,891 (Code A 0,941); 34 kişinin 27'si 0,95 eşiğinin altında, 9'u 0,80'in altında.
- Süre: STA testi A varyantında 588 s, B varyantında 704 s (iki varyant paralel).
- Sınırlamalar: P61 yok; InsertSort için kodun ekranda kaldığı zaman aralığı ayrıca doğrulanmadı; permütasyon ve zaman kaydırma testleri (DEC-109 eki) Code B'de yapılmadı; kalibrasyon kayması düzeltilmedi.
- Ham çıktı yerelde: `experiments/dec-104/rec/out/codeb/` (git'e girmiyor).

```
python experiments/dec-104/batch_fixations.py --snippet InsertSort --code-letter B --code-name "Code B" --out experiments/dec-104/rec/out/codeb
python experiments/dec-104/convert.py experiments/dec-104/rec/out/codeb/fixations.csv --size "Code B=615x385" --merge --out experiments/dec-104/rec/out/codeb/sta_drop
python experiments/dec-102/leave_one_out.py experiments/dec-104/rec/out/codeb/sta_drop --sta <sta-ds-custom-participantbased.py>
```

B varyantı için `convert.py` komutuna `--snap-top 100` eklenir.

## Sonuç (sentetik veri, 16 Aralık 2026)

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

- Gerçek veri iki kodla sınırlı (Code A: 19 experienced, 17 novice; Code B: 18 experienced, 16 novice); doğruluk yüzdesi geniş bir belirsizlik taşır.
- Sentetik veri sonucu yalnız script'in çalıştığını gösterir.
- Makineye bağlı değil: saf Python, rastgelelik yok. Böyle olması da gerekir.

## Todo

- [x] Code A, gerçek veriyle çalıştırıldı (21 Aralık 2026).
- [x] Code B, gerçek veriyle çalıştırıldı (23 Aralık 2026, P61 eksik).
- [ ] P61 eklenip Code B yeniden çalıştırılacak.
- [ ] Ek kodlar (ArrayAverage, DumpSorting) için fixation dosyaları üretilmedi.

## SRS için cümle

> Classification accuracy is estimated with leave-one-out cross-validation: for each Developer, both trending paths are built without that Developer's scanpath, which is then assigned to the more similar path.

## Kaynaklar

1. Eraslan, S. (2025). *STA: Scanpath trend analysis* [Computer software]. GitHub. https://github.com/SukruEraslan/sta (commit 8c3939e, 21 Oct 2025)
2. Eraslan, S., Yesilada, Y., & Harper, S. (2016). Scanpath trend analysis on web pages: Clustering eye tracking data. *ACM Transactions on the Web, 10*(4), Article 20. https://doi.org/10.1145/2970818
