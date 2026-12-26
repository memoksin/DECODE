# DEC-66: Webcam fixation → 3×3 AOI dizisi → STA girdisi

Durum: kod hazır, gerçek bir pilot kaydında uçtan uca çalıştı (7 Aralık 2026, Mehmet + agent). Varsayılan eşit grid korunuyor. DEC-104 uyumu için --image-size kullanılabilir. Şükrü Hoca'ya gösterilmedi.

## Sonuç

- `experiments/dec-66/to_aoi.py`, DEC-84'ün fixation CSV'sini (ekran %'si: `x_pct`, `y_pct`) 3×3 hücre dizisine (A–I, satır satır) çevirir ve STA-DS girdi dosyası yazar. Dosya biçimi DEC-63 ile aynı: 25 sütun; sütun 0 katılımcı, 5 süre (ms), 6 AOI; sonda boş satır yok.
- Grid kod paneline kurulur: `--panel sol üst sağ alt` (ekran %'si). Panel dışındaki fixation'lar atılır ve sayısı yazılır.
- Ardışık aynı hücredeki fixation'lar ayrı satır kalır. STA-DS bunları kendisi birleştirir (`getNumberedSequence`: aynı numara, süreler toplanır). Bu yüzden ikinci kez birleştirme yapılmaz.
- Pilot kaydında (Mehmet, 5 Aralık) 192 fixation'ın 188'i ekranda kaldı. STA-DS dosyayı okudu ve path üretti.

## Yöntem

1. Hücre: `col = int((x - sol) / genişlik × 3)`, `row` aynı şekilde; sağ/alt kenar son hücreye sayılır. AOI = `row × 3 + col`.
2. Katılımcı başına bir girdi: `P1=fixations.csv`. Aynı kimlik iki kez verilemez; boşluk içeren kimlik reddedilir (TSV bozulur).
3. Hatalı girdi (dosya yok, `x_pct` yok, sayı olmayan değer) traceback yerine dosya ve satır numarasıyla durur.
4. Windows'ta da `\n` yazılır (`newline="\n"`); STA-DS `\r\n` ve sondaki boş satırı kaldırmaz.
5. Self-check: `python experiments/dec-66/to_aoi.py --test` (yalnız stdlib). `tools/check.py` bunu çalıştırır.
6. Review: Sonnet reviewer (temiz bağlam) 1 blocker (CLI hata yönetimi) ve 3 öneri buldu; hepsi düzeltildi.

Çalıştırma:

```
cd experiments/dec-84
uv run --project ../../src/analysis --python 3.12 python fixations.py ../dec-39/rec/pilot-X.webm --calib ../dec-39/rec/pilot-X.webm --reuse
cd ../..
python experiments/dec-66/to_aoi.py out.tsv M1=experiments/dec-39/rec/pilot-X-fixations.csv [--panel L T R B]
python experiments/dec-63/run_sta.py local/dec-63/sta/sta-ds/sta-ds-custom-participantbased.py out.tsv
```

## Ölçümler

7 Aralık 2026, agent; kayıt `pilot-2026-12-05T16-26-22` (Mehmet, gözlüklü, MacBook Pro dahili kamera; ayrıntı `docs/dec-84-fixation.md`). Python 3.12 (fixations.py, dec-45 ortamı); to_aoi.py ve run_sta.py sistem Python'u ile.

| Grid | Hücreye düşen fixation | Panel dışı | Dizi başı |
|---|---|---|---|
| Tüm ekran (0 0 100 100) | 188 | 4 | `DBDDEEEEEEEAAAAAABBBCCCCDDDDDDEEEEEEFFFFFFGGGGGGGHHHHHIIIIII…` |
| Panel (20 10 80 90) | 105 | 87 | `DDDDEDEEEDDEEDEEHHHBBBBBABGGGCFFCFIIIAAA…` |

- Tüm ekran dizisinde kalibrasyon turu açıkça görünür: A, B, C, … I sırayla (9 nokta, satır satır).
- STA-DS (tek katılımcı): path `DBDEABCDEFGHIDBGEFEBEIHDADAEFHABCDAEFGHIBABCBHEGDFEFD`, ardışık tekrarlar birleşmiş. Tek kişiyle trending path bireysel path'in aynısı; bu yalnız biçimin doğru olduğunu gösterir.

### İki oturumla tekrar — 16 Aralık 2026

Codex, Mehmet’in 5 Aralık [DEC-84](dec-84-fixation.md) kayıtlarında saklanan açıları ve hedef zamanlarını kullandı. M4 Max, macOS 27.2.1, Python 3.12.14, NumPy 1.26.4. `accuracy.fit_calibration` ve `fixations.fixations` ile üretilen iki CSV arşivle bayt düzeyinde aynı. Video çıkarımı tekrarlanmadı. Python 3.15.2 ile her oturum ayrı ayrı tam ekran 3×3 dönüştürücüden ve [STA-DS](dec-63-sta-araci.md) üzerinden geçti.

| UTC | Kalibrasyon karesi | Fiksasyon | İçeride / dışarıda | STA-DS yol başlangıcı |
|---|---:|---:|---:|---|
| 16-26-22 | 812 | 192 | 188 / 4 | `DBDEABCDEFGHI` |
| 18-12-48 | 810 | 219 | 205 / 14 | `CFCBABCDEFIFI` |

İki oturum aynı kişiye ait. Kalibrasyon dahil tüm kayıt kullanıldığı için yalnız dosya uyumu sınandı.

### 19 Aralık 2026 • DEC-104 uyumu

Codex, M4 Max, macOS 27.2.1, Python 3.12.14. Yerel DEC-83 aoi-grid.json içindeki LengthOfLast 747×435 ve Palindrome 791×210 için --panel 10 20 90 80 ve --image-size ile sınırları sınadım. Her görselde 35 sentetik örnekten 20 satır yazıldı, 15 dışarıda kaldı. İki TSV de DEC-104 convert.py ile bayt bayt aynı. Gerçek okumada panel konumu ayrıca kaydedilmeli.

## Sınırlamalar

- Varsayılan grid sağ ve alt kenarı içerir. DEC-104 için --image-size genişlik yükseklik verildiğinde sınırlar tam piksele yuvarlanır ve sağ/alt kenar dışarıda kalır. --panel, görüntünün gerçek ekran dikdörtgeni olmalı.
- **Kod panelinin ekrandaki yeri bilinmiyor.** Prototipte Code View (DEC-83) gelince `--panel` değeri ondan okunmalı. Panel küçüldükçe aynı gaze hatası daha çok hücre kaçırır (DEC-84 Sınırlamalar).
- Test kaydı kod okuma değil, nokta takibi. Gerçek kod okuma kaydı yok.
- Panel dışı fixation'lar atılıyor. Kenara yakın gaze hatası (DEC-84) bunların bir kısmını yanlışlıkla dışarıda bırakabilir; sayısı her çalıştırmada yazılır.

## Todo

- [x] DEC-83 görsel boyutlarıyla DEC-104 piksel sınırlarını doğrula.
- [ ] Code View (DEC-83) panel konumunu kayda yazsın; `--panel` oradan gelsin.
- [ ] Mehmet: çıktıyı Şükrü Hoca'ya göster, biçim uygun mu sor (issue'daki adım).

## SRS için cümle

> Each fixation from the session recording is assigned to one cell of a 3×3 grid laid over the code panel (AOIs A–I, row by row); fixations outside the panel are dropped and counted, and the per-participant AOI sequence with fixation durations is written in the input format of the participant-based STA-DS implementation, which merges consecutive fixations within the same AOI.
