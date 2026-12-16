# DEC-103 — Webcam büyüklüğünde fiksasyon hatası

## Sonuç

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

## Sınırlamalar

Tekrarlar yeni kişiler değildir. Hata ölçeği pilot hedeflerinden yaklaşık aktarıldı. Gerçek kayma, baş hareketi, fiksasyon kaybı ve zamansal bağımlılık modellenmedi. Donanım işlem süresini etkiler, yapay hata ölçeği ekran geometrisine bağlıdır. B bu dalın tarihsel Palindrome verisidir. InsertSort’a genellenemez.

## Todo

DEC-102 betiği kullanılabilir olduğunda aynı kesitlerde karşılaştır. Burada DEC-115 reference.py kullanıldı. Sıfır hatada iki karışıklık matrisi de DEC-115 ile eşleşti.

## SRS için cümle

Under simulated fixation noise, classification performance varied by snippet and group. Report coverage alongside balanced accuracy.
