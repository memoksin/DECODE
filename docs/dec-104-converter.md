# DEC-104: Bakış verisini STA-DS girdi dosyalarına çevirme (converter)

Durum: **taslak** (16 Aralık 2026; 23 Aralık'ta güncellendi). Converter gerçek veriyle çalıştı: Code A, 36 Developer (19 experienced, 17 novice). Üst kenar kuralı (A / B) ekip kararı bekliyor.

## Sonuç

- `experiments/dec-104/convert.py` fixation tablosunu, her kod × grup (`novice` / `experienced`) için bir STA-DS girdi dosyasına çevirir: `<kod>_<grup>.tsv`.
- Biçim DEC-63'te STA-DS kaynak kodundan çıkarılan biçimdir (`docs/dec-63-sta-araci.md`): ilk satır başlık, 25 sekmeyle ayrılmış sütun; sütun 0 = Developer, 5 = süre (ms), 6 = AOI numarası (A=0 … I=8); diğer sütunlar 0; sonda boş satır yok.
- Toplantı notundaki `[A, 188], [C, ...]` gösterimi bu dosyadaki satır sırasının mantıksal halidir: her satır bir fixation, aynı Developer'ın satırları zaman sırasında.
- AOI: (x, y) noktası 3×3 grid hücresine çevrilir; hücre sınırları DEC-64'teki `grid.py` ile aynı.
- Converter'ın çıktısı, DEC-63'ün STA-DS'te çalıştırdığı `synthetic_novice.tsv` ile aynı dizilerde (N1, N2) satır satır aynı.
- **Gerçek veri (21 Aralık 2026):** 7790 I-DT fixation'ından `Code_A_experienced.tsv` (19 Developer, 1819 satır) ve `Code_A_novice.tsv` (17 Developer, 1316 satır) üretildi (`--merge`; 688 fixation görsel dışı). STA-DS bu dosyalarla çalıştı (DEC-67, DEC-102). Ayrıntı aşağıdaki tarihli bölümlerde. Dosyalar yerelde (`experiments/dec-104/rec/out/`, git-ignored).

## Yöntem

1. Girdi CSV (başlıklı): `developer, code, group, x, y, duration_ms`. Satırlar her Developer için zaman sırasında olmalı. `x, y` kod görselinin pikseli (sol üst köşe 0, 0).
2. Her kodun görsel boyutu komut satırından verilir: `--size "Code A=800x600"`.
3. Her fixation için hücre: kenarlar `round(i × boyut / 3)`; sol/üst kenar dahil, sağ/alt kenar hariç.
4. Görsel dışına düşen fixation'lar ve boyutu verilmemiş kodun fixation'ları atlanır; sayıları ekrana yazılır.
5. Art arda aynı hücreye düşen fixation'lar `--merge` ile tek satır olur (süreler toplanır; gerçek veride kullanıldı). `--merge` olmadan ayrı kalır.
6. Süre tam ms'ye yuvarlanır.

Çalıştırma (yalnızca Python stdlib):

```
python experiments/dec-104/convert.py fixations.csv --size "Code A=800x600" --out experiments/dec-104/out
python experiments/dec-104/convert.py --test
```

## Ölçümler

- Self-test (`--test`), **sentetik veri** (gerçek değil): 2 novice + 2 experienced Developer, Code A, 300×300 görsel, hücre merkezleri. Kontroller: hücre kenarları (sol kenar dahil, sağ kenar hariç), görsel dışı nokta, boyutu verilmemiş kod, 25 sütun, başlık, sonda boş satır olmaması, Developer başına AOI sırası. Sonuç: geçti.
- Self-test özeti: `Code A / experienced`: 2 Developer, 7 fixation; `Code A / novice`: 2 Developer, 10 fixation; 1 fixation görsel dışı, 1 fixation boyutsuz kod nedeniyle atlandı.
- DEC-63 karşılaştırması: DEC-63'ün N1 (`ABCDEFGHI`) ve N2 (`ABCADEFGHI`) dizileri, aynı sürelerle (200/250/300 ms), hücre merkezleri olarak converter'dan geçirildi; çıktı `experiments/dec-63/synthetic_novice.tsv` içindeki başlık + N1, N2 satırlarıyla birebir aynı.
- `run_sta.py` ile çalıştırma: 8 Aralık'ta yapılmadı; gerçek veriyle 21 Aralık'ta yapıldı (DEC-67).
- Kayıt: 8 Aralık 2026, Burcu Baran. Çalışma süresi: kaydedilmedi.
- Donanım/yazılım: Dell G15 5510, Intel Core i7-10870H, Windows 11 Home (10.0.26300), Python 3.14.0. Lint/format: Ruff 0.17.6.

## Sınırlamalar

- Gerçek veri Code A ve Code B (P61 eksik, `docs/dec-102-leave-one-out.md`); ek kodlar için dosya üretilmedi.
- Görsel dışı fixation'ların %8,8'i atıldı (çoğu üst kenarın üstünde); kural ekip kararı bekliyor.
- Makineye bağlı değil: saf Python, rastgelelik yok; aynı girdi her makinede aynı dosyaları verir. Böyle olması da gerekir.
- Converter görsel pikseli bekler; ekran koordinatından çevirmeyi `batch_fixations.py` yapar.
- Görsel boyutu kod başına elle veriliyor; yanlış boyut sessizce yanlış hücre verir.

## Todo

- [x] Fixation listesi üretildi (`batch_fixations.py`, 21 Aralık 2026) ve Code A dosyaları yazıldı.
- [x] Dosyalar STA-DS ile çalıştırıldı (DEC-67, DEC-102).
- [x] Art arda aynı hücre birleştirilir (Burcu Baran, 20 Aralık 2026).
- [ ] Ekip kararı: üst kenarın üstündeki fixation'lar (A: atılır, B: üst satıra sayılır).
- [x] Kod görselleri (DEC-87, DEC-106): LengthOfLast 747×435, InsertSort 615×385, ArrayAverage 593×310, DumpSorting 736×735.

## SRS için cümle

> A converter maps each fixation to its 3×3 grid cell on the code image and writes, for every code snippet and experience group (novice, experienced), one input file in the participant-based STA-DS format, with each Developer's fixations as an ordered sequence of AOIs and durations.

## Kaynaklar

1. Eraslan, S. (2025). *STA: Scanpath trend analysis* [Computer software]. GitHub. https://github.com/SukruEraslan/sta (commit 8c3939e, 21 Oct 2025)
2. Eraslan, S., Yesilada, Y., & Harper, S. (2016). Scanpath trend analysis on web pages: Clustering eye tracking data. *ACM Transactions on the Web, 10*(4), Article 20. https://doi.org/10.1145/2970818
3. Python Software Foundation. (2025). *Python* (Version 3.14.0) [Computer software]. https://www.python.org

## Veri setinde hazır fixation var mı (16 Aralık 2026, Burcu Baran'ın isteğiyle agent baktı)

Yalnız dosya adları ve boyutları listelendi; dosya indirilmedi.

- OSF `4hjbd` (https://osf.io/4hjbd), `raw_data/`: kökte `Demographics.csv`, `ProgrammingExperience.csv` ve katılımcı klasörleri. Listede hazır fixation dosyası görülmedi.
- `Participant01/` içeriği: `experiment_data.csv` (372.861.244 B, ham göz örnekleri), `CollectedData_2021-07-29_1.fif` (545.797.420 B, EEG ve olay zamanları), PsychoPy `.csv`, `.log`, `.psydat`. Diğer katılımcı klasörlerinin içi listelenmedi.
- GitHub `brains-on-code/NoviceVsExpert` (commit `4e99950`): fixation tespiti kodu var, `dataEvaluation/Preprocessing05_PAPER_I2MC_fixxation_detection.ipynb`; yardımcılar `dataEvaluation/utils/preparers.py`. Notebook'un içi okunmadı, çalıştırılmadı.
- Tahmin: her klasör Participant01 kadar ise 39 katılımcı için yaklaşık 36 GB.

### EMIP (16 Aralık 2026, Burcu Baran'ın isteğiyle agent baktı)

- Makale yalnız ham göz verisi anlatıyor (TSV dosyaları, SMI RED250, 250 Hz); dağıtılan bir fixation listesinden söz etmiyor. Stimulus kodları `Rectangle` ve `Vehicle` (Java, Python, Scala).
- OSF `53kts` içinde tek dosya var: `emip_dataset.zip` (515.641.746 B). İndirilmedi, içi kontrol edilmedi.
- Kaynak: Bednarik, R., vd. (2020). EMIP: The eye movements in programming dataset. *Science of Computer Programming, 198*, 102520. Okunan kopya: https://par.nsf.gov/servlets/purl/10251907
- Düzeltilmiş EMIP: SRS Table 2'ye göre Corrected EMIP (Al Madi vd., 2021) ham veri yerine token ve satırlara eşlenmiş fixation veriyor (159 katılımcı, 2 program). Dosyaları henüz kontrol edilmedi.

## Göz verisini koda bölme: `.fif` olmadan kısayol denemesi (16 Aralık 2026, Burcu, agent yardımıyla)

Soru: kodun ekranda olduğu aralık, 546 MB'lık `.fif` yerine PsychoPy kaydından bulunabilir mi?

İndirilen (Participant01, OSF `4hjbd`, toplam yaklaşık 1,1 MB): PsychoPy `.log` ve `.csv`, `experiment_data.csv`'nin ilk ve son 200 kB'ı. Kaynak kod: `brains-on-code/NoviceVsExpert` @4e99950 (`Study/Study.py`, `dataEvaluation/utils/preparers.py`).

- Yazarların kodunda göz verisinin saati `(system_time_stamp − ilk örnek) / 10^6` saniyedir.
- `Study.py` göz kaydını `warningStartStudy` ekranından hemen sonra başlatır, deney sonunda durdurur.
- Kayıt başlangıcının PsychoPy saatindeki yeri iki uçtan tahmin edildi: baştan 262,63 s (uyarı ekranının kapanışı), sondan 263,19 s (bitiş yazısı 4336,71 s − göz verisi süresi 4073,52 s). Fark **0,56 s**.
- Sondan tahminle LengthOfLast, göz verisi saatinde yaklaşık **2105,45–2196,18 s** aralığında.

**Sonuç:** kısayol umut verici, henüz doğrulanmadı. Gereken: bu aralıktaki örnekleri kod görselinin üstüne çizip bakmak (`experiment_data.csv`, 373 MB). Sınırlamalar: tek katılımcı; kayıt başlangıcı doğrudan ölçülmedi, belirsizlik en az 0,56 s; yazarlar olay zamanlarını `.fif`'ten alıyor.

### Doğrulama (16 Aralık 2026)

`experiment_data.csv` (Participant01, 372.861.244 B; indirme 215 s) indirildi; sondan tahmin edilen aralıktaki ham örnekler `LengthOfLast.png` (747×435) üstüne çizildi.

| Ölçüm (2105,45–2196,18 s) | Değer |
|---|---|
| Örnek sayısı | 22.681 |
| Geçerli (en az bir göz) | %98,4 |
| Geçerli örneklerden görselin içine düşen | %99,5 |

- Noktalar kod satırlarının üstünde toplanıyor.
- Başlangıç: 2105,45 s'den önce bakış ekran ortasında (medyan yaklaşık x 350, y 220; artı işareti), hemen sonra ilk satıra atlıyor (y ≈ 20).
- Bitiş: 2196,18–2196,68 s arasında yeni ekrana geçiş görülüyor.
- Sonuç: **bu katılımcıda `.fif` gerekmeden** kodun aralığı yaklaşık 0,5 s hassasiyetle bulundu.
- Sınırlamalar: tek katılımcı, tek kod; ham örnekler (fixation henüz çıkarılmadı); kontrol gözle ve medyan konumla yapıldı. Diğer katılımcılarda kayıt başlangıcı ayrıca tahmin edilmeli.
- Sıradaki adım: aynı aralıkta I2MC ile fixation çıkarmak.

### İlk gerçek fixation listesi (16 Aralık 2026)

Participant01, LengthOfLast, 2105,45–2196,18 s. I2MC 2.2.8 (Python 3.14.0, numpy 2.5.5), yazarların ayarları (`Preprocessing05_PAPER_I2MC_fixxation_detection.ipynb` @4e99950). Script: `experiments/dec-104/extract_fixations.py`; çıktı `experiments/dec-104/p01/` altında, yalnız yerelde (commit edilmedi; dataset lisansı kontrol edilmedi).

- 249 fixation, medyan süre yaklaşık 268 ms, toplam 85,0 s (90,7 s'lik aralıkta); görselin dışına düşen yok.
- İlk fixation ekran ortasında (artı işaretinden kalma); sonra ilk satırlar soldan sağa okunuyor.
- 3×3 grid'in sağ sütununa (C, F, I) çok az fixation düşüyor, çünkü kod satırlarının çoğu görselin sol üçte ikisinde. Grid seçimi için not (DEC-110).
- Art arda aynı AOI birleştirilmedi.
- I2MC'nin 2-means adımı rastgele başlar: tohumsuz iki deneme 248 ve 249 fixation verdi (konumlarda birkaç piksel fark). Script `np.random.seed(0)` kullanır; iki çalıştırma birebir aynı dosyayı verdi.
- Sınırlamalar: tek Developer; grup (experienced/novice) sonucu yok; yazarların yayımlanmış fixation çıktısıyla karşılaştırılamadı.
- I2MC: Hessels, R. S., Niehorster, D. C., Kemner, C., & Hooge, I. T. C. (2017). Noise-robust fixation detection in eye movement data: Identification by two-means clustering (I2MC). *Behavior Research Methods, 49*, 1802–1823.

### I-DT ile I2MC karşılaştırması (20 Aralık 2026, Burcu Baran'ın isteğiyle agent çalıştırdı)

Neden: webcam tarafı (DEC-84) ve SRS I-DT kullanıyor, Peitek verisinde yazarların I2MC'si kullanıldı. Model bir tarafta kurulup diğerinde denenecek (DEC-103); yöntem farkı sonuç farkını karıştırmasın.

Veri: Participant01, LengthOfLast, 2105,45–2196,18 s, 22.681 örnek (geçerli %98,4). Aynı pencere, aynı AOI atama (`extract_fixations.py`). Donanım ve yazılım: Dell G15 5510, Intel Core i7-10870H, Windows 11 Home, Python 3.14.0, numpy 2.5.5; I2MC 2.2.8 (seed 0).

Yöntem: I-DT, `experiments/dec-84/fixations.py` içindeki `idt()` (main `b448b8c`), en az 100 ms, dağılım = (max−min yaw) + (max−min pitch). İki gözün ortalaması; geçersiz örnekler atıldı; Mehmet'in webcam hattındaki 5 karelik medyan yumuşatma uygulanmadı. Piksel açıya çevrildi: ekran 55 × 32,5 cm, mesafe 65 cm (yazarların ayarları), küçük açı yaklaşımı.

| Yöntem | Fixation | Medyan süre | Fixation'da geçen zaman | Ortak fixation zamanı* | AOI dizisi benzerliği** |
|---|---|---|---|---|---|
| I2MC (yazarların ayarı) | 249 | 268 ms | %93,7 | – | – |
| I-DT 4,0° | 193 | 420 ms | %97,2 | %95,2 | %85,2 |
| **I-DT 3,0°** (DEC-84 varsayılanı) | 265 | 276 ms | %96,1 | %95,2 | **%92,6** |
| I-DT 2,5° | 303 | 248 ms | %95,1 | %95,2 | %93,3 |
| I-DT 2,0° | 348 | 224 ms | %92,6 | %94,0 | %92,8 |
| I-DT 1,5° | 406 | 176 ms | %82,6 | %85,7 | %89,2 |
| I-DT 1,0° | 192 | 116 ms | %26,0 | %27,7 | %57,8 |
| I-DT 0,5° | 0 | – | %0 | – | – |

\* ikisinin de fixation saydığı süre / en az birinin saydığı süre. \*\* art arda aynı harfler birleştirildikten sonra Levenshtein benzerliği (DEC-68 formülü), I2MC dizisine göre. Birleştirmeden 3,0° için %83,4.

- **Karar notu:** Fixation yöntemi olarak I-DT, 16 Aralık 2026 hoca toplantısında seçilmişti (Burcu Baran'ın aktarımı; toplantı notu repoda yok, `docs/toplantilar/` içinde 16 Aralık dosyası bulunmuyor). Bu karşılaştırma kararı değiştirmek için değil, seçimin veriyi bozmadığını göstermek için yapıldı.
- **Sonuç:** 2,0–3,0° aralığında I-DT, I2MC ile büyük ölçüde aynı sonucu veriyor (ortak fixation zamanı yaklaşık %94–95, birleştirilmiş AOI dizisi benzerliği yaklaşık %93). Ekip kararı I-DT; DEC-84'ün 3,0° ayarı bu veride uygun.
- **Eşiğe duyarlılık:** 1,0° ve altında I-DT bu veride çöküyor (%26 ve %0). Eşik veri kalitesine bağlı; 3,0° webcam gürültüsü için seçilmişti (DEC-39), Tobii verisinde de çalıştığı bu tek örnekte görüldü.
- **Art arda aynı AOI'yi birleştirmek önemli:** birleştirmeden benzerlik %83, birleştirince %93; yöntem farkının büyük kısmı aynı hücrenin parçalanma biçimi.
- Sınırlamalar: tek Developer, tek kod; "doğru" fixation bilinmiyor, yalnız iki yöntemin birbirine yakınlığı ölçüldü; tek eşik taraması yalnız bu pencerede yapıldı.

Tekrar üretmek için (I2MC ve Pillow kurulu bir ortamda; `experiment_data.csv` repoda yok, OSF 4hjbd'den indirilir):

```
python experiments/dec-104/compare_fixation_methods.py experiment_data.csv --start 2105.45 --end 2196.18 --size 747 435 --figure karsilastirma.png --code-image LengthOfLast.png
```

Betik: `experiments/dec-104/compare_fixation_methods.py` (`--test` kendi kendini kontrol eder). Şekil (yerelde, git'e eklenmedi): `experiments/dec-104/p01/LengthOfLast_idt_vs_i2mc.png`; solda I2MC, sağda I-DT 3°, altta eşiğe göre ortak fixation zamanı. Tablo değerleri betiğin son çıktısıdır (ilk el hesabıyla en fazla 0,3 puan fark).

## Toplu fixation hattı: 37 Developer, Code A (20 Aralık 2026, Burcu Baran'ın isteğiyle agent yazdı)

Durum (20 Aralık): **araçlar hazır, yalnız Participant01 ile denendi.** Tüm Developer'ların sonucu aşağıda, "36 Developer'ın tam çalıştırması" bölümünde (21 Aralık).

Kararlar (Burcu Baran, 20 Aralık 2026): fixation yöntemi I-DT 3° (5 karelik yumuşatma yok, en az 100 ms, iki göz ortalaması); art arda aynı AOI birleştirilir (süreler toplanır). Liste DEC-87'den: Code A'yı okuyan 37 Developer (19 experienced, 18 novice; `ranking.csv` `kept_exp` + `kept_nov`), 49 ve 61 DEC-87'de elenmişti.

Araçlar (`experiments/dec-104/`):

- `psychopy_log.py`: PsychoPy `.log` ve `experiment_data.csv` uçlarından kodun göz verisi saatindeki aralığı bulur. Kayıt başlangıcı öncelikle bitiş yazısından (`text_15: autoDraw = True` zamanı − göz verisi süresi) bulunur; log'da bitiş yazısı yoksa uyarı ekranının kapanışından (`warningStartStudy`) + 0,566 s. Bu gecikme, iki çıpası da olan 17 Developer'ın farklarının medyanı (aralık 0,558–0,577 s, 21 Aralık 2026); Participant01'de 0,565 s'ydi.
- `batch_fixations.py`: her Developer için aralığı bulur, I-DT çalıştırır, `rec/out/fixations.csv` (convert.py girdisi) ve `rec/out/qc.csv` yazar. Eksik klasör veya dosya hata değil, `qc.csv`'de durum olarak yazılır; indirme sürerken tekrar çalıştırılabilir.
- `convert.py --merge`: art arda aynı hücredeki fixation'ları birleştirir, süreler toplanır (aradaki boşluklar sayılmaz). Görsel dışı atlanan fixation önce çıkarılır, yani A, dışarısı, A tek A olur. `--merge` olmadan davranış eskisi gibi.

Otomatik kontrol eşikleri (aşan Developer işaretlenir, elle bakılır):

| Kontrol | Eşik | Kaynak |
|---|---|---|
| Geçerli örneklerin görsel içindeki payı | en az %95 | ekip kuralı |
| Geçerli örnek oranı | en az %80 | agent seçti, kaynağı yok (Participant01: %98,4) |
| Saniyedeki fixation | 1–5 | agent seçti, kaynağı yok (Participant01: 2,9) |
| Aralık uzunluğu − DEC-87 okuma süresi | en çok 2 s | agent seçti |
| İki log çıpasının farkı | en çok 2 s | agent seçti |

Doğrulama, Participant01 (OSF `4hjbd`, `raw_data/Participant01`):

- Bulunan aralık 2105,45–2196,18 s: yukarıdaki elle bulunanla aynı (2 ondalığa kadar). Uzunluk DEC-87'deki okuma süresinden (90,7 s) 0,03 s farklı. Görsel boyutu log'dan okundu: 747×435.
- 265 fixation (daha önceki I-DT 3,0° çalıştırmasıyla aynı sayı), 2,9 fixation/s; geçerli örnek %98,4, geçerlilerin %99,5'i görselin içinde; hiçbir işaret çıkmadı.
- Birleştirince 134 fixation (1 fixation görsel dışı olduğu için atlandı).
- Çalışma süresi: bu Developer için 2,5 s.
- Donanım ve yazılım: Dell G15 5510, Intel Core i7-10870H, Windows 11 Home (10.0.26300), Python 3.14.0, numpy 2.3.3; Ruff 0.17.6. Sonuç deterministik (rastgelelik yok), makineye bağlı olmamalı.

Sınırlamalar:

- 36 Developer henüz işlenmedi; log'u eksik olanların aralığı yalnız uyarı ekranı çıpasıyla bulunacak, belirsizlik en az 0,5 s (tek Developer'dan biliniyor).
- Bitiş yazısı olayının adı (`text_15`) tek Developer'ın log'undan alındı; başkalarında farklıysa "no window" durumu yazar.
- Eşiklerin dördü kaynaksız seçim; ilk gerçek sonuçlara bakıp gerekirse değişir ve burada not edilir.
- Fixation ve QC çıktıları `experiments/dec-104/rec/out/` altında, git'e girmiyor (dataset lisansı kontrol edilmedi). TSV'lerin commit edilip edilmeyeceği açık.

### Gerçek veriyle DEC-67 / 68 / 102 çalıştırma sırası (20 Aralık 2026, hazırlık)

Hazırlık notu: komutlar kısmi veriyle (6 Developer: P01, P66, P67, P68, P70, P71) uçtan uca çalıştırılıp doğrulandı; çıktılar geçici klasörde, **bulgu değil**, kayıt altına alınmadı. Gerçek çalıştırma 37 Developer inince yapılacak.

Önkoşul: STA-DS tek dosyası (`sta-ds-custom-participantbased.py`, commit `8c3939e`), repoya konmaz (lisans yok), yerelde bir yerde durur. Aşağıda `<STA>` yerine yolu yaz.

1. Hat (37 Developer, art arda aynı AOI birleşik):

```
python experiments/dec-104/batch_fixations.py
python experiments/dec-104/convert.py experiments/dec-104/rec/out/fixations.csv --size "Code A=747x435" --merge --out experiments/dec-104/rec/out/sta
```

2. `experiments/dec-104/rec/out/qc.csv` içindeki `flags` dolu satırlara bak, işaretlenenleri çalıştırmadan önce karara bağla (dışarıda bırakılacaksa `fixations.csv`'den çıkarıp 1'in ikinci komutunu yeniden çalıştır).
3. DEC-67, trending path (her grup için bir komut):

```
python experiments/dec-63/run_sta.py <STA> experiments/dec-104/rec/out/sta/Code_A_experienced.tsv
python experiments/dec-63/run_sta.py <STA> experiments/dec-104/rec/out/sta/Code_A_novice.tsv
```

4. DEC-68, bir Developer'ı iki yola karşılaştırma: yollar 3. adımdan alınır, dizi `fixations.csv`'den; tek dizi için `python experiments/dec-68/compare.py <dizi> --novice <yol> --experienced <yol>`.
5. DEC-102, leave-one-out doğruluk:

```
python experiments/dec-102/leave_one_out.py experiments/dec-104/rec/out/sta --sta <STA>
```

6. Sonuçlar `docs/dec-67-trending-path.md`, `dec-68-string-matching.md`, `dec-102-leave-one-out.md` içine yazılır (ölçümler, tarih, donanım) ve üçünün üstündeki "yalnız sentetik veri" uyarısı kaldırılır; gerçek çalıştırmada kaç Developer'ın işlendiği ve kaçının QC'de işaretlendiği açıkça yazılır.

Not: dec-67 `out_*.txt` dosyaları ve DEC-63 sentetik sonuçları silinmez, "sentetik" etiketiyle kalır.

Kısmi veride görülen, işlenecek Developer sayısı arttıkça tekrar bakılacak iki şey:

- Başlangıç çıpası ile bitiş çıpası farkı üç Developer'da aynı çıktı (P01 −0,565 s, P66 −0,568 s, P71 −0,572 s). Bitiş yazısı olmayan Developer'lar (P67, P68, P70) için başlangıç çıpası yaklaşık 0,57 s geç; düzeltme eklenip eklenmeyeceği 37 Developer sonrası karara bağlanacak.
- P66'da geçerli örneklerin %87,9'u görselin içinde (kural %95): otomatik kontrol işaretledi, elle bakılacak.

### 36 Developer'ın tam çalıştırması (21 Aralık 2026, Burcu Baran'ın isteğiyle agent çalıştırdı)

**Katılımcı sayısı 37 değil 36.** DEC-87'nin Code A listesinde 37 Developer var (19 experienced, 18 novice), ama P09'un (novice) göz verisi yok: OSF `4hjbd` `raw_data/Participant09/` içinde yalnız `.fif` (EEG), `.psydat`, `.log` ve `.csv` var, `experiment_data.csv` yok. 39 Participant klasöründen `experiment_data.csv` olmayan tek klasör bu (`osf -p 4hjbd ls` ile 21 Aralık 2026'da kontrol edildi). Sonuç: **19 experienced, 17 novice, toplam 36.** DEC-87'deki `kept_nov` sayısı gerçek veriyle uyuşmuyor, düzeltilmeli; raporda "37 Developer'dan 36'sının göz verisi var" diye yazılmalı.

- Başlangıç çıpası düzeltmesi: iki çıpası da olan 17 Developer'da (bitiş çıpası − başlangıç çıpası) −0,558 ile −0,577 s arasında, medyan −0,566 s. Bitiş yazısı olmayan Developer'lar için (19 kişi, log'ları "Danke für die Teilnahme" ekranında bitiyor) kayıt başlangıcı uyarı ekranının kapanışı + 0,566 s alınır. QC'deki "bitiş yazısı yok" bayrağı bu yüzden kaldırıldı; `qc.csv`'de `anchor` sütunu duruyor.
- 7790 fixation (art arda aynı AOI birleştirilmeden). `convert.py --merge` ile TSV'ler: experienced 19 Developer, 1819 fixation; novice 17 Developer, 1316 fixation. 688 fixation görsel dışı olduğu için atıldı (%8,8); 639'u görselin üst kenarının üstünde (ortanca y −22 px).
- QC: 36 Developer'dan 19'u işaretli. 18'inde geçerli örneklerin görsel içi oranı %95'in altında (en düşükler: P24 %63,9, P60 %69,8, P55 %71,4, P50 %77,2, P36 %79,6); P42'de fixation hızı 0,92/s (eşik 1–5). Dışarı düşen bakışların hemen hepsi görselin üst kenarının üstünde (ortanca 20–40 px, yaklaşık 0,5–1°) ve pencerenin ilk yaklaşık 3 saniyesinde yoğun (P24: ilk 3 s %99, sonrası %33). Bitiş çıpalı Developer'larda da aynı, yani zamanlama kayması değil. Nedeni bilinmiyor: dikey kalibrasyon kayması ya da bakışın önceki ekranda kalması olabilir; ikisi de doğrulanmadı.
- Karar bekliyor: üst kenarın üstündeki fixation'lar atılmaya devam mı, görsele çizip bakılsın mı, yoksa ilk satırın hücrelerine mi sayılsın (ekip kararı).

### Görsel dışına düşen fixation'lar: 36 Developer'a bakış (21 Aralık 2026, Burcu Baran'ın isteğiyle agent çizdi)

Her Developer'ın fixation'ları kod görselinin üstüne çizildi (`experiments/dec-104/rec/out/all_fixations.png`, yerelde; kırmızı = görsel dışı). Sayılar `rec/out/fixations.csv`'den (I-DT 3°, birleştirmeden önce, 7790 fixation).

- Üst kenarın üstüne düşen fixation payı Developer'a göre çok değişiyor: 0 ile %47 arası. Payı %10'dan büyük olanlar: P04 %11, P07 %16, P24 %44, P36 %15, P38 %17, P42 %47, P50 %22, P55 %27, P60 %43 (9 Developer). P66 %10 sınırında.
- Üstteki fixation'lar rastgele değil: ilk satırın üstünde, satırın uzunluğu boyunca yatay bir bant oluşturuyor (P24, P60, P55, P36'nın ilk 12 fixation'ında soldan sağa tarama). Bu, o Developer'larda ölçülen bakışın gerçek bakıştan yukarıda olduğunu düşündürüyor (dikey kalibrasyon kayması); **doğrulanmadı**, başka açıklamalar (örneğin bakışın önceki ekranda kalması) elenmedi.
- Kayma tek bir sabit değil, Developer'a özgü ve yönü değişiyor: P41'de fixation bulutu görselin sol altına kaymış (ilk 5 fixation'ın ortanca y'si 257 px), P05'te 130 px, P60'ta −103 px. Dolayısıyla herkese tek bir düzeltme uygulanamaz.
- Grup farkı: ortalama üst kenar payı experienced %5,5, novice %14,1 (medyan %5,2 ve %6,9). Atılan fixation'lar gruplar arasında eşit dağılmıyor; üst kenarın üstündekileri atmak novice dizilerinin başını daha çok eksiltir ve DEC-102'de yapay bir ayrım yaratabilir.
- P42'de yalnız 58 fixation var (0,92/s) ve %47'si üst kenarın üstünde: bu Developer'ın verisi güvenilir görünmüyor.
- Karar bekliyor (ekip): (a) atılmaya devam + not, (b) Developer başına dikey kayma düzeltmesi (yöntem gerekir), (c) en bozuk Developer'ları (P24, P42, P60) analizden çıkarmak, (d) üst kenara yakın fixation'ları ilk satıra saymak. Öneri: karar verilene kadar DEC-67/68/102'yi (a) ve (d) ile iki kez çalıştırıp farkı rapor etmek.

### DEC-102 gerçek veriyle, iki yöntemle (21 Aralık 2026, Burcu Baran'ın isteğiyle agent çalıştırdı)

Amaç: üst kenarın üstündeki fixation'ların atılması (A) ile ilk satıra sayılması (B) sonucu değiştiriyor mu. **Yöntem duyarlılığı**; hangisinin doğru olduğunu söylemez. Veri: 36 Developer (19 experienced, 17 novice), Code A, I-DT 3°, art arda aynı AOI birleştirilmiş (`convert.py --merge`).

- A: `--snap-top` yok; 688 fixation görsel dışı olduğu için atıldı (7790'ın %8,8).
- B: `--snap-top 100`; görselin en çok 100 px üstündeki ve genişliği içindeki 630 fixation üst satıra sayıldı, 58 atıldı. 100 px kaynaksız seçim (dışarı düşenlerin %90'ı 93 px içinde).
- Araç: STA-DS `sta-ds-custom-participantbased.py`, commit `8c3939e`, Windows klonunda 16.330 B (CRLF; satır sonları dışında DEC-63'te kullanılan 15.882 B'lık dosyayla aynı). `leave_one_out.py`, tolerance 0,50–0,99 yalnız eğitim verisinde seçilir.

| | A: atıldı | B: üst satıra sayıldı |
|---|---|---|
| Experienced doğru | 15/19 (%78,9) | 11/19 (%57,9) |
| Novice doğru | 8/17 (%47,1) | 10/17 (%58,8) |
| Toplam doğru | **23/36 (%63,9)** | **21/36 (%58,3)** |
| Kararsız | 2 | 2 |
| Toplam için %95 güven aralığı (Wilson) | %47,6–77,5 | %42,2–72,9 |
| Şansa (%50) karşı tek yönlü binom p | 0,066 | 0,203 |
| Çoğunluk sınıfına (19/36, %52,8) karşı p | 0,121 | 0,309 |

- **İki yöntemde de doğruluk şans düzeyinden anlamlı farklı değil** (p > 0,05; güven aralıkları %50'yi ve çoğunluk sınıfını içeriyor).
- Toplam doğruluk A'da 2 Developer daha iyi, ama grup bazında fark büyük: experienced 4 Developer azaldı, novice 2 Developer arttı. A'da sınıflandırıcı experienced'a kayıyor (experienced %79, novice %47); B'de dengeli (%58 / %59). Yani A'nın toplamdaki avantajı, bir gruba yanlı çalışmasından gelebilir.
- Bu 36 kişilik veride 1–2 Developer'lık farklar gürültü sınırında; A ile B arasındaki 2 Developer'lık toplam fark yorumlanmamalı.
- Sınırlamalar: tek kod (Code A), tek eşik (100 px), I-DT 3° tek ayar, kalibrasyon kayması düzeltilmedi, QC'de işaretlenen 19 Developer dahil. DEC-108 (baseline) ve DEC-109 (istatistik testi) bu sonuçla karşılaştırılmadı.
- Ham sonuç dosyaları: `experiments/dec-104/rec/out/loo_drop.txt`, `loo_snap100.txt` (yerelde).
