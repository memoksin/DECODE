# DEC-87 — Kod seçimi ve gruplar (Peitek 2022)

Kayıt: 7 Aralık 2026, Sude (agent yardımıyla). Karar (grup ölçütü, Code A/B): Sude, 7 Aralık 2026. Güncelleme 15 Aralık 2026: Code B Palindrome → InsertSort (Sude). Güncelleme 22 Aralık 2026: göz verisi olan sayılar eklendi (Mehmet'in DEC-93 yorumu; Burcu'nun DEC-104 kontrolü).

## Sonuç

- **Code A: `LengthOfLast`** — 747×435 px, 27 dolu satır. Atlamadan okuyan: 19 experienced / 18 novice. **Göz verisi olan: 19 / 17** (P09'un göz verisi yok, aşağıya bkz.).
- **Code B: `InsertSort`** — 615×385 px, 29 dolu satır. Atlamadan okuyan: 18 experienced / 17 novice. Göz verisi olan: 18 / 17 (P09 bu kodu okumadı).
- Code B önce `Palindrome` idi (791×210 px, 18/18). 15 Aralık'ta sıralamadaki bir sonraki koda geçildi: Palindrome çok yatık; ekranda bir hücre ~2,9° yüksek, yarısı (1,4°) webcam fixation hatasından (1,8–2,2°) küçük, bakışlar dikeyde komşu hücreye kayabilir (İrem, DEC-83; DEC-101). InsertSort'ta hücre ~7,7° × 4,8°, yarım yükseklik 2,4° (LengthOfLast ile aynı).
- Ek kodlar (DEC-106, 15 Aralık): Code C `ArrayAverage`, Code D `DumpSorting`; bkz. `docs/dec-106-ek-kodlar.md`. `code_participants.csv` artık A–D kodlarını içerir.
- Gruplar: `yearsOfProgramming` medyanı **6,0 yıl**. 6'dan fazla → experienced (**19 kişi**), diğerleri → novice (**20 kişi**). Toplam 39 katılımcı.
- **Göz verisi:** P09'un (novice) OSF klasöründe `experiment_data.csv` yok; 39 klasörden yalnız bu eksik (Burcu, `osf -p 4hjbd ls`, 21 Aralık 2026; DEC-104). P09 kod sıralamasında sayılır (sıralama PsychoPy kayıtlarına dayanır), trending path'e girmez. `code_participants.csv`'deki `has_gaze` sütunu bunu gösterir. Kod başına göz verisi olan experienced/novice: A 19/17, B 18/17, C 17/16, D 18/15. Seçilen kodlar değişmez.
- Dataset'te hazır experienced/novice klasörü **yok** (DEC-87 açıklamasındaki "iki klasör, 19+19" veride bulunmadı). Gruplar `ProgrammingExperience.csv` anketinden kuruldu.
- Herkes 32 kodun hepsini okumadı: 39 kişinin 22'si 16–30 kod okudu (oturum süresi bitti). Bu yüzden kodlar arasında gerçek bir sayı farkı var.
- Koordinatlar (DEC-87 madde 3): bakış noktası ekranın **0–1 normalize** konumu (Tobii "display area"). Ekran 1920×1080. Kod görüntüsü ekran ortasında, **1:1 piksel** (PsychoPy `units='pix'`, `pos=(0,0)`). Dönüşüm: `x_kod = x·1920 − (960 − genişlik/2)`, `y_kod = y·1080 − (540 − yükseklik/2)`. Dataset'te satır/kelime koordinatı **yok**; satır sınırları görüntüden çıkarılmalı.

## Yöntem

1. Veri: OSF `4hjbd`, klasör `raw_data/` (7 Aralık 2026'da indirildi). Yalnızca küçük dosyalar: `ProgrammingExperience.csv`, `Demographics.csv`, her katılımcının PsychoPy kaydı `<id>_test_<tarih>.csv`. Göz verisi (`experiment_data.csv`) yalnızca Participant01 için incelendi; EEG (`.fif`) indirilmedi.
2. Gruplar: 39 katılımcının `yearsOfProgramming` medyanı; medyandan büyük → experienced.
3. Geçerli deneme: kod ekranda gösterilmiş ve cevap "Skipped" değil.
4. Kod puanı = min(experienced geçerli, novice geçerli). Eşitlikte: toplam geçerli, sonra medyan okuma süresi (kodun ekrana gelişinden input ekranına kadar).
5. Script: `experiments/dec-87/select_code.py` (stdlib, `--test` öz-kontrolü). Çıktılar (yalnızca anonim katılımcı numaraları ve sayılar):
   - `experiments/dec-87/ranking.csv`: 32 kodun sıralaması.
   - `experiments/dec-87/groups.csv`: 39 katılımcı, programlama yılı, grup.
   - `experiments/dec-87/code_participants.csv`: Code A–D'yi atlamadan okuyan her katılımcı (kod, grup, cevap, okuma süresi, göz verisi var mı: `has_gaze`). DEC-104 bu listeyi kullanır.
   ```
   python3 experiments/dec-87/select_code.py <raw_data klasörü> experiments/dec-87
   ```
   Katılımcı numarası = anket numarası. OSF klasörü genelde `ParticipantNN` (NN = numara); iki istisna: 19 → `Participant18`, 46 → `Participant46` (kayıt adı `048_test_...`).
6. Kaynak kod ve görüntü boyutları: GitHub `brains-on-code/NoviceVsExpert`, commit `4e99950` (2 Mart 2026), `CodeSnippets/Source`, `CodeSnippets/Snippets`.

## Ölçümler

İlk 7 ve son 4 kod (tamamı `experiments/dec-87/ranking.csv`):

| Kod | Gördü (E/N) | Atlamadı (E/N) | Puan | Medyan okuma (sn) |
|---|---|---|---|---|
| **LengthOfLast** | 19/19 | 19/18 | **18** | 63,0 |
| Palindrome (çıkarıldı, bkz. Sonuç) | 18/18 | 18/18 | 18 | 25,1 |
| **InsertSort** | 18/18 | 18/17 | **17** | 60,4 |
| ArrayAverage | 19/18 | 17/17 | 17 | 25,3 |
| Power | 16/19 | 16/19 | 16 | 32,5 |
| DumpSorting | 18/17 | 18/16 | 16 | 56,6 |
| CheckIfLettersOnly | 16/18 | 16/18 | 16 | 30,7 |
| … | | | | |
| SiebDesEratosthenes | 19/15 | 17/10 | 10 | 98,8 |
| BinomialCoefficient | 17/16 | 8/8 | 8 | 71,1 |
| RabbitTortoise | 18/17 | 9/7 | 7 | 89,2 |
| Ackerman | 19/17 | 6/14 | 6 | 88,4 |

- Duyarlılık: grup ölçütü `yearsOfJava` medyanı (3 yıl, 19/20) alınınca da ilk iki kod aynı (LengthOfLast 18/19, Palindrome 18/18); InsertSort 17 puanla yine üst sıralarda (Power, CheckIfLettersOnly ve ArrayAverage da 17).
- Ekran uygunluğu (DEC-83 ile aynı hesap: en büyük panel 1504×676 CSS px, 1536×864 görüntü alanı, 15.6" ekran): LengthOfLast hücre 8,3° × 4,8°; Palindrome 10,8° × 2,9°; InsertSort 7,7° × 4,8°. Yarım hücre yüksekliği: 2,4° / 1,4° / 2,4°.
- Participant01 göz verisi: 1.018.345 örnek, 4.073,5 sn, örnek arası 4 ms (~250 Hz). En az bir göz geçerli %98,1, iki göz %96,6.
- PsychoPy 2021.1.4, ekran yenileme ~60 Hz (PsychoPy kaydından).

## Sınırlamalar

- Sonuç makineye/sisteme bağlı değil: sayım saf Python, aynı girdi aynı çıktıyı verir.
- Sayım, "kodu gördü ve atlamadı" ölçütüne dayanır; her denemenin **göz verisi kalitesi** henüz kontrol edilmedi. Göz verisini kodlara bölmek için zaman işaretleri EEG `.fif` dosyalarında (yazarların `dataEvaluation/utils/preparers.py` kodu). Seçilen iki kod için bu kontrol ayrıca yapılmalı.
- Grup sınırı kendi seçimimiz (medyan); dataset'in hazır etiketi yok. Yıl sayısı kendi beyanı.
- Kimlik tutarsızlığı: `Participant46` klasöründeki kayıt `048_test_...`, ankette 46 var, 48 yok → 46 kabul edildi. `Participant18` klasöründeki kayıt `019_test_...` ve ankette 19 var → 19 kabul edildi.
- 15 katılımcının son denemesinde PsychoPy `participant` alanını boş bırakmış (oturum süre dolunca kapanmış). Bu denemeler tam (okundu + cevaplandı); kimlik dosyanın diğer satırlarından alındı.
- Göz takipçisi: **Tobii Pro Fusion, 250 Hz**, PsychoPy ile (Peitek vd. 2022, 3.5; Sude 21 Aralık doğruladı). EEG: LiveAmp 64. Fixation algoritması yazarlarda I2MC (4.2).
- Yazarlar 39 davetten 37 katılımcıyı analize aldı: biri bitirmedi (38), birinin göz takipçisi kalibre edilemedi (göz verisi yok, diğer veriler var), biri aykırı yanıt süreleri yüzünden çıkarıldı (4.1). Bizim sayım 39 kişinin PsychoPy kaydına dayanıyor; bu iki kişiden göz verisi olmayan P09'dur (göz verisi dosyası yok; DEC-104) ve `has_gaze = no` ile işaretlidir. Makaledeki aykırı değer kuralı (en yavaş ve en hızlı %5 yanıt süresi) bizim seçimde uygulanmadı.
- Kod seçimi iki ölçüte dayanıyor: (1) iki grupta en çok katılımcı (dataset), (2) webcam gaze hatasına göre hücre boyutu (ekran). (2) makineye bağlı: hücre açısı ekran boyutu ve oturma mesafesine göre değişir; hesap DEC-83'teki HP 15.6" ekran içindir.

## Todo

- [x] Code A/B katılımcı listesi grup başına (`code_participants.csv`, 8 Aralık 2026).
- [ ] Göz verisini koda bölme: `.fif` olay zamanları (sonra bakılacak, Sude 8 Aralık).
- [ ] Fixation tespiti kimde? Mehmet'e soruldu (8 Aralık).
- [ ] Seçilen iki kod için göz verisi kalitesi: `.fif` olay zamanları + geçerli örnek oranı (DEC-87 / DEC-104).
- [ ] 3×3 grid koordinatları (DEC-64, DEC-83): LengthOfLast 747×435, InsertSort 615×385 (Palindrome yerine).
- [ ] Final rapor dataset ve grup yöntemi metni (DEC-100) bu dosyadan alınır.

## SRS için cümle

> We used the eye-tracking data of Peitek et al. (2022), in which 39 programmers read up to 32 Java snippets. We split participants at the median of their self-reported years of programming (6 years; 19 experienced, 20 novice) and chose the two snippets read without skipping by the most participants in both groups, LengthOfLast (19/18) and InsertSort (18/17), because each snippet needs a novice and an experienced trending path and the smaller group limits both. The second-ranked snippet, Palindrome, was skipped because its wide layout makes a 3×3 cell only about 2.9° high on the Developer's screen, too small for webcam gaze error (1.8–2.2°). One novice (P09) has no eye-tracking file, so the trending paths of LengthOfLast use 19 experienced and 17 novice Developers (36 in total).

## Kaynaklar

1. Peitek, N., Bergum, A., Rekrut, M., Mucke, J., Nadig, M., Parnin, C., Siegmund, J., & Apel, S. (2022). Correlates of programmer efficacy and their link to experience: A combined EEG and eye-tracking study. In *Proceedings of the 30th ACM Joint European Software Engineering Conference and Symposium on the Foundations of Software Engineering (ESEC/FSE '22)* (pp. 120–131). ACM. https://doi.org/10.1145/3540250.3549084
2. Peitek, N., et al. (2022). *NoviceVsExpert* [Replication package]. GitHub. https://github.com/brains-on-code/NoviceVsExpert (commit 4e99950, 2 Mar 2026). CC BY-SA 4.0
3. Peitek, N., et al. (2022). *Raw data* [Data set]. OSF. https://osf.io/4hjbd (indirme: 7 Aralık 2026)
