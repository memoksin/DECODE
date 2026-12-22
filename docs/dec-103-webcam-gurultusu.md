# DEC-103 — Webcam büyüklüğünde fiksasyon hatası

## Sonuç

**DEC-102 ile ana karşılaştırma:** 1,8° hata eklenince LengthOfLast’ta dengeli doğruluk %59,72 → %57,53, Palindrome’da %51,52 → %48,33. Aşağıdaki ilk ölçüm DEC-115 referansıdır. İki yöntem test dizisini farklı işler.

1,8° medyan hata eklendiğinde karar verilenlerde dengeli doğruluk LengthOfLast’ta %64,47’den %58,32’ye düştü. Palindrome’da %44,23’ten %49,07’ye çıktı. İkincisinde novice grubunun doğru karar oranı %38,46’dan %25,53’e düştü. Artış, experienced yönündeki kaymanın iki grubu farklı etkilemesinden kaynaklanıyor. Gerçek webcam ile sınıflandırma henüz doğrulanmadı.

## Yöntem

16 Aralık 2026, Codex, Apple M4 Max, macOS 27.2.1, Python 3.12.14, NumPy 1.26.4. [Peitek ve ark. kaynakları, 71 kesit, STA-DS 8c3939e ve I-DT](dec-115-bas-pozisyonu.md#14-aralık-2026--peitek-gerçek-göz-verisiyle-kişi-dışarıda-sta). [Betik](../experiments/dec-103/noise.py) depo kökünden DEC-45 ortamında `python experiments/dec-103/noise.py` ile çalışır. Yerel Peitek kesitleri ve STA-DS gerekir.

75 px, 100 ms. Her kodda test kişisini iki grubun yol ve tolerans seçiminden çıkardık. Eğitim temiz kaldı. Testte her fiksasyona panel filtresinden önce bağımsız iki eksenli normal hata ekledik. Sıra ve süre sabit. [DEC-101](dec-101-gaze-hatasi-grid-hucresi.md) geometrisinde 360 px ≈ 6,2°. Eksen başına standart sapma = medyan radyal hata × (360 / 6,2) / √(2 ln 2). Aynı çekilişler dört ölçekte kullanıldı. Tohum 103, 30 tekrar. Eksik 09 ve temiz durumda üç panel içi fiksasyona ulaşamayanlar hep kararsız kaldı.

## Ölçümler

A LengthOfLast (37 kişi), B Palindrome (36 kişi). Satırlar 30 tekrarın toplamı. Her gerçek grup için tahmin sırası novice / experienced / kararsız. Son iki sütun grupların doğru oranlarının ortalaması (%). Tümünde kararsızlar başarısız sayıldı.

| Kod | Medyan | σ px | Novice | Experienced | Kapsama % | Kararda | Tümünde |
|---|---:|---:|---|---|---:|---:|---:|
| A | 0° | 0 | 240/240/60 | 120/450/0 | 94,59 | 64,47 | 61,70 |
| A | 1° | 49,3 | 153/336/51 | 66/499/5 | 94,95 | 59,80 | 57,94 |
| A | 1,8° | 88,8 | 131/351/58 | 60/509/1 | 94,68 | 58,32 | 56,78 |
| A | 2,2° | 108,5 | 135/350/55 | 61/503/6 | 94,50 | 58,51 | 56,62 |
| B | 0° | 0 | 150/240/150 | 180/180/180 | 69,44 | 44,23 | 30,56 |
| B | 1° | 49,3 | 94/279/167 | 110/280/150 | 70,65 | 48,50 | 34,63 |
| B | 1,8° | 88,8 | 96/280/164 | 106/281/153 | 70,65 | 49,07 | 34,91 |
| B | 2,2° | 108,5 | 101/267/172 | 117/260/163 | 68,98 | 48,21 | 33,43 |

### Ekip betiğiyle tekrar — DEC-102

16 Aralık 2026, Codex, aynı makine ve ortam. [team_noise.py](../experiments/dec-103/team_noise.py), `origin/main` anlık görüntüsü `7af7753b` içindeki DEC-102, DEC-68 ve DEC-63 ile çalıştırıldı. Bu dalda betikler yoksa ilgili sürümün `experiments` klasörünü argüman olarak ver. Örnek: `python experiments/dec-103/team_noise.py local/current/experiments`.

DEC-102 `leave_one_out` test kişisini çıkardı. `sta_path_builder` kalan kimliklerin temiz TSV satırlarından her eğitim grubunun yolunu oluşturdu. Aynı kimlik kümesinin yolu tekrar kullanıldı. Böylece yalnız test dizisi gürültülü. Eksik ve kısa kayıt kuralı, I-DT merkezleri ve çekilişler ilk deneyle aynı. DEC-104’ün I2MC çıkarımı bu karşılaştırmada kullanılmadı.

| Kod | Medyan | Novice | Experienced | Kapsama % | Kararda % | Tümünde % |
|---|---:|---|---|---:|---:|---:|
| A | 0° | 120/360/60 | 30/510/30 | 91,89 | 59,72 | 55,85 |
| A | 1° | 117/376/47 | 60/501/9 | 94,95 | 56,52 | 54,78 |
| A | 1,8° | 120/370/50 | 52/499/19 | 93,78 | 57,53 | 54,88 |
| A | 2,2° | 129/358/53 | 63/500/7 | 94,59 | 57,65 | 55,80 |
| B | 0° | 120/210/210 | 150/300/90 | 72,22 | 51,52 | 38,89 |
| B | 1° | 109/290/141 | 86/272/182 | 70,09 | 51,65 | 35,28 |
| B | 1,8° | 90/279/171 | 104/271/165 | 68,89 | 48,33 | 33,43 |
| B | 2,2° | 91/273/176 | 109/253/178 | 67,22 | 47,44 | 31,85 |

Sıfır hatada tek tekrar A için 34/37 karar, 21 doğru. B için 26/36 karar, 14 doğru. DEC-102 `sequence_of` ardışık aynı AOI’leri koruyor. DEC-115 içindeki STA-DS `getStringSequences` bunları birleştiriyor. Sentetik örnekte novice yolu ABC ve experienced yolu AAB iken AABC iki yola da %75 benziyor. Birleştirmeden sonra ABC için oranlar %100 ve %33,33. Bu fark tek başına gerçek sonuçlardaki değişimin nedeni olarak yorumlanamaz.

### 19 Aralık 2026 • Tekrar

Codex aynı yerel ortamda team_noise.py girişinden DEC-102 betiğini tekrar çalıştırdı. İki kod × dört seviye için sekiz karışıklık matrisi ve tabloda iki basamakla gösterilen oranlar eşleşti. Bu sonuçlar aynı referans göz izleme verisi ve aynı tohumla tekrarlanabilirliği gösteriyor.

## Sınırlamalar

Tekrarlar yeni kişiler değildir. Hata ölçeği pilot hedeflerinden yaklaşık aktarıldı. Gerçek kayma, baş hareketi, fiksasyon kaybı ve zamansal bağımlılık modellenmedi. Donanım işlem süresini etkiler, yapay hata ölçeği ekran geometrisine bağlıdır. B bu dalın tarihsel Palindrome verisidir. InsertSort’a genellenemez.

## Todo

Gerçek webcam kod okuma verisinde doğrula. Eğitim ve test dizilerinde ardışık tekrar kuralını sabitle. İlk tablonun sıfır hata koşulunda iki karışıklık matrisi de DEC-115 ile eşleşti.

## SRS için cümle

Under simulated fixation noise, classification performance varied by snippet and group. Report coverage alongside balanced accuracy.
