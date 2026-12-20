# DEC-104: Bakış verisini STA-DS girdi dosyalarına çevirme (converter)

Durum: **taslak** (16 Aralık 2026). Converter hazır ve sentetik veriyle test edildi; gerçek dataset için fixation listesi henüz yok.

## Sonuç

- `experiments/dec-104/convert.py` fixation tablosunu, her kod × grup (`novice` / `experienced`) için bir STA-DS girdi dosyasına çevirir: `<kod>_<grup>.tsv`.
- Biçim DEC-63'te STA-DS kaynak kodundan çıkarılan biçimdir (`docs/dec-63-sta-araci.md`): ilk satır başlık, 25 sekmeyle ayrılmış sütun; sütun 0 = Developer, 5 = süre (ms), 6 = AOI numarası (A=0 … I=8); diğer sütunlar 0; sonda boş satır yok.
- Toplantı notundaki `[A, 188], [C, ...]` gösterimi bu dosyadaki satır sırasının mantıksal halidir: her satır bir fixation, aynı Developer'ın satırları zaman sırasında.
- AOI: (x, y) noktası 3×3 grid hücresine çevrilir; hücre sınırları DEC-64'teki `grid.py` ile aynı.
- Converter'ın çıktısı, DEC-63'ün STA-DS'te çalıştırdığı `synthetic_novice.tsv` ile aynı dizilerde (N1, N2) satır satır aynı.
- **Henüz yok:** gerçek Code A dosyaları (veri setinde hazır fixation görülmedi, aşağıya bkz.) ve `run_sta.py` ile çalıştırma (bu makinede STA-DS klonu yok).

## Yöntem

1. Girdi CSV (başlıklı): `developer, code, group, x, y, duration_ms`. Satırlar her Developer için zaman sırasında olmalı. `x, y` kod görselinin pikseli (sol üst köşe 0, 0).
2. Her kodun görsel boyutu komut satırından verilir: `--size "Code A=800x600"`.
3. Her fixation için hücre: kenarlar `round(i × boyut / 3)`; sol/üst kenar dahil, sağ/alt kenar hariç.
4. Görsel dışına düşen fixation'lar ve boyutu verilmemiş kodun fixation'ları atlanır; sayıları ekrana yazılır.
5. Art arda aynı hücreye düşen fixation'lar birleştirilmez, ayrı satır kalır.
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
- `run_sta.py` ile çalıştırma: yapılmadı (STA-DS klonu bu makinede yok).
- Kayıt: 8 Aralık 2026, Burcu Baran. Çalışma süresi: kaydedilmedi.
- Donanım/yazılım: Dell G15 5510, Intel Core i7-10870H, Windows 11 Home (10.0.26300), Python 3.14.0. Lint/format: Ruff 0.17.6.

## Sınırlamalar

- Sonuçlar sentetik. Dataset koordinatları ekranda 0–1 normalize (DEC-87); kod görseli pikseline çevirme formülü `docs/dec-87-kod-secimi.md` içinde, henüz uygulayan kod yok.
- Makineye bağlı değil: saf Python, rastgelelik yok; aynı girdi her makinede aynı dosyaları verir. Böyle olması da gerekir.
- Koordinatlar ekran pikselindeyse önce kod görseline çevrilmeli; converter bunu yapmıyor.
- Art arda aynı hücre birleştirilmiyor. STA-DS'in tekrar bakışları nasıl saydığı (DEC-63: `A1`, `A2`) sonucu etkileyebilir; birleştirme kararı açık.
- Görsel boyutu kod başına elle veriliyor; yanlış boyut sessizce yanlış hücre verir.

## Todo

- [ ] Fixation listesi: işi kimin alacağı 16 Aralık'ta Mehmet'e soruldu. Liste gelince Code A için `novice` ve `experienced` dosyalarını üret.
- [ ] STA-DS'i klonla (`local/`, git-ignored) ve çıktıyı `experiments/dec-63/run_sta.py` ile çalıştır.
- [ ] Art arda aynı hücredeki fixation'lar birleştirilsin mi, karar (DEC-67 ile birlikte).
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
