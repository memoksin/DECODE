# DEC-101 — Webcam gaze hatası 3×3 grid hücresinden büyük mü?

Durum: hesap yapıldı (9 Aralık 2026, İrem + agent). Grid ekranın tamamına kurulduğu varsayıldı; kod panelinin gerçek boyutu DEC-64 gelince güncellenecek.

## Sonuç

- **L2CS için evet, grid ekranın tamamını kaplıyorsa hata hücreden küçük.** Pilot ekranında (HP 15.6", 60 cm) bir 3×3 hücre **10,9° × 6,2°**. L2CS hatası 0,9°–2,2°, yani hücre yüksekliğinin %15–36'sı. AOI eşlemesi fixation'larla yapılacağı için geçerli değer DEC-84'ün fixation hatası: **1,8–2,2°** (hücre yüksekliğinin %29–36'sı). Hata hiçbir durumda yarım hücreyi geçmiyor, bu yüzden fixation en fazla **1 komşu hücreye** kayabilir.
- **Kayma yalnızca sınıra yakın fixation'larda olur.** Hücre ortasındaki fixation'lar doğru hücrede kalır. DEC-84'teki ölçüm de bunu gösteriyor: 16 gösterimin 12–13'ü doğru hücreye düştü, kaçanlar sınıra %3,3 uzaklıktaki noktalardı.
- **MediaPipe yetmez:** 3,4° hata, hücre yüksekliğinin yarısından büyük (0,55). Orta hücrede bile güvenli alan kalmıyor.
- **Asıl risk kod panelinin boyutu.** Grid ekranın yarısına (her iki yönde %50) kurulursa hücre 5,5° × 3,1° olur. O zaman DEC-84'ün fixation hatası (1,8–2,2°) yarım hücreyi geçer. L2CS fixation hatası için kod paneli ekranın en az **%60–75'i** olmalı.
- **Karar (şartlı):** 3×3 grid, kod paneli ekranın en az **%60**'ı olursa yeterli. SRS taslağında DECODE, MiroTalk içinde kameraların yanında bir yan panel olarak çizildi (`docs/srs/srs-1.4.1.2-taslak.md`). Böyle dar bir panelde hata yarım hücreyi geçebilir. Bu yüzden kod paneli boyutu DEC-83 (Code View) tasarımının girdisi. Panel %60'tan küçük kalırsa grid kararı (DEC-110) tekrar konuşulmalı.

## Yöntem

- Hücrenin fiziksel boyutu = ekran boyutu × panel oranı / 3. Açı = 2·atan(boyut / 2 / mesafe), ekran ortası için.
- Hata değerleri yeni ölçülmedi; DEC-39 ve DEC-84 bulgu dosyalarından alındı.
- **Güvenli alan:** Orta hücrede, `e` derecelik hatanın fixation'ı başka hücreye taşıyamayacağı alan = (1 − 2e/genişlik) × (1 − 2e/yükseklik). Hata iki eksene de tam uygulandı. Bu en kötü durumdur, çünkü DEC-39 yalnız toplam hatayı veriyor.
- **Yarım hücre koşulu:** Hata yarım hücreden küçükse hücre ortasında her zaman güvenli bir alan kalır ve kayma en fazla 1 hücredir.
- Kod: `experiments/dec-101/cell_size.py` (yalnız stdlib, `--test` self-check). Çıktı: `experiments/dec-101/results-2026-12-09.md`. Python 3.12.10 (uv 0.13.9), Windows 11 Pro 10.0.26200, HP ProBook 450 G10.

## Ölçümler

Hesap 9 Aralık 2026'da yapıldı (İrem + agent). Ekran boyutları ve mesafeler kaynak bulgu dosyalarından alındı.

| Ekran | Kaynak | Boyut | Mesafe | 3×3 hücre (tam ekran) | 3×3 hücre (ekranın %50'si) |
|---|---|---|---|---|---|
| HP ProBook 450 G10, 15.6" | DEC-39 | 34,5 × 19,4 cm | ~60 cm (cetvel, ±3 cm) | 10,9° × 6,2° | 5,5° × 3,1° |
| MacBook Pro 16" | DEC-84 | 34,9 × 21,9 cm (16,2" köşegen ve 1728×1084 oranından) | ~59 cm (karış) | 11,3° × 7,1° | 5,6° × 3,5° |

HP ekranı, grid tam ekranda:

| Hata | Kaynak | ° | Hata / hücre yüksekliği | Orta hücrede güvenli alan (en kötü durum) |
|---|---|---|---|---|
| L2CS, nokta başına medyan | DEC-39 | 0,9 | 0,15 | %59 |
| L2CS, kare medyanı | DEC-39 | 1,3 | 0,21 | %44 |
| L2CS, fixation medyanı (16:26) | DEC-84 | 1,8 | 0,29 | %28 |
| L2CS, fixation medyanı (18:12) | DEC-84 | 2,2 | 0,36 | %17 |
| MediaPipe, nokta başına medyan | DEC-39 | 3,4 | 0,55 | %0 |
| L2CS, kare p95 | DEC-39 | 3,5 | 0,57 | %0 |

Hatanın yarım hücreden küçük kaldığı en küçük kod paneli (ekranın oranı, her iki yönde):

| Hata | HP 15.6" | MacBook 16" |
|---|---|---|
| L2CS 0,9° | %30 | %30 |
| L2CS 1,3° | %45 | %40 |
| L2CS 1,8° | %60 | %55 |
| L2CS 2,2° | %75 | %65 |
| MediaPipe 3,4° | tam ekran bile yetmez | %100 |

- **Ölçümle karşılaştırma (DEC-84, 16:26 kaydı):** fixation hatası x'te %3,1, y'de %6,0 (ekran oranı). Hücre ekranın %33,3'ü olduğuna göre bu, hücrenin 0,09 ve 0,18'i. Ayrı eksenlerle hesaplanan güvenli alan ~%52, en kötü durum hesabından (%33) daha iyi. Gerçek isabet (12/16) de bu yüzden en kötü durumdan yüksek.

## Sınırlamalar

- **Kod panelinin boyutu bilinmiyor.** DEC-64 (hücre koordinatları) henüz çıkmadı. Tüm sonuç grid'in ekranın tamamını kapladığı varsayımına dayanıyor. %50 satırı yalnız bir "ya şöyle olursa" senaryosu; gerçek panel boyutu değil.
- **Hatalar başka koşullardan:** tek kişi, tek kayıt, kalibrasyonla aynı oturum (DEC-39, DEC-84). Gözlük, baş hareketi ve zamanla kayma etkisi ayrıca ölçülecek (DEC-113). DEC-84'te kalibrasyondan ~35 sn sonra hata arttı.
- **Kenar hücreler:** hesap orta hücre için. Kenar hücrelerin dış tarafında komşu yok, orada kayma olmaz. Ama kalibrasyon kenara uzanmıyorsa kenarda hata büyür (DEC-84).
- **Açı ekran ortası için hesaplandı.** Ekran kenarındaki hücreler gözden biraz daha uzak, açıları %1–2 daha küçük.
- **Makineye bağımlı mı:** derece hesabı ekran boyutuna ve mesafeye bağlı; olması gereken de bu. 13–14" laptopta aynı mesafede hücre daha küçük olur, hata payı azalır. Mesafe ölçümü ±3 cm belirsiz, derece değerleri bundan ~%5 etkilenir.

## Todo

- [x] DEC-39 ve DEC-84 hatalarını al, hücre boyutunu dereceye çevir, yan yana yaz.
- [ ] DEC-83'te kod panelini en az ekranın %60'ı olacak şekilde tasarla.
- [ ] DEC-64 gelince kod panelinin gerçek boyutuyla tabloyu güncelle (`cell_size.py` içinde panel oranı).
- [ ] Panel ekranın %60'ından küçükse ekibe haber ver: grid kararı (DEC-110: 2×2 / 3×3 / 4×4) etkilenir.

## SRS için cümle

Pilot ekranında (15.6", ~60 cm) ekranın tamamına kurulan 3×3 grid'in bir hücresi 10,9° × 6,2° görüş açısına denk gelir. L2CS-Net'in ölçülen hatası (0,9°–2,2°) hücre yüksekliğinin %15–36'sı olduğu için bir fixation en fazla komşu hücreye kayabilir ve bu yalnızca hücre sınırına yakın fixation'larda olur. MediaPipe'ın hatası (3,4°) ise yarım hücreden büyüktür. Bu nedenle kod paneli ekranın en az %60'ını kaplamalıdır. (DEC-83 bitince "tasarlanmıştır" olarak güncellenecek.)
