# DEC-102: Sınıflandırma ayırıyor mu? Leave-one-out testi

Durum: **taslak** (26 Aralık 2026, Burcu, agent yardımıyla). Yöntem: STA ve tolerans seçimi `STA_withToleranceLevel.py`'den [2], gruba atama ve doğruluk ölçüleri W4A 2020 kodundan [1] (ikisi de Python 3 uyarlaması).

## Sonuç

> Code A sayıları 26 Aralık 2026'da güncel I-DT girdisiyle (7799 fixation) yenilendi (Mehmet onayı, DEC-54). Eski 7790 girdisine dayanan sayılar tarihseldir: `docs/dec-102-leave-one-out.md`, "Code A yeniden üretilebilirlik".

İki kodda ve iki üst kenar kuralında yöntemin şanstan **tutarlı biçimde** iyi olduğu gösterilemedi.

| Kod | Üst kenar | Doğru / toplam (experienced + novice) | Kararsız | Tek yönlü binom p |
|---|---|---|---|---|
| A | atıldı | 18/36 (11 + 7) | 0 | 0,566 |
| A | üst satıra | 16/36 (8 + 8) | 0 | 0,797 |
| B | atıldı | 15/34 (7 + 8) | 2 | 0,804 |
| B | üst satıra | 18/34 (9 + 9) | 0 | 0,432 |

- Dört koşunun hiçbiri şanstan ayrılmıyor ve hiçbiri baseline'lardan anlamlı farklı değil (`docs/dec-109-significance.md`).
- Sonuç kod penceresinin zamanlamasına duyarlı (`docs/dec-109-robustness.md`).
- **Sonuç toleransa çok duyarlı:** 3×3'te sabit toleransla doğru sayısı Code A'da 6–24/36, Code B'de 9–29/34 arasında değişiyor. Tablodan en yükseği seçip doğruluk diye raporlamak test verisine bakarak ayar yapmak olur.

## Yöntem

- `src/sta/sta_tolerance.py`: [2]'nin Python 3 uyarlaması; iki geçiş, eşitlik kuralları (tek kişinin yaptığı ziyaretin ilk geçişte elenmemesi dahil) ve `highestFidelity=True` tolerans seçimi.
- `src/sta/sta_w4a.py`: [1]'den alınan benzerlik ölçüsü ve yedi doğruluk ölçüsü. 26 Aralık'ta hocanın yazılı cevabıyla bu ayrıma geçildi (Burcu aktardı).
- Geçiş kontrolü (26 Aralık 2026): Code A ve B, iki üst kenar kuralında tolerans tabloları, seçim dosyaları ve tahminler öncekiyle aynı; kayıtlı atma yolları değişmedi.
- `src/sta/tolerance_sweep.py`: her seferinde 1 Developer ayrılır. [1]'deki rastgele 5 test kişisi × 100 tekrar **uygulanmadı**. Eşit benzerlik `kararsız` sayılır ([1]'de ilk grup kazanır).
- İki çıktı: her tolerans (0,01–1,00) için [1]'in sütunlarıyla bir tablo; ve tek sonuç. Tek sonuçta tolerans (0,00–1,00), her grup ve her ayrılan kişi için, eğitim kişilerine medyan benzerliği en yüksek yol olarak seçilir (eşitlikte yüksek olan). Bu kural [1]'de yok; [2]'den geliyor.
- Girdi: DEC-104 converter çıktısı, `--merge` **olmadan** (fixation başına bir satır, [1]'in kendi verisindeki gibi). STA art arda aynı AOI'yi kendisi birleştirir ve fixation sayısını da kullanır.
- Kontrol: aynı girdi ve toleransta o günkü `sta_w4a.py` (W4A STA uyarlaması) ile `dec-109/fast_sta.py` 14 800 yolun hepsinde aynı sonucu verdi (birleştirilmiş girdi, tolerans 0,01–1,00). [1]'in kendisi (Python 2) çalıştırılmadı.

```
python src/sta/convert.py experiments/dec-104/rec/out/fixations.csv --size "Code A=747x435" --out <tsv klasörü>
python src/sta/tolerance_sweep.py <tsv klasörü> Code_A --out <çıktı klasörü>
python src/sta/tolerance_sweep.py --test
```

Üst satıra sayma için `convert.py` komutuna `--snap-top 100` eklenir. Code B için önce `batch_fixations.py --snippet InsertSort --code-letter B --code-name "Code B"`, boyut `"Code B=615x385"`.

### Ekibe sorulanlar (26 Aralık 2026)

DEC-102 issue'suna öneri olarak yazıldı; **henüz onaylanmadı**.

1. Tolerans 0,01–1,00 aralığında aranır.
2. STA girdisi birleştirilmez.
3. Her tolerans için sonuç tablosu yazılır.
4. Tek tolerans: eğitim kişilerine medyan benzerliği en yüksek yol, eşitlikte yüksek tolerans.
5. Karar (26 Aralık 2026, şimdilik; Burcu bildirdi): kod görseli dışındaki bakışlar hem videodan gelen veride hem veri setinde **atılır**. Videodan gelen veri için Şükrü Hoca aynı gün yazılı olarak "şimdilik ekran dışında olanları yok sayalım" dedi ve nasıl değerlendirileceğinin ayrıca konuşulmasını istedi. "Üst satıra" satırları duyarlılık sonucu olarak kalır.

## Ölçümler

**Veri.** Fixation: I-DT 3°. İki varyant: görsel dışındaki fixation'lar atılır, ya da görselin en çok 100 px üstündekiler üst satıra sayılır (100 px kaynaksız bir seçim).

- Code A (LengthOfLast, 747×435): 36 Developer (19 experienced, 17 novice; P09'un göz verisi OSF'te yok). 7799 fixation; atma varyantında 689, üst satır varyantında 58 fixation atılır.
- Code B (InsertSort, 615×385): 34 Developer (18 experienced, 16 novice; P61 eksik, OSF indirmede HTTP 500). 7746 fixation; atma varyantında 974, üst satır varyantında 77 fixation atılır.
- Code B'nin veri kalitesi Code A'dan düşük: görsel içindeki örnek payının medyanı 0,891 (Code A 0,941); 34 kişinin 27'si 0,95 eşiğinin altında, 9'u 0,80'in altında.

Seçilen toleranslar %29–55, yollar 50–92 harf (`docs/dec-67-trending-path.md`).

Kayıt: 26 Aralık 2026, Burcu Baran'ın isteğiyle agent; Dell G15 5510, Intel Core i7-10870H, Windows 11 Home, Python 3.14.0. Süre bu girdiyle ölçülmedi. Ham çıktı yerelde: `experiments/dec-104/rec/out/w4a/`.

### Code A yeniden üretilebilirlik (26 Aralık 2026)

| Code A girdisi | Satır | Görsel dışı | Yol uzunluğu, atıldı (exp / nov) | Doğru, atıldı | Doğru, üst satıra |
|---|---|---|---|---|---|
| **Güncel (esas)** | 7799 | 689 | 78 / 53 | 18/36 (11 + 7) | 16/36 (8 + 8) |
| Tarihsel: 21 Aralık CSV, eski I-DT kuralı | 7790 | 688 | 104 / 43 | 25/36 (15 + 10), p 0,014 | 17/36 (7 + 10), 1 kararsız |

- Neden: `b88cd72` (DEC-115) I-DT'de 100 ms sınırındaki kayan nokta hatasını düzeltti; kayıtlı Code A CSV'si bu düzeltmeden önceki kuralla üretilmişti. Güncel koda eski sınır (`MIN_DURATION_MS = 100 + 1e-7`) verilince eski CSV birebir (satır sonu farkı dışında) yeniden üretildi.
- Fark 10 Developer'da: 9'unda birer fixation fazla, birinde sayı aynı ama sınırlar kaymış.
- Code B güncel kodla birebir aynı çıkıyor (7746 satır); Code B sayıları değişmedi.
- Mehmet 26 Aralık'ta demo ve rapor için güncel 7799 girdisini onayladı (DEC-54).
- Çok küçük bir girdi farkı STA doğruluğunu 25'ten 18'e indiriyor: yöntem girdiye duyarlı.

Kayıt: Burcu Baran'ın isteğiyle agent; Dell G15 5510, Windows 11 Home; fixation üretimi Python 3.12 + numpy 1.26.4, STA Python 3.14.0. Güncel CSV SHA-256 başı `9b84bf463c46`, eski `c47e8baa834f` (CRLF → LF sonrası). Eski çıktılar yerelde `experiments/dec-104/rec/out/history-7790/`.

### `STA_withToleranceLevel.py` ile karşılaştırma (26 Aralık 2026)

[2]'deki dosyanın `highestFidelity=True` kolu Python 3'e uyarlandı ve `tolerance_sweep.py`'deki o günkü tek tolerans seçimiyle (W4A STA uyarlaması üzerinde `selected_path`) aynı girdide yan yana çalıştırıldı. Girdi: yukarıdaki güncel Code A ve Code B fixation tabloları, `--merge` olmadan.

| Koşu | Karşılaştırılan seçim | Farklı yol veya tolerans | Farklı tahmin | Doğru ([2] uyarlaması / DECODE) |
|---|---|---|---|---|
| Code A, atıldı | 38 | 0 | 0 | 18/36 / 18/36 |
| Code A, üst satıra | 38 | 0 | 0 | 16/36 / 16/36 |
| Code B, atıldı | 36 | 0 | 0 | 15/34 / 15/34 |
| Code B, üst satıra | 36 | 0 | 0 | 18/34 / 18/34 |

- Seçim: her grup için bir kez herkesle, bir kez de her Developer dışarıda bırakılarak.
- Uyarlamada değişenler: Python 3 sözdizimi; `pylab` yerine `statistics.median`; ham göz verisi aşaması yerine hazır AOI dizileri; AOI adları A–I listesinden; aynı tam sayı kişi eşiğini isteyen toleranslar tek kez hesaplandı (yalnız hız).
- [2]'de test düzeni yok: leave-one-out ve eşitlikte "kararsız" iki koşuda da DECODE'dan.
- [2] 0,00'dan, DECODE 0,01'den başlar; bu girdilerde sonucu değiştirmedi.
- Sınır: [2]'nin kendisi (Python 2, ham veri girişiyle) çalıştırılmadı.
- Uyarlama ve karşılaştırma betiği yerelde: `local/sta-tolerance/` (commit edilmedi; [2]'nin deposunda lisans dosyası görülmedi).
- Kayıt: Burcu Baran'ın isteğiyle agent; Dell G15 5510, Windows 11 Home, Python 3.14.0. Süre ölçülmedi. Sonuç makineye bağlı olmamalı (deterministik hesap); ikinci makinede denenmedi.

## Sınırlamalar

- İki kod, 34–36 kişi; 1–2 Developer'lık farklar yorumlanamaz.
- Üst kenar kuralı ekip kararı bekliyor; sonuç kurala göre değişiyor.
- QC'de işaretli Developer'lar dahil; kalibrasyon kayması düzeltilmedi.
- Eşitlik durumunda sıralama Python 2'deki sözlük sırasına bağlı olabilir; [1]'in özgün çıktısıyla küçük farklar mümkün.
- InsertSort için kodun ekranda kaldığı zaman aralığı ayrıca doğrulanmadı.
- DEC-62, DEC-103, DEC-110 ve DEC-115 sonuçları bu koda geçmeden alındı (STA-DS) ve yeniden çalıştırılmadı.
- Makineye bağlı değil: saf Python, rastgelelik yok.

## Todo

- [ ] Ekran dışı bakışların değerlendirilmesi (tolerans açısı, `degreeOfAccuracy`) Şükrü Hoca ile konuşulacak; şimdilik atılıyor.
- [x] Code B için permütasyon ve zaman kaydırma testleri (26 Aralık 2026, `docs/dec-109-robustness.md`).
- [ ] P61 eklenip Code B yeniden çalıştırılacak.
- [ ] DEC-62, DEC-103, DEC-110 ve DEC-115 için yeniden çalıştırma gerekip gerekmediği.
- [ ] Ek kodlar (ArrayAverage, DumpSorting) için fixation dosyaları üretilmedi.

## SRS için cümle

> Classification accuracy is estimated with leave-one-out cross-validation: for each Developer, both trending paths are built without that Developer's scanpath, which is then assigned to the more similar path.

## Kaynaklar

1. Eraslan, S., Yesilada, Y., Yaneva, V., & Harper, S. (2020). *Autism detection based on eye movement sequences on the web: A scanpath trend analysis approach* [kod ve veri]. Zenodo. https://doi.org/10.5281/zenodo.3668740 (CC BY 4.0; `Autism_Detection_With_STA.py`, md5 `b413ccad6510acfdf5fc65f0137977b2`). Makalenin özeti için bkz. `docs/dec-68-string-matching.md`.
2. Eraslan, S. *STA* [yazılım]. https://github.com/SukruEraslan/sta, commit `8c3939e`, `STA_withToleranceLevel.py`.
3. Eraslan, S., Yesilada, Y., & Harper, S. (2016). Scanpath trend analysis on web pages: Clustering eye tracking data. *ACM Transactions on the Web, 10*(4), Article 20. https://doi.org/10.1145/2970818
