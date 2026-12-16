# DEC-113 — İlk kalibrasyondan sonra zaman ve baş hareketi

## Sonuç

9 Aralık’ta sabit başla 16/16, sonraki dört pozda toplam 31/64 (%48,44) hedef doğru hücredeydi. 5 Aralık’ta aynı sekiz hedef tekrarlandığında iki oturumda da yatay ve dikey medyan hata arttı. Gözlüğün bağımsız etkisi ölçülmedi.

## Yöntem

16 Aralık 2026, Codex. Mehmet’in [DEC-84](dec-84-fixation.md) ve [DEC-115](dec-115-bas-pozisyonu.md) kayıtları. M4 Max, macOS 27.2.1, dahili kamera, Python 3.12.14, NumPy 1.26.4. Her WebM’in saklanan L2CS-Net açılarını `fixations.read_gaze_csv` ile oku. JSON events içinden yalnız set=calib, round=1 ile `accuracy.fit_calibration` çalıştır. Tüm açılarda `fixations.fixations`, her turun eval olaylarında `accuracy.score` ve `accuracy.summary` kullan. Süre ilk turun son kalibrasyon hedefinin bitiminden itibaren. 5 Aralık ikinci kalibrasyon noktaları haritaya girmedi. DEC-115 A ham açı ortalaması kullanıyordu. Burada DEC-84 filtreli merkezi kullanıldı.

## Ölçümler

İlk kalibrasyon sırasıyla 404, 405, 406 kare. 112/112 hedefte fiksasyon var. Tüm ölçümler gözlüklü. 5 Aralık arkadan ışık, alttan kamera, yaklaşık 59 cm. 9 Aralık normal oda ışığı, başlangıç 60 cm, kamera açısı not recorded. 4. turda gözlükte yansıma var.

| UTC | Poz | Saniye | Medyan x/y hatası (% ekran) | Doğru hücre |
|---|---|---:|---|---:|
| 05 16-26 | Sabit | 0–16 | 1,6 / 4,6 | 7/8 |
| 05 16-26 | Sabit | 34–50 | 4,7 / 6,8 | 6/8 |
| 05 18-12 | Sabit | 0–16 | 5,5 / 3,0 | 5/8 |
| 05 18-12 | Sabit | 34–50 | 9,2 / 4,8 | 5/8 |
| 09 17-14 | Sabit | 0–32 | 2,3 / 6,2 | 16/16 |
| 09 17-14 | Sola yaslanma | 41–73 | 13,5 / 20,9 | 7/16 |
| 09 17-14 | Yaklaşma | 80–112 | 10,1 / 29,6 | 11/16 |
| 09 17-14 | Uzaklaşma | 126–158 | 14,9 / 17,0 | 6/16 |
| 09 17-14 | Sağa çevirme | 165–197 | 7,4 / 25,8 | 7/16 |

## Sınırlamalar

Tek kişi, tam ekran 3×3 nokta testi. Poz ve süre birlikte değişti. Günler arasında hedefler farklı. Kamera, mesafe ve ışık sonucu etkileyebilir. Bu ölçüm kalibrasyon kabul eşiği vermez.

## Todo

Aynı kişide aynı ışık ve hedeflerle gözlüklü ve gözlüksüz kayıt al. Her ikisinde de baş sabitken birkaç dakika sonra hedefleri tekrarla.

## SRS için cümle

The validation protocol should repeat the same targets after a delay with head position held constant.
