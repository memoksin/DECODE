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
