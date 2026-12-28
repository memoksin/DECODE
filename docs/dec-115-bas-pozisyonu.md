# DEC-115: Baş pozisyonu ile gaze eşlemesi

Durum: baş hareketli kayıt alındı ve donmuş kurala göre değerlendirildi (9 Aralık 2026). Sonuç: C ile A **eşit**. Aşağıdaki "Ön kayıt" bölümü kayıttan önce yazıldı ve dondu (8 Aralık 2026, commit tarihi kanıt).

## Ön kayıt (kayıttan önce donduruldu)

**Neden:** Yöntem C ilk olarak affine eşlemeyle denendi, eski pilotlarda A'dan 1–3 hücre kötü çıktı. Aynı kayıtlarla bakılarak ridge'e çevrildi ve A ile eşitlendi. Bu yüzden eski iki pilot (`pilot-2026-12-05T16-26-22`, `T18-12-48`) **ayar verisi** sayılır. Temiz test baş hareketli yeni kayıttır.

**Donmuş yöntemler** (`experiments/dec-115/compare.py`, commit `0ec67771`):
- A: L2CS (yaw, pitch) → ridge quadratic (`dec39.fit`) → ekran %.
- B: (yaw, pitch, göz x, y, z) → aynı ridge.
- C0: göz kalibrasyondaki medyan konumunda sabit; bakış ışını × kamera düzlemi (z = 0) → aynı ridge.
- C: aynı, ama her fixation'da gözün o anki konumu (`head.py`).
- Hepsi yalnız kalibrasyon noktalarıyla (1. tur, baş sabit) kurulur. Fixation'lar bir kez, L2CS açılarında bulunur (DEC-84 ayarları: 5 kare medyan, I-DT 3°, 100 ms).

**Donmuş ayar:** `head.py` görüş açısı varsayılan 70°. Kayıtta cetvelle ölçülen mesafe varsa tek kural şu: görüş açısı, 1. turdaki medyan göz uzaklığı ölçülen mesafeye eşit olacak şekilde seçilir. Bu değişiklik raporda yazılır ve 70° ile sonuç da verilir.

**Ölçüt:** 2–5. turlar (baş hareketli, 4 × 16 = 64 eval noktası): doğru 3×3 hücre sayısı (birincil), medyan hata x / y (% ekran). 1. tur ve tur bazında sonuçlar da verilir. 6. tur (başı ekrandan çevirme): fixation'ların ekran dışı veya yüz yok sayılma oranı.

**Karar kuralı:** C, A'dan "daha iyi" sayılır ancak ve ancak 2–5. turlarda doğru hücre sayısı A'dan en az 6 fazla (64'te ~%10) **ve** medyan hata x ile y'nin ikisi de A'dan düşükse. 6'dan küçük fark "eşit" yazılır (16 noktalık turlarda 1–3 fark gürültü düzeyinde, DEC-84). Kayıttan sonra herhangi bir yöntem değişikliği yapılırsa ayrı satırda "kayıttan sonra değişti" diye raporlanır; donmuş sonuç da yanında kalır.

## Sonuç: baş hareketli kayıt (9 Aralık 2026, kayıt Mehmet, analiz agent)

**Karar (donmuş kural):** 2–5. turlarda C 33/64, A 32/64 doğru hücre. Fark +1, eşik 6. Bu yüzden C, A'dan **daha iyi değil, eşit**. Medyan hata C'de düşük (x 7,3 / y 20,5 %), A'da daha yüksek (x 11,1 / y 22,3 %). Ama hücre şartı sağlanmadığı için karar değişmiyor. HFOV 68° (kural) ve 70° aynı kararı veriyor.

**Kayıt:** `experiments/dec-39/rec/pilot-2026-12-09T17-14-51` (git'te yok). Mesafe 60 cm (cetvel), gözlük var, normal oda ışığı, akşam. Sayfa tam ekran değildi: görüntü alanı 1728×1084 (ekran 1728×1117). Noktalar bu alana göre çizildi, analiz de aynı alanı kullanıyor. 249 sn, 7 483 kare. Yönerge sayfası Boşluk ile onay bekliyor (commit `1e54d992`, kayıttan önce).

**HFOV kuralı:** 1. turda medyan göz uzaklığı 70°'de 57,8 cm çıktı. 60 cm'ye eşitlemek için HFOV = 68,0°.

| Tur (baş) | A | B | C0 | C (68°) | C err x/y (%) | A err x/y (%) |
|---|---|---|---|---|---|---|
| 1 sabit (kalibrasyon turu) | 16/16 | 3/16 | 16/16 | 15/16 | 3,1 / 7,6 | 2,6 / 6,0 |
| 2 sola yaslan | 7/16 | 2/16 | 7/16 | 5/16 | 6,6 / 31,9 | 13,6 / 20,7 |
| 3 yaklaş | 12/16 | 2/16 | 11/16 | 11/16 | 5,6 / 9,7 | 10,3 / 29,0 |
| 4 uzaklaş | 6/16 | 2/16 | 6/16 | 8/16 | 15,6 / 19,2 | 14,9 / 16,7 |
| 5 sağa çevir | 7/16 | 2/16 | 7/16 | 9/16 | 8,2 / 24,1 | 7,4 / 25,9 |
| **2–5 toplam** | **32/64** | – | – | **33/64** | **7,3 / 20,5** | **11,1 / 22,3** |

- Baş hareketi doğruluğu çok düşürüyor: A, 1. turda 16/16, hareketli turlarda 32/64 (%50).
- C, yaklaşma turunda y hatasını 29,0 → 9,7 %'e indiriyor (hücre sayısı aynı). Uzaklaşma ve sağa çevirmede +2 hücre, sola yaslanmada −2. Yön tutarlı değil.
- B yine çöktü (2/16): kalibrasyonda baş sabit, göz konumu katsayısı öğrenilemiyor (eski pilotlarla aynı).
- 6. tur (ekran dışına bakma, yalnızca Boşluk'tan sonraki 8 sn): sola 22 fixation'ın 19'u (%86), sağa 31'in 31'i (%100) ekran dışına düştü (A eşlemesi). Yüz hiçbir karede kaybolmadı.

**Kare kontrolü (agent, video kareleri, 9 Aralık):** En kötü 14 noktanın ve 4. turun tüm noktalarının kareleri gözle incelendi.
- Kişi hatası bulunmadı: gözler her noktada hedefin yönüne bakıyor (aşağı hedefte aşağı, yukarı hedefte yukarı). Hiçbir nokta çıkarılmadı.
- 3. tur (yaklaş): yüz kameraya çok yakın, gözler aşağı hedeflerde belirgin aşağıda. A'nın y hatası (hedef 0,95 → tahmin 1,3–2,0) beklenen baş etkisi: yakında aynı nokta için daha büyük açı gerekiyor. C bunu kısmen düzeltiyor.
- 4. tur (uzaklaş): gözlüğün sol camında (kişinin sağ gözü) ekranın parlak yansıması var ve göz bu turda çoğu karede yansımanın altında. Uzaklaşınca göz görüntüde küçülüyor. 4. turdaki hatanın bir kısmı buna bağlı olabilir; ölçülmedi.
- 6. tur, sola bakma: kişi başını net çevirmedi. Karelerde baş kameraya yakın kalıyor, gözler aşağı ve yana bakıyor. Mehmet'e göre bu sırada klavyede ses tuşunu arıyordu, çünkü ses kısıktı. Bu yüzden "sola bak" ölçümü temiz değil. Sağa bakma temiz: baş net çevrili.

**Ortam:** MacBook Pro (Apple M4 Max), dahili "MacBook Pro Kamerası" 1920×1080 @ 30 fps, macOS 27.2.1, Chrome 159. L2CS-Net CPU'da 336,5 ms/kare. MediaPipe 0.10.21, OpenCV 4.11.0, PyTorch 2.5.1. L2CS süresi makineye bağlı; doğruluk sonuçları bu kamera, gözlük ve oda için geçerli.

**Sınırlamalar:**
- Tek kişi, tek kayıt, gözlüklü. Tur başına 16 nokta; ±2 hücre gürültü düzeyinde (DEC-84).
- 4. turda gözlük yansıması, 6. turda sola bakma kusurlu. İkisi de kayıttan sonra fark edildi; donmuş sonuç değiştirilmedi.
- Kayıt tam ekran değildi (33 px kısa); etkisi beklenmiyor.

## Todo

- [ ] Gözlük yansıması (ileri tarih, DEC-113): 4. turda ekran yansıması gözü kapattı. Aynı protokolü gözlüksüz ya da yansımasız (ekran parlaklığı, açı) tekrar et ve hatayı karşılaştır.
- C `fixations.py`'ye eklenmedi: kazanç eşiği (+6 hücre) tutmadı (karar Mehmet, 9 Aralık 2026).

## Ayar verisi: eski pilotlar (baş sabit, 7–8 Aralık 2026, agent)

| Kayıt | A | B | C0 | C |
|---|---|---|---|---|
| 16:26 | 12/16 | 11/16 | 12/16 | 12/16 |
| 18:12 | 13/16 | 9/16 | 13/16 | 13/16 |

- B aşırı uyuyor: kalibrasyonda baş sabit, göz konumunun katsayısı öğrenilemiyor.
- C, baş sabitken A'yı bozmuyor (sağlamlık kontrolü). Hareketli veride kazanç beklenir; ölçülmedi.
- "Baş sabit" kayıtlarda bile göz konumu 5–95 % aralığında x/y ~1,5–2 cm, z ~6 cm oynadı (`head.py` özeti; z'nin bir kısmı iris ölçüm gürültüsü olabilir).
- `head.py` (MediaPipe 0.10.21, M4 Max CPU): 7,4 ms/kare. Göz arası mesafe 6,5 cm; 16:26 kaydında kamera uzaklığı 59 cm (elle karışla ~59 cm, DEC-84).

## Kaynaklar (web scout'ları, 7 Aralık 2026; kontrol edilecek)

Rapor yazılırken her künye açılıp kontrol edilecek. Scout'un Jung et al. (2014) künyesi bozuk geldi; burada yok.

- Krafka, K., et al. (2016). Eye tracking for everyone. *CVPR*. (yüz konumu/boyutu girdi olarak)
- Falch, C. (2024). Webcam-based gaze estimation for computer screen interaction. *Frontiers in Robotics and AI*. https://doi.org/10.3389/frobt.2024.1369566 (geometrik ışın–ekran izdüşümü, 4 nokta)
- Papoutsaki, A., et al. (2016). WebGazer: Scalable webcam eye tracking using user interactions. *IJCAI-16*, 3839–3844.
- Chen, A., et al. (2021). Webcam-based online eye-tracking for behavioral research. *Judgment and Decision Making, 16*(6), 1485–1505. (yarıda yeniden kalibrasyon)
- Ablavatski, A., et al. (2020). Real-time pupil tracking from monocular video for digital puppetry. arXiv:2006.11341. (iris ~11,7 mm; künye bellekten, kontrol edilecek)

## Ek deney — Poz değişince dört hedefle yeniden kalibrasyon (12 Aralık 2026)

### Sonuç

Donmuş karşılaştırma yukarıda korunuyor. DEC-84 [accuracy.cell](../experiments/dec-84/accuracy.py) ekran dışı koordinatları en yakın kenara kırpıyor. Örneğin x = %130, y = %50 sağ orta hücrede doğru sayılabiliyor. DEC-66 [to_aoi.cell_of](../experiments/dec-66/to_aoi.py) ise panel dışını eliyor. Tam ekranı panel alıp dışarıdaki hedef tahminlerini hata sayınca A'nın 32 isabetinden 12'si, C'nin 33 isabetinden 18'i kayboluyor. Bu ölçütte C'yi devreye almak için gerekçe yok.

### Yöntem

Mehmet'in 9 Aralık kaydının yukarıdaki ortamda üretilen CSV'lerini Codex yeniden puanladı. Python 3.12, NumPy 1.26.4 ve 2.5.5 aynı tabloyu verdi. Video ve ağlar tekrar çalıştırılmadı.

```sh
python experiments/dec-115/anchors.py experiments/dec-39/rec/pilot-2026-12-09T17-14-51.webm
```

[Deney](../experiments/dec-115/anchors.py) DEC-115 fixation'larını ve DEC-84 hedef pencerelerini kullanıyor. Her poz için dört bilinen hedefte süre ağırlıklı ortalama yaw/pitch ile iki boyutlu afin dönüşüm öğreniliyor. Aynı turdaki diğer 12 hedefte A, C ve yeni dönüşüm test ediliyor. A ve C yalnız ilk tur kalibrasyonunu kullanıyor. Ekran dışı kontrolü her hedefin süre ağırlıklı ortalamasına uygulanıyor. Tek tek fixation'ların AOI doğruluğu ayrıca ölçülmeli.

### Ölçümler

| Ayrılan hedefler | Yöntem | Doğru | Ekran dışı | Medyan mutlak x / y hatası (% genişlik / yükseklik) |
|---|---|---:|---:|---:|
| Yok, 2–5. turlar | A | 20/64 | 18 | 11,14 / 22,30 |
| Yok, 2–5. turlar | C | 15/64 | 24 | 7,24 / 20,44 |
| Her turun ilk dördü | A | 15/48 | 14 | 9,71 / 22,30 |
| Her turun ilk dördü | C | 14/48 | 16 | 7,42 / 18,75 |
| Her turun ilk dördü | Afin | 17/48 | 11 | 7,73 / 13,12 |
| Her turun dört köşesi | A | 15/48 | 10 | 10,15 / 23,04 |
| Her turun dört köşesi | C | 10/48 | 14 | 6,68 / 21,11 |
| Her turun dört köşesi | Afin | 28/48 | 6 | 5,11 / 8,35 |

Eksik hedef yok. Köşe kalibrasyonunda sola yaslanma 9/12, yaklaşma 8/12, uzaklaşma 2/12, sağa çevirme 9/12. Uzaklaşma en zayıf koşul. Yansıma ile gözün görüntüde küçülmesinin etkileri ayrıştırılmadı.

### Sınırlamalar

Tek kişi, tek kamera, keşif analizi. Köşeler (%5 ve %95) bazı test noktalarından sonra gösterildi. İlk dört ve köşe deneylerinin test kümeleri farklı. Kalibrasyon hedefleri, dönüşüm tipi ve kalibrasyon zamanı birlikte değişti. Kazancı tek bir etkene bağlayamayız. Hareketli başta sabit 60 cm ile derece hesabı yanıltıcı olur. Medyan hata üst sınır vermez. DEC-101'deki yarım hücre hesabı tek başına güvence sağlamaz.

### Todo — mühendislik sırası

1. **Ölçüm.** Eski skoru karşılaştırma için sakla. Yeni deneylerde gerçek kod paneli sınırlarını ve zamanını kaydet. Panel dışı, yüz kaybı ve düşük güveni ayrı say. Tüm hedeflerde isabeti, geçerli veri oranını ve yalnız geçerli tahminlerde hatayı birlikte ver. AOI'ye zorla yuvarlamadan önce ham konumu sakla. DEC-84 yüzsüz kareleri silip kalanları yumuşatıyor. Uzun boşlukta filtre ve I-DT penceresini sıfırla. İki sabit bakışı yüz kaybı üzerinden birleştirmeyen bir test ekle.
2. **Poz ve kalibrasyon.** İlk dokuz hedefi koru. Yeni kayıtta her pozun başında dört köşeyi göster, sonra bağımsız ve rastgele aynı hedefleri ölç. İlk tur afin, ilk tur ridge, poz başına yalnız kayma düzeltmesi ve poz başına afin yöntemlerini eşleştir. Poz değişimini göz orta noktası, derinlik oranı ve baş dönüşüyle izle. Tekrar kalibrasyon eşiğini ayrı geliştirme kayıtlarında yanlış alarm ve kaçırma maliyetiyle seç. Bilinen doğrulama hedefi olmadan tahmin edilen AOI'yi eğitim etiketi yapma.
3. **Yüz ve 3B.** RetinaFace yüz kutusu buluyor. Kimlik eşlemesi gerekmiyor. head.py sabit 11,7 mm iris çapı ve yaklaşık odak uzaklığı kullanıyor. compare.py ışını z=0 düzlemiyle kesiştiriyor. Baş dönüşü ölçülse de C bunu açıkça kullanmıyor. Önce kalibre edilmiş bir cihazda kamera iç parametrelerini, distorsiyonu ve ekranın kamera koordinatlarındaki konumunu ölç. İki gözün görüntüsünü baş pozuna göre normalize et. Göz bazında yansıma, kırpma ve netlik kalitesini ölç. Her göz için ışın başlangıcı o, yön d, ekran normali n ve düzlem noktası p ile kesişim o + d·(n·(p−o))/(n·d). Paralel ve geriye giden ışınları reddet. Ekran eksenlerine izdüşürüp güvenle ağırlıklandır. L2CS tek yüz yönü üretiyor, iki bağımsız ışın için ayrı göz çıktılı model gerekir. Kişiye özel küçük düzeltmeyi [FAZE](https://openaccess.thecvf.com/content_ICCV_2019/papers/Park_Few-Shot_Adaptive_Gaze_Estimation_ICCV_2019_paper.pdf) yaklaşımıyla ayrı deney olarak kıyasla. Cihaz geometrisi bilinmeyen uzaktan oturumlarda 2B kontrol grubunu koru.
4. **Hız.** [DEC-62](dec-62-makine-bagimliligi.md) M4 Max MPS üzerinde her 10 karede aramayla 70,5 → 22,9 ms/kare ölçtü. Ara karelerde kutuyu yüz işaretleriyle güncellemeyi ve iz kaybında hemen yeniden aramayı sabit 10 kareyle karşılaştır. Kamera örneklerini atlama. Çözme, yüz, göz, eşleme ve filtre dahil toplam süreyi, P95 gecikmeyi ve kuyruk büyümesini ölç. 30 fps için ortalama bütçe 33,3 ms/kare. Merkezli beş karelik filtre canlıda iki kare ileriye bakar. Çevrimdışı toplu işlem süresini canlı gecikmeden ayır.
5. **Doğrulama.** Aynı kişide eşzamanlı referans cihaz ve webcam, ortak zaman işaretleri, farklı günler, gözlük, ışık, farklı kamera ve baş hareketi. Kalibrasyon ve test hedeflerini ayır. Katılımcı bazında ayrılmış testte açısal hata medyanı ve P95, sabit hedefte ardışık örnek farklarının RMS'i, veri kaybı, 3×3 karışıklık matrisi ve STA yol farkını ölç. Güven aralıklarını katılımcı bazında hesapla. Referansla fark için kabul sınırını testten önce belirle. Ham ve filtrelenmiş sonuçları ayır.

### SRS için cümle

> In an exploratory replay of one participant’s recording, fitting a separate affine map per head pose using four corner targets increased correct 3×3 assignments from 15 to 28 of 48 held-out targets. Prospective validation is pending.

### Kaynaklar

- Kaduk, T., Goeke, C., Finger, H. ve König, P. (2024). [Webcam eye tracking close to laboratory standards: Comparing a new webcam-based system and the EyeLink 1000](https://doi.org/10.3758/s13428-023-02237-8). Behavior Research Methods, 56, 5002–5022. Webcam için genel hata 1,4°. DECODE ile ortak protokol yok.
- Park, S., De Mello, S., Molchanov, P., Iqbal, U., Hilliges, O. ve Kautz, J. (2019). [Few-Shot Adaptive Gaze Estimation](https://openaccess.thecvf.com/content_ICCV_2019/papers/Park_Few-Shot_Adaptive_Gaze_Estimation_ICCV_2019_paper.pdf). ICCV.
- Tobii AB. [Tobii Pro Fusion, Technical specifications](https://www.tobii.com/products/eye-trackers/screen-based/tobii-pro-fusion), erişim 12 Aralık 2026. İdeal koşullarda 0,3° doğruluk, ham 0,2° RMS hassasiyet, sürüme göre en çok 250 Hz.

## 30 FPS deneyi — 12 Aralık 2026

### Sonuç

MediaPipe yüz ağından tek geçişte yüz kutusu, gözler ve poz çıkarıldı. L2CS-Net aynı karede bu kutuyu kullandı. Ek RetinaFace araması gerekmedi. Poz değiştiğinde ilk kalibrasyondan öğrenilen 3B ışın eşlemesine geçiş, aynı yüz kutusundaki sabit afin eşlemeye göre hareketli hedeflerde **8/64 → 23/64** kazandırdı. Sabit başta ikisi de **35/48**. Bu karşılaştırma yalnız yeni, geçmiş kareleri kullanan iki yöntem arasında. Eski çevrimdışı A yöntemi hareketli hedeflerde 20/64 idi.

### Yöntem

- [stream.py](../experiments/dec-115/stream.py) videoyu kare atlamadan sıralı çözer. FaceLandmarker IMAGE, 478 işaretin sınır kutusu, RGB 224×224 kırpma, L2CS paketi içinde 448×448 giriş, ResNet50 Gaze360, MPS. İrislerin iki ayrı konumu ve kapak açıklıkları kaydedilir. Ağ tek bakış yönü verir.
- [L2CS-Net 4a0f978](https://github.com/edavalosanaya/L2CS-Net/tree/4a0f978d5b4c426a7d37022d8c927d6ea031dcb6/l2cs) yerel kaynak denetimi. model.py önce yaw sonra pitch döndürürken pipeline.py bunları pitch, yaw diye alıyor. Eski CSV şeması korundu. Üç kayıtta yatay hedef hareketini pitch sütunu izliyor. Yeni ışına girişte sıra çevrildi. İki açıyı da öğrenen A için sütun adları tek başına sorun oluşturmuyor. Eski C sonucu korunuyor.
- [online.py](../experiments/dec-115/online.py) ilk dokuz hedefin her birinde medyan açı ve düzeltilmiş ışın kesişimi için ayrı afin harita kurar. Son beş örneğin medyanını kullanır. Takip kaybı veya 80 ms üzeri boşlukta geçmişi siler. Derinlik ilk kalibrasyon medyanından %15 veya yatay/dikey konum 3 cm üzerinde 500 ms boyunca değişirse ışın haritasına geçer. Bu eşikler aynı üç kayıt incelendikten sonra seçildi. Dört yeni hedef verilirse yerel açı haritasına geçer. Otomatik kalibrasyon çağrısı henüz yok.
- [evaluate.py](../experiments/dec-115/evaluate.py) çevrimiçi ve çevrimdışı sonuçları ayrı hesaplar. İlk tur kalibrasyonuyla yetinir. 5 Aralık'taki ikinci kalibrasyon kullanılmaz. Ekran dışı ve kayıp tahminler isabet sayılmaz. Çevrimiçi hedef puanı ilk 500 ms sonrasındaki tahminlerin medyanıyla, kare puanı o aralıktaki tüm karelerle hesaplanır. Poz bayrağı pencerenin yarısından fazlasında açıksa hedef işaretlenir. Çevrimdışı puan DEC-84 fixation sürelerini kullanır, boşluklarda I-DT yeniden başlatılır.

### Ölçümler

Kayıtlar Mehmet, analiz Codex. MacBook Pro M4 Max dahili kamera 1920×1080, yaklaşık 30 Hz, macOS 27.2.1 (kayıt bilgisi), PyTorch 2.5.1, MediaPipe 0.10.21, OpenCV 4.11.0, Python 3.12. Kamera ve bilgisayar aynı. Üç dosyada 11.747 kare ve sıfır boş yüz kutusu. İlk 10 kare süre dağılımından çıkarıldı. Birim ms/kare.

| Pilot | Kare | Çözme ve yüz ort. | Açıya kadar ort. | P95 | 33,33 ms üstü | Maks. |
|---|---:|---:|---:|---:|---:|---:|
| 5 Aralık 16-26-22 | 2133 | 8,71 | 26,04 | 27,97 | %0,19 | 84,21 |
| 5 Aralık 18-12-48 | 2131 | 8,66 | 25,63 | 27,81 | %0,19 | 59,62 |
| 9 Aralık 17-14-51 | 7483 | 8,73 | 25,83 | 27,87 | %0,32 | 93,80 |

İlk geçiş yalnız açıya kadardı. 5 Aralık 16-26-22 dosyasında poz bayrağı ve tek afin harita dahil tekrar 25,62 ms ortalama, 27,88 ms P95 verdi.

**Son hız testi, 9 Aralık videosu.** Çözmeden poz kontrolü, iki eşleme, geçmiş filtresi ve 3×3 hücre kararına kadar 7483 kare işledi. İlk 10 kare hariç ortalama 26,33 ms, P95 28,17 ms, P99 30,88 ms, en yüksek 109,19 ms. 7473 karenin 51'i (%0,68) 33,3 ms'yi aştı. 30 Hz sabit gelişle tek işçi kuyruk simülasyonu P95 28,61 ms. Çözme ve yüz bölümü ortalama 8,87 ms. Kaydedilen koordinatlar, hücre ve poz bayrağı 7483 karede CSV'den tekrar hesaplanıp eşleşti. Süreler fixation gruplamasını içermiyor.

| Çevrimiçi karşılaştırma | Sabit hedef | Değişen poz | Değişen poz, kare | Dışarıda hedef | Medyan mutlak x/y hatası, hareketli (%) |
|---|---:|---:|---:|---:|---:|
| Sabit harita | 35/48 | 8/64 | 406/2880 | 27 | 14,19 / 28,80 |
| Pozla geçiş | 35/48 | 23/64 | 1037/2880 | 18 | 7,09 / 12,57 |

Poz göstergesi sabit 0/48, hareketli 64/64 hedefte açık. Bunlar dört pozdan gelen pencereler, 64 bağımsız hareket yok. Sabit kare isabetleri sırasıyla 502/720, 441/721 ve 603/721.

| Çevrimdışı, hareketli 64 hedef | A | Eski C | Eksen düzeltmesi | Yalnız derinlik |
|---|---:|---:|---:|---:|
| Eski RetinaFace CSV | 20 | 15 | 22 | 27 |
| Yeni MediaPipe kırpması | 14 | 18 | 24 | 14 |

- Yalnız derinlik kazancı kırpmaya bağlı. MediaPipe ile göz açıklığına göre ağırlıklı iris ofsetleri 12/64, bunlarla A'nın eşit ağırlıklı ortalaması 18/64. İki gözün açıklığı da kalibrasyon medyanlarının %60'ından düşükken kare elemek 216 kareyi çıkardı, eksen düzeltmesi 24/64 kaldı. Bunlar varsayılan yapılmadı.
- Yeni kırpma, geriye dönük köşe deneyinde aynı 48 hedefte A 10, yalnız kayma düzeltmesi 15, yerel afin 30 isabet verdi. Yerel afin medyan hatası %4,25 / %7,68. Dört köşe daha sonra gösterilmiş olabildiğinden bu sonuç çevrimiçi tabloya dahil edilmedi.

### Sınırlamalar

Kayıt tekrarında kamera pozlama, tarayıcı, ağ, canlı görüşme yükü ve disk çıktısı süreye dahil değil. Beş örneklik geçmiş filtresinin hareketi yansıtma gecikmesi işlem süresinden ayrı. Her karenin bütçeyi tutturduğu gösterilmedi. Gözleri tam görememek yüz kaybı sayılmıyor. Tek kişi, gözlük yansıması, yaklaşık 68° görüş açısı ve sabit iris çapı. Fiziksel ekran pozu ve kamera distorsiyonu ölçülmedi. Endüstriyel cihazla eşzamanlı referans yok.

### Todo — yeni kayıt için karar

[Dört nokta testi](../experiments/dec-39/pilot.html) ilk turdan sonra her pozda önce %10/%90 köşelerini sonra farklı konumlardaki 16 hedefi gösterir. İlk dört hedef test puanından hariçtir. Birincil karşılaştırma 64 hedefte aynı çevrimiçi yöntem, yerel kalibrasyon açık ve kapalı. Devam ölçütü önerisi en az 6 ek isabet, iki eksende daha düşük medyan hata ve 33,33 ms altında P95. Yeni kişide ayrıca doğrulanmalı.

```sh
# From the repository root, using the existing DEC-45 environment on Apple Silicon.
src/analysis/.venv/bin/python experiments/dec-115/stream.py experiments/dec-39/rec/*webm
src/analysis/.venv/bin/python experiments/dec-115/evaluate.py --method mesh experiments/dec-39/rec/*webm
# Add --blink to evaluate.py for the eyelid filter. Original comparison needs legacy gaze and head CSVs.
```

### SRS için cümle

> During sequential replay of three recordings from one participant, the 95th percentile of processing time from video decoding to gaze angles was below 28 ms on an Apple M4 Max. Live camera latency and cross-participant accuracy remain unverified.

## Dört nokta testi — 12 Aralık 2026, 02-04-32 UTC

### Sonuç

Önceden seçilen yöntem **devam ölçütünü geçmedi**. Poz değişiminde ışın haritasına dönen kontrol 22/64, dört yeni hedefle yerel afin 24/64. Fark +2, eşik +6. İki medyan hata azaldı ve hız koşulu geçti. 16 hedef kazanıldı, 14 kaybedildi, 34 hedefin doğru/yanlış durumu aynı kaldı. Sürekli yeniden kalibrasyonu varsayılan yapmıyoruz.

### Yöntem

Mehmet, 60 cm başlangıç, gözlük, normal oda ışığı. Apple M4 Max MacBook Pro dahili kamera, 1920×1080, macOS 27.2.1, Safari 27.2. Yukarıdaki DEC-45 ortamı, analiz Codex. Yerel pilot-2026-12-12T02-04-32.webm ve JSON. FFprobe 9.1 ile VP9, 10.965 paket, son zaman 365,527 s, JSON 365,568 s. Görüntü alanı 1728×1084, ekran 1728×1117. Test yarıda kesilmedi. İlk tur dokuz kalibrasyon, 16 test. Sonraki her tur dört bağımsız kalibrasyon sonra 16 test. Her hedef için ilk 500 ms hariç tutuldu. Ana karşılaştırmada 19b0a704 sürümündeki çevrimiçi yöntemler kullanıldı. Tüm kayıtlı ekran koordinatları ve poz bayrakları yeniden hesaplanarak doğrulandı.

### Ölçümler

| Poz | Yerel kalibrasyon kapalı | Açık | Kapalı x/y (%) | Açık x/y (%) |
|---|---:|---:|---:|---:|
| Sabit | 13/16 | 13/16 | 4,79 / 6,84 | 4,79 / 6,84 |
| Sola yaslan | 6/16 | 2/16 | 8,94 / 12,90 | 5,06 / 27,05 |
| Yaklaş | 2/16 | 11/16 | 4,28 / 22,54 | 5,59 / 7,82 |
| Uzaklaş | 5/16 | 1/16 | 3,61 / 20,26 | 56,31 / 46,02 |
| Sağa çevir | 9/16 | 10/16 | 10,54 / 7,46 | 5,05 / 7,19 |
| Hareketli toplam | 22/64 | 24/64 | 6,72 / 15,79 | 6,62 / 15,51 |

- Hareketli karenin isabeti 994/2884 → 1008/2884. İlk kullanılabilir 200 ms medyanı 23/64 → 22/64. Ekran dışı hedef 20 → 25. Poz bayrağı 60/64 hareketli, 0/16 sabit. Kayıp 22 kare 112,738–113,437 s aralığında, üçüncü turun yönergesi içinde. Hiçbir test hedefi eksik değil.
- Video çözmeden hücreye kadar ilk 10 kare hariç ortalama 26,11 ms, P95 27,99 ms, P99 29,50 ms, maksimum 77,17 ms. 10.955 karenin 56'sı 33,3 ms'yi geçti. İlk kare 215,58 ms. 30 Hz kuyruk simülasyonu P95 28,09 ms. Canlı görüşme ölçülmedi.
- Dördüncü turda baş pitch değeri kalibrasyondaki dört noktanın medyanlarının ortalamasında −9,05°, son test hedefinde −3,9°. Tahmini göz mesafesi de değişti. Bu birlikte değişim tek başına hata sebebini kanıtlamıyor.

### Sınırlamalar

Tek kişi, tek oturum. [guard.py](../experiments/dec-115/guard.py) sonuçları gördükten sonra yazıldı. Baş yaw/pitch/roll değerlerinin dört kalibrasyon medyanından Öklid uzaklığı eşikten büyükse ilk 3B kontrollü yönteme döner. 2°, 3°, 4°, 5° eşiklerinde sırasıyla 32, 29, 28, 25 isabet. 3° için x/y %6,62 / %12,68 ve 1266/2884 kare. Bu ek hesabın süresi ana hız testine dahil değil. Yeni kayıt olmadan eşiklerin üstünlüğü doğrulanmış sayılamaz.

### Todo

- Yeni bağımsız oturumda 3° kuralını değiştirmeden ve kontrolü koruyarak sınamak. Birincil ölçütler aynı. Özellikle uzaklaşma ve sola yaslanmada iyileşmeyi kontrol etmek.
- Tekrar için stream.py ve evaluate.py komutlarının ardından DEC-45 ortamında `python experiments/dec-115/guard.py experiments/dec-39/rec/pilot-2026-12-12T02-04-32.webm experiments/dec-115/rec/pilot-2026-12-12T02-04-32-mesh-10965.csv` çalıştırılır.

### SRS için cümle

> In one prospective replay, four-point recalibration improved target accuracy from 22/64 to 24/64 after head movement, below the six-target threshold. Processing time from decoding to cell assignment was 27.99 ms at the 95th percentile.

## Oturumlar arası kişisel model ve uzak mesafe — 12 Aralık 2026

### Sonuç

**Bir hareketli kayıttan diğerine geçişte 45/128 → 83/128 doğru hedef** (%35,2 → %64,8). Aynı kişide, iki günün kayıtları sırayla test ve eğitim için ayrıldı. Sadece 9 Aralık'tan 12 Aralık'a yön gerçek zaman sırasını izliyor. 12 Aralık'ta 22/64 → 42/64. Bu bir keşif deneyi. Yeni kullanıcıya veya önceden hiç görmediğimiz bir kayda genelleme henüz ölçülmedi.

### Yöntem

Mehmet'in 5 Aralık'taki iki sabit ve 9, 12 Aralık'taki iki hareketli kaydı. Analiz Codex, Apple M4 Max, macOS 27.2.1, dahili 1920×1080 kamera, yaklaşık 30 Hz. Model ve bağımlılıklar yukarıdaki 30 FPS deneyiyle aynı. Kayıtlar ve ara CSV'ler yerel.

1. [crops.py](../experiments/dec-115/crops.py) her hedefin kullanılabilir penceresini beşe ayırıp her parçanın ortasına en yakın kareyi aldı. 1310 eşleşmiş karede mevcut kutu, yalnız üstten %10 genişletme ve her yönden %10 genişletme karşılaştırıldı. İlk dokuz hedefle her kırpmaya ayrı afin ışın haritası kuruldu. Orijinal açılar kayıtlı mesh CSV ile eşleşti.
2. [transfer.py](../experiments/dec-115/transfer.py) ilk dokuz hedefe göre merkezlenmiş 14 özellik kullandı. Düzeltilmiş ışın kesişimi (2), L2CS açıları (2), iki gözün ortalama iris ofseti (2), baş açıları (3), göz orta noktası (3), iki gözün ayrı kapak açıklıkları (2). Eğitimde bir hedef bir satır, her sütun kendi standart sapmasına bölündü. Ridge cezası 10. Eğitim oturumunun hedef etiketleri kullanılır. Test oturumundan sadece ilk dokuz kalibrasyon noktası sabit terimi ayarlar. Sonraki dört noktalı kalibrasyonlar kullanılmaz.
3. [stream.py](../experiments/dec-115/stream.py) içindeki isteğe bağlı `--train` ile değişim bayrağı kapalıyken eski harita, açıkken son beş tahminin medyanı kullanılır. Boş kare veya 80 ms üzeri aralık geçmişi temizler. İki yöntem de aynı poz bayrağını kullanır.

### Ölçümler

**Kırpma.** Uzaklaşırken medyan yüz genişliği ve tahmini iris çapı 9 Aralık'ta 328 → 248 px ve 27,8 → 20,0 px, 12 Aralık'ta 301 → 209,5 px ve 25,3 → 16,8 px. Uzakta orijinal / üst / geniş isabeti sırasıyla 6 / 6 / 4 ve 5 / 7 / 4 (16'da). Hareketli dört poz toplamında aynı sıra 23 / 26 / 13 ve 22 / 28 / 28 (64'te). Üst genişletme araştırılabilir. Tüm yönlere genişletme tutarsız. Seyrek örnekleme bu deneyi canlı zaman serisinden ayırıyor. İris çapı ile hatanın beraber değişmesi nedensellik göstermiyor.

**Kare kare hız doğrulaması.** 12 Aralık'ta 10.965 karelik dosya diğer üç kayıtla öğrenilen katsayılarla yeniden işlendi. Giriş açıları, poz bayrakları ve ekran çıktıları önceden kaydedilmiş mesh verisinden hesaplananlarla eşleşti. 39/64 doğru hedef, 1536/2884 doğru kare. Video çözme, yüz, göz, kişisel model ve hücre seçimi dahil ilk 10 kare hariç ortalama 26,06 ms, P95 27,83 ms, P99 28,85 ms, maksimum 75,12 ms. 32/10.955 kare 33,3 ms'yi aştı. İlk kare 176,93 ms. Kamera, disk çıktısı, model yükleme, eğitim ve görüşme yükü dahil değil. 42/64 sonucundaki tek eğitim kaydı için ayrı süre ölçülmedi.

**Eğitim seçimi.** Test kaydı her satırda tamamen ayrı tutuldu. Hareketli pozlar, 64'er hedef.

| Eğitim ve poz değişiminde kullanılan yöntem | 9 Aralık test | 12 Aralık test |
|---|---:|---:|
| Kontrol, aynı oturumun 3B haritası | 23 | 22 |
| Diğer üç kayıt, 14 özellik | 37 | 39 |
| Diğer hareketli kaydın 9 başlangıç + 20 köşe hedefi | 39 | 37 |
| Diğer hareketli kaydın 9 başlangıç + 40 kenar/köşe hedefi | 42 | 39 |
| Diğer hareketli kaydın tüm 89 hedefi | 41 | 42 |
| Aynı 89 hedeflik kümeden puanlanan konum da çıkarılınca | 40 | 42 |

Son satırda her konum için yeniden eğitim yapıldı. Test etiketi sadece katlamayı belirledi. Yalnız diğer hareketli kaydın sabit ilk turuyla eğitim ayrı kontrolde 0/64 ve 2/64 verdi. Bu yüzden eğitim komutu en az bir çok pozlu protokol arıyor. Bu kontrol gerçekten hareket edildiğini doğrulamaz.

**Tek hareketli eğitim kaydı ve 14 özellik**, karşılaştırma kontrol → yeni.

| Ölçüt | 9 Aralık | 12 Aralık |
|---|---:|---:|
| Uzak poz isabeti | 6 → 10 / 16 | 5 → 9 / 16 |
| Hareketli kare isabeti | 1037 → 1799 / 2880 | 994 → 1691 / 2884 |
| İlk kullanılabilir 200 ms'de hedef isabeti | 24 → 43 / 64 | 23 → 33 / 64 |
| Hareketli medyan mutlak x/y hatası (%) | 7,09 / 12,57 → 5,49 / 9,94 | 6,72 / 15,79 → 4,46 / 8,57 |
| Ekran dışına düşen hedef | 18 → 4 | 20 → 8 |
| Uzak poz medyan mutlak x/y hatası (%) | 6,73 / 12,40 → 7,69 / 13,62 | 3,61 / 20,26 → 11,07 / 12,45 |

Uzak pozda hücre sayısı artarken yatay hata iki günde de büyüdü. 9 Aralık'ta dikey hata da büyüdü. Uzak mesafe sorunu çözülmedi. Ekran dışına bakma pencerelerinde kontrol 0/957 kareyi içeride saydı, yeni yöntem 4/957. Dördü de 9 Aralık'ın yönergeye tam uyulmayan sola bakma penceresinde. Dört kayıtta sabit hedeflerde poz bayrağı kapalı kaldı, kontrolle aynı 48/64.

### Sınırlamalar

Dört kayıt da aynı gözlüklü kişiden. Yöntem, ceza ve eğitim alt kümeleri bu veriler incelenirken denendi. İki hareketli kayıt arasında çapraz kontrol yapılması bağımsız doğrulama sağlamaz. Birbirini izleyen kareler bağımsız gözlem sayılmaz. Eğitim için önceki oturumda bilinen hedefler gerekiyor. Gerçek kod okuma sırasında bu etiketler yok. Kişiye özel ağırlıklar başka bir kişiye aktarılmamalı.

### Todo

- Yeni bağımsız baş hareketi kaydında yalnız 9 ve 12 Aralık hareketli oturumlarından öğrenilen 14 özelliği ve sabit 10 cezayı dene. Başlangıçtaki dokuz hedef yeterli. Oturum ortasında yeni etiket gerekmez. Kontrole göre en az 6/64 ek isabet, iki eksende daha düşük hata ve P95 < 33,33 ms ara hedefleri korunsun. Uzak poz x/y ayrıca raporlansın.
- Tekrar için DEC-45 Python ortamında repo kökünden aşağıdaki komutlar kullanılır. Önce her videonun mesh CSV'si hazırlanmış olmalı.

```sh
python experiments/dec-115/crops.py experiments/dec-39/rec/*webm
python experiments/dec-115/transfer.py --ablate experiments/dec-39/rec/*webm
python experiments/dec-115/transfer.py --spatial experiments/dec-39/rec/*09T*webm experiments/dec-39/rec/*12-12T*webm
python experiments/dec-115/stream.py experiments/dec-39/rec/*12-12T*webm --train experiments/dec-39/rec/*05T*webm experiments/dec-39/rec/*09T*webm
```

### SRS için cümle

> In an exploratory two-session comparison for one participant, a pose-triggered personal regression model improved 3×3 target accuracy after head movements from 45/128 to 83/128. Horizontal error at the farthest pose increased in both sessions.

## 12 Aralık 2026 — Ayrı baş hareketi kaydında doğrulama

### Sonuç

Önceden seçilen kişisel model doğruluk eşiğini geçemedi. Hareketli 3×3 isabeti 18/64 → 19/64, beklenen artış en az 6 idi. Medyan mutlak yatay hata azaldı, dikey hata arttı. Hız eşiği geçti. Kişisel modeli varsayılan yapmıyoruz. Sağa dönüşü çıkarmak sonucu kurtarmıyor.

### Yöntem

Mehmet, Chrome 159, dahili MacBook Pro kamerası, 1920×1080 VP9 30 Hz, gözlük, normal oda ışığı. Analiz Codex, Apple M4 Max, macOS 27.2.1, önceki hız deneyiyle aynı ortam ve modeller. ba93f854 sürümünün 14 özellikli, cezası 10 olan modeline sadece önceki iki hareketli oturum verildi. Testte başlangıçtaki dokuz sabit hedef kullanıldı. [verify.py](../experiments/dec-115/verify.py) ham özelliklerden bütün poz bayraklarını ve koordinatları yeniden hesaplayıp kayıtla eşleştirdi. DEC-45 Python ortamında tekrar için önce iki eğitim kaydının mesh CSV'leri hazır olmalı.

```sh
python experiments/dec-115/stream.py experiments/dec-39/rec/pilot-2026-12-12T02-39-09.webm --train experiments/dec-39/rec/pilot-2026-12-09T17-14-51.webm experiments/dec-39/rec/pilot-2026-12-12T02-04-32.webm
python experiments/dec-115/verify.py experiments/dec-115/rec/pilot-2026-12-12T02-39-09-personal-7080.csv experiments/dec-39/rec/pilot-2026-12-12T02-39-09.webm --train experiments/dec-39/rec/pilot-2026-12-09T17-14-51.webm experiments/dec-39/rec/pilot-2026-12-12T02-04-32.webm
```

### Ölçümler

236,002 s kayıt, son video zaman damgası 235,989 s. 7080 karede eksik yüz yok. Sıra kontrol → kişisel model. Derinlik ve baş açısı hedef medyanlarının medyanı. Hata ekran genişliği ve yüksekliğinin yüzdesi.

| Poz | Tahmini derinlik (cm) | Yatay baş açısı (°) | İsabet /16 | Mutlak x/y hatası (%) |
|---|---:|---:|---:|---|
| Sabit | 59,47 | 0,67 | 13 → 13 | 2,37 / 5,92 → 2,37 / 5,92 |
| Sola yaslanma | 70,52 | 7,95 | 3 → 0 | 17,94 / 11,35 → 9,67 / 30,50 |
| Yakın | 40,56 | 3,25 | 10 → 8 | 5,49 / 8,34 → 3,95 / 13,55 |
| Uzak | 95,04 | 2,89 | 4 → 7 | 8,75 / 16,69 → 11,73 / 17,22 |
| Sağa dönüş ve uzaklık | 91,31 | −13,17 | 1 → 4 | 22,48 / 26,65 → 10,74 / 20,88 |

Hareketli 64 hedefte 10 kazanım, 9 kayıp. Hata 13,50 / 15,14 → 9,17 / 21,63. Ekran dışı tahmin 19 → 16, doğru kare 842 → 871 / 2882. İlk kullanılabilir 200 ms isabeti 18 → 20 / 64. Son poz hariç 17 → 15 / 48, hata 8,49 / 12,21 → 8,65 / 21,84.

İlk kare 175,17 ms. İlk 10 kare hariç ortalama 26,16 ms, P95 27,98 ms, P99 29,16 ms, maksimum 62,96 ms. 17/7070 kare 1000/30 ms sınırını geçti. Ön uç ortalaması 8,86 ms.

**Kalibrasyon süresi.** Yönerge ve geri sayım dahil ilk test 28,002 s'de başladı. Dokuz hedef 18,011 s sürdü. Her hedefte ilk 500 ms atıldı. İkinci saniyeyi de atıp yeniden oynatınca 9 Aralık, 12 Aralık ilk ve son kayıt sırasıyla hareketli 41 → 37, 42 → 40, 19 → 21 / 64, sabit 14 → 14, 13 → 14, 13 → 12 / 16. İlk ikisinde diğer tek hareketli kayıtla eğitim yapıldı. 9 saniyelik akış henüz seçilmedi.

**Ek kayma deneyi.** Her hareketli pozun ilk hedefindeki gerçek konum eksi tahmin medyanı sonraki 15 hedefe eklendi. Kişisel modelde aynı sırayla 39 → 27, 41 → 24, 18 → 29 / 60. İlk iki veya üç hedefin medyan düzeltmesiyle sırasıyla 25, 21, 28 / 56 ve 25, 18, 25 / 52. Otomatik tek nokta düzeltmesi tutarsız.

### Sınırlamalar

Aynı kişi, aynı cihaz ve tekrarlanan hedef dizisi. Sağa dönüşte Mehmet yaklaşık 80–90 cm uzakta kaldığını bildirdi. Derinlik model tahmini, fiziksel ölçüm yapılmadı. Dönüş ve mesafe etkileri bu bölümde ayrılamaz. Kısaltma ve kayma analizleri keşif amaçlı. Gerçek hızlı hedef değişimi, yeni kişi, kamera ve görüşme yükü sınanmadı. Önceden etiketli oturum gereksinimi ilk kullanımda karşılanmıyor.

### Todo

- Önceki kişisel kayıt olmadan dokuz sabit nokta ve ayrı doğrulama hedefleriyle ilk kullanımı ölç. Sola yaslanmada dikey sapmayı incele. Sağ dönüş ve uzaklığı ayırmak için aynı mesafede kontrollü dönüş kullan.

### SRS için cümle

> On a held-out recording of the same participant, personal regression improved displaced-pose accuracy by one target out of 64 and increased median vertical error. Replay P95 was 27.98 ms on the M4 Max.

## 12 Aralık 2026 — Çevrimdışı analiz ve STA öncesi hücre geçişleri

### Sonuç

Kod okuma kayıttan işlenecek. Kare süresi yerine toplam analiz süresinin kayıt süresine oranını izleyeceğiz. Araştırmadaki öncelik doğru hücrede geçen süreyi artırırken kısa bakışları ve geçişleri korumak. DEC-84'ün merkezli beş karelik filtresi şimdilik korunuyor.

### Yöntem

Mehmet'in yukarıdaki beş MacBook Pro kaydı, analiz Codex. Aynı donanım ve aynı mesh özellikleri. [offline.py](../experiments/dec-115/offline.py) her oturumun sadece ilk dokuz hedefiyle açı ve ışın haritalarını kurar. Başka kişisel kayıt gerekmez. DEC-115 poz bayrağı haritayı seçer. Açı medyanı ardından [DEC-84 I-DT](dec-84-fixation.md) (100 ms, 3°) uygulanır. İz kaybında veya 80 ms üstü boşlukta kesilir. Her fixation için ham ekran tahminlerinin medyanı alınır. İlk 500 ms sonrası hedef penceresiyle kesişen süreler sayılır. Ekran dışı ve eksik süre paydada kalır. Hücreler tam ekran 3×3. En uzun toplam süreyi tek başına alan hücre doğruysa isabet sayılır. Geçiş, aynı hedef penceresinde art arda görülen farklı ekran içi hücrelerdir.

```sh
python experiments/dec-115/offline.py experiments/dec-115/rec/*-mesh-*.csv experiments/dec-115/rec/*39-09-personal-*.csv
```

### Ölçümler

| Baş | Medyan | Ekran içi süre % | Doğru süre % | Geçiş | İsabet |
|---|---|---:|---:|---:|---:|
| Sabit | Geçmiş 5 | 92,23 | 75,72 | 24 | 64/80 |
| Sabit | Merkezli 5 | 93,02 | 75,02 | 30 | 61/80 |
| Sabit | Merkezli 9 | 93,60 | 76,32 | 19 | 66/80 |
| Poz değişmiş | Geçmiş 5 | 68,41 | 32,27 | 72 | 74/192 |
| Poz değişmiş | Merkezli 5 | 68,84 | 32,70 | 76 | 78/192 |
| Poz değişmiş | Merkezli 9 | 70,01 | 32,42 | 77 | 79/192 |

30 Hz sentetik örnekte 6° sapıp geri dönen dört karelik bakışta merkezli 5 kare E→F→E dizisini korudu. Merkezli 9 kare yalnız E verdi.

Son kaydın 26,16 ms/kare ortalamasıyla tahmini oran 0,785. [DEC-87 süreleri](../src/dataset/code_participants.csv) A için 37 kişide medyan 63 s, B için 36 kişide 25,15 s. 30 Hz varsayımıyla tekil analiz yaklaşık 49,4 ve 19,7 s sürer. Kalibrasyon videosu 30–60 s ise ek 23,5–47,1 s. Bu doğrusal tahmin model açılışı, aktarım, kuyruk, disk çıktısı, fixation, STA ve container yükünü içermez.

### Sınırlamalar

Tek kişi, uzun sabit hedefler, gerçek kod okuma yok. Gerçek bakış referansı olmadan her geçişin hata olduğu söylenemez. Dokuz karelik pencere gerçek kısa bakışları da silebilir. Testler sınıflandırma başarısı ölçmüyor. [DEC-87](dec-87-kod-secimi.md) görselleri 1920×1080 ekranda özgün boyutlarıyla gösterilirse bir hücre yüksekliği A'da 145, B'de 70 piksel. Tam ekran sonucu bu ölçekte geçerli sayılamaz.

### Todo

- İki kodu ayrı değerlendir. Bir kişinin bütün kayıtlarını dışarıda tutarak kalan kişilerden her grup için STA yolu çıkar. Test kişisinin iki benzerlik skorunu, farkını ve kararını kaydet. Eşitlik ve yetersiz veri kuralını ölçümden önce sabitle. Dengeli doğruluk, karışıklık matrisi ve karar verilenlerin oranını raporla.
- Önce etiketli referans verisinde sınıflandırmayı, sonra aynı panel geometrisiyle webcam etkisini ölç. Parametre seçimine test kişisini katma. Pilot etiketleriyle deneyim sınıfı tahmini yapma.

### SRS için cümle

> The prototype processes recorded calibration and code-reading segments offline. Evaluation measures gaze coverage, AOI dwell accuracy, participant-held-out classification and total processing time per recorded minute.

## 12 Aralık 2026 — Derinliğe bağlı ışın sapması

### Sonuç

Kamera altında tahmini ekran merkeziyle ışın eğimindeki sabit sapmayı düzeltmek poz değişiminde doğru hücre süresini %32,70'ten %43,20'ye çıkardı. Kazanç özellikle yaklaşmada. Sağ dönüşte isabet düştü ve toplam hücre geçişi arttı. Varsayılan yöntem değişmedi.

### Yöntem

Aynı beş kayıt, kişi, donanım ve yazılımlar. Önceki çevrimdışı komutuna `--geometry bias --by-pose` eklenir. Merkezli beş kare, aynı I-DT sınırları ve poz bayrağı kullanıldı. Geçmiş oturumla eğitim yok. İlk dokuz hedefin her birinde medyan ışın kesişimi ve göz derinliği, bunların da medyanı alındı (P₀ ve z₀). Kameradan sağa x, aşağı y yönünde tahmini ekran merkezi C = (0, 10) cm. Afin harita öncesi P' = P + (z − z₀) (C − P₀) / z₀. Kalibrasyon mesafesinde düzeltme sıfır.

### Ölçümler

| Geometri | Ekran içi % | Doğru süre % | Geçiş | İsabet /192 |
|---|---:|---:|---:|---:|
| Doğrudan açı | 64,88 | 23,65 | 59 | 51 |
| Sabit göz konumu (fixed) | 66,09 | 25,29 | 53 | 54 |
| Yalnız x,y değişken (xy) | 70,28 | 37,03 | 88 | 79 |
| Yalnız z değişken (depth) | 67,23 | 30,77 | 96 | 68 |
| Üç eksen (full) | 68,84 | 32,70 | 76 | 78 |
| İris merkezleri arası uzaklıktan z (binocular) | 68,44 | 33,02 | 81 | 78 |
| Derinliğe bağlı düzeltme (bias) | 71,05 | 43,20 | 81 | 93 |

Binocular için normalize iris merkezleri arasındaki uzaklık kalibrasyon derinliğiyle ölçeklendi ve yatay baş açısının kosinüsüyle düzeltildi. Ayrı bir keşif hesabında 32×20 cm varsayılan görüntü alanının fiziksel hedeflerine göre ışın eğimlerini afin kalibre edip kare bazında yeniden yansıtmak 57/192 ve %25,48 doğru süre verdi. Sola yaslanma 0/48. Bu yöntem ve doğrudan açı kontrolü yalnız geçici analizde çalıştırıldı.

| Poz | Full → bias isabet /48 | Doğru süre % |
|---|---:|---:|
| Sola yaslanma | 23 → 22 | 39,64 → 39,74 |
| Yakınlaşma | 19 → 34 | 33,48 → 68,41 |
| Uzaklaşma | 18 → 24 | 25,13 → 39,00 |
| Sağa dönüş | 18 → 13 | 32,53 → 25,65 |

Sabit baş her ikisinde 61/80 ve %75,02. Hareketli kayıtlar tarih sırasıyla 26 → 25, 28 → 38, 24 → 30 /64. Doğru süre %33,86 → 38,38, %34,12 → 51,04 ve %30,10 → 40,17.

### Sınırlamalar

Ekran merkezi ve fiziksel boyut ölçülmedi. Aynı kişinin daha önce incelenen kayıtlarıyla yapılan keşif. İris çapına bağlı derinlik yanlı olabilir. Yöntem gerçek kod okuma veya STA sınıflandırmasında denenmedi.

### Todo

- Yeni ölçümde kamera ile görüntü alanı merkezi arasındaki fiziksel uzaklığı kaydet. Yatay dönüşü ve uzaklaşmayı ayrı kontrol et. Aynı yöntemle doğru süre, geçiş ve isabeti tekrar ölç.

### SRS için cümle

> In exploratory offline replay for one participant, depth-dependent gaze correction increased correct AOI dwell time during displaced poses by 10.5 percentage points, with lower accuracy on right turns.

## 12 Aralık 2026 — Baş dönüşüyle taşınan sapma, deney planı

### Yöntem

Sonuçları hesaplamadan belirlenen keşif planı. Mevcut beş kaydın hepsi aynı kişinin geliştirme verisi. Kontrol `bias`. Tek değişiklik, ilk dokuz noktada tahmin edilen sapma vektörünü başın başlangıca göre yatay dönüşüyle döndürüp ışını yeniden ekran düzlemine yansıtmak. Ek katsayı, poz etiketi, açı eşiği ve parametre taraması yok. Merkezli beş kare, I-DT, mevcut poz bayrağı ve 10 cm varsayımı aynı. Ana ölçüt poz değişiminde doğru hücre süresindeki yüzde puan farkının üç oturumdaki eşit ağırlıklı ortalaması. Oturumları veya başarısız pozları çıkarmayacağız.

İlerleme kararı için en az +3 puan, üç oturumun hiçbirinde doğru sürede kayıp olmaması, sağ dönüş isabetinin artması, sabit başta kayıp olmaması ve toplam hareketli geçiş sayısının artmaması aranacak. Bunlar mühendislik eşikleri. İstatistiksel anlamlılık göstermez. Geçmezse aynı kayıtlarda yeni eşik aramayacağız.

### Sonuç

**Elendi.** e8fa362 ile sabitlenen +3 puan eşiğine karşı −0,195 puan. Sağ dönüşte 13/48 değişmedi. Geçiş sayısı 81 → 84. Yatay baş açısına göre sapma döndürmeyi sonraki doğrulamaya taşımıyoruz.

### Ölçümler

12 Aralık 2026, Mehmet'in aynı beş kaydı, önceki çevrimdışı deneyle aynı Mac, ortam ve analiz. `offline.py` deney sürümünde `--geometry bias` ve `--geometry yaw`, `--by-pose`, pencere 5. Kamera düzlemindeki sapma (a,b), nötr baştan yatay dönüş θ, orijinal ışın eğimi (u,v). Dönmüş eğim ((u+a cos θ)/(1−a sin θ), (v+b)/(1−a sin θ)). Nötr başta kontrolle aynı.

| Kayıt | Doğru süre % | Geçiş | İsabet |
|---|---:|---:|---:|
| 9 Aralık hareket | 38,384 → 38,384 | 24 → 25 | 25 → 25 /64 |
| 12 Aralık ilk hareket | 51,045 → 51,045 | 33 → 33 | 38 → 38 /64 |
| 12 Aralık son hareket | 40,168 → 39,584 | 24 → 26 | 30 → 30 /64 |
| Beş kayıt sabit | 75,017 → 75,017 | 30 → 30 | 61 → 61 /80 |

Yakınlaşmada doğru süre %68,411 → %67,633. Diğer üç hareketli pozda aynı. Hareketli toplam isabet 93/192, ekran içi süre %71,052 kaldı.

### Sınırlamalar

Yatay dönüş ve uzaklık son kayıtta beraber değişti. Poz bayrağı yalnız göz konumunu izliyor, konumu değişmeyen saf dönüşte düzeltme devreye girmeyebilir. Tek kişinin geliştirme kayıtlarından farklı kişilere genelleme çıkarılamaz.

### Todo

- Önceki derinlik düzeltmesini ayrı kayıtla, mesafe ve dönüşü çaprazlayarak kontrol et. Sonuçtan sonra değiştirilen sürüm için yeni test verisi ayır.

### SRS için cümle

> Rotating the calibration bias with head yaw did not improve target accuracy in exploratory replay.

## 12 Aralık 2026 — Ayrılmış oturum için mesafe ve dönüş protokolü

### Sonuç

Henüz gerçek kayıt yok. Elenen dönüş deneyinin kodu dfcf10b sürümünde arşivlendi ve çalışma sürümünden çıkarıldı. Yeni deneme önceki derinlik düzeltmesini değerlendirecek.

### Yöntem

[Mesafe ve dönüş testi](../experiments/dec-39/pilot.html), `crossed`. Başlangıç 60 cm, düz baş, eski dokuz kalibrasyon noktası. 45, 60 ve 80 cm ile düz, hafif sol ve hafif sağ yönlerinin dokuz birleşimi. İlk poz 60 cm düz, diğer sekiz poz rastgele sırada. Her kayıtta hücre başına bir yeni hedef, kalibrasyon noktalarından normalize Öklid uzaklığı en az 0,05. Dokuz hedef pozlar arasında ortak, sıra her turda karışık. JSON rastgelelik tohumunu ve istenen pozu saklar.

İlk eksiksiz yeni oturumda aynı mesh CSV için `offline.py --by-pose --geometry full` ve `--geometry bias` karşılaştırılır. Kalibrasyon yalnız ilk dokuz nokta. Kamera merkez varsayımı 10 cm ve merkezli pencere 5 sabit. Birincil ölçüt ilk poz dışındaki 72 hedefte doğru hücre süresinin toplam kullanılabilir süreye oranı. İz kaybı ve ekran dışı süre paydada. İlerlemek için en az +3 yüzde puan, sabit başta doğru sürede kayıp olmaması ve 72 hedefte toplam isabetin düşmemesi aranır. Tüm pozlar ve geçişler ayrıca raporlanır. Geçersiz kayıt nedenleri yarıda kesilme, eksik video veya bozuk olay sırası ve eksik poz/hedef kümesidir. Yüksek hata tekrar gerekçesi değildir.

### Ölçümler

Node.js 24.19.0, `node experiments/dec-39/schedule-test.js --test`. 100 tohumda program yapısı, hücre ve kalibrasyon ayrımı, ayrıca eski modların hedef sayıları sınandı. 115 tohumu için JavaScript çıktısı Python denetiminden geçti. 9 yönerge, 9 kalibrasyon, 81 test. Başlangıç ve yönerge geri sayımları dahil boşluk tuşunu bekleme hariç 210 saniye. Ölçüm Codex, aynı Mac.

### Sınırlamalar

İstenen mesafe ve yön fiziksel ölçüm değildir. Analizde göz derinliği, baş açısı ve poz bayrağı dağılımlarını raporla. Sonuçları gördükten sonra bu kaydı geliştirme kümesine taşı. Aynı kişinin yeni oturumu kişi bağımsız doğrulamaya yetmez. STA için test kişisinin hiçbir kaydı grup yollarına veya parametre seçimine giremez.

### Todo

- Yeni oturum ve sonrasında farklı kişilerle doğrulama. Bu protokol araştırma içindir. Ürün kalibrasyon süresi ayrı ölçülür.

### SRS için cümle

> The validation protocol crosses three viewing distances with three head directions and uses a separate calibration set.

## 12 Aralık 2026 — İlk bağımsız mesafe ve dönüş oturumu

### Sonuç

**Derinlik sapması düzeltmesi ilerleme eşiğini geçmedi.** Kontrol → düzeltme, 72 hedefte doğru süre %37,938 → %38,096 (+0,158 puan, gereken +3), isabet 31 → 32, geçiş 56 → 59. 60 cm düz başta ikisi de %71,203 ve 7/9. Yöntemi varsayılan yapmıyoruz. Sekizinci turu tekrarlamak karar için gerekli değil.

### Yöntem

d3582b1 planı, Mehmet, 12 Aralık 2026, 03-23-32 UTC adlı kayıt, tohum 3567823622. Mezura ile yaklaşık mesafeler, gerçek kare başına mesafe ve açı için harici referans yok. Gözlük, normal oda ışığı. Dahili MacBook Pro kamera, 1920×1080 VP9, Chrome 159, görüntü alanı 1728×1084, tam ekran bayrağı kapalı. Aynı M4 Max ve yazılım ortamı, analiz Codex. FFprobe 9.1 ile 13.864 paket, son damga 462,141 s, JSON 462,137 s. İlk dokuz hedefle kalibrasyon, 81 test. Kalibrasyon ve test boyunca 5404 karede sıfır iz kaybı. Kayıt genelindeki 1485 kayıp bu pencerelerin dışında. Poz bayrakları yeniden hesaplamayla birebir eşleşti.

```sh
python experiments/dec-115/stream.py experiments/dec-39/rec/pilot-2026-12-12T03-23-32.webm
python experiments/dec-115/crossed.py experiments/dec-115/rec/pilot-2026-12-12T03-23-32-mesh-13864.csv --sensitivity 8
```

[Denetim](../experiments/dec-115/crossed.py) iki yöntemi aynı offline.score ile çalıştırır. İlk poz dışındaki kullanılabilir toplam süre 108,101 s. Mehmet puanlar hesaplanmadan önce sekizinci turda baş yönünün değiştiğini bildirdi. Ana hesap tüm hedefleri içerir.

### Ölçümler

Tahmini derinlik cm ve yatay açı derece olarak P10 / medyan / P90. Bayrak kullanılabilir karelerde düzeltme yolunun seçilme oranı. Son üç sütun full → bias.

| Tur ve istenen poz | Derinlik | Yatay açı | Bayrak % | Doğru süre % | İsabet /9 | Geçiş |
|---|---|---|---:|---|---|---|
| 1 · 60 düz | 60,8 / 62,1 / 64,1 | 0,5 / 0,9 / 1,6 | 0 | 71,20 → 71,20 | 7 → 7 | 7 → 7 |
| 2 · 60 sol | 61,8 / 64,0 / 66,2 | 12,7 / 13,0 / 13,4 | 0 | 18,63 → 18,63 | 2 → 2 | 8 → 8 |
| 3 · 45 sol | 56,2 / 58,5 / 60,2 | 14,1 / 14,5 / 15,1 | 23,82 | 19,47 → 19,47 | 2 → 2 | 5 → 5 |
| 4 · 60 sağ | 74,5 / 77,3 / 79,6 | −12,9 / −12,3 / −11,9 | 94,83 | 61,63 → 63,14 | 7 → 7 | 5 → 5 |
| 5 · 45 sağ | 58,1 / 59,7 / 63,3 | −14,2 / −13,8 / −13,1 | 100 | 73,19 → 73,19 | 7 → 7 | 0 → 3 |
| 6 · 80 düz | 82,6 / 84,5 / 87,0 | 1,2 / 2,1 / 2,5 | 100 | 37,23 → 34,89 | 3 → 3 | 8 → 9 |
| 7 · 45 düz | 60,2 / 61,3 / 63,2 | 1,2 / 1,6 / 2,0 | 0 | 48,15 → 48,15 | 5 → 5 | 6 → 6 |
| 8 · 80 sağ, karışık | 96,3 / 98,4 / 101,7 | −15,0 / 0,6 / 1,2 | 100 | 26,73 → 29,49 | 3 → 3 | 10 → 9 |
| 9 · 80 sol | 93,7 / 96,9 / 100,5 | 19,2 / 20,5 / 21,7 | 100 | 18,48 → 17,82 | 2 → 3 | 14 → 14 |

Tur 8 hedef medyan açıları 0,6 / 1,0 / 0,7 / 1,3 / 0,9 / 0,7 / −15,5 / −14,6 / −14,5°. İlk altı hedefte 3/6, son üçünde 0/3 (iki yöntem de). Sekizinci tur hariç ikincil analizde doğru süre %39,539 → %39,326, isabet 28 → 29 /63, geçiş 46 → 50. Ana karar değişmedi.

Özellik çıkarma ve çevrimiçi kontrol toplam 395,16 s. İlk 10 kare hariç ortalama 28,49 ms, P95 56,03 ms, 1866/13854 kare 33,33 ms üzerinde. Model yükleme, çıktı yazımı ve sonraki çevrimdışı analiz hariç.

### Sınırlamalar

Aynı kişinin yeni oturumu. Sekizinci turdan sabit sağ dönüş başarısı çıkarılamaz. Etiketler hedeflenen poz. Mesafe tahmini özellikle 45 cm düz başta 61,3 cm verdi. Bunun nedeni tek başına bu videodan belirlenemez. Eski hedef dizisiyle isabetler doğrudan kıyaslanamaz.

Sonuç sonrası tanı için aynı I-DT sınırları ve ilk dokuz hedefle tüm karelerde tek bir harita zorlandı. 60 cm sol dönüşte poz bayrağı hiç açılmadı. Açmaya zorlayınca iki ışın haritası da 2/9'dan 0/9'a indi. Tüm 72 hedefte doğrudan açı %24,89 ve 18/72, sürekli full %35,42 ve 29/72, sürekli bias %35,57 ve 30/72. Tek başına dönüşte bayrağı açmak çözüm görünmüyor.

### Todo

- Bu oturum artık geliştirme verisi. Yeni bir yöntemi farklı kişilerde sınamadan genelleme iddiasında bulunma. Sol ve sağ dönüşte göz konumu ve açı hatasını ayrı incele.

### SRS için cümle

> The prespecified depth correction improved correct dwell time by 0.16 percentage points on a held-out session, below the three-point progression threshold.

## 12 Aralık 2026 · Ayna deneyi ön planı

### Yöntem

Mehmet'in altı geliştirme videosunda hedef başına beş sabit kare (crops.py). Her karede aynı yüz kutusunu yatay çevir, L2CS yatay açısının işaretini geri al ve iki açı çiftini eşit ortala. Kontrol orijinal görüntü. İki kolda aynı 3B göz konumu ve sürekli ışın kesişimi, ilk dokuz hedefle ayrı afin harita. Hedef başına beş kesişimin medyanı, ekran dışı ve eksik tahmin yanlış. Poz etiketi yalnız raporda.

Dört hareketli kayıtta ilk tur sonrası 3×3 isabet oranı farklarının eşit ağırlıklı ortalaması en az +5 yüzde puan, en az üç kayıtta artış ve altı ilk tur toplamında kayıp yoksa tam video testine geç. Sekizinci karışık tur dahil. Bu tarama doğru süreyi ölçmez. Ek tanı olarak son videoda yüz kutusu, iris ve gözler arası ölçek ile yatay hatayı karşılaştır.

### Sonuç

Ayna ortalaması elendi. Hareketli dört kaydın hepsi iyileşti fakat ortalama +4,21 yüzde puan ve ilk turlar 57 → 52 /73. İki koşul sağlanmadığından tam video çalıştırılmadı. Varsayılan sistem aynı kaldı.

### Ölçümler

12 Aralık 2026, Mehmet'in yukarıdaki altı videosu, analiz Codex. Aynı M4 Max, macOS 27.2.1, Python 3.12.14, DEC-45 ortamı, MediaPipe FaceLandmarker ve L2CS Gaze360 ResNet50 MPS. Ön plan 833409d. [crops.py](../experiments/dec-115/crops.py) --mirror, tekrar puanlamak için --score-only. Orijinal açılar arşivle 0,001° toleransla kontrol edildi. Toplam 2205 örnek. İki 5 Aralık kaydının ikinci turları hareketli değil, ana karşılaştırmaya girmedi.

| Kayıt UTC | İlk tur | Sonraki turlar |
|---|---:|---:|
| 05.12 16-26-22 | 5 → 6 /8 | 3 → 3 /8 |
| 05.12 18-12-48 | 5 → 5 /8 | 5 → 7 /8 |
| 09.12 17-14-51 | 14 → 12 /16 | 23 → 28 /64 |
| 12.12 02-04-32 | 15 → 13 /16 | 22 → 23 /64 |
| 12.12 02-39-09 | 11 → 10 /16 | 18 → 21 /64 |
| 12.12 03-23-32 | 7 → 6 /9 | 28 → 30 /72 |

Son kayıtta 60 sol yatay imzalı medyan ekran hatası −%28,64 → −%21,98, 60 sağ +%10,46 → +%20,72. Düz 45 / 60 / 80 cm için kutu genişliği 326 / 321 / 242 px, iris çapı 27,2 / 26,8 / 19,7 px. 45 ve 60 arasında yüz genişliği yalnız %1,6 artmış. Sabit odak ve aynı pozda ters mesafe modeli %33,3 öngörürdü.

[crossed.py](../experiments/dec-115/crossed.py) ile tüm kullanılabilir karelerde aynı dokuz hedefin 60 düz tura göre eşleştirilmiş medyan farkları. Kamera x ekseni görüntüde sağa doğru. Işın katkısı kesişim x eksi göz x, açı ve derinliğe birlikte bağlı. Sütun medyanları ayrı alındığından toplanmayabilir.

| Tur | Göz x cm | Derinlik cm | İris merkezleri arası ölçekten derinlik farkı cm | Yatay bakış ° | Işın katkısı cm | Kesişim x cm | Pozitif fark |
|---|---:|---:|---:|---:|---:|---:|---:|
| 60 sol | 2,35 | 1,05 | 2,42 | −10,98 | 13,27 | 15,75 | 9/9 |
| 45 sol | 3,14 | −4,02 | −2,70 | −10,47 | 11,03 | 14,34 | 9/9 |
| 60 sağ | −2,50 | 15,67 | 14,29 | −1,21 | 0,91 | −1,69 | 2/9 |
| 45 sağ | −3,15 | −2,17 | 0,52 | −4,12 | 4,49 | 1,27 | 7/9 |
| 80 düz | 0,52 | 22,09 | 21,55 | −2,15 | 0,95 | 1,41 | 6/9 |
| 45 düz | 0,37 | −0,59 | −1,23 | −3,01 | 3,22 | 3,54 | 9/9 |
| 80 karışık | 0,11 | 36,99 | 34,55 | 1,11 | −5,13 | −5,50 | 1/9 |
| 80 sol | 3,29 | 34,13 | 39,02 | −2,86 | 5,84 | 9,12 | 9/9 |

### Sınırlamalar

Tek kişi, aynı geliştirme kayıtları. Kutunun genişliği ve iki derinlik hesabı aynı yüz ağından geliyor. Görüntü ölçeğinden fiziksel mesafe, olası kadraj değişimi ve ölçüm anı ayrıştırılamaz. 60 sağ ve 60 sol göz derinlikleri de farklı. Yatay bakış değişimi gerçek açısal hata değildir. Karışık tur dahil. Seyrek testten STA başarısı veya işleme hızı çıkarılamaz.

### Todo

- Sabit bir hedefe bakarken sağ ve sol baş dönüşüyle değişen kişisel açı sapmasını kalibrasyonda ölç. Test hedeflerini katsayı belirlemek için kullanma. Farklı oturum ve kişilerde doğrula.

### SRS için cümle

> Averaging reflected and original gaze estimates improved displaced target accuracy by 4.21 percentage points across four development sessions but lost five of 73 first-round hits.

## 12 Aralık 2026 · Baş dönüşüne göre kişisel yatay açı düzeltmesi

### Yöntem

Sonuç öncesi plan. 02-04-32 kaydında yalnız ilk dokuz kalibrasyon ve sağa dönüşteki dört anchor kullanılacak. Her köşede düz poz ışınının yatay kesişimi X olsun. Dönük pozda göz x ve z ile aynı X için beklenen açı atan2(x−X,z). Gözlenen yatay açıdan bu değeri çıkar. Dört farkın medyanını medyan baş dönüşüne böl. Başka oturumda ilk dokuz kalibrasyonun medyan baş açısına göre sağ dönüşle çarp, eğitim açısında doyur ve yatay açıdan çıkar. Sola ekstrapolasyon yok. Başlangıç haritaları, full poz seçimi ve ham açılardan merkezli beş kare I-DT sabit.

Ana geliştirme testi ayrı üç kayıtta (09.12, 02-39-09, 03-23-32) tüm sağ dönüş turları, karışık tur dahil. Doğru süre farkı oturum başına eşit ağırlıkla ≥3 yüzde puan, en az iki oturumda artış, toplam isabette düşüş yok, toplam fazladan geçiş en çok iki. Beş ayrı kayıtta ilk tur doğru süresi ortalaması en çok 1 puan düşebilir. Eğitim oturumu sonuçlara girmez. Test etiketleri sadece puanlama için.

Ayrı, ileriye dönük deneyde aynı yöntem her iki yönde tek oturumda uygulanacak. İlk dokuz hedef, sonra her yön için merkezde iki ölçüm. Yeni konumlarda düz, sol, sağ dokuzar test hedefi. İki dönüşün her birinde doğru süre artsın, birleşik artış ≥3 puan, toplam dönüş isabeti düşmesin ve geçiş en çok iki artsın, düz kayıp ≤1 puan. Bu, oturumlar arası aktarımdan ayrı bir hipotez. İki yön için de en az 5° kalibrasyon dönüşü şart.

### Sonuç

Eski oturumdan sağ dönüş katsayısı taşımayı eledik. Ortalama doğru süre farkı +0,39 yüzde puan, üç kayıttan birinde artış. Sağ dönüşte toplam 26 → 27 /59 isabet, 31 → 32 geçiş. Beş ilk turun ortalama farkı +1,58 puan. Aynı oturumda çift yön kalibrasyonunun insan verisi henüz yok.

### Ölçümler

12 Aralık 2026, Mehmet'in aynı altı kaydı. Codex, M4 Max macOS 27.2.1, DEC-45 Python 3.12.14, önceden çıkarılan MediaPipe ve L2CS izleri. [yaw.py](../experiments/dec-115/yaw.py) --source ile 10965 karelik mesh kaydı, test olarak 2133, 2131, 7483, 7080 (personal ham sütunları), 13864 karelik izler. Plan 6ee9d00. Kalibrasyon dönüşü −16,189°, yatay sapma +1,906°. Doğru süre yüzdeleri tüm kullanılabilir zamanı içerir.

| Kayıt UTC | İlk tur % | Sağ % | Sağ isabet | Sağ geçiş |
|---|---:|---:|---:|---:|
| 05.12 16-26-22 | 80,64 → 80,64 | — | — | — |
| 05.12 18-12-48 | 66,43 → 66,43 | — | — | — |
| 09.12 17-14-51 | 85,18 → 86,60 | 35,62 → 39,67 | 7 → 9 /16 | 9 → 8 |
| 12.12 02-39-09 | 72,72 → 79,22 | 10,14 → 8,95 | 2 → 2 /16 | 7 → 9 |
| 12.12 03-23-32 | 71,20 → 71,20 | 53,85 → 52,14 | 17 → 16 /27 | 15 → 15 |

[Kişisel dönüş testi](../experiments/dec-39/pilot.html) mod yaw. 60 cm sabit. Başlangıç ve üç yönergenin geri sayımları dahil 38 s kalibrasyon, 63 s test, boşluk beklemeleri hariç. Dört saniyelik merkez bakışı iki bitişik pencereye ayrılır. Node.js 24.19.0 schedule-test.js ile 100 tohum. Tohum 115 çıktısı Python denetiminden geçti. Yapay ±12° dönüş ve ∓6° sapma geri kazanıldı. Bu kontrol yalnızca yazılımı sınar.

### Sınırlamalar

Tek kişi, tek eğitim pozu, değişen mesafe, bilinen geliştirme kayıtları. Karışık tur dahil. İlk turda da küçük baş hareketleri düzeltmeyi tetikleyebilir. İki bitişik pencere bağımsız tekrar değildir. Kamera ve indirme akışı yeni modda henüz canlı denenmedi.

### Todo

- Yeni yaw oturumunda mesh izini yaw.py ile --source olmadan değerlendir. Başarı halinde farklı kişide doğrula.

### SRS için cümle

> Transferring a right-turn correction across sessions improved correct dwell time by 0.39 percentage points on average, below the prespecified three-point threshold.

## 12 Aralık 2026 · Aynı oturumda iki yönlü merkez kalibrasyonu

### Sonuç

Ön plan 6ee9d00, uygulama 0865749. Düzeltme elendi. İki dönüşte toplam doğru süre %59,47 → %50,58 (−8,89 yüzde puan), isabet 13 → 9 /18, geçiş 3 → 7. Düz baş korundu. Sağ dönüşte süre arttı ama sol dönüş, birleşik süre, isabet ve geçiş koşulları sağlanmadı. Varsayılan yöntem değişmedi.

### Yöntem

Mehmet, pilot-2026-12-12T04-34-15, yaw, tohum 1568363481. Gözlük, normal oda ışığı, beyan 60 cm. M4 Max MacBook Pro dahili kamera, macOS 27.2.1, Chrome 159, VP9 1920×1080 30 fps, görünüm 1728×1084 CSS piksel, tam ekran doğrulanmadı. Analiz Codex, Python 3.12.14, NumPy 1.26.4, MediaPipe 0.10.21 FaceLandmarker, OpenCV 4.11.0.86, PyTorch 2.5.1 MPS, yukarıdaki L2CS Gaze360 ResNet50. [stream.py](../experiments/dec-115/stream.py) mesh ardından [yaw.py](../experiments/dec-115/yaw.py) --source olmadan. Kalibrasyon ilk dokuz hedef ve her yöne iki bitişik merkez penceresi. Sonraki 27 gösterim yalnız değerlendirme. Aynı dokuz farklı konum üç pozda tekrarlı. Hiçbir hedef çıkarılmadı.

### Ölçümler

140,724 s, 4222 kare. Kalibrasyon sonu 67,160 s (boşluk beklemesi dahil), ilk test başlangıcı 73,746 s. 38 eksik kare kullanılabilir hedef aralıkları dışında. Bu aralıklarda 586 kalibrasyon ve 1215 test karesinin tamamında ölçüm var. Başlangıç referansı −0,237°. Sağa göreli dönüş −9,926°, öğrenilen yatay açı sapması +1,839°. Sola +5,201°, sapma −2,567°. İki sol pencere +5,287° ve +5,114° ile önceden konan 5° sınırını geçti.

| Test | Medyan baş açısı | Kapsama % | Doğru süre % | İsabet /9 | Geçiş | Medyan mutlak yatay hata (ekran genişliği %) |
|---|---:|---|---|---|---|---|
| Düz | +1,35° | 88,70 → 88,70 | 66,55 → 66,55 | 6 → 6 | 1 → 1 | 6,81 → 4,44 |
| Sağ | −6,14° | 78,76 → 88,71 | 46,00 → 67,06 | 6 → 6 | 1 → 1 | 4,36 → 6,38 |
| Sol | +6,40° | 99,56 → 88,47 | 72,95 → 34,10 | 7 → 3 | 2 → 6 | 5,29 → 7,85 |

Sonuç sonrası tanı. Ham karelerin hedef başına medyan ekran koordinatları kullanıldı. Solda imzalı yatay hata medyanı −%3,93 → +%6,38. Düzeltme yaklaşık %10,3 sağa kaydırdı. Örneğin x=%90,3 hedefi için %95,6 → %105,9. Sağda doğru süre artışı iki hedefte +1476,7 ve +1500,9 ms, birinde −132,3 ms, diğer altısında sıfır. Tek seferde bir dönüş hedefi dışarıda bırakılınca birleşik fark −15,30 ile −3,54 puan arasında kaldı. Bu duyarlılık hesabı karar için kullanılmadı.

Özellik çıkarma ve çevrimiçi kontrol 109,85 s. İlk on kare hariç ortalama 25,97 ms, P95 27,82 ms, 9/4212 kare 33,33 ms üzerinde. Model yükleme, dosya yazma ve ayrı çevrimdışı analiz hariç.

### Sınırlamalar

Tek kişi ve tek oturum. Sol test dönüşü merkez kalibrasyonundan büyük olduğu için düzeltme doydu. Poz bayrağı puanlanan karelerde hiç açılmadı. Sapma hesabı 3B ışın kesişimine, uygulanan harita doğrudan açılara dayanıyor. Bu uyumsuzluk olası bir etken. Nedensellik ve STA sınıflandırma etkisi ölçülmedi. Sağ taraftaki süre kazancı tek başına daha düşük konum hatası göstermiyor.

### Todo

- Bu oturumu geliştirme verisi olarak tut. Sonraki deneyde açı ve ışın haritalarının kendi koordinatlarında kalibrasyon hatasını ayrı ölç. Yeni bağımsız kayıt öncesi yöntemi ve eşikleri sabitle.

### SRS için cümle

> Within-session center calibration reduced correct dwell time during head turns by 8.89 percentage points in one participant, with opposite effects across directions.

## 12 Aralık 2026 · Harita uyumu, kalibrasyon ve hata kaynakları

### Yöntem

Geliştirme planı. Tüm kayıtların sonuçları daha önce görülmüş durumda. Test hedefleri hiçbir modelin girdisi olamaz. Katsayı taraması yapılmayacak.

1. 04-34-15 oturumunda iki sabit harita (doğrudan açı, ışın) × üç yatay düzeltme (yok, aynı merkezde ham açı farkı, önceki 3B açı farkı). Aynı dönüş ölçeği ve doyum, aynı ham I-DT sınırları. Harita uyumu açıklamasını desteklemek için her iki haritada kendi düzeltmesi kontrolü ve diğer düzeltmeyi birleşik doğru sürede geçmeli. Ana ilerleme koşulu 6ee9d00 ile aynı.
2. Yedi oturumda ilk dokuz hedefle iki ayrı tek değişkenli doğru (yatay ve dikey) ile tam afin haritayı karşılaştır. Harita seçimi her ikisinde de eski poz bayrağı. Gerekçe dokuz noktayla çapraz eksen katsayıları gürültüyü öğrenebilir. Ayrı kontrol olarak ilk dokuz noktanın her birini dışarıda bırakarak kendi kalibrasyonunda iki haritadan düşük medyan Öklid hatalı olanı seç, eşitlikte tam afin. Seçim her harita için bağımsız. Düzeltmesiz full temel. Karşılaştırma birimi oturum. İlk iki eski sabit oturumda iki tur da sabit, diğerlerinde ilk değerlendirme sabit. Beş hareketli oturumda ortalama ≥3 puan, en az dört artış, sabit oturum ortalaması en çok 1 puan kayıp, hareketli toplam isabet düşmeyecek ve geçiş en çok iki artacak. İki alternatif de keşif.
3. Temel hatayı zaman üzerinden ayrıştır. Sabitleme oluşmayan, ekran dışı, yanlış satır, yanlış sütun, ikisi yanlış ve doğru süreler birbirini dışlasın. Aynı hedefteki kareler bağımsız tekrar sayılmaz.

### Sonuç

Harita uyumu tek başına yeterli açıklama değil. İki haritada da düzeltmesiz kol iki dönüş toplamında daha iyi. Eksenleri ayırma ve kalibrasyondan harita seçme de elendi.

### Ölçümler

12 Aralık, Mehmet'in yukarıdaki yedi kaydı, analiz Codex. Aynı Mac, yazılım ve özellik izleri. Plan d5790d9. [maps.py](../experiments/dec-115/maps.py) rec/*-mesh-*.csv rec/*personal-7080.csv. 04-34-15 ham açı sağ/sol farkları −0,084° ve −1,829°. İlk üç sütun doğru süre yüzdesi, son iki sütun dönüşlerde.

| Harita ve düzeltme | Sağ | Sol | Birleşik | Geçiş | İsabet /18 |
|---|---:|---:|---:|---:|---:|
| Açı, yok | 46,00 | 72,95 | 59,47 | 3 | 13 |
| Açı, ham açı | 46,00 | 60,89 | 53,45 | 6 | 13 |
| Açı, 3B | 67,06 | 34,10 | 50,58 | 7 | 9 |
| Işın, yok | 53,49 | 74,12 | 63,80 | 5 | 12 |
| Işın, ham açı | 53,49 | 72,94 | 63,22 | 3 | 12 |
| Işın, 3B | 49,12 | 67,81 | 58,47 | 6 | 13 |

| Harita | Sabit % | Hareketli % | Hareketli geçiş | Hareketli isabet /282 |
|---|---:|---:|---:|---:|
| Tam afin | 73,26 | 39,10 | 135 | 122 |
| Ayrı eksen | 69,52 | 39,80 | 139 | 117 |
| Kalibrasyondan seçim | 72,18 | 39,77 | 137 | 118 |

Sırasıyla sabit / hareketli zaman payları (%). Sabitlemesiz 0,91 / 1,97, ekran dışı 5,83 / 22,42, yalnız satır hatası 10,24 / 17,97, yalnız sütun hatası 6,34 / 10,33, ikisi yanlış 3,43 / 8,22, doğru 73,26 / 39,10. Ek tanıda 09.12, 02-04 ve 02-39 yakınlaşma turlarında medyan dikey hata −24,0 / −22,5 / −8,3 ekran yüzdesi, uzaklaşmada +11,7 / +16,7 / +10,8. Üst sınırı aşan yakınlaşma süresi 7,6 / 6,9 / 0,4 s, alt sınırı aşan uzaklaşma 4,2 / 2,4 / 2,4 s.

### Sınırlamalar

Kişi sayısı bir. Sabit ve hareketli ortalamaları oturum başına eşit ağırlıklı. Son iki protokolde farklı hedef sayıları var. Ekran dışı tahmini kenara sıkıştırmak gerçek ekran dışı bakışları gizleyebilir. Uygulanmadı.

### Todo

- Baş pozunun oluşturduğu sistematik kaymayı ayrı protokollerde sına.

### SRS için cümle

> During displaced poses, out-of-screen predictions accounted for 22.42% of target time and missing fixations for 1.97%, averaged over five development sessions.

## 12 Aralık 2026 · Poz kaynaklı ekran hatasının aktarımı

### Yöntem

İkinci keşif planı. Birinci kol önceki derinlik sapması düzeltmesini yalnız dikey eksene uygular. İkinci kol tam afin kontrolün üzerine ayrı geliştirme protokollerinden öğrenilen kaymayı çıkarır. Eğitimde bir poz turu tek gözlem. İlk kalibrasyona göre göz x,y,z ve yatay/dikey baş açısı değişiminden medyan imzalı ekran hatasına sabit terimsiz doğrusal ridge (transfer.py, ceza 10). Sadece başka protokoldeki hareket turları eğitimde. Eski üç 16 hedefli kayıt tek grup, mesafe ve dönüş ikinci grup, kişisel dönüş üçüncü grup. Her grup sırayla tamamen dışarıda. Tahminde test tur sınırı, hedef konumu ve istenen poz kullanılmaz. Sabit iki kayıtta tüm üç grup eğitimde. Ölçütler d5790d9 ile aynı. Katılımcı ve geliştirme kayıtları aynı olduğundan bu bir genelleme testi değil.

### Sonuç

Dikey düzeltme tek başına geçiş koşulunu kaçırdı. Kazancı araştırmaya değer. Protokol dışı poz aktarımı +1,32 puan, iki oturumda artış ve 23 ek geçişle elendi.

### Ölçümler

12 Aralık, aynı Mehmet kayıtları, Codex. Ön plan 9f59c08. [residual.py](../experiments/dec-115/residual.py) aynı yedi izle. Aşağıda doğru süre yüzdeleri.

| Hareketli kayıt | Full | Yalnız dikey | Poz aktarımı |
|---|---:|---:|---:|
| 09.12 | 33,87 | 40,14 | 31,53 |
| 02-04 | 34,12 | 51,42 | 35,47 |
| 02-39 | 30,10 | 39,01 | 29,12 |
| 03-23 | 37,94 | 38,31 | 37,65 |
| 04-34 | 59,47 | 59,47 | 68,31 |
| Ortalama | 39,10 | 45,67 | 40,42 |
| İsabet /282 | 122 | 141 | 118 |
| Geçiş | 135 | 152 | 158 |
| Sabit ortalama | 73,26 | 73,26 | 73,59 |
| Sabit isabet /98 | 74 | 74 | 75 |
| Sabit geçiş | 38 | 38 | 32 |

### Sınırlamalar

Yalnız dikey değişim ilk üç hareketli kayıtta yoğunlaşıyor. 04-34'te poz bayrağı kapalı. Eğitilen aktarım modeli başka kişileri içermiyor. Üç eski hareketli kayıt aynı hedefleri kullandığından birlikte dışarıda bırakıldı. Yalnız sabit iki kayıt aktarım eğitiminde kullanılmadı.

### Todo

- Dikey düzeltmeye eşlik eden hedef içi hücre geçişlerini azaltmayı dene.

### SRS için cümle

> Vertical-only compensation improved mean correct dwell time by 6.57 percentage points but added 17 within-target cell changes across five development recordings.

## 12 Aralık 2026 · Komşu sabitlemelerde konum kararı

### Yöntem

Üçüncü keşif planı. Full ve yalnız dikey ile ayrı ayrı karşılaştır. Ham I-DT sınırları sabit. Arası en çok 80 ms, veri kaybı olmayan ve sabitleme açı medyanlarının grup içi toplam yayılımı en çok 3° olan komşu ekran içi parçaları soldan sağa grupla. Karar tüm grup karelerinin medyanından. Zaman boşluklarına süre ekleme. Ekran dışını değiştirme. Süre ve isabet eşikleri d5790d9 ile aynı, kontrol orijinal full. Ayrıca aynı turda farklı hücreli ardışık iki hedefin ikisinde de doğru baskın hücre sayısı düşmemeli (sabit ve hareketli ayrı). Sentetik 30 Hz, 6° dört karelik dönüş korunmalı. Grup kararı ham merkezli beş kare yerine geçmez. 3° altındaki gerçek hareketi gizleme riski ayrıca gösterilecek.

### Sonuç

Geliştirme eşiğini yalnız dikey düzeltme ile komşu sabitleme kararının birleşimi geçti. Beş hareketli kaydın beşinde artış. Sabit kayıtlarda ortalama +2,15 puan, birinde −2,03 puan. Yeni bağımsız oturum gerekli. Varsayılan sistem henüz değişmedi.

### Ölçümler

12 Aralık, aynı Mehmet kayıtları, Codex. [grouping.py](../experiments/dec-115/grouping.py), ca581f7 planı ve aynı yedi iz. Dizilim doğru süre %, hedef içi geçiş, isabet, ardışık çift isabeti. Tüm kollarda sabitleme zamanları ve ekran dışı işaretleri birebir kontrol edildi (aynı izdüşümde gruplama öncesi ve sonrası).

| Yöntem | Sabit /98, çift /83 | Hareketli /282, çift /245 |
|---|---|---|
| Full | 73,26 · 38 · 74 · 47 | 39,10 · 135 · 122 · 59 |
| Full ve grup | 75,41 · 16 · 79 · 53 | 40,10 · 78 · 124 · 60 |
| Dikey | 73,26 · 38 · 74 · 47 | 45,67 · 152 · 141 · 76 |
| Dikey ve grup | 75,41 · 16 · 79 · 53 | 47,05 · 91 · 147 · 85 |

Hareketli full → birleşim. 09.12 %33,87 → 41,26, 02-04 %34,12 → 52,05, 02-39 %30,10 → 39,78, 03-23 %37,94 → 40,43, 04-34 %59,47 → 61,73. İlk üç aynı hedefli kayıt hariç iki oturum ortalama +2,37 puan. 30 Hz dört kare 6° dönüş korundu. 2° sınır geçişine ait önceden ayrılmış üç sabitleme ise tek hücreye atandı.

### Sınırlamalar

Ardışık hedef isabeti gerçek sakkadın yakalandığını kanıtlamaz. Grup kararı komşu hücreler arasındaki küçük ama gerçek hareketleri silebilir. Zaman kazancının çoğu ilk üç kayıtta, daha önce incelenen tek kişi. Son iki kayıt da geliştirme verisi.

### Todo

- Önce mevcut her uygun hücre çiftinin iki hedefinden kararlı kare kesitleri kullanarak yapay A-B-A dizisi kur. Her turda ardışık ve hücreleri farklı hedefler, A için 15'er kare, B için ortadan 4, 8 ve 15 kare, 30 Hz. Başarı üç pencerede de doğru baskın hücre. Dikey düzeltme ile grup öncesi ve sonrası eşleştir. Gerçek kayıt doğrulaması ayrı.

### SRS için cümle

> Vertical correction with adjacent fixation grouping raised mean correct dwell time from 39.10% to 47.05% during displaced poses across five development recordings of one participant.

## 12 Aralık 2026 · Kısa geri dönüş ve zaman damgası sınırı

### Sonuç

I-DT'de tam 100 ms süren pencere başlangıç zamanına göre kaçabiliyordu. Örneğin 30 Hz'de 15–18. indeksler farkı 99,99999999999994 ms. [fixations.py](../experiments/dec-84/fixations.py) artık 0,0000001 ms kayan nokta toleransı kullanıyor. 99,999 ms hâlâ eleniyor. Yedi gerçek kaydın grouping.py raporları düzeltme öncesi ve sonrası birebir aynı (SHA-256 63f430da80835ef1942490f6d6608bd858014296aa089b6c99e9886b13ff7451).

### Yöntem

[returns.py](../experiments/dec-115/returns.py), d462b99 planı. Aynı 328 çift, 15 ilk ve 15 son A karesi, B merkezinden kesit. Üç pencerede de doğru baskın hücre gerekiyor. Yalnız dikey ve dikey + grup.

### Ölçümler

12 Aralık, aynı Mehmet kayıtları, Codex. Sınır düzeltmesi öncesi dört karede 2 → 1 doğru dizi. Düzeltme sonrası 4 kare 92 → 91, 8 kare 94 → 94, 15 kare 97 → 97. Kazanılan dizi yok. Dört karede bir kayıp.

### Sınırlamalar

Kesitler gerçek göz geçişi, tepki gecikmesi veya doğal okuma ritmi içermiyor. Bu test kısa bakış duyarlılığının mutlak ölçümü değil.

### Todo

- Yeni oturumda gerçek hedef dönüşlerini ölç.

### SRS için cümle

> Fixation grouping lost one of 92 correctly decoded four-frame synthetic return sequences and preserved all correctly decoded eight- and fifteen-frame sequences.

## 12 Aralık 2026 · Yeni oturum için doğrulama planı

### Yöntem

Veri toplanmadan dondurulan doğrulama. Tek yöntem dikey derinlik düzeltmesi + komşu sabitleme grubu, kontrol değişmemiş full. Ortak zaman toleransı. Eğitim sadece düz 60 cm ilk dokuz hedef. Yeni rastgele dokuz hedef üç mesafede, düz baş 60 cm ardından 45 ve 80 cm rastgele sırada. Mesafeler hedef, gerçek ölçüm değil. 60 cm'de ayrıca 12 A-B-A dizisi. Altısı sınır yakınında, altısı uzak hücreler arasında. A 1300 ms, B 800 ms, A 1300 ms, her gösterimin ilk 500 ms'si dışarıda. Bu bölüm ayrı puanlanır. Protokol kısa geri dönüş ve derinlik etkisini ölçer, yatay baş dönüşüne kanıt sağlamaz.

İlerleme için 45 ve 80 birleşik doğru süresi en az +3 puan, iki mesafede de düşüş yok, birleşik isabet ve doğru ardışık çift düşmez, hedef içi geçiş en çok iki artar. Düz 60 cm kaybı en çok 1 puan. Üç hedefi de doğru çözülen dizi sayısı yakın ve uzakta ayrı ayrı düşmemeli. Her tipte en az bir doğru kontrol dizisi yoksa o bölüm bilgilendirici değil ve tam başarı ilan edilmez. Aynı kişide geçerse sonraki aşama farklı kişiler.

### Sonuç

[Mesafe ve geri dönüş](../experiments/dec-39/pilot.html) ve [depth.py](../experiments/dec-115/depth.py) hazır. Yeni oturum henüz alınmadı. Dondurulan karar b88cd72. Yeni iz için stream.py mesh ardından depth.py rec/...-mesh-....csv.

### Ölçümler

12 Aralık, Codex, aynı Mac ve Python ortamı, Node.js 24.19.0. schedule-test.js ve Python validate ile 100 tohum, üç bozuk program reddedildi. 9 kalibrasyon + 27 test + 36 geri dönüş gösterimi, boşluk beklemesi hariç 127,8 s. Yakın hareket ilgili ekran boyutunun %13'ü, uzak %64'ü. Tohum 99 için yapay 30 Hz gürültüsüz girişte yatay 25° ve dikey 15° tam ölçek, sabit göz konumu. Her iki kol 27/27 uzun hedef, 3/6 yakın ve 6/6 uzak dizi. Kontrol ile eşitlik beklendiği gibi ilerleme eşiğini geçmedi.

### Sınırlamalar

Yapay yakın dikey hareket 1,95°. I-DT 3° sınırının altında kaldığından her iki kolda 0/3. Yakın yatay harekette 3,25° ile 3/3. Bu nedenle eksen ayrımı da raporlanır. Gerçek bakış hassasiyeti bu örnekten çıkarılamaz. Yeni modun canlı kamera ve indirme akışı denenmedi.

### Todo

- İki yöntemi yeni tek oturumda hiçbir parametre değiştirmeden karşılaştır. İki dönüş türünü ayrı raporla.

### SRS için cümle

> The validation protocol tests depth changes separately from short return movements across horizontal and vertical cell boundaries.

## 12 Aralık 2026 · Mesafe ve geri dönüş doğrulaması

### Sonuç

**Geçmedi.** 45 ve 80 cm birleşik doğru süre %21,2551 → %32,6954 (+11,4402 puan), geçiş 6 → 6, isabet 4 → 6 /18, çift 0 → 1 /16. Ancak 60 cm kaybı 3,657 puan (izin verilen 1). İki kolda da sınır yakını ve uzak hücreler arasında 0/6 ve 0/6 tam geri dönüş. Her türde yatay 0/3 ve dikey 0/3. Kontrol bilgilendirici olmadığı için gruplamanın dönüşleri koruduğu söylenemez. Varsayılan full korundu.

### Yöntem

Plan b88cd72, uygulama 42e7975, Mehmet, 14-08-01 UTC, depth, tohum 3100787037. Gözlük, normal oda ışığı. Analiz Codex, MacBook Pro Apple M4 Max CPU ve MPS GPU, macOS 27.2.1, dahili 1920×1080 30 Hz, Chrome 159 WebM VP9, görünüm 1728×1084 CSS piksel, tam ekran bayrağı kapalı. Python 3.12.14, NumPy 1.26.4, MediaPipe 0.10.21 FaceLandmarker, OpenCV 4.11.0.86, PyTorch 2.5.1, yukarıdaki L2CS-Net Gaze360 ResNet50. 9 kalibrasyon, 27 uzun test ve 36 dönüş gösteriminin tamamı dahil. İlk 500 ms hariç, kayıp ve ekran dışı süre paydada.

```sh
cd experiments/dec-115
../dec-45/.venv/bin/python stream.py ../dec-39/rec/pilot-2026-12-12T14-08-01.webm
../dec-45/.venv/bin/python depth.py rec/pilot-2026-12-12T14-08-01-mesh-4550.csv
```

### Ölçümler

Kontrol → dikey + grup. Derinlik, hedef başına medyan göz z değerlerinin medyanı.

| İstenen cm | Tahmin cm | Poz bayrağı % | Kapsama % | Doğru süre % | İsabet /9 | Geçiş |
|---|---:|---:|---|---|---|---|
| 60 | 77,92 | 0 | 88,84 → 88,84 | 41,81 → 38,16 | 5 → 4 | 8 → 8 |
| 80 | 90,30 | 100 | 61,26 → 78,07 | 3,76 → 6,63 | 0 → 1 | 4 → 4 |
| 45 | 56,33 | 100 | 88,59 → 84,99 | 38,76 → 58,77 | 4 → 5 | 2 → 2 |

151,6982 s, son damga 151,674 s, en büyük aralık 51 ms. 4550 kare, sıfır yüz kaybı. İlk 10 hariç ortalama 26,50 ms, P95 28,13 ms, %1,10 bütçe üstü. Özellik ve çevrimiçi kontrol 120,82 s. Model açılışı ve CSV dahil stream.py 123,58 s, iki kollu depth.py 0,935 s. Toplam 49,25 s/kayıt dakikası, aktarım ve STA hariç.

**Sonuç sonrası keşif.** Gruplamasız dikey düzeltme 60/45/80 cm'de %41,815 / 61,158 / 7,683. Son ikisi birleşik %34,416, 8 geçiş, 7 isabet ve 2 çift. Sadece grup 60 cm'deki kaybı aynen üretti, birleşik puanı değiştirmedi. Hiçbir kol tam dönüş çözemedi. 80 cm'de hedef başına kare medyanlarının mutlak dikey hatası medyanı %40,28 → %34,08. Dönüşlerde kontrol yatay/dikey %14,17 / %23,44. Dördüncü kalibrasyon hedefi (%10, %50) haritada (%52,06, %36,60) çıktı. Yatay açı −1,11°, aynı sütunun üst ve alt noktaları −11,52° ve −10,98°.

### Sınırlamalar

Tek kişi, tek yeni oturum. Mesafe fiziksel referansı ve eşzamanlı göz izleyici verisi yok. Kalibrasyon sapmasının nedeni bilinmiyor. Hız donanıma, doğruluk kişiye, kameraya ve ortama bağlı. Bu oturum artık geliştirme verisi.

### Todo

- Dönüş yönünün ham tahminde korunup korunmadığını ve tek kalibrasyon noktasının etkisini ayır.

### SRS için cümle

> The combined method failed prospective validation despite an 11.44 percentage point gain at displaced distances. Neither arm decoded a complete return sequence.

## 12 Aralık 2026 · Kalibrasyonda tek aykırı noktaya dayanıklılık

### Yöntem

Sonuç öncesi keşif planı. Bir bozuk hedefin afin haritayı çekmesi olasılığına karşı dokuz kalibrasyon noktasından sekiziyle tüm tam dereceli afin uyumları kur. Kendi sekiz noktasında toplam kare ekran hatası en küçük olanı seç. Açı ve ışın için ayrı, aynı poz bayrağı, full ve gruplamasız I-DT. Test etiketiyle nokta seçimi yok. Sekiz geliştirme oturumunda sabit doğru süre ortalaması ≥3 puan artmalı, en az beşinde artış, altı hareketli ortalamasında en çok 1 puan kayıp ve her iki kümede toplam isabet ve doğru çift düşmemeli. Ek tanı olarak 12 dönüşte ham ekran medyanlarının iki adımda da istenen eksende doğru yönde değişimini say. Her türde ≥5/6 ise mutlak konumdan ayrı olarak göreli hareket sinyalini araştır. Bu tanı bilinen pencereleri kullanır, bağımsız hareket tespiti değildir.

### Sonuç

[robust.py](../experiments/dec-115/robust.py) ile bir nokta eleme elendi. Sabit +2,018 puan, hareketli isabet ve çift birer azaldı. Ancak tam hücre dizisi 0/12 olan kontrolde **bilinen pencereler ve eksen verilince yön 12/12**. Mutlak konumdan bağımsız hareket deneyi gerekçesi sağlandı.

### Ölçümler

Plan 0c7e1cf. Mehmet'in aynı sekiz kaydı, Codex, aynı M4 Max ve DEC-45 ortamı. `python robust.py rec/*-mesh-*.csv rec/*personal-7080.csv`. 04-34 için ilk değerlendirme 4. tur, poz ayrımında move kullanıldı. Sabit doğru süre %69,329 → 71,347 (5/8 artış), isabet 79 → 81 /107, çift 48 → 53 /91, geçiş 46 → 46. Hareketli %36,125 → 37,228 (4/6 artış), 126 → 125 /300, 59 → 58 /261, geçiş 141 → 157. Yeni kayıtta iki harita da dördüncü noktayı eledi. 60 cm %41,815 → 42,789, 45+80 %21,255 → 24,651. Yakın tam dönüş 0 → 0, uzak 0 → 1. Her iki kolda da her tür ve eksende 3/3 doğru gidiş ve dönüş yönü.

### Sınırlamalar

Adım büyüklüğü ve diğer eksendeki hata yön testine girmiyor. Bu sonuç hedef zamanlarını bilmeyen bir dedektörün başarısı değil. Aynı kişinin geliştirme kayıtları.

### Todo

- Olay zamanlarını gizleyerek iki yönü bulmayı dene.

### SRS için cümle

> Removing one calibration point fell short of the prespecified dwell improvement and reduced displaced target hits by one.

## 12 Aralık 2026 · Hedef zamanından bağımsız yön tespiti

### Yöntem

Keşif ön planı. Full kare konumlarında her sınırın iki yanındaki altışar karenin medyan farkını al. En büyük mutlak bileşen eksen ve işareti belirler. 80 ms üstü boşluk ve eksik kare üzerinden geçme. Eşik, ilk dokuz kalibrasyonun kullanılabilir pencereleri içinde kalan farkların en büyük mutlak bileşeni. Eşiği aşan tepelerden en güçlüyü önce seçip ±200 ms komşularını bastır. Test zamanları yalnız puanlamada. Her B ve son A başlangıcından itibaren 500 ms içinde birer tek tepe, doğru eksen ve işaret, üç kullanılabilir aralıkta fazladan tepe yoksa başarı. Her türde ≥4/6 ve sekiz oturumun uzun değerlendirme hedeflerinde toplam kullanılabilir dakikada ≤6 fazladan tepe aranacak. Geçmezse aynı kayıtlarla eşik ayarlanmayacak. Duyarlılık tanısı için eşik olmadan bilinen pencerelerde en büyük bileşenin yönünü de say.

### Sonuç

Elendi. [movement.py](../experiments/dec-115/movement.py) hedef zamanları gizliyken uzak 6/6, yakın 0/6. Uzun hedeflerde 161 / 10,1867 dakika = 15,80 ek tepe/dk. Büyük hareketlerin iki yönü de seçilebiliyor ancak mutlak AOI hâlâ yanlış.

### Ölçümler

Plan 8f125b8. Aynı Mehmet kayıtları ve M4 Max ortamı, Codex. `python movement.py rec/*-mesh-*.csv rec/*personal-7080.csv`. Tarih sırasında kalibrasyon eşiği (ekran yüzdesi) ve fazladan tepe sayıları 13,23/3 · 20,76/2 · 9,13/88 · 29,05/6 · 13,29/45 · 25,18/10 · 67,25/0 · 24,00/7. Son eşik yakın hedef aralığının (%13) üstünde. Uzak hareketlerde ilk tepe hedef başlangıcından 279–353 ms, dönüş tepesi 259–367 ms sonra. Pencere biliniyor, eksen bilinmiyorsa iki adımda doğru yön yakın 5/6 ve uzak 6/6.

### Sınırlamalar

Ek tepe sayısı hedefin sabit olduğu zamana göre hesaplandı. Gerçek göz hareketleri bilinmiyor. İki yüz milisaniyelik bastırma aralığı daha kısa hareketlerde sınanmadı. Eşik taraması yapılmadı.

### Todo

- İris kanallarının küçük hareketlerde bağımsız bilgi taşıyıp taşımadığını ölç.

### SRS için cümle

> Blind movement detection recovered all six large returns and none of the six small returns in one session.

## 12 Aralık 2026 · Küçük hareket için göz sinyali

### Yöntem

Keşif ön planı. Aynı altışar kare farklarını full ile iki gözün ortalama iris ofsetinden ilk dokuz hedefle afin kalibre edilen konumda karşılaştır. Her 500 ms yanıt penceresinde doğru yöndeki en büyük bileşen, aynı oturumun 60 cm uzun sabit değerlendirmesindeki tüm kullanılabilir altışar kare farklarının mutlak maksimumunu aşmalı. Test verisinden çıkan bu maksimum yalnız ayrışabilirlik tanısıdır, dedektör girdisi olamaz. İki adımı da aşan yakın dizi sayısı ≥4/6 ve full'den yüksekse, ayrıca uzak ≥5/6 ise iris ile yeni kör deney. Aynı ölçümde iki eksenden büyük olanı zorunlu tut. İkinci tanı olarak 60 cm uzun test ve dönüş pencerelerindeki mutlak konum hatalarını karşılaştır.

### Sonuç

İris ofsetleri küçük hareket dedektörü için elendi. Buna karşılık uzun pencerelerde yatay medyan hata düştü.

### Ölçümler

97011d7 planı. Aynı movement.py komutu, 14-08-01 Mehmet kaydı, Codex ve aynı yazılım/donanım. Sabit pencerede en büyük fark full %50,12, iris %106,49. İki tepesi de bu sınırı geçen yakın 0 → 0, uzak 5 → 0 /6. Hedef başına medyanın mutlak x/y hatası medyanı 60 cm uzun %8,97 / 7,16 → 3,69 / 13,21 ve 36 kısa gösterim %14,17 / 23,44 → 8,43 / 23,47.

### Sınırlamalar

Maksimum tek bir sıçramaya duyarlı. Eşik genelleme testi için kullanılmadı. Dönüşlerde pencere medyanı için gösterim süreleri farklı.

### Todo

- İrisin yatay avantajının başka oturumlarda sürüp sürmediğini kontrol et.

### SRS için cümle

> In one session the iris-based map reduced median horizontal error but failed the movement separation test.

## 12 Aralık 2026 · Sabit pozda yalnız yatay iris haritası

### Yöntem

Keşif ön planı. Önceki eşit ağırlıklı iki eksenli denemeden farklı olarak poz bayrağı kapalıyken yalnız x için iki gözün ortalama iris ofsetinin dokuz noktalı afin tahmini. Y ve poz değişiminde iki eksen full. Ham L2CS I-DT sınırları korunacak. Sekiz oturumda sabit doğru süre ortalaması ≥3 puan artmalı, bu fikri üreten son oturum hariç diğer yedide de ≥3 puan, en az beşinde artış. Hareketli ortalama kaybı ≤1 puan, iki kümede de toplam isabet ve doğru çift düşmemeli. Geri dönüşler ayrıca sayılacak.

### Sonuç

Elendi. Yalnız yeni oturumda +25,28 puanlık sabit baş kazancı önceki yedi kayıtta −2,68 puana döndü.

### Ölçümler

7b04980 planı, aynı sekiz kayıt, Mehmet, Codex ve aynı ortam. `robust.py --iris` aynı izlerle. Sabit %69,329 → 70,141 (4/8 artış), isabet 79 → 78, çift 48 → 44, geçiş 46 → 45. Hareketli %36,125 → 36,379, isabet 126 → 128, çift 59 → 57, geçiş 141 → 138. 14-08-01 sabit %41,815 → 67,091 fakat her iki türde 0/6 tam geri dönüş.

### Sınırlamalar

Yatay sinyal kalitesi oturumla değişiyor. Aynı kişinin kayıtlarından yöntem seçimi genellenemez.

### Todo

- Mesafe değişmeden zamanla kaymayı tekrarlı kalibrasyonla ölç.

### SRS için cümle

> The horizontal iris substitution lost 2.68 percentage points on the seven earlier sessions.

## 12 Aralık 2026 · Sabit mesafede tekrarlı kalibrasyon planı

### Yöntem

Hipotez, uzun süre sonra oluşan mutlak kayma yeniden kalibrasyonla giderilebiliyorsa ikinci turda aynı test zaman çizelgesi üzerinde yakın tarihli dokuz noktanın ilk dokuzdan daha iyi sonuç vermesi. İki eski 5 Aralık standard pilotta yine ikinci turdaki sekiz uzun hedefte kontrol et. İkisinde de artış ve ortalama ≥3 puan varsa eski kayıtlarda destek var. Eski kayıtlarda gerçek dönüş yok.

Yeni drift oturumunda 60 cm sabit, iki tur aynı dokuz kalibrasyon ve ayrı dokuz uzun test, ardından aynı 12 A-B-A dizisi. İkinci kalibrasyon ters sırada, testler ve üçlüler her tur ayrı karışık. Test hedefleri girdiye girmez. Yöntem full, merkezli beş kare, gruplama yok. İkinci tur ilk kalibrasyon kontrolü ile ikinci kalibrasyon karşılaştırılacak. Doğru süre ≥3 puan artmalı, isabet ve çift düşmemeli, hedef içi geçiş en çok iki artmalı. Yakın ve uzak tam dönüşler ayrı ayrı düşmemeli, yeni haritada her türde ≥1/6 ve toplamda en az iki ek tam dönüş gerekli. İlk tur ve iki kalibrasyondaki eş hedeflerin kayması tanı amaçlı. Bu test tekrar kalibrasyonu ürüne eklemez. Aynı mesafede yön ve zaman etkileri hâlâ karışabilir.

### Ölçümler

281f4c2 planı, 5 Aralık Mehmet standart kayıtları, 12 Aralık Codex, aynı M4 Max ve DEC-45 ortamı. İkinci tur uzun hedeflerde ilk → güncel harita. 16-26-22 %56,428 → 85,023, isabet 4 → 7 /8, çift 2 → 6 /7, geçiş 9 → 5. 18-12-48 %62,367 → 87,283, isabet 5 → 7 /8, çift 4 → 5 /7, geçiş 0 → 0. Ortalama +26,755 puan. İlk haritanın ikinci kalibrasyondaki imzalı medyan x/y hatası sırasıyla %3,43 / −2,87 ve −3,17 / 8,00.

### Yöntem · ek kontrol planı

İkinci harita doğrudan daha iyiyse ilk tur testlerinde de iki oturumda üstün olmalı. Zamanla kayma açıklamasını desteklemek için iki kayıtta da her test turu kendi kalibrasyonuyla diğerinden daha iyi olmalı. Geriye dönük tanı, ileriye dönük puana dahil değil. İlk tur için gelecek kalibrasyonu kullanırken poz bayrağının etkisini dışlamak üzere iki yönde de yalnız doğrudan açı haritasını karşılaştır.

### Sonuç

**İkinci harita iki kayıtta da her iki turda daha iyi.** Geriye dönük doğrudan açı kontrolünde ilk turda ilk → ikinci harita 16-26-22 %80,641 → 85,437 ve 18-12-48 %66,432 → 91,016. İkinci tur yüzdeleri yukarıdaki full ile aynı. Dolayısıyla kazanç sadece kalibrasyonun zamansal yakınlığıyla açıklanamaz. İkinci haritanın neden daha iyi olduğu bilinmiyor.

[drift.py](../experiments/dec-115/drift.py) ile `python drift.py rec/*05T*mesh*.csv`. Yeni [pilot](../experiments/dec-39/pilot.html) drift modunda başlangıç dahil 162,6 s + Boşluk bekleme süreleri. Node.js 24.19.0 schedule-test.js ve Python validate ile 100 tohum geçti. Tohum 99, yapay 30 Hz, tam ölçek 30° yatay ve 20° dikey, ikinci tur +9° yatay ölçüm sapması. İkinci turda doğru süre %0 → 100, isabet 0 → 9, çift 0 → 8, yakın 0 → 3, uzak 0 → 6. Yazılım denetimi, insan sonucu değil.

### Sınırlamalar

İki eski kayıt aynı kişide ve aynı sırada. İkinci kalibrasyon ilk turda geleceği kullanır, yalnız tanıdır. Yeni kayıt modunda kamera ve tarayıcı indirmesi henüz doğrulanmadı. 3×3 tüm görünüm alanında. Gerçek kod paneli ve STA etkisi ölçülmedi.

### Todo

- Yeni drift videosunda stream.py mesh ve ardından drift.py ile yalnız yeni izi değerlendir. Yeni kayıt olmadan eşikleri değiştirme.

### SRS için cümle

> The second calibration outperformed the first on both rounds of two development sessions, so temporal proximity alone cannot explain the gain.

## 12 Aralık 2026 · Sabit mesafede gerçek geri dönüşler

### Sonuç

**Geçmedi.** 281f4c2 planı, 0a94f92 uygulaması. Yeni kalibrasyon ikinci turda uzun hedeflerde +30,879 puan kazandırdı. Yakın tam dönüş yine 0/6 ve toplam tam dönüş artmadı. Varsayılan yöntem değişmedi.

### Yöntem

Mehmet, 14-35-31 UTC, drift, tohum 2953168397, 60 cm beyanı, gözlük, normal oda ışığı. Analiz Codex, Apple M4 Max MacBook Pro, macOS 27.2.1, dahili 1080p 30 Hz, Chrome 159 VP9, 1728×1084 CSS piksel, tam ekran bayrağı kapalı. 14-08-01 ile aynı Python, NumPy, OpenCV, MediaPipe, PyTorch MPS ve L2CS-Net Gaze360 sürümleri. İki turda 108 gösterim. `stream.py` ardından `drift.py rec/*14-35-31-mesh-5096.csv`.

### Ölçümler

| Tur ve harita | Ekran içi % | Doğru süre % | Geçiş | İsabet /9 | Çift /8 | Yakın /6 | Uzak /6 |
|---|---:|---:|---:|---:|---:|---:|---:|
| 1 · ilk | 97,052 | 68,817 | 6 | 7 | 5 | 0 | 3 |
| 2 · ilk | 88,825 | 59,783 | 2 | 5 | 4 | 0 | 1 |
| 2 · ikinci | 99,941 | 90,662 | 2 | 8 | 6 | 0 | 1 |

İlk haritanın ikinci kalibrasyondaki imzalı medyan x/y hatası −%16,004 / +%1,558. İkinci harita geriye dönük doğrudan açı kontrolünde ilk turu da %68,817 → 88,768 yükseltti. Önceki iki standart kayıttaki yön üçüncü kez görüldü. İkinci kalibrasyon sırası burada ters.

169,8886 s, son damga 169,867 s, en büyük aralık 51 ms. 5096 kare, sıfır yüz kaybı. İlk 10 hariç ortalama 26,51 ms, P95 28,41 ms, %0,69 bütçe üstü. Özellikler 135,36 s. stream.py 137,80 s ve drift.py 0,942 s, toplam 49,00 s/kayıt dakikası. Video çizimi, aktarım ve STA hariç.

### Sınırlamalar

Tek kişi, hedeflere gerçekten bakıldığını doğrulayan harici referans yok. Zamanla kayma, alışma ve kalibrasyon kalitesi ayrıştırılamadı. Bir yüzün bulunması gözlerin açık olduğunu garanti etmez. Hız donanıma, sonuçlar kameraya ve kişiye bağlı. Bu oturum artık geliştirme verisi.

### Todo

- İki drift turu ve önceki depth dönüşlerinde, her tur kendi kalibrasyonuyla, hedef penceresi medyanı ve I-DT baskın hücre kararını karşılaştır. Bilinen pencerede her iki yakın hareket yönü ≥12/18 doğru ve üç mutlak hücre ≤6/18 doğru ise konum hatasını önceliklendir. Pencere medyanı I-DT'den ≥6 ek tam yakın dizi çözerse segmentasyonu da önceliklendir. Yön için en büyük bileşen ve işareti birlikte doğru olmalı.
- İkinci kalibrasyon avantajının önceden anlaşılabilirliğini üç çift kayıtta ölç. Her dokuzlu içinde tek hedef dışarıda bırakılarak açıdan afin haritanın medyan Öklid ekran hatasını hesapla. İkinci dokuzlu üçünde de daha düşük çıkarsa yeni kayıtta seçimi sına. Bu seçim kuralı test etiketlerini kullanmaz, sonuçları görülen oturumlarda keşiftir.

### SRS için cümle

> On a repeated fixed-distance test, recalibration improved long-target dwell accuracy from 59.78% to 90.66% without increasing complete return hits.

### Görsel tekrar

[replay.py](../experiments/dec-115/replay.py) 30 Hz, 1600×900 H.264. DEC-45 Python ortamında `python replay.py rec/*14-35-31-mesh-5096.csv rec/gaze-drift.mp4` ve `python replay.py rec/*14-08-01-mesh-4550.csv rec/gaze-depth.mp4`. Yalnız JSON ve CSV okunur. Drift her turda kendi kalibrasyonu, depth üç mesafede ilk kalibrasyon. Siyah nokta hedef, mor tek kare full tahmini, turkuaz çember merkezi ekran koordinatlarının merkezli beş kare medyanı. Çapı sabit, güven aralığı değil. Turuncu kenar işareti dışarı taşmanın yönüdür. Uzaklık orijinal CSS pikselinde, ekran dışı koordinat korunur. Ölçüm tablosu I-DT süreleriyle hesaplandığı için anlık gösterge farklı olabilir. İlk 500 ms gösterilir ve puan dışıdır. Kayıt damgasına en yakın kare, en çok 40 ms fark. Yönergeler ve kalibrasyonlar atlandı. Çıktılar 3531 ve 1621 kare, FFmpeg ile eksiksiz çözüldü.

- Pillow contributors. [Pillow 13.0.0, Image module](https://pillow.readthedocs.io/en/stable/reference/Image.html), Python Imaging Library, erişim 12 Aralık 2026.
- FFmpeg developers. [FFmpeg 9.1, rawvideo demuxer](https://ffmpeg.org/ffmpeg-all.html#rawvideo), erişim 12 Aralık 2026.

## 12 Aralık 2026 · Yön ile konumun ayrılması

### Sonuç

8c7e561 planı. Konum hatası öncelikli. Yakında doğru yön 15/18, hem bilinen pencere medyanı hem I-DT ile tam isabet 0/18. Kalibrasyon içi hata ile ikinci haritayı seçme elendi.

### Yöntem

[probes.py](../experiments/dec-115/probes.py) `rec/*05T*mesh*.csv rec/*T14*mesh*.csv` (2133, 2131, 4550 ve 5096 kare). Hedef pencereleri yalnız tanıda. Aynı Mehmet kayıtları, Codex, aynı M4 Max ve yazılım.

### Ölçümler

Her satırda altı yakın ve altı uzak üçlü. Sıra her iki adımda doğru yön / pencerede üç doğru hücre / I-DT ile üç doğru hücre. İmzalı hata, yakın hedeflerin pencere medyanlarının hedefe göre farkının medyanı.

| Blok | Yakın | Uzak | Yakın x/y % |
|---|---|---|---|
| Depth | 5 / 0 / 0 | 6 / 0 / 0 | −7,23 / +23,26 |
| Drift 1 | 5 / 0 / 0 | 6 / 3 / 3 | −13,99 / −8,71 |
| Drift 2 | 5 / 0 / 0 | 6 / 0 / 1 | +7,33 / −16,25 |

Dokuz noktada birini dışarıda bırakarak medyan Öklid hata (ekran yüzdeleri). 5 Aralık 16-26 %7,509 → 11,324, 18-12 %11,520 → 11,582, drift %11,420 → 11,151. Sadece 1/3 doğru seçim. Ek tanıda 12'şer dönüş gösteriminin ilk ve son grubunda baş pitch medyanı depth −3,41° → +0,98°, drift 1 +6,46° → +8,91°, drift 2 +7,75° → +10,03°. Dikey hata sırasıyla +%24,04 → +22,97, −%9,70 → −9,34 ve −%16,25 → −17,49. Tek bir baş açısının neden olduğu gösterilmedi.

### Sınırlamalar

Yön bilinen yanıt pencerelerinde ölçüldü. Eşzamanlı gerçek göz hareketi verisi yok. Tek kişi, iki oturum ve drift içinde tekrarlı diziler. Yön puanı gerçek zamanlı algılama başarısı değildir.

### Todo

- İki uçtaki kalibrasyonlarla aradaki kayıt bölümünü düzeltmeyi dene.

### SRS için cümle

> In known response windows, 15 of 18 small return sequences preserved movement direction but none yielded all three correct cells.

## 12 Aralık 2026 · İki kalibrasyon arasında çevrimdışı eşleme

### Yöntem

Keşif ön planı. İki standart kayıt ve drift ilk turu iki kalibrasyon arasında kaldığı için aynı kareye iki doğrudan açı haritası uygula. İlk kalibrasyon bitişinden ikinci başlangıcına kadar zamanla doğrusal ağırlıkla ekran koordinatlarını birleştir. İkinci kol iki haritanın eşit ortalaması. İlk harita kontrolü, ham I-DT aynı. Model girdisinde test etiketi veya test sınırı yok. Her kol için üç oturum eşit ortalama doğru sürede ≥3 puan, her oturumda kayıp ≤1 puan, toplam isabet ve çift düşmemeli. Drift ilk turunda ≥1 yakın ve ≥3 uzak tam dizi gerekli. Zaman bağımlılığını desteklemek için doğrusal kol eşit ortalamayı ayrıca ≥3 puan geçmeli. Sonraki kalibrasyon izinli, sonraki testler girdi olamaz.

### Sonuç

İki kol da geliştirme eşiğini geçti. İlk harita %71,963, doğrusal %77,451 (+5,488), eşit %82,445 (+10,482). Doğrusal yöntem eşit ortalamadan 4,994 puan geride. Zaman bağımlılığı lehine kanıt yok. Daha önce raporlanan tek başına ikinci harita ilk turda üç oturumda ortalama %88,407.

### Ölçümler

bb2b88e planı, aynı üç Mehmet kaydı, Codex ve M4 Max ortamı. `drift.py rec/*05T*mesh*.csv rec/*14-35-31*mesh*.csv`. Sıra ilk, doğrusal, eşit.

| İlk tur | Doğru süre % | Geçiş | İsabet | Çift |
|---|---|---|---|---|
| 16-26 | 80,641 / 86,794 / 85,437 | 5 / 4 / 2 | 6 / 7 / 7 | 3 / 5 / 5 |
| 18-12 | 66,432 / 72,308 / 75,967 | 6 / 4 / 6 | 5 / 5 / 5 | 1 / 1 / 1 |
| Drift | 68,817 / 73,251 / 85,932 | 6 / 7 / 2 | 7 / 8 / 8 | 5 / 7 / 7 |

Drift yakın 0 / 1 / 1, uzak 3 / 4 / 4. İki kol da yalnız bir yakın üçlü kazanıyor.

### Sınırlamalar

İkinci kalibrasyon ilk testten sonra yapıldı. Sonuç kayıt sonu kalibrasyonu gerektiren bir senaryo için geçerli. Sadece bir oturumda gerçek geri dönüş var.

### Todo

- İki kalibrasyonun da önce geldiği ikinci turda eşit ortalamayı aynı iki tekil açı haritasıyla karşılaştır. İki tekil ortalamadan da en az 3 puan daha yüksek doğru süre, toplam isabet ve çiftte kayıp olmaması ve drift dönüşlerinde her türde en iyi tekil sonucu koruyup ≥1 yakın tam dizi koşuluyla kullanıma aday kabul et. Üstün değilse tek başına ikinci harita kazancının ısınmadan mı, tekrar kalibrasyondan mı geldiğini ayırmak gerekir.

### SRS için cümle

> Averaging two calibrations improved first-round dwell accuracy in three sessions but required calibration after the test.

## 12 Aralık 2026 · İki harita da hazırken karşılaştırma

### Sonuç

Eşit ortalama elendi. İkinci test turunda üç kaydın üçünde de ikinci harita tek başına daha yüksek doğru süre verdi. Yakın tam dönüşte iki haritanın ortalaması bir ek dizi çözdü.

### Yöntem

66dd4af planı, aynı drift.py komutu, aynı Mehmet kayıtları ve M4 Max ortamı. İki dokuzlu da bu karşılaştırmada testten önce. Codex. [replay.py](../experiments/dec-115/replay.py) --compare ile 14-35-31 izinin ikinci turu aynı açılar üzerinde iki harita, ilk turuncu ve ikinci turkuaz. 1766 kare 58,87 s, FFmpeg ile çözüldü.

### Ölçümler

İkinci tur ilk / eşit / ikinci harita. 16-26 %56,428 / 69,959 / 85,023. 18-12 %62,367 / 72,331 / 87,283. Drift %59,783 / 87,913 / 90,662. Ortalama %59,526 / 76,734 / 87,656. İsabet 14 / 19 / 22 (25 hedef), çift 10 / 14 / 17 (22 çift). Drift yakın 0 / 1 / 0, uzak 1 / 1 / 1.

### Sınırlamalar

İkinci kalibrasyona kadar eski kayıtlarda sekiz, yeni kayıtta 45 test gösterimi de geçti. İki dokuzlunun art arda gelmesi henüz sınanmadı. Süreler tek kişinin kayıtlarından.

### Todo · 36 saniye kalibrasyonun ileriye dönük sınaması

Yeni paired kaydı, 60 cm düz, tek oturum, normal sıra ve hemen ardından ters sıra dokuzar hedef (36 s). Ayrı dokuz uzun test, 12 A-B-A dizisi, aynı dokuz uzun test tekrar karışık. Testte araya ek kalibrasyon girmeyecek. İki ayrı full haritası ilk ve ikinci dokuzluyla kurulur. Tek karar ikinci harita eksi ilk. 18 uzun gösterimde toplam doğru süre ≥3 puan artmalı, erken ve geç dokuzlular ayrı ayrı en çok 1 puan kaybedebilir. Toplam isabet ve doğru çift düşmemeli, hedef içi geçiş en çok iki artmalı. Yakın ve uzak tam dönüşler ayrı ayrı düşmemeli ve ikinci haritada her türde ≥1 doğru olmalı. Dönüşler uzun testten ayrı. Yeni kaydı gördükten sonra eşik değişmez. Amaç iki kısa kalibrasyonun faydasını sınamak. Alışma ve sıra etkisini tek başına ayıramaz.

### SRS için cümle

> The second map outperformed the average of both maps on long targets across three second-round tests.

### Uygulama · Çift kalibrasyon

458a7d1 planı. [pilot.html](../experiments/dec-39/pilot.html) paired modu, 12 Aralık Codex, aynı M4 Max ortamı. Boşluk beklemesi hariç 118,8 s. Ters sıraya geçişte iki bitişik pencere aynı köşeyi gösterir. İki bağımsız bakış sayılmaz. Node.js 24.19.0 schedule-test.js ve Python doğrulayıcıları ile 100'er paired ve drift dizisi. Dört bozuk olay türü reddedildi. Tohum 99, önceki yapay 30 Hz senaryosu, ikinci dokuzlu başından itibaren +9° yatay sapma. İlk → ikinci harita erken ve geç %0 → 100, isabet 0 → 18 /18, çift 0 → 16 /16, geçiş 0 → 0, yakın 0 → 3 /6 ve uzak 0 → 6 /6. İnsan doğrulaması bekleniyor. Yeni videoda stream.py mesh ardından [paired.py](../experiments/dec-115/paired.py) yalnız o CSV ile çalıştırılır.

## 12 Aralık 2026 · Çift kalibrasyon doğrulaması

### Sonuç

**458a7d1 planı geçti.** Erken ve geç 18 gösterimde doğru süre %64,5624 → 74,8856 (+10,3232 puan), isabet 11 → 14 /18, çift 6 → 10 /16, geçiş 3 → 5. Yakın tam dönüş 2 → 2 /6, uzak 3 → 3 /6. Kazanç uzun hedeflerde. Aynı kişinin yeni oturumu, kişi bağımsız doğrulama sağlamaz.

### Yöntem

299a1af, Mehmet, paired 15-03-26 UTC, tohum 3337889695, gözlük, normal oda ışığı, 60 cm beyanı. Aynı MacBook Pro M4 Max MPS, macOS 27.2.1 ve DEC-45 yazılımları, Chrome 159 1920×1080 30 Hz VP9, görünüm 1728×1084. Codex, stream.py ardından `paired.py rec/*15-03-26-mesh-3692.csv`. 72 gösterim dahil. İlk 500 ms hariç, kayıp ve ekran dışı süre paydada.

### Ölçümler

| Blok | Kapsama % | Doğru süre % | Geçiş | İsabet /9 |
|---|---|---|---|---|
| Erken | 99,896 → 99,896 | 66,605 → 76,646 | 0 → 2 | 6 → 7 |
| Geç | 86,675 → 89,822 | 62,520 → 73,126 | 3 → 3 | 5 → 7 |

123,0749 s, son damga 123,059 s, 3692 kare, yüz kaybı yok. Kare aralığı min / medyan / P95 / maks 17 / 34 / 38 / 48 ms. Özellikler 98,14 s. İlk on kare hariç ortalama 26,50 ms, P95 28,12 ms. stream.py 100,58 s ve paired.py 0,496 s, toplam 49,28 s/kayıt dakikası.

### Sınırlamalar

Kayıtta 80 ms üstü boşluk yok. Bu, ekrandaki oynatıcının kare atlamadığını göstermez. Nokta sabitken gözün tam sabit kaldığı bilinmiyor. İki dokuzlunun sıra, zaman ve alışma etkileri ayrılamaz. Tek donanım ve aynı gözlük. Bu oturum artık geliştirme verisi.

### Todo · titreme ön planı

- Kareden kareye Öklid adımı ve hedefe uzaklık ayrı ölçülecek. Kontrol videodaki merkezli beş kare ekran medyanı. Ham tahmin de gösterilecek. Yeni kol medyanı ±5 kare içinde, merkeze göre medyan açıların toplam mutlak farkı ≤3° olan komşularla ortalar. 80 ms üzeri boşluk veya kayıp kare üzerinden geçme. Hedef zamanı filtreye girmez.
- On oturum, ilk kalibrasyondan full, uzun eval hedefleri. Paired ikinci kalibrasyon ayrıca. İlk 500 ms sonrası her oturumda ardışık adım P95'i ≥%25 düşmeli, eşit oturum ortalaması doğru kare süresi kaybı ≤1 puan. Depth, drift ve paired dönüşlerinde her bloğun kendi kalibrasyonuyla yakın ve uzak tam dönüş toplamları ayrı ayrı azalmamalı. 30 Hz sentetik dört kare 6° geri dönüş korunmalı. Koşullar yalnız görsel filtre için. I-DT değişmez.
- Dış veri geliştirme örneği Brown EOTT. Laptop ve PC'de Normal, Glasses, Contacts gruplarından ilk kimlikler P01, P07, P24 ve P06, P08, P17. İlk dot testinde her hücre için son tıklamadan önceki 200 ms medyanı ve tıklama ekran konumuyla afin harita. Ayrı final videosunda en yakın geçerli Tobii örneği (±25 ms, geçerli gözlerin ortalaması) referans. Videonun recording start zamanı + PTS, eşit damgalar tek medyan. Zaman belirsizliği için ayrıca bitişten hizalama. Puan için referansı ekran içinde olan zamanlar, kayıp ve ekran dışı webcam yanlış. 3×3 isabet, kapsama, medyan piksel hatası ve adım P95. Altı kişi geliştirme, diğer kişiler yöntem seçiminden ayrı tutulacak.

### SRS için cümle

> The second of two consecutive calibration grids improved correct dwell time by 10.32 percentage points on a new session without changing complete return counts.

## 12 Aralık 2026 · Görüntüdeki titreme ve mutlak hata

### Sonuç

6c6b8c3 planı. On oturumun hepsinde P95 en az %25 azaldı ama yakın tam dönüş 3 → 2 /24, uzak 8 → 6 /24. **Görsel filtre elendi.** Mevcut çember tek kareden zaten daha kararlı. Konum yanlılığı sürüyor. Varsayılan I-DT değişmedi.

### Yöntem

[jitter.py](../experiments/dec-115/jitter.py) ile `rec/*-mesh-*.csv rec/*personal-7080.csv`. Mehmet'in on kaydı, Codex, aynı DEC-45 Python ve M4 Max ortamı. Her karenin süresi sonraki damga ve medyan kare periyodundan kısa olanla sınırlı. Eksik süre paydada. Nokta sabitken ilk 500 ms sonrası ardışık hareket ve hedefe Öklid uzaklığı CSS pikseli, oturumlara eşit ağırlık. Kare puanı I-DT puanından ayrı. Ardışık adım gerçek göz hareketi, baş hareketi, ölçüm gürültüsü ve yansımayı ayıramaz.

### Ölçümler

| Uzun hedefler | Medyan adım | P95 adım | Medyan hedef hatası | Doğru kare süresi % |
|---|---:|---:|---:|---:|
| 10 oturum ham | 40,11 | 134,35 | 220,15 | 48,84 |
| Medyan 5 | 11,57 | 63,25 | 217,44 | 49,41 |
| Açıya göre ortalama | 5,90 | 21,84 | 215,50 | 49,78 |
| Paired ikinci harita ham | 35,34 | 116,76 | 162,63 | 69,97 |
| Medyan 5 | 11,25 | 54,21 | 159,39 | 70,39 |
| Açıya göre ortalama | 5,46 | 14,50 | 158,40 | 73,58 |

Yakın ve uzak toplamı ham 2 ve 8, medyan 3 ve 8, filtre 2 ve 6. Yeni paired için sırasıyla 2 ve 4, 2 ve 4, 2 ve 3. Dört karelik yapay 6° dönüş korundu.

### Sınırlamalar

Tam dizi sayısı mutlak hücre yanlılığına duyarlı. Her ek kayıp gerçek sakkadın silindiğini kanıtlamaz. Aynı kişinin farklı protokolleri. EOTT son nokta testinin tüm zaman çizelgesi hedef değişimlerini de içerir.

### Todo · bağımsız veri sınaması

Geliştirme altılısı dışında P02, P14, P29, P47, P28, P53, P10, P12, P16, P20. Aynı görev ve kamera gruplarında sıradaki iki kimlik, PC lens grubunda başka katılımcı yok. İlk altılı için tanımlanan aynı zaman eşlemesi ve tıklama haritası. Kişi başına medyan ekran hatası ve 3×3 isabet esas. Eşit kişi ağırlıklı ortalamada isabet ≥3 puan artıp medyan hata azalmadıkça filtreyi doğruluk artışı sayma. Eksik tıklama veya eşleme başarısızlığını bildir. Test grubunda ayar seçme.

### SRS için cümle

> The additional smoothing reduced large step sizes but lost three correctly localized return sequences across four blocks.

## 12 Aralık 2026 · EOTT saat kontrolü ve ek plan

### Sonuç

İlk hizalama kuralı geliştirme altılısının sadece 2/6'sında çalıştı. Son tıklama P01, P07, P24'te son kareden 511, 512 ve 529 ms sonra görünüyor. Bu durum 200 ms kalibrasyon penceresini boş bırakıyor. P17'de sekiz farklı hücre ve başlangıç görevinde kayıt sonu olayı eksik. P06 ve P08 puanlanabildi. Başlangıç saati ve medyan 5 ile kişi eşit isabet %55,892. İki kişi karşılaştırma için yeterli değil.

### Yöntem

Ek kural, bağımsız grubun sonuçlarını hesaplamadan önce. Başlangıç görevinde videonun son PTS değerini recording stop ile eşleştir. Fare tıklaması ilk görevde kalibrasyon girdisi, Tobii sadece ayrı final videosunda puanlamada. Kayıt bitişi veya dokuz farklı hücre eksikse ikinci analizde de başarısız say. Finalde iki zaman hizalamasını raporla. Ana ek karşılaştırma iki videoda da bitişten. Aynı 200 ms, ±25 ms ve 3 puan eşiği. İlk kural ayrı saklanır. Zamanı isabete göre kişiye özel ayarlama yok.

### Todo · ikinci titreme deneyi

İlk ortalama komşuluğu genişti ve kısa hedefler kayboldu. Yeni tek seçenek medyan 5 üzerine merkezli üç kareli [1, 2, 1]/4 çekirdek. Merkez ile komşunun medyan açı farkı toplamı >3° ise o komşunun ağırlığını merkeze ver. İki tarafta boşluk varsa kes. Aynı on oturum, 6c6b8c3 koşulları ve aynı sentetik dönüş. EOTT'de aynı iki filtre ve ham tahmin raporlanır. EOTT'de hareketli hedef zamanındaki adım P95'i doğrudan titreme sayılmaz.

## 12 Aralık 2026 · Kısa filtre ve titreme kaynağı

### Sonuç

14204ee planı. Kısa filtre görsel eşiği geçti. On oturum P95 ortalaması 63,25 → 41,58 px, doğru kare süresi %49,414 → 49,366. Yakın 3/24 ve uzak 8/24 tam dönüş değişmedi. Bu puanlar görselleştirme için. Ana fixation çıkarıcı ve L2CS ağırlıkları değişmedi.

### Yöntem

Aynı on kayıt, yazılım, kişi ve cihaz. `jitter.py` aynı komut. `replay.py --jitter rec/*15-03-26-mesh-3692.csv rec/gaze-jitter.mp4`. 2307 kare 30 Hz, 76,90 s, iki tarafta aynı kare ve ikinci harita. Tam video FFmpeg ile çözüldü.

### Ölçümler

İlk kalibrasyonla tarihe göre P95 adım px medyan 5 → kısa. 44,53 → 28,73 · 38,89 → 26,41 · 75,26 → 51,63 · 61,38 → 40,47 · 75,21 → 47,87 · 87,00 → 55,61 · 52,50 → 33,51 · 90,04 → 61,09 · 51,07 → 33,39 · 56,64 → 37,14. On oturum ortalama medyan adım 11,57 → 11,66, medyan hata 217,44 → 216,99 px. Yeni paired ikinci harita medyan adım 11,25 → 11,13, P95 54,21 → 35,67, medyan hata 159,39 → 159,39 px, doğru süre %70,39 → 71,50.

### Sınırlamalar

Filtre büyük sıçramaları küçültüyor, tipik adımı ve konum hatasını belirgin düşürmüyor. Çevrimdışı iki yönlü filtre gerçek zamanlı tahmin değil.

### Todo · neden deneyi

Son üç oturumdaki her uzun test hedefinden crops.sample_indices ile beş ardışık kare çifti seç. L2CS ham açı adımını (iki eksenin Öklid normu) ölç. Aynı görüntüde yalnız kutuyu sonraki karenin kutusuyla değiştir, ardından kutuyu sabit tutup görüntüyü değiştir. Her oturumda sabit kutu medyan adımı normalden ≥%20 küçükse kutu kararlılığını yeni yöntem olarak araştır. Aynı görüntüde kutu değişikliğinin etkisini ayrıca ver. Farklar toplamsal değil.

### SRS için cümle

> The shorter display filter reduced large jumps while preserving aggregate return counts. Typical step size and location error changed little.

## 12 Aralık 2026 · Yüz kutusunun etkisi

### Sonuç

cab057d planı geçti. Aynı görüntüde yalnız yüz kırpması değiştiğinde bile L2CS çıktısı değişiyor. Ardışık iki karede kutuyu aynı tutunca medyan açı adımı her üç oturumda %33–41 azaldı. Bu oranı toplam ölçüm hatasının belirli bir payı olarak yorumlayamayız.

### Yöntem

[sensitivity.py](../experiments/dec-115/sensitivity.py) ve `../dec-39/rec/*T{14-08-01,14-35-31,15-03-26}.webm`. Aynı Mehmet kayıtları, M4 Max MPS, Codex. İlk kare ve kutusu referans. İki karenin normal kırpmaları arşiv açısıyla 0,001° toleransla doğrulandı. 315 çift, çalışma süresi 39,193 s.

### Ölçümler

| Kayıt | Çift | Normal medyan / P95 ° | Yalnız kutu ° | Aynı kutu, farklı kare ° |
|---|---:|---|---|---|
| Depth | 135 | 0,841 / 2,759 | 0,576 / 2,263 | 0,561 / 1,548 |
| Drift | 90 | 0,683 / 1,695 | 0,519 / 1,634 | 0,401 / 0,965 |
| Paired | 90 | 0,426 / 1,122 | 0,345 / 1,257 | 0,250 / 0,650 |

### Sınırlamalar

Kutu değişince kırpmanın konumu ile yeniden boyutlandırma birlikte değişir. Kalan adımda gerçek göz hareketi, yansıma, baş pozisyonu ve kamera etkisi birlikte. Tek katılımcı.

### Todo · girişte kararlılık deneyi

İlk aşama paired tam kayıt, ikinci kalibrasyon. Görüntüyü değiştirmeden yüz kutusunun dört kenarına merkezli beş kare medyanı, kayıp veya >80 ms boşlukta kes. Aynı ağ, aynı full ve I-DT, haritaları yeni açılardan tekrar kur. Ham ekran adımı medyanı ve P95 en az %20 düşmeli. Uzun doğru I-DT süre kaybı ≤1 puan, isabet, çift ve yakın/uzak ayrı tam dönüş sayıları düşmemeli. Geçerse diğer iki kayıtla da sına. Farklı kişilere genelleme için yeni veri ayrılmalı.

### SRS için cümle

> Holding the crop constant across adjacent frames reduced median angular steps by 33–41% in matched samples from three development sessions.

## 12 Aralık 2026 · EOTT webcam ve Tobii karşılaştırması

### Sonuç

İlk dış kişi testinde kısa filtre 3×3 isabeti artırmadı. 10 test kişisinden 8'i bitiş zamanıyla eşleşti. Eşit kişi ortalaması medyan 5 %42,810 → kısa %42,667. Geniş filtre %42,801. Üç puan eşiğini ikisi de geçmedi. Ölçülen değerler dokuz sabit hedef ve aralarındaki geçişlerdeki Tobii hücresi ile uyumdur. Kod okuma veya deneyim sınıflandırması değil.

### Yöntem

6c6b8c3 ve 14204ee planları. 12 Aralık 2026, Codex. Brown HCI EOTT [kaynak arşivi](https://webgazer.cs.brown.edu/data/WebGazerETRA2018Dataset_Release20180420.zip) 21.263.599.023 bayt, 51 kişiden 16 kişi, yaklaşık 2,6 GB yerel alt küme ve çıktılar. ZIP merkezi dizini ve seçili üyeler HTTP Range ile alındı, ZipFile üye CRC denetimi. Arşivdeki P_NN dizinlerinden başlangıç ve final dot_test webcam videoları, olay JSON'u, P_NN.txt Tobii kaydı ve final_dot_test_locations.tsv. Ekran videosu gerekmedi. Yerel adlar rec/eott/pNN-start.webm, pNN-final.webm, pNN-events.json, pNN-tobii.txt, pNN-locations.tsv. Modele yalnız webcam kırpması ve ilk görevdeki tıklamalar girdi. Son hedef TSV dosyası girdi değil. Ham veriler, izler ve kişi videoları Git dışında.

Aynı M4 Max MPS ve DEC-45 Python ortamı. Kaynak görüntü 640×480 VP8, nominal 30 Hz, EOTT MacBook Pro ekran 1440×900 ve PC ekran 1920×1200. Kamera model ve gerçek optik parametreler bu analizde not recorded. Referans Tobii Pro X3-120, 120 Hz. [extract.py](../experiments/dec-115/extract.py) her karede MediaPipe kutusu, 16'lı L2CS çıkarımı. Her videonun ilk geçerli karesi tekil çıkarımla 0,01° toleransta eşleşti. 32 video, başlangıç 11.011 ve final 12.646 kare, her grupta dokuz eksik yüz. Toplam son PTS 791,875 s, iki çalıştırma toplamı 355,50 s (26,94 s/kayıt dakikası, özellik çıkarımı). Eşit PTS nedeniyle başlangıçta 3.642 ve finalde 4.669 ek kare tek medyan içinde birleşti. 30 Hz bağımsız zaman noktası varsayılmadı.

[eott.py](../experiments/dec-115/eott.py) kişi başına ilk dot_test içinde her hücrenin son tıklamasından önceki 200 ms, ekran koordinatına afin eşleme. Ürün için varsayılan fiziksel derinlik modeli kullanılmadı. Final görevinin geçerli bir veya iki gözünün ortalaması, true_time ile ±25 ms içinde en yakın örnek. Sadece ekran içi referansı olan benzersiz damgalar paydada. Webcam dışarıda veya eksikse hata. Referans yüzdesi tüm benzersiz damgalar içinde geçerli ekran içi referans. Kapsama bu referanslarda ekran içi webcam. Piksel hatası sonlu tahminlerde, ekran dışı dahil. Adım P95 tüm ardışık ≤80 ms çiftlerde. Kişiler eşit ağırlıklı.

```sh
cd experiments/dec-115
../dec-45/.venv/bin/python extract.py rec/eott/*.webm
../dec-45/.venv/bin/python eott.py rec/eott --end-aligned
../dec-45/.venv/bin/python eott.py rec/eott --held-out --end-aligned
```

### Ölçümler

İlk kural (--end-aligned olmadan, iki görevde başlangıç saati) testte 2/10, P10 ve P16. Ham / medyan / geniş / kısa %52,362 / 56,167 / 62,119 / 57,252. Bu alt küme yalnız PC. Bitiş hizalaması geliştirmede 5/6. Medyan 5 isabet %52,345, kısa %52,218. Test grubunda iki görev de bitişten hizalandığında aşağıdaki sonuçlar elde edildi.

| Yöntem | Referans % | Kapsama % | İsabet % | Medyan hata px | Adım P95 px |
|---|---:|---:|---:|---:|---:|
| Ham | 84,173 | 66,163 | 40,964 | 250,930 | 258,174 |
| Medyan 5 | 84,173 | 67,624 | 42,810 | 244,368 | 145,153 |
| Geniş | 84,173 | 67,354 | 42,801 | 242,526 | 137,457 |
| Kısa | 84,173 | 67,501 | 42,667 | 244,302 | 125,027 |

Medyan 5 → kısa kişi isabeti %. Laptop normal P02 12,13 → 12,36 ve P14 60,00 → 59,40. Gözlük P29 38,99 → 39,38 ve P47 22,71 → 22,50. Lens P28 24,30 → 22,80 ve P53 67,46 → 67,16. PC normal P10 62,12 → 63,28, gözlük P16 54,77 → 54,46. P12 ile P17 başlangıç görevinde kayıt sonu ve dokuzuncu farklı hücre yok, P20 kayıt sonu eksik. P28'in Tobii günlük dosyasının son satırı eksik. Görevden yaklaşık 35 s sonra, puanlama penceresi bitince okuma durduruldu. Bu düzeltme öncesi 7/10, medyan 5 %45,454 idi.

### Sınırlamalar

Son video saati başlangıca göre laptopta 495–564 ms, PC'de 111–113 ms oynadı (puanlanan sekiz test kişisi). Aynı sekiz kişide kalibrasyonu sabit tutup sadece finali başlangıçtan hizalamak medyan 5 isabetini %42,810 → 38,049 değiştiriyor. Zaman belirsizliği filtre farkından büyük. Kameralar önerilen 720p altı, iki ekranın piksel ölçeği farklı ve görevler arasında zaman var. EOTT veri setinde test kişisi başına yalnız bir son video seçildi. Alt gruplardan gözlük, lens veya mesafe etkisi çıkarılamaz. Eğitim veya hiperparametre taraması yapılmadı.

### Todo

- Kalan 35 EOTT kişisini yeni yöntem seçimine katma. Yeni bağımsız karşılaştırma için sakla. Yüksek çözünürlük ve daha güvenilir zaman için EVE erişimi araştırılabilir. İzin gerektiren iki kaynağa başvuru yapılmadı.

### SRS için cümle

> On eight evaluable held-out EOTT participants, the shorter filter changed agreement with Tobii screen cells from 42.81% to 42.67%. Clock alignment materially affected the results.

### Kaynaklar

- Papoutsaki, A., Gokaslan, A., Tompkin, J., He, Y., Huang, J. (2018). [The Eye of the Typer Dataset (EOTT)](https://webgazer.cs.brown.edu/data/). Brown HCI, ETRA 2018, Release20180420. Veri ve şema, erişim 12 Aralık 2026.
- Park, S., Aksan, E., Zhang, X., Hilliges, O. (2020). [Towards End-to-end Video-based Eye-Tracking](https://ait.ethz.ch/eve). ECCV 2020. Eşzamanlı ekran, yüz kamerası ve gaze verisi, erişim başvurulu. Erişim 12 Aralık 2026.
- Funes Mora, K. A., Monay, F., Odobez, J.-M. (2014). [EYEDIAP, a database for the development and evaluation of gaze estimation algorithms from RGB and RGB-D cameras](https://zenodo.org/records/4467455). ACM ETRA 2014, Idiap. Ticari olmayan araştırma ve lisans başvurusu. Erişim 12 Aralık 2026.

### Ek tanı ön planı · EOTT sabit hedef aralıkları

16 final_dot_test_locations.tsv dosyasının her birinde 9 farklı hedef ve 8 değişim var. Yukarıdaki tüm video raporu geçişleri de kapsar. İki saat eşlemesinin farkını azaltmak için her hedefin ilk ve son 750 ms'sini at. Kalan damgaları kamera ve Tobii için birlikte kullan. Ardışık iki damga aynı sabit aralıkta, ≤80 ms, ikisinde de geçerli ekran içi Tobii ve sonlu webcam ölçümü olmalı. Yöntem seçmeden, bitiş hizalamasıyla aynı sekiz kişide medyan 5 ve kısa filtre adım P95'lerini Tobii ile karşılaştır. Her kişide iki webcam P95'i de Tobii'den büyükse hareket farkını araştır. Bu tanı gerçek hedef etiketiyle konum düzeltmez. Saat duyarlılığı için başlangıç hizalamasındaki sabit pencere isabeti de verilecek.


### Ek tanı sonucu

[eott.py](../experiments/dec-115/eott.py) --held-out --end-aligned --fixed. Aynı 8 kişinin 1541 zaman çiftinde, bitiş hizalamasıyla, kişi eşit P95 adım ortalaması Tobii 84,59 px, webcam ham 158,28 px, medyan 5 69,46 px, geniş 28,95 px, kısa 46,57 px. Ham adım 8/8 kişide Tobii'den büyük, medyan 5 yalnız 2/8, kısa filtre 0/8. Medyan 5 / kısa hücre uyumu %43,367 / 43,378. Final başlangıçtan hizalanırsa %41,441 / 41,121. Filtreli tahmin, filtrelenmemiş Tobii akışından küçük adımlar atabilir ve aynı anda yanlış hücrede kalabilir. Bu ölçümde iki cihazın mutlak hassasiyeti sıralanamaz.

## 12 Aralık 2026 · Merkezli beş kare yüz kutusu

### Yöntem

8efbab7 planı. Önce paired, ilk aşama geçildiği için aynı yöntem depth ve drift. Bu iki kayıtta ayrı ayrı her uzun test bloğunda (depth 27 hedef birlikte, drift her tur kendi haritasıyla) ham medyan ve P95 adımda ≥%20 düşüş, doğru süre en çok 1 puan kayıp, isabet, çift ve yakın/uzak ayrı tam dönüş sayılarında kayıp olmaması aranacak. Depth için doğru süre ve isabet 60 ve 45+80 ayrı, çift 45+80. Bu iki kayıt da geliştirme verisi.

### Sonuç

Paired ilk aşaması geçti. Depth ve drift ek koşulları geçmedi. Daha sakin kutu, doğru AOI garantisi vermiyor. Varsayılan yapılmadı.

### Ölçümler

Mehmet'in 12 Aralık kayıtları, Codex, aynı M4 Max MPS ortamı. [stabilize.py](../experiments/dec-115/stabilize.py) ile her video ayrı, yeniden puanlama --score-only. İki geçişte önce kutular, sonra extract.py ile en fazla 16 karelik grup çıkarımı. Orijinal tekil çıkarıma karşı ilk geçerli kare kontrolü. Tüm zaman damgaları ve yüz geçerliliği eşleşti. Toplam süreler paired 67,00 s, depth 84,93 s, drift 96,83 s. İş yükü stream.py ile farklı. [replay.py](../experiments/dec-115/replay.py) --crop ile paired, her iki tarafta beşli ekran medyanı ve aynı ikinci dokuzlu, iki farklı kutu. 2307 kare 76,90 s, tam video çözüldü.

| Blok | Ham medyan adım px | Ham P95 px | Medyan hedef hatası px | I-DT doğru süre % | İsabet | Çift | Yakın / uzak |
|---|---|---|---|---|---|---|---|
| Paired | 35,34 → 24,04 | 116,76 → 84,24 | 162,63 → 159,92 | 74,89 → 76,32 | 14 → 15 | 10 → 12 | 2 / 3 → 2 / 3 |
| Depth | 55,40 → 43,48 | 181,62 → 154,82 | 313,08 → 314,83 | 60 cm 41,81 → 37,85 ve 45+80 cm 21,26 → 21,15 | 5 → 4 ve 4 → 4 | 0 → 0 (45+80) | 0 / 0 → 0 / 0 |
| Drift 1 | 37,75 → 32,23 | 110,95 → 87,60 | 243,61 → 243,02 | 68,82 → 68,25 | 7 → 6 | 5 → 3 | 0 / 3 → 0 / 3 |
| Drift 2 | 30,37 → 21,53 | 90,01 → 65,20 | 152,70 → 152,88 | 90,66 → 88,66 | 8 → 8 | 6 → 6 | 0 / 1 → 0 / 0 |

### Sınırlamalar

Tek kişi. Ardışık çift örneğinde kutu tamamen sabitken gerçek dizide beşli kutu medyanı hareket edebilir. Ağ çıkarımının gruplanması küçük sayısal fark yaratabilir. Yüz kutusunun etkisi gözlük veya ışığın bağımsız etkisi olarak yorumlanamaz.

### Todo

- Yeni aday yöntemlerde sabit hedef titremesi ile bakış konumu hatasını ayrı tut. Kullanılmamış EOTT kişilerini karşılaştırma yöntemi sabitlenene kadar ayır. Kamera zaman eşlemesini doğrulamadan milisaniye düzeyinde sakkad sonuçları raporlama.

### SRS için cümle

> Stabilizing the input crop reduced median steps but lost one large return and failed to preserve target accuracy across sessions.

## 12 Aralık 2026 · Tıklama kalibrasyonu ve iki gözlü ağ ön planı

### Yöntem

Keşif. Puanları daha önce görülmüş 16 EOTT kişisinin tamamı artık geliştirme verisi. Önceki bitiş hizalamasıyla değerlendirilebilen 13 kişide aynı kontrol, ekran sınırları ve referans paydası. Diğer 35 kişi kullanılmayacak. İlk görevde tıklamadan önceki 200 ms, son görevde 5 kare merkezli ekran medyanı. Test referansı hiçbir haritaya girmiyor.

1. Kalibrasyon tanısı. İlk videodaki eş zamanlı Tobii ile sadece kalibrasyon etiketlerini değiştir. Her hücrede geçerli eşleşmelerin medyanı, hiç yoksa aynı tıklama etiketi. L2CS ve kare seçimi aynı. Testte +3 puan ve ekran köşegenine bölünmüş medyan hata ortalamasında azalma varsa etiket uyuşmazlığına öncelik ver. Referans cihaz isteyen bu kol ürüne girmeyecek.
2. Yeni görüntü modeli. Intel Open Model Zoo gaze-estimation-adas-0002 ve head-pose-estimation-adas-0001, MediaPipe göz köşeleri, 1,8 göz genişliğinde kare kutular. Yönün normalize x,y bileşenlerinden dokuz tıklamaya ayrı afin harita. L2CS ile tek başına ve iki tahminin eşit ekran ortalamasıyla karşılaştır. Eksik göz tahmini yanlış. Her kol için en az +3 puan, kişilerin yarısından fazlasında artış, normalize medyan hata ortalamasında en az %5 göreli düşüş, kapsamada en çok 1 puan kayıp. Başlangıç saatiyle final hizalamasında değişim ayrıca gösterilecek. Test kişileriyle katsayı taraması yapılmayacak.
3. Ayrı 1080p tanısı. Paired son oturum, ikinci dokuzlu, iki ağ için aynı doğrudan açı haritası türü. Her modelin ham açılarından I-DT. Uzun doğru sürede ≥3 puan, isabette ve iki dönüş türünde kayıp olmaması. Bir kişinin sonucu EOTT kararı yerine geçmez.

### Sonuç

7dd553b planı. EOTT geliştirme ölçütlerini yalnız iki haritanın eşit ortalaması geçti. Tıklamayı Tobii etiketiyle değiştirmek +1,647 puanda kaldı. Intel tek başına daha çok hücreyi doğru buldu ama medyan konum hatası arttı. 1080p paired üzerinde Intel tek başına elendi.

### Ölçümler

12 Aralık, Codex, aynı 16 Brown EOTT kişisi ve Mehmet'in 15-03-26 pilotu. P12, P17, P20 bitiş damgası eksik. Diğer 13 kişide ilk görevdeki 117 tıklamadan 104'ü için Tobii etiketi bulundu. Kamera, ekran ve saatler önceki EOTT ve paired bölümlerinde. MacBook Pro M4 Max CPU, macOS 27.2.1, OpenVINO 2025.4.0, iki CPU iş parçacığı, DEC-45 Python 3.12.14, NumPy 1.26.4, MediaPipe 0.10.21, OpenCV 4.11.0.86. Önceden çıkarılan L2CS-Net Gaze360 MPS açıları. [eyes.py](../experiments/dec-115/eyes.py) 32 EOTT videosu ve paired için 27.349 kare, 18 eksik yüz. İlk 12 video ve paired 117,29 s, diğer 20 video 128,20 s, işlemler kısmen eşzamanlı. Paired göz modeli çıkarımı tek başına 38,04 s, kayıt dakikası başına 18,55 s. Görüntü solu 33/133, sağı 362/263, 60×60 BGR. Baş dönüşü modele girdi, bağımsız göz kapama sınıflandırıcısı yok. İki FP32 ağın xml ve bin dosyalarının SHA-384 değerleri Intel manifestleriyle eşleşti. Model dosyaları ve sayısal izler yerel.

[binocular.py](../experiments/dec-115/binocular.py) rec/eott. Bitiş hizalaması, kişi eşit. Ortalama referans %84,719. Hata, kişinin sonlu tahminlerinde medyan uzaklığın ekran köşegenine oranı. Son sütun yalnız final görevini başlangıç saatine göre eşler.

| Yöntem | Kapsama % | Hücre % | Hata % | Kontrolden iyi kişi | Alternatif saat hücre % |
|---|---:|---:|---:|---:|---:|
| L2CS | 70,453 | 46,477 | 12,599 | — | 41,845 |
| L2CS, Tobii kalibrasyon etiketi | 74,559 | 48,124 | 11,924 | 10 | 43,398 |
| Intel | 77,768 | 53,171 | 13,156 | 9 | 47,780 |
| Eşit ortalama | 78,636 | 57,648 | 10,836 | 9 | 51,369 |

Kontrol → ortalama hücre yüzdeleri. P01 42,16 → 85,14 · P07 31,29 → 48,91 · P24 72,21 → 67,19 · P06 25,29 → 37,01 · P08 90,77 → 75,00 · P02 12,13 → 4,58 · P14 60,00 → 91,94 · P29 38,99 → 57,89 · P47 22,71 → 50,62 · P28 24,30 → 66,45 · P53 67,46 → 69,55 · P10 62,12 → 79,45 · P16 54,77 → 15,69.

`binocular.py --pilot rec/*15-03-26-mesh*.csv`. L2CS → Intel doğru süre %74,886 → 30,691, isabet 14 → 6 /18, çift 10 → 2 /16, geçiş 5 → 1, yakın 2 → 1, uzak 3 → 1 /6. Intel, kendi birim vektöründen dereceye çevrilen açılarla I-DT.

### Sınırlamalar

Yöntem seçimi bu kişilerin önceki sonuçları görülerek yapıldı. 13 kişi bağımsız doğrulama değildir. Intel ağının araç içi kullanımı, göz kırpması ve baş pozu modeli farklı koşullarda hata yapabilir. Hata nedeni bu karşılaştırmadan ayrışmaz.

### Todo · EOTT kişi bağımsız sınama planı

Kalan 35 kişiye tek karar. 7dd553b yöntemlerinden kontrol L2CS ve eşit ortalama. Her ikisi de sadece oturumun başlangıç tıklamalarıyla kalibre edilir. Bitiş hizalaması ana, finalin başlangıç hizalaması duyarlılık. Tüm final videoları, gözlem birimi kişi. Puanlanabilirlik iki videoda tekil başlangıç ve bitiş olayı, dokuz farklı hücre ve her birinde 200 ms içinde geçerli iki model girdisi, iki tam dereceli harita ve geçerli son Tobii eşlemesi gerektirir. Başarısız olanlar raporlanır. En az 20 kişi, ≥3 puan artış, yarıdan fazlasında artış, ortalama normalize medyan hatada ≥%5 göreli azalma, kapsamada en çok 1 puan kayıp. Kişi bazında eşleştirilmiş bootstrap 10.000 tekrar, tohum 115, yüzde 2,5 ve 97,5. Kişi sonuçlarına göre yöntem değişmez. Ayrıca paired üzerinde aynı eşit ekran ortalamasını L2CS sabitleme sınırlarında kontrol et. Önceki 1080p koşulları korunur.

### SRS için cümle

> Averaging two independently calibrated screen estimates improved mean cell agreement by 11.17 percentage points in 13 development participants, with losses in four participants.

### Kaynaklar

- Intel. [gaze-estimation-adas-0002](https://docs.openvino.ai/2023.3/omz_models_model_gaze_estimation_adas_0002.html), [head-pose-estimation-adas-0001](https://docs.openvino.ai/2023.3/omz_models_model_head_pose_estimation_adas_0001.html). Open Model Zoo 2023.0 FP32. [Gaze manifesti](https://github.com/openvinotoolkit/open_model_zoo/blob/master/models/intel/gaze-estimation-adas-0002/model.yml), [poz manifesti](https://github.com/openvinotoolkit/open_model_zoo/blob/master/models/intel/head-pose-estimation-adas-0001/model.yml), [göz kırpma bölgesi](https://github.com/openvinotoolkit/open_model_zoo/blob/master/demos/gaze_estimation_demo/cpp/include/eye_state_estimator.hpp), [gaze demo](https://github.com/openvinotoolkit/open_model_zoo/blob/master/demos/gaze_estimation_demo/cpp/src/gaze_estimator.cpp). Erişim 12 Aralık 2026.
- OpenVINO Toolkit. [Model input and output](https://github.com/openvinotoolkit/openvino/blob/master/docs/articles_en/openvino-workflow/running-inference/model-input-output.rst), OpenVINO Runtime Python 2025.4.0. Erişim 12 Aralık 2026.

## 12 Aralık 2026 · Eşit ekran ortalaması ve 1080p geri dönüşler

### Sonuç

76755de planı. 1080p koşulu geçmedi. Tam dönüşler 5/12 → 9/12 artarken doğru süre %74,886 → 65,913 ve uzun isabet 14 → 12 /18. L2CS temel yöntem olarak kaldı.

### Yöntem

Mehmet'in 15-03-26 paired kaydı, önceki M4 Max ortamı, Codex. İkinci dokuzlu ile her modelin ekran haritasını ayrı kurup eşit ortala. L2CS I-DT sınırları sabit. `binocular.py --pilot rec/*15-03-26-mesh*.csv`. [replay.py](../experiments/dec-115/replay.py) --ensemble ile yan yana gösterim, H.264, 2307 kare 76,90 s, tam video çözüldü. Videoda 5 kare merkezli ekran medyanı, tablodaki karar için I-DT.

### Ölçümler

| Uzun hedefler | Kapsama % | Doğru süre % | Geçiş | İsabet /9 |
|---|---|---|---|---|
| Erken | 99,896 → 88,787 | 76,646 → 75,475 | 2 → 3 | 7 → 7 |
| Geç | 89,822 → 97,538 | 73,126 → 56,351 | 3 → 2 | 7 → 5 |

Çift 10 → 6 /16. Yakın tam dönüş 2 → 4 /6, uzak 3 → 5 /6.

### Sınırlamalar

Tek kişi, önceden görülmüş oturum, sabit hedefler. Geri dönüşlerdeki artış diğer kod okuma koşullarını veya modelin bir sonraki bakışı öngördüğünü göstermez.

### Todo · sonuç sonrası tanı

Erken ve geç tekrarları hedef konumuna göre eşleştir. İki harita ve ortalamada geç eksi erken tahminin medyanını ve aynı işaretli hedef sayısını ölç. Bir eksende dokuz hedefin en az sekizinde aynı yön ve o eksende ekranın ≥%10'u büyüklüğünde medyan hareket varsa ortak kayma araştır. Test hedefleri model girdisi olamaz.

### SRS için cümle

> The combined estimate recovered nine of twelve returns but reduced long-target dwell accuracy by 8.97 percentage points in the paired pilot.

## 12 Aralık 2026 · Tekrarlanan hedeflerde konum kayması

### Ölçümler

e720e7c tanısı. Aynı Mehmet paired izi, Codex, aynı ortam. Her test hedefinin ilk 500 ms sonrası kare tahminlerinin medyanı, aynı hedefte geç eksi erken. Ekran genişliği ve yüksekliği yüzdesi, sağ ve aşağı pozitif. L2CS x +5,285 (8/9 sağ), y +1,421 (6/9 aşağı). Intel x −14,270 (9/9 sol), y +25,327 (9/9 aşağı). Eşit ortalama x −3,844 (8/9 sol), y +13,552 (9/9 aşağı). Intel iki eksende ve ortalama dikey eksende ortak kayma eşiğini geçti.

### Yöntem · ek tanı ön planı

Aynı göz kırpmaları ve ağırlıklarla, Intel ağına her karede anlık baş açısı yerine ikinci kalibrasyonun dokuz hedef medyanının medyanını ver. Yeni yönler için ikinci dokuzlu ile aynı afin haritayı yeniden kur. Göz görüntüleri güncel kalacak. Amaç nedensel giriş duyarlılığı, baş hareketini atmak için ürün kararı değil. Medyan mutlak kayma büyüklüğü x ve y'de ayrı ayrı en az yarıya inerse iki eksen için baş pozu girdisini önceliklendir. Aksi halde her ekseni ayrı raporla. Değişen baş açısı, göz kırpması ve göze düşen ışık birlikte değişebilir.

### Sonuç

İki eksende de yarıya düşme eşiği geçilmedi. [poseprobe.py](../experiments/dec-115/poseprobe.py) aynı 3692 kareden göz kırpmalarını bellekte bir kez aldı. Anlık baş pozuyla tüm Intel yönleri önceki izle 0,00001 toleransta eşleşti. Sabit açı yaw −0,271°, pitch +3,816°, roll −2,605°. Erken → geç baş açısı değişim medyanları +0,180°, +10,840°, +0,781°. Aynı göz görüntüleriyle sabit baş girdisinde x −%13,383 ve y +%16,786. Dokuz hedefte de sola ve aşağı kayma sürdü. Intel tek başına doğru süre %30,691 → 39,398, uzun isabet 6 → 7, çift 2 → 2, yakın 1 → 2, uzak 1 → 3. M4 Max CPU, yukarıdaki ortam, iki çıkarım dahil 55,06 s.

### Sınırlamalar

Bir kişinin aynı oturumunda, baş pozu sayısal girdisi sabitlenirken göz görüntülerindeki poz etkisi devam ediyor. Kalan sapmanın nedenini bu deney açıklamıyor. Baş açısı referans cihaz ölçümü değildir.

### Todo

- Baş pozuna göre geometrik olarak normalize edilmiş göz görüntülerini yeni protokolde araştır. Mevcut kişi sonuçlarıyla karışım ağırlığı ayarlama.

### SRS için cümle

> Holding head-pose inputs constant reduced vertical shift but left a consistent offset across all nine repeated targets.

## 12 Aralık 2026 · EOTT bağımsız katılımcı karşılaştırması

### Sonuç

**Önceden tanımlanan doğrulama geçmedi.** Eşit ortalama ölçülebilen 18 kişinin 14'ünde hücre uyumunu artırdı, 15'inde medyan hatayı azalttı. Dört performans koşulu sağlandı ancak 20 kişi koşulu sağlanmadı. 18 kişi üzerinde ortalama uyum %48,763 → 56,631 (+7,868 puan), normalize hata göreli %14,77 azaldı. Geliştirme grubundan kişi eklenmedi. Varsayılan sistem değişmedi.

### Yöntem

Plan 76755de, puanlayıcı e720e7c, analiz Codex. [Brown HCI EOTT](https://webgazer.cs.brown.edu/data/) Release20180420, yukarıdaki kaynak ve sürümler. Önceki 16 kişi dışındaki 35 kimlik. Eğitim yapılmadı. Girdi olarak her kişinin sadece ilk görevindeki tıklama etiketleri ve kendi videoları kullanıldı. Tobii sadece ayrı final değerlendirmesinde. [external.py](../experiments/dec-115/external.py) aynı dokuz hücrenin her birinde son tıklamadan önceki 200 ms, iki ayrı afin harita. L2CS veya iki ekran tahmininin eşit ortalaması, ardından merkezli beş kare medyanı. Medyan 80 ms üstü boşluk veya iz kaybını geçmez. Aynı PTS'de bir gözlem. Bitiş hizalaması ve ±25 ms eşleştirme önceki EOTT bölümüyle aynı. Her kişiye eşit ağırlık. 10.000 kişisel eşleştirilmiş bootstrap yeniden örneklemesi, NumPy tohum 115. Tek kişinin kareleri bağımsız tekrar sayılmadı.

MacBook Pro M4 Max, macOS 27.2.1, L2CS-Net Gaze360 ResNet50 MPS ve Intel iki ağ CPU FP32. Kaynak kameralar 640×480 VP8, nominal 30 Hz, model not recorded, Tobii Pro X3-120. Python 3.12.14, NumPy 1.26.4, MediaPipe 0.10.21, OpenCV 4.11.0.86, PyTorch 2.5.1, OpenVINO 2025.4.0. CRC denetimli seçili ZIP üyeleri rec/external içinde. Ekran boyutları people.json dosyasında participant_characteristics.csv tablosundan. Yerel olay kayıtlarında iki nokta testinin başlama, durma ve tıklama alanları saklandı. 20 tam kamera çifti, 13.259 + 15.749 kare, L2CS yüz kaybı 13 + 13. 969,618 s toplam son PTS. İşlemler kısmen paralel, toplam özellik çıkarma süresi not recorded. Puanlayıcı 13,61 s. 18 puanlanan kayıtta 13 laptop 1440×900, 5 PC 1920×1200.

```sh
cd experiments/dec-115
export PYTHONPATH="$PWD/.venv/ov"
# OpenVINO 2025.4.0 in .venv/ov, verified FP32 XML and BIN pairs under models/.
# Process only complete pairs, with the original identifiers retained.
for video in rec/external/*-final.webm; do
    initial="${video%-final.webm}-start.webm"
    ../dec-45/.venv/bin/python eyes.py "$initial" "$video"
    ../dec-45/.venv/bin/python extract.py "$initial" "$video"
done
../dec-45/.venv/bin/python external.py rec/external
../dec-45/.venv/bin/python poseprobe.py rec/*15-03-26-mesh-3692.csv
```

### Ölçümler

| Birincil ölçüm | L2CS | Eşit ortalama | Fark ve %95 bootstrap aralığı |
|---|---:|---:|---|
| Geçerli ekran içi Tobii % | 86,271 | 86,271 | aynı |
| Ekran içi webcam % | 70,210 | 73,222 | +3,012 [−1,373, +7,069] |
| 3×3 hücre uyumu % | 48,763 | 56,631 | +7,868 [+2,603, +13,442] |
| Medyan hata / ekran köşegeni % | 11,913 | 10,154 | −1,759 [−2,695, −0,831] |
| Adım P95 px | 128,833 | 120,048 | −8,785 |

Kişi başına hücre uyumu %. P15 60,04 → 76,92 · P34 56,87 → 44,78 · P35 61,22 → 74,34 · P41 94,16 → 97,08 · P46 80,47 → 77,18 · P48 63,70 → 59,32 · P50 57,00 → 69,14 · P51 58,43 → 59,01 · P52 65,39 → 55,73 · P55 55,44 → 64,51 · P56 29,77 → 42,05 · P57 56,58 → 70,56 · P58 21,98 → 56,04 · P60 18,52 → 35,19 · P61 1,95 → 4,26 · P62 47,46 → 52,19 · P63 35,09 → 37,90 · P64 13,66 → 43,17.

Sadece final saati başlangıca göre eşlenince %44,625 → 51,624 (+6,999 puan, aralık +2,258 ile +12,186), 11/18 artış. Normalize hata %12,802 → 10,703. Önceden belirlenmiş bitiş hizalaması değişmedi.

### Sınırlamalar

- 35 kişiden 17'si puanlanamadı. P13, 18, 19, 23, 25, 27, 31, 40, 42, 44, 45, 59 ilk kayıt bitişi eksik, P31 final bitişi de eksik. P37, 38, 39 final yönergesi var ancak final webcam videosu arşivde yok. P33 ve P54'ün Tobii günlüklerinde finali çevreleyen boşluklar 831,35 ve 307,82 s. Bu iki kişinin finalinde hiçbir Tobii örneği yok.
- Aralıklar sadece puanlanabilen katılımcılar için. Eksik kişilerdeki sonuç bilinmiyor. P61'de birleşik uyum bile %4,26. Herkes için güvenilir sonuç çıkarılamaz. EOTT hücre uyumu, pilot doğru süresi ve STA deneyim sınıflandırması ayrı ölçüler.

### Todo

- Bu veri setinin tüm 51 kimliği tarandı. Yeni bağımsız karşılaştırma için ayrı, güvenilir eşzamanlı referans kaydı olan kişiler gerekiyor. Eksik veriyi tamamlamak için farklı protokolleri bu gruba ekleme.

### SRS için cümle

> Agreement with Tobii increased by 7.87 percentage points among 18 evaluable held-out participants. The study fell short of the prespecified minimum of 20 participants.

## 12 Aralık 2026 · Baş pozuna göre göz görüntüsünü düzeltme

### Yöntem

Keşif ön planı. Önceki 1080p paired kaydının ikinci dokuzlu kalibrasyonu. Anlık Intel kontrolü ile iki yeni kolu karşılaştır. MediaPipe yüz dönüş matrisinin en yakın düzgün dönmesini al. Her gözde yerel teğet düzlemin görüntüye izdüşümünü, göz köşelerinin orta noktasındaki perspektif türeviyle yaklaşıkla. Düzlemdeki köşe mesafesinin 1,8 katı kareyi 60×60 BGR olarak örnekle. HFOV önceki 68° varsayımı. Bu yöntem gerçek göz küresini veya gözlük yansımasını modellemez. Her iki kolda da yeni kırpma ve kalibrasyon var.

- Görüntü etkisi. Ağın baş açısı girdisi eskisi gibi Intel baş modeli, çıkış doğrudan.
- Baş koordinatları. Ağda baş açısı sıfır, çıkış yönünü MediaPipe dönüşüyle kamera koordinatlarına geri al. İki dokuzluda da sola bakarken Intel x pozitif, aşağı bakarken y negatif, ön yönde z negatif. Kamera görüntüsü aynalanmamış. MediaPipe sağ, yukarı, kameraya doğru pozitif. Dönüşün iki yanında z işaretini ters çevir. Bu deneysel eksen varsayımıdır.

Kontrolün eş hedeflerde mutlak kayma medyanını iki eksende de ≥%50 düşürme, Intel tekil doğru süresinde ≥3 puan artış ve tekil yakın/uzak tam dönüşlerde kayıp olmaması mekanizma ölçütü. Kullanım için ayrıca L2CS ile eşit ortalama L2CS'yi ≥3 puan geçmeli, isabet, çift ve yakın/uzak tam dönüşler düşmemeli. İkinci kol için referans pozda birim dönüş, bilinen yapay yaw ve ters dönüş sayısal kontrolü yapılacak. İlk kayıt kararı sonrası farklı protokoller ayrı. Tüm eski EOTT kişileri artık önceden görülmüş kabul edilir, yeni bağımsızlık iddiası yok.

### Sonuç

29b5c9c planı geçmedi. Görüntüyü hizalayıp baş açısını olduğu gibi vermek, L2CS ile birleşimde 11/12 tam dönüş çözdü. İki eksendeki kayma büyüdü ve birleşim uzun hedeflerde L2CS'yi geçemedi. Yönü geri döndürme kolunda geç dokuz hedefin tamamı kaçtı.

### Ölçümler

12 Aralık, Mehmet paired 15-03-26, Codex. Aynı 1080p kayıt, M4 Max CPU ve OpenVINO ortamı. [frontal.py](../experiments/dec-115/frontal.py) rec/*15-03-26-mesh*.csv, tekrar --score-only. 3692 kare. Ham Intel kontrolü tüm karelerde arşivle 0,00001 toleransta eşleşti. Üç kol için çıkarım 46,25 s (kayıt dakikası başına 22,55 s), komut toplamı 46,70 s. Kayma eşleşmiş hedeflerin konum farkının medyanı, ekran yüzdesi. Birleşimler L2CS sabitleme sınırlarında.

| Tahmin | Kayma x / y % | Doğru süre % | İsabet /18 | Çift /16 | Geçiş | Yakın / uzak |
|---|---|---:|---:|---:|---:|---|
| L2CS | +5,28 / +1,42 | 74,89 | 14 | 10 | 5 | 2 / 3 |
| Intel | −14,27 / +25,33 | 30,69 | 6 | 2 | 1 | 1 / 1 |
| Görüntü hizalı | −14,78 / +28,02 | 34,85 | 7 | 3 | 3 | 1 / 1 |
| Yön döndürülmüş | −16,00 / +50,79 | 23,23 | 4 | 1 | 3 | 0 / 0 |
| L2CS + Intel | −3,84 / +13,55 | 65,91 | 12 | 6 | 5 | 4 / 5 |
| L2CS + hizalı | −3,64 / +15,96 | 72,64 | 13 | 7 | 4 | 5 / 6 |
| L2CS + döndürülmüş | −1,76 / +28,90 | 41,64 | 9 | 5 | 5 | 0 / 1 |

### Sınırlamalar

Tek oturum, sabit hedefler, modelin eğitim dağılımına uygunluğu bilinmeyen perspektif düzeltmesi. Merkezler düzlemde, gerçek göz yüzeyi eğri. Geometrik kayma ve kişinin gerçekten baktığı konum ayrı ölçülmedi. 11/12 gözlenen geliştirme sonucu, yeni kişiye genellenemez.

### Todo · iki ağın göreli hareketini ayırma

Son üç pilotta dört 60 cm blok (depth, drift 1/2, paired). Her blok kendi dokuzlu kalibrasyonunu kullanır. L2CS konumu F, görüntü hizalı güncel baş pozlu Intel konumu E. Üç kol F, (F+E)/2 ve F + ((E−F) − medyan(E−F))/2. Medyan iki eksende ayrı, merkezli ±1000 ms, 80 ms üstü boşluk ve iz kaybında kes. Test hedefi, blok zamanı ve hücre bilgisi düzeltme girdisi değil. L2CS I-DT sınırları sabit. Amaç uzun konum sapmasını eklemeden kısa göz hareketi bilgisini korumak. Her yeni kolu F ile karşılaştır. Eşit blok ağırlıklı uzun doğru süre kaybı ≤1 puan, tek blokta ≤3 puan kayıp, toplam isabet ve çift düşmemeli. Her dönüş türünün toplamı düşmemeli ve toplamda en az üç ek tam dizi, en az iki blokta artış. Kontrolün sıfır kaldığı bloklar dahil. Tümünün sağlanması gerekli. Sonuç sürerse daha büyük veri setinde ayrı kontrol et.

### SRS için cümle

> Eye-plane normalization combined with the face model recovered 11 of 12 return sequences in one pilot, but reduced long-target dwell accuracy and did not correct positional drift.

### Kaynaklar

- Google AI Edge. [MediaPipe Face Mesh, Face Geometry](https://github.com/google-ai-edge/mediapipe/wiki/MediaPipe-Face-Mesh), metrik kamera eksenleri, erişim 12 Aralık 2026.
- OpenCV contributors. [Image warping implementation](https://github.com/opencv/opencv/blob/5.x/modules/imgproc/src/imgwarp.cpp), ters örnekleme yönü, erişim 12 Aralık 2026. Yerel sürüm OpenCV 4.11.0.86.
- Intel Open Model Zoo, yukarıdaki gaze-estimation-adas-0002 ve baş pozu dokümanları.

## 12 Aralık 2026 · Yavaş farkı çıkarma ve kısa hareketler

### Sonuç

f26f126 ön planı. İki yöntem de koşulları geçemedi. Hizalı göz ve yüz ortalaması 9 → 30 /48 tam dönüş kazandırırken bir blokta 10,29 puan doğru süre, toplamda iki isabet ve üç çift kaybetti. Ağlar arası yavaş farkı çıkarınca tam dönüşler 12/48'e düştü. Drift 2 kaybı 7,64 puan. Tek başına zaman ortalaması bu kayıtlar için güvenilir konum düzeltmesi sağlamadı.

### Yöntem

[relative.py](../experiments/dec-115/relative.py) rec/*T1[45]-*mesh*.csv, mevcut frontal CSV'leriyle --score-only. Aynı Mehmet kayıtları, Codex ve önceki M4 Max ortamı. Depth ve drift için görüntü çıkarımı 56,96 ve 63,24 s, 4550 ve 5096 kare, sıfır kayıp. Aralarında en fazla 80 ms olan geçerli karelerde ±1 s, koordinat başına medyan. L2CS ve Intel doğrudan haritaları. Yalnızca istenen 60 cm. İlk 500 ms sonrası süre ve L2CS I-DT.

### Ölçümler

| Blok | L2CS süre % · tam dönüş | Hizalı eşit | Yavaş fark çıkarılmış |
|---|---|---|---|
| Depth | 41,81 · 0 | 46,04 · 2 | 49,48 · 1 |
| Drift 1 | 68,82 · 3 | 58,53 · 7 | 70,77 · 5 |
| Drift 2 | 90,66 · 1 | 99,94 · 10 | 83,02 · 0 |
| Paired | 74,89 · 5 | 72,64 · 11 | 73,38 · 6 |
| Ortalama süre ve toplam dönüş | 69,04 · 9 | 69,29 · 30 | 69,16 · 12 |

Aynı sıra kapsama %95,17 / 96,78 / 95,40, uzun isabet 34 / 32 / 34 (45 hedef), çift 22 / 19 / 22 (40 çift), geçiş 21 / 15 / 17, yakın dönüş 2 / 12 / 3 ve uzak 7 / 18 / 9 (24'er).

### Sınırlamalar

Tek kişi, üç oturum, dört blok. Drift'teki iki tur aynı konumları tekrarlar. Hedefin 800 ms kaldığı dönüşler okuma sırasında daha kısa bakışları temsil etmeyebilir. Blok ortalaması tek başına riskleri saklıyor.

### Todo · bileşen deneyi

Aynı dört blokta L2CS, ham Intel, hizalı Intel ve L2CS ile her birinin eşit ortalaması. Kararı puanlama penceresi değiştirmesin diye tümünde L2CS I-DT. Hiza etkisi için iki eşit karışım arasında ≥4 ek tam dönüş, ikiden fazla blokta artış ve uzun süre ortalamasında en çok bir puan kayıp. Dönüşlerde ayrı gidiş, orta ve son hedefler, süre ve yanlış geçişler ayrıca ölçülecek. Sonuçta önce hizalamanın gerekli olup olmadığına karar ver.

### SRS için cümle

> The aligned ensemble recovered 30 of 48 return sequences compared with nine for L2CS alone, while losing two of 45 long-target hits.

### Ek veri kaynakları

- Evdokimov, A., Finegan-Dollak, C. ve Robbins, A. (2024). [WEyeDS: A Desktop Webcam Dataset for Gaze Estimation](https://robbinslab.github.io/weyeds/), ETRA '24, 52. DOI 10.1145/3649902.3655646. Yüz ve göz görüntüleri, hedef koordinatları, kurumsal e-posta ile talep. Eşzamanlı cihaz kaydı doğrulanmadı.
- Kar, A. ve Corcoran, P. (2019). [NUIG_EyeGaze01](https://data.mendeley.com/datasets/cfm4d9y7bh/1), Mendeley Data, sürüm 1, DOI 10.17632/cfm4d9y7bh.1. Farklı mesafe ve pozlarda bakış CSV'leri, eşleşmiş yüz videosu doğrulanmadı. İki kaynağa erişim 12 Aralık 2026, sonuçlara katılmadılar.

## 12 Aralık 2026 · Geri dönüş kazanımının bileşenleri

### Sonuç

4e1354e planı geçmedi. Geri dönüş kazanımının çoğu iki tahmini birleştirmeden geliyor. İlave hizalamanın katkısı dört blokta sırasıyla 0, 0, 0, +2 tam dönüş. İki karışımın da isabet ve çift sayısı L2CS'den düşük.

### Yöntem

[components.py](../experiments/dec-115/components.py) rec/*T1[45]-*mesh*.csv. Önceki aynı Mehmet videoları, M4 Max ortamı, Codex. L2CS I-DT sınırları tüm sütunlarda aynı. Her bileşen kendi dokuzlu haritasıyla. Dönüş hedeflerinde ilk 500 ms payda dışında. Süreler dört blok ortalaması, sayılar toplam.

### Ölçümler

| Harita | Uzun doğru % | İsabet /45 | Çift /40 | Dönüş doğru % | A / B / A isabeti (48'er) | Tam /48 | Dönüş içi değişim |
|---|---:|---:|---:|---:|---|---:|---:|
| L2CS | 69,045 | 34 | 22 | 47,820 | 27 / 22 / 22 | 9 | 17 |
| Intel | 48,305 | 22 | 11 | 52,193 | 27 / 25 / 24 | 13 | 13 |
| Hizalı Intel | 53,737 | 25 | 14 | 54,428 | 29 / 25 / 24 | 13 | 16 |
| L2CS + Intel | 65,315 | 30 | 18 | 76,445 | 39 / 35 / 37 | 28 | 11 |
| L2CS + hizalı Intel | 69,289 | 32 | 19 | 78,032 | 40 / 36 / 38 | 30 | 8 |

### Sınırlamalar

Dönüş dizileri uzun testle aynı mekânsal dağılıma sahip değil. Buradaki değişimler aynı hedef içinde. Daha kısa okuma bakışları henüz sınanmadı.

### Todo

- İki tahmini eşit birleştirmek yerine kalibrasyon karelerinin kendi değişkenliğini dikkate almayı dene.

### SRS için cümle

> The eye-plane adjustment added two complete returns in one of four blocks compared with averaging the unwarped estimates.

## 12 Aralık 2026 · DEC-115 eski pilotların yüzde ve derece denetimi

### Sonuç

5 Aralık'taki iki sabit kayıtta baş pozisyonu düzeltmesi C, önceki DEC-84 isabetlerini değiştirmedi. Açısal hata ilkinde +0,1°, ikincisinde −0,4°. İlk karar ve 9 Aralık karşılaştırması değişmedi.

### Yöntem

[compare.py](../experiments/dec-115/compare.py) eski iki WebM için ayrı ayrı --diag-in 16.2. Arşivdeki gaze ve head CSV'leri. [DEC-84 accuracy.py](../experiments/dec-84/accuracy.py) ile aynı derece hesabı. DEC-84 sabitleme içinde filtreli açıların ortalamasını, A aynı sınırlardaki ham ortalamayı eşler. Bu tarihsel karşılaştırma iki kalibrasyon turunu birlikte kullanıyor.

### Ölçümler

Mehmet, 5 Aralık 2026 16-26-22 ve 18-12-48 UTC, 12 Aralık Codex tekrar hesabı. M4 Max, DEC-45 Python 3.12.14, NumPy 1.26.4. Kamera ve ağ geçmişi [DEC-84](dec-84-fixation.md). Kullanılan kalibrasyon karesi 812 ve 810. Her yöntemde 16/16 hedefte ölçüm var. Sıra x/y medyan hata (%), derece ve doğru hedef.

| Eşleme | 16-26 | 18-12 |
|---|---|---|
| DEC-84 | 3,1 / 6,0 · 1,8° · 12/16 | 4,0 / 3,4 · 2,2° · 13/16 |
| A | 3,2 / 5,5 · 1,7° · 12/16 | 3,9 / 3,3 · 2,2° · 13/16 |
| B | 4,0 / 6,1 · 2,0° · 11/16 | 6,3 / 7,2 · 2,2° · 9/16 |
| C0 | 3,2 / 5,2 · 1,8° · 12/16 | 3,9 / 3,5 · 2,2° · 13/16 |
| C | 3,0 / 6,7 · 1,9° · 12/16 | 3,0 / 4,8 · 1,8° · 13/16 |

### Sınırlamalar

59 cm yaklaşık ölçüm. Görüntü alanları 1728×1084 ve 1728×1028, ekran köşegeni varsayımı 16,2 inç. Donmuş tarihsel C eski açı sırasını ve eski hücre kuralını koruyor. Hareketli başa sabit mesafeyi uygulama. Bu tablo yeni I-DT doğru süre sonuçlarıyla karıştırılmamalı.

### Todo

- Bu veri üzerinden varsayılan eşlemeyi değiştirme.

### SRS için cümle

> Head-position correction preserved 12/16 and 13/16 target hits in two stationary pilot sessions.

## 12 Aralık 2026 · Kalibrasyondaki doğal değişkenlikle ortak harita ön planı

### Yöntem

Keşif. İki modelin ayrı ekran haritalarını eşit ortalamak yerine L2CS iki açısı ve Intel birim yönünün ilk iki bileşeniyle tek afin harita. Kalibrasyonda yalnız hedef medyanı yerine tüm geçerli eşleşmiş kareleri kullan. Her dokuz hedefin toplam ağırlığı bir, kare ağırlığı hedefteki kare sayısının tersi. Kareler bağımsız örnek sayılmaz. Sabit terim serbest, ek ceza veya katsayı taraması yok. Ayrı kontrol iki modelin kendi ağırlıklı kare haritalarının eşit ortalaması. Karşılaştırma önceki iki medyan haritasının eşit ortalaması.

Dört 60 cm pilot blokta ham Intel ve aynı L2CS sabitleme sınırları. EOTT'nin artık tamamı geliştirme verisi olan 31 puanlanabilir kişisinde bitiş hizalaması, aynı 200 ms kalibrasyon, 5 kare medyanı. Yeni kolun ilerlemesi için pilotlarda ortalama ≥3 puan doğru süre kazancı, hiçbir blokta >3 puan kayıp yok, toplam isabet, çift, yakın ve uzak dönüş sayılarında düşüş yok. EOTT'de ≥3 puan hücre artışı, yarıdan fazla kişide artış, normalize medyan hata ve kapsamada kötüleşme yok. İki koşul da gerekli. Test kişi etiketleri ağırlıklara girmez. Yeni bağımsız doğrulama sayılmaz.

### Sonuç

7a27128 planında iki yöntem de elendi. Ortak harita uzun doğru sürede +5,57 puan kazandırdı ancak tek blokta −3,60 puan ve toplam altı tam dönüş kaybı var. EOTT'de iki kolun da kazancı üç puanın altında.

### Ölçümler

12 Aralık, aynı Mehmet pilotları ve önceden puanlanmış 31 EOTT kişisi, önceki M4 Max ortamı, Codex. [joint.py](../experiments/dec-115/joint.py) rec/*T1[45]-*mesh*.csv ve --cohort rec. Her kalibrasyon hedefinde tasarım ve çıktı satırları geçerli kare sayısının kareköküne bölündü. Kontrol medyan çıktıları önceki EOTT izleriyle 0,000001 toleransta doğrulandı.

| Harita | Pilot doğru % | İsabet /45 | Çift /40 | Yakın / uzak | EOTT kapsama % | EOTT uyum % | EOTT hata / köşegen % |
|---|---:|---|---|---|---:|---:|---:|
| İki medyan haritası | 65,315 | 30 | 18 | 11 / 17 | 75,493 | 57,057 | 10,440 |
| Ayrı kare haritaları | 66,205 | 31 | 19 | 11 / 17 | 76,590 | 58,292 | 10,316 |
| Ortak kare haritası | 70,885 | 34 | 22 | 6 / 16 | 73,933 | 58,169 | 10,651 |

İki kolda da EOTT'de 17/31 kişide uyum arttı. Ortak haritada P64 %43,17 → 80,87, P55 %64,51 → 26,17. Ortalama, kişilerdeki farklılığı gizliyor.

### Sınırlamalar

EOTT önceki iki grubun tamamı. Geliştirme ve önceki test birleştirildiği için bu tablo bağımsız doğrulama sonucu değildir. EOTT ve Mehmet kayıtlarının payda ve görevleri farklı.

### Todo · panel boyutları için duyarlılık

[DEC-87](dec-87-kod-secimi.md) 1920×1080 ekran, A 747×435, B 791×210. Aynı 31 EOTT kişisinin tüm bitiş hizalamalı geçerli referans örnekleri. Yalnız L2CS ve önceki eşit medyan ortalaması. Normalize ekran x/y artıklarını varsayımsal 1920×1080 ekran boyutlarına ölçekle. Tam ekran ve iki panel için her eksende yarım hücreden küçük hata payını ve iki eksenin ortak payını bul. Ayrıca hücre içinde düzgün dağılımlı bir başlangıç noktası için hücrede kalma olasılığını (1−|dx|/hücre genişliği) ve (1−|dy|/hücre yüksekliği) pozitif kısımlarının çarpımıyla hesapla. Geçersiz webcam sıfır, ekran dışı artıklar kırpılmadan dahil. Kişiler eşit ağırlıklı. Bunlar karşılaştırmalı duyarlılık hesapları. Gerçek okuma veya STA ölçümü değildir. İki panelde de yarım hücre koşulunu örneklerin en az yarısı karşılamazsa tam ekran ölçümünü özgün panel için dayanak sayma.

### SRS için cümle

> Joint calibration improved long-target dwell but lost six complete returns and increased normalized position error on the pooled development data.

## 12 Aralık 2026 · Kod paneli boyutlarına hata aktarımı

### Sonuç

Önceden yazılan koşul tetiklendi: iki panelde de yarım hücre koşulunu (x ve y birlikte) örneklerin yarısı bile karşılamıyor. Tam ekran ölçümleri özgün kod paneli için dayanak sayılmaz. Eşit ortalama, LengthOfLast panelinde %20,540, Palindrome panelinde %10,417. Ortak koşulda %50'yi geçen kişi LengthOfLast'ta 1/31, Palindrome'da 0/31. Mevcut webcam hatasıyla panel içi 3×3 AOI güvenilir değil.

### Yöntem

[panel.py](../experiments/dec-115/panel.py) önceki bölümdeki "Todo · panel boyutları için duyarlılık" planını uygular. Aynı 31 EOTT kişisi (geliştirme verisi), bitiş hizalaması, ±25 ms Tobii eşleşmesi, ilk görev tıklamalarından iki ayrı afin harita, 5 kare medyan. Normalize ekran artığı 1920×1080 piksele ölçeklenir, panel hücresi panel boyutunun üçte biri. Geçersiz webcam örneği sıfır, ekran dışı artık kırpılmaz. Kişi başına ortalama, sonra kişiler eşit ağırlıklı. Düzgün dağılımlı başlangıç için hücrede kalma olasılığı max(0, 1−|dx|/w)·max(0, 1−|dy|/h).

```sh
cd experiments/dec-115
export PYTHONPATH="$PWD/.venv/ov" OMP_NUM_THREADS=1
../dec-45/.venv/bin/python panel.py --test
../dec-45/.venv/bin/python panel.py rec
```

### Ölçümler

12 Aralık 2026, Claude Code. MacBook Pro M4 Max, macOS 27.2.1, DEC-45 Python 3.12.14, NumPy 1.26.4. Mevcut özellik CSV'leri, puanlama 22,3 s. Sıra L2CS / eşit ortalama, yüzde.

| Alan (hücre px) | Yarım hücre x | Yarım hücre y | x ve y | Düzgün başlangıç | Kişi ≥%50 ortak |
|---|---|---|---|---|---|
| Tam ekran 1920×1080 (640×360) | 80,167 / 84,381 | 65,902 / 72,726 | 54,929 / 65,443 | 42,165 / 48,356 | 19 / 24 |
| LengthOfLast 747×435 (249×145) | 44,208 / 49,400 | 32,307 / 37,305 | 13,959 / 20,540 | 12,884 / 17,526 | 0 / 1 |
| Palindrome 791×210 (264×70) | 46,480 / 51,659 | 16,083 / 18,558 | 7,402 / 10,417 | 6,641 / 9,562 | 0 / 0 |

### Sınırlamalar

- Hata aktarımı, gerçek kod okuma ölçümü değil. EOTT hedefleri tüm ekrana yayılı; panel içine bakışta hata dağılımı farklı olabilir.
- EOTT 640×480 webcam ve 1440×900 / 1920×1200 ekranlar. Artıkların 1920×1080'e oransal ölçeklenmesi açı farkını yok sayar.
- Tüm 31 kişi daha önce görüldü; bağımsız test değil.

### Todo

- Gerçek panel boyutlarında hedef gösteren pilot modu (kalibrasyon tam ekran, test panel içinde).
- Daha doğru model arayışı: kişisel kalibrasyonu doğrudan öğrenen modeller (kkrausse gaze/gaze-nc ilk aday).

### SRS için cümle

> Transferring observed webcam errors to the actual code panels, fewer than 21% of samples stayed within half a 3×3 cell on both axes.

## 12 Aralık 2026 · Kalibrasyonu doğrudan öğrenen model ön planı (kkrausse gaze)

### Yöntem

Sonuçlardan önce yazıldı. Model: [kkrausse/gaze](https://github.com/kkrausse/gaze), MIT kod. Ağırlıklar Hugging Face [kkrausse/gaze-nc](https://huggingface.co/kkrausse/gaze-nc) m68 (9 nokta, MPIIFaceGaze, UT Multiview ve EVE ile de eğitilmiş, yalnız ticari olmayan kullanım) ve [kkrausse/gaze](https://huggingface.co/kkrausse/gaze) m91c (4 köşe). İkisi de Sapiens2 0.4B omurga ve Sapiens2 lisansı. DECODE akademik ve ticari değil. Erişim 12 Aralık 2026, fp32 ONNX, yerel CPU çıkarımı, video dışarı gönderilmedi.

Model her karede iki gözü kapsayan 768×252 hizalı pencere, 31 geometri sayısı ve kalibrasyon karelerinin token'larıyla çapraz dikkat kurar. Çıktı ekran merkezine göre mm. [kkgaze.py](../experiments/dec-115/kkgaze.py) demo kodunun pencere kesimini (window.ts) ve bağlam sırasını (calib.ts) OpenCV ve onnxruntime ile Python'a taşır. MediaPipe Face Landmarker VIDEO modu, demo ile aynı .task dosyası (SHA-256 64184e22…, DEC-45 ile aynı). Her kalibrasyon noktası için tek kare: kullanılan pencerenin (ilk 500 ms sonrası) ortasına en yakın yüzlü kare. Ayar veya tarama yok. 0,2 mm/CSS px (16,2" MacBook Pro). m91c için yalnız dört köşe noktası.

Değerlendirme önceki bileşen deneyiyle aynı dört 60 cm blok (depth, drift 1/2, paired ikinci kalibrasyon). Kollar:

1. L2CS kontrol (yeniden hesap).
2. gaze-nc ve m91c, L2CS I-DT sınırlarıyla (aynı fixation sınırları, yalnız konum farkı).
3. gaze-nc ve m91c, kendi I-DT sınırlarıyla: ekran mm 60 cm'de açıya çevrilir, aynı I-DT 100 ms / 3° ve 5 kare medyan.

Ek ölçümler: uzun hedeflerde medyan ve P95 konum hatası (ekran %), kare adımı medyanı, ekran dışı oran, kayıt dakikası başına işlem süresi.

**Karar kuralı.** Bir model L2CS'nin yerine geçmeye aday sayılır ancak ve ancak L2CS sınırlarıyla dört blok ortalaması uzun doğru süre ≥ L2CS + 10 puan, hiçbir blokta L2CS'ye göre > 3 puan kayıp yok, toplam isabet ve çift L2CS'den düşük değil ve tam dönüş ≥ 30/48 (önceki en iyi birleşim). Kendi sınırlarıyla aynı koşullar ikincil sonuç. Sonuç tek kişi geliştirme verisidir; EOTT için ayrı plan yazılacak.

**Uygulama notu (sonuçlardan önce, 12 Aralık):** İlk 1500 karelik denemede tahminler hedef sırasını koruyup ~5 kat ölçekli çıktı. Neden: kv grafı `ctx_mm` girdisini ham mm bekliyor ve `mm` çıktısı mm. Model README'si "mm / 100" diyor, demo kodu (model.ts) ham mm veriyor. Düzeltme 968ca9b. Kalibrasyon karelerinin kendisinde tahminler hedefin yönünde ama merkeze ~%15 yakın (138 yerine 115–126 mm). Ön plan gereği ölçek ayarı yapılmadı.

### EOTT ön planı (sonuçlardan önce)

[kkeott.py](../experiments/dec-115/kkeott.py). Aynı 31 puanlanabilir kişi, bitiş hizalaması, ±25 ms Tobii eşleşmesi. Kalibrasyon ilk görevde her hücrenin son tıklamasından 100 ms önceki yüzlü tek kare (external.py'nin 200 ms penceresinin ortası). EOTT fiziksel ekran boyutu kaydetmediği için demo ile aynı nominal 0,2646 mm/px. Tahminler L2CS kollarıyla aynı merkezli 5 kare medyanından geçer. Karşılaştırma aynı kişide L2CS ve eşit medyan ortalaması.

**Karar kuralı (gaze-nc ve m91c ayrı ayrı):** Kişi ortalamasında 3×3 hücre uyumu eşit ortalamadan ≥ 5 puan yüksek, 31 kişinin yarısından fazlasında artış, normalize medyan hata düşük ve kapsama kaybı ≤ 2 puan. Panel yarım hücre oranları (DEC-87 A ve B) ikincil sonuç. EOTT'nin tamamı önceden görüldü; sonuç geliştirme verisidir, bağımsız doğrulama değildir. Model EOTT ile eğitilmedi (model kartında yok).

## 13 Aralık 2026 · kkrausse gaze pilot sonucu (dört 60 cm blok)

### Sonuç

İki model de önceden yazılan karar kuralını geçti. L2CS sınırlarıyla uzun doğru süre dört blok ortalamasında %69,0'dan gaze-nc ile %94,0'a, m91c ile %93,5'e çıktı; her blokta artış var. Tam dönüş 38/48 (gaze-nc) ve 30/48 (m91c), önceki en iyi birleşim 30/48. Konum hatası medyanı 38,7 mm'den 17,8 mm'ye (gaze-nc) indi. Tek kişi, geliştirme verisi; endüstriyel göz izleyici düzeyi iddiası yok, eşzamanlı referans yok.

### Yöntem

Ön plan yukarıda (12 Aralık). [kkscore.py](../experiments/dec-115/kkscore.py), girdiler `rec/pilot-2026-12-12T14-08-01-mesh-4550.csv`, `…T14-35-31-mesh-5096.csv`, `…T15-03-26-mesh-3692.csv` ve aynı kayıtların `-kk-gaze-nc.csv`, `-kk-gaze.csv` çıktıları ([kkgaze.py](../experiments/dec-115/kkgaze.py)). Ayar veya tarama yapılmadı. Kaydeden: Mehmet (12 Aralık), analiz: agent (13 Aralık).

### Ölçümler

| Kol | Kapsama % | Uzun doğru süre % (blok ort.) | Bloklar | Değişim | İsabet | Çift | Yakın/uzak dönüş | Hata medyan / P95 mm | Ekran dışı % | Titreme mm |
|---|---|---|---|---|---|---|---|---|---|---|
| L2CS | 95,2 | 69,0 | 41,8 / 68,8 / 90,7 / 74,9 | 21 | 34 | 22 | 2 / 7 | 38,7 / 71,0 | 3,65 | 9,3 |
| gaze-nc (L2CS sınırları) | 98,5 | 94,0 | 87,8 / 97,0 / 99,9 / 91,4 | 12 | 43 | 38 | 17 / 21 | 17,8 / 37,6 | 0 | 3,8 |
| gaze-nc (kendi I-DT) | 99,0 | 95,2 | 92,2 / 99,6 / 99,9 / 88,9 | 10 | 43 | 37 | 19 / 21 | 17,8 / 37,6 | 0 | 3,8 |
| m91c (L2CS sınırları) | 98,5 | 93,5 | 85,1 / 97,0 / 99,9 / 92,0 | 15 | 44 | 38 | 13 / 17 | 21,9 / 44,3 | 0 | 5,2 |
| m91c (kendi I-DT) | 98,6 | 95,0 | 89,5 / 99,6 / 99,9 / 90,9 | 12 | 44 | 38 | 14 / 18 | 21,9 / 44,3 | 0 | 5,2 |

Bloklar: depth, drift 1, drift 2, paired ikinci kalibrasyon. Kural: dört kolun dördü de geçti.

İşlem süresi (Apple M4 Max, macOS 27.2.1, onnxruntime 1.32.0 CPU, fp32; gaze-nc 4 iş parçacığı nice 15, m91c 6 iş parçacığı; ikisi aynı anda koştu):

| Kayıt | Kare | gaze-nc ms/kare/blok | m91c ms/kare/blok | Kayıt dakikası başına sn (gaze-nc / m91c) |
|---|---|---|---|---|
| 14-08-01 (1 blok) | 4550 | 256,7 | 220,8 | 478 / 414 |
| 14-35-31 (2 blok) | 5096 | 255,8 | 211,5 | 935 / 777 |
| 15-03-26 (2 blok) | 3692 | 251,0 | 199,3 | 920 / 733 |

Her kalibrasyon bloğu için model ayrı koşuyor; gerçek oturumda tek blok kullanılırsa süre ~yarıya iner. Yüz bulma tüm karelerde başarılı (13 338/13 338). MediaPipe + pencere kesimi ~0,5 sn/kayıt sn.

### Sınırlamalar

- Tek kişi, tek makine, tek oturum; ön plan bu kayıtlardan sonra yazıldı (kayıtlar önceden görüldü, model çıktıları görülmedi).
- Hata ve dwell gerçek bakış yerine ekran hedefine göre; eşzamanlı referans göz izleyici yok.
- İşlem süresi makineye bağlı ve gerçek zaman değil (~8–15× yavaş). Çevrimdışı sunucu analizi için uygun; canlı kullanım için değil.
- Ağırlık lisansları ticari olmayan kullanım (gaze-nc) ve Sapiens2 lisansı; ürünleşme (Haziran 2027) öncesi tekrar bakılmalı.
- Gözlük parlaması (DEC-113) bu kayıtlarda test edilmedi.

### Todo

- EOTT sonucu (31 kişi, ön plan yukarıda).
- Gerçek kod paneli boyutunda pilot (panel yarım hücre aktarımı tekrar).
- Hız: GPU (MPS) yolu ~245–300 ms/kare, CPU'dan hızlı değil; tek blok ve kare atlama ayrı ön planla.

### SRS için cümle

> In a single-person development pilot, a calibration-conditioned gaze model raised long-target dwell accuracy from 69% to 94% and halved the median position error (38.7 mm → 17.8 mm) compared with L2CS-Net, at about 8 s of offline processing per recorded second on an Apple M4 Max CPU.

## 13 Aralık 2026 · kkrausse gaze-nc EOTT sonucu

### Sonuç

gaze-nc EOTT ön planındaki kuralı geçti. Kişi ortalaması 3×3 hücre uyumu eşit ortalamada %57,1, gaze-nc ile %89,4; 31 kişinin 30'unda artış, birinde eşit (p41, 97,08). Kod paneli yarım hücre oranı LengthOfLast'ta %20,5'ten %44,1'e, Palindrome'da %10,4'ten %24,5'e çıktı; ama hâlâ yarıdan az. EOTT önceden görüldü: geliştirme verisi, bağımsız test değil.

### Yöntem

EOTT ön planı yukarıda. [kkeott.py](../experiments/dec-115/kkeott.py) `--model gaze-nc --provider mps`: kare grafı PyTorch MPS'te (onnx2torch, CPU'ya göre fark ≤ 0,06 mm), kv grafı onnxruntime CPU. Ayar veya tarama yok. Koşu 12–13 Aralık gecesi, agent.

### Ölçümler

| Kol | Kapsama % | 3×3 uyum % | Medyan hata / köşegen % | Yarım hücre: tam ekran / A / B % |
|---|---|---|---|---|
| L2CS | 70,3 | 47,8 | 12,2 | 54,9 / 14,0 / 7,4 |
| Eşit ortalama | 75,5 | 57,1 | 10,4 | 65,4 / 20,5 / 10,4 |
| gaze-nc | 99,9 | 89,4 | 5,9 | 85,6 / 44,1 / 24,5 |

Kişi dağılımı (gaze-nc 3×3 uyum): en düşük 32,5 (p61; eşit ortalama 4,3), medyan 93,3, en yüksek 99,3. Artış medyanı 31,1 puan, en düşük 0. A = LengthOfLast, B = Palindrome panel boyutu (DEC-87).

Uyum paydası Tobii'nin ekranda olduğu tüm karelerdir; kayıp veya ekran dışı tahmin hata sayılır (eott.score). Kapsama = bu karelerde tahminin ekranda olma oranı. L2CS kollarının kapsama kaybının kaynağı (yüz bulunamama mı, ekran dışı mı) ayrıştırılmadı.

### Sınırlamalar

- EOTT tamamı önceden görüldü; sonuç geliştirme verisi.
- Fiziksel ekran boyutu kaydı yok; nominal 0,2646 mm/px. Gerçek ölçek farkı mm tahminini ölçekler, 3×3 uyumu daha az etkiler.
- Tobii referansıyla ±25 ms eşleşme; Tobii hatası da içeride.
- Kod paneli yarım hücre hâlâ < %50: panel ölçeğinde AOI kararları için yeterli değil (12 Aralık panel tetikleyicisi geçerli).

### Todo

- p61 gibi düşük kişilerde hata nedeni (ışık, gözlük, baş pozu).

### SRS için cümle

> On the EOTT development data (31 people), the calibration-conditioned model raised mean 3×3 cell agreement with the Tobii reference from 57% to 89% and improved 30 of 31 people.

## 13 Aralık 2026 · kkrausse m91c (4 köşe) EOTT sonucu

### Sonuç

m91c de EOTT kuralını geçti ama gaze-nc'den zayıf. 3×3 uyum %57,1 (eşit ortalama) → %80,8; 31 kişinin 30'unda artış. Panel yarım hücre A %24,6, B %12,4: eşit ortalamaya göre küçük artış. Dört köşeli kalibrasyon dokuz noktalı gaze-nc'nin gerisinde (%89,4).

### Yöntem

Aynı ön plan ve kod, `--model gaze --provider mps`, yalnız dört köşe kalibrasyon karesi. Ayar yok.

### Ölçümler

| Kol | Kapsama % | 3×3 uyum % | Medyan hata / köşegen % | Yarım hücre: tam ekran / A / B % |
|---|---|---|---|---|
| Eşit ortalama | 75,5 | 57,1 | 10,4 | 65,4 / 20,5 / 10,4 |
| m91c | 99,9 | 80,8 | 8,5 | 75,4 / 24,6 / 12,4 |
| gaze-nc (karşılaştırma) | 99,9 | 89,4 | 5,9 | 85,6 / 44,1 / 24,5 |

Kişi dağılımı: en düşük 23,1 (p16; eşit ortalama 15,7), medyan 90,5, en yüksek 99,3; artış medyanı 21,7 puan, en düşük 0. p61 her iki modelde de en kötülerden (m91c 24,2, gaze-nc 32,5).

### Sınırlamalar

EOTT gaze-nc bölümüyle aynı. m91c ile gaze-nc yalnız nokta sayısında değil eğitim verisinde de farklı; fark yalnız kalibrasyon noktası sayısına bağlanamaz.

### SRS için cümle

> With only four corner calibration points, the same model family reached 81% mean 3×3 agreement on EOTT, below the nine-point variant (89%).

## 13 Aralık 2026 · Hata incelemesi ön planı

### Sonuç

Önbellekten doğrulamada m91c tam dönüş toplamı 13 + 17 = 30 olarak düzeltildi. Eşik dahil. İki EOTT kolu da 30/31 kişide daha iyi.

### Yöntem

p61, p16 ve p56 için başlangıç ve son videolarda MediaPipe göz penceresinin parlaklığı, parlak yansıma, dış köşe açıklığı, kesilme ve baş yönü değişimini yerelde ölç. İlk 500 ms hariç. Aynı bitiş hizalamasıyla iki modelde ekran yüzdesi cinsinden imzalı medyan hata ve hücre uyumunu çıkar. Kayıp ve ekran dışı tahmin uyumsuz. Önceki EOTT tabloları tüm eşleşmeleri içeriyor.

### Ölçümler

Başarı üç kişide de iki aşama ve iki kolun raporlanması. Bir eksende en az 10 yüzde puan medyan sapma yönlü kayma, en az %10 eksik veya kesik pencere kırpma sorunu işareti. Parlak piksel ≥245/255. Gözlük için bağımsız etiket ara. Yansıma tek başına gözlük kanıtı sayılmaz.

### Sınırlamalar

Seçilmiş uç örnekler, nedensellik testi yapılamaz. Yalnız toplu bulgular repoya girer.

### Todo

- Hata türünü model bazında ayır.

### SRS için cümle

> The failure analysis is descriptive and uses development recordings only.

### Ek tanı ve panel pilotu ön planı

p61'de iki modelin ortak dikey sapması görüldükten sonra ek kontrol. Üç kişide son görev tıklamasından 100 ms önce ±25 ms içinde Tobii ve iki tahminin tıklamaya göre medyan farkını ayrı hesapla. İlk 500 ms hariç. Tıklama yalnız tanı içindir. En az 9 eşleşme, bir kaynakta mutlak eksen sapması ≥10 puan ve diğerinde <10 ise uyuşmazlığı o kaynak yönünde raporla. Tıklama gerçek bakış garantisi vermez.

Panel pilotunda tek tam ekran dokuzlu kalibrasyon, 60 cm, DEC-87 A ve B boyutlarında merkezli iki panel, her birinde dokuz hücre merkezi birer kez rastgele sırada. Başarı için sentetik testte 18 merkez doğru hücrede, kayıp ve dışarıdaki tahmin sıfır katkılı olmalı. Gerçek kayıtta ilk 500 ms hariç süre ağırlıklı doğru hücre ve iki eksende yarım hücre içinde süre her panelde ayrı ayrı ≥%50 olursa bir sonraki pilot aşamasına geç. Eksik süre paydada. Hedefler yalnız puanlamada.

## 13 Aralık 2026 · Üç düşük sonucun tanısı

### Sonuç

p61'de iki modelle de yaklaşık bir satır yukarı kayma var. Tobii'nin ekrandaki 550 eşleşmesinin hiçbiri üst sırada değil. Hangi tarafta sapma olduğu belirlenemedi. p16 en karanlık ve en az göz pikseli içeren kayıt, iki modelde de aşağı kayıyor. p56'da yalnız m91c yukarı kayıyor. Üçünde de yüz kaybı veya görüntü kenarından kesilme açıklaması desteklenmedi.

### Yöntem

Yerel tekrar, kkgaze.windows_of içinde aynı yüz noktaları ve placement ters dönüşümüyle dört pencere köşesi denetlendi. Gri seviye ve dış göz köşeleri arası kaynak pikseli kare medyanı. Baş eğimi göz çizgisinin açısı. kkeott ile aynı beş kare medyanı ve bitiş hizası, ilk 500 ms hariç. Δy = tahmin eksi Tobii, ekran yüksekliğinin yüzdesi.

### Ölçümler

| Kayıt | Gri başlangıç → son | Açıklık px | Eğim ° | Uyum % gaze-nc / m91c | Δy gaze-nc / m91c |
|---|---|---|---|---|---|
| p61 | 74 → 81 | 119 → 126 | 1,6 → 1,3 | 33,1 / 24,7 | −31,5 / −31,7 |
| p16 | 33 → 30 | 66 → 64 | 1,3 → −0,8 | 61,5 / 23,3 | +11,5 / +15,0 |
| p56 | 38 → 37 | 88 → 86 | −2,3 → −1,2 | 98,2 / 54,6 | −2,3 / −11,9 |

Altı videoda 4196 karenin tamamında yüz ve tam pencere var. Yatay medyan sapmaların mutlak değeri <8 puan. Her videoda parlak piksel oranı medyanı %0. Son görevlerde sıfır tıklama olduğundan ek tanı ölçütü karşılanmadı.

### Sınırlamalar

Yerel olay dosyalarında gözlük etiketi yok. Parlak piksel ölçütü gözlüğü veya yansımayı dışlamaz. Eğim tam üç boyutlu poz ölçümü sağlamaz. Işık ve çözünürlük karışıyor. Üç kişi seçilmiş geliştirme örneği.

### Todo

- p61 için bağımsız zaman damgalı hedef kaydı bulunursa referans kaymasını sınamak. Kişileri sonuçtan çıkarmamak.

### SRS için cümle

> Large vertical discrepancies persisted even with continuous face detection and complete eye crops.

## 13 Aralık 2026 · Adım 11, panel pilotu

### Sonuç

[DEC-39 pilotunda](../experiments/dec-39/pilot.html) kod paneli modu hazır. Gerçek kayıt henüz yok.

### Yöntem

60 cm, tarayıcı yakınlaştırması %100, tam ekran. [DEC-87](dec-87-kod-secimi.md) boyutları CSS pikseli olarak ortalandı. JSON her hedefte panelin sol üst köşesini ve boyutunu saklar. Video ve JSON aynı kökle dec-39/rec dizinine konur. dec-115 içinde PYTHONPATH=.venv/ort ile DEC-45 Python kullanarak önce kkgaze.py --threads 4 VIDEO, sonra panelpilot.py JSON çalıştırılır. Kare süresi medyan periyotla sınırlı.

### Ölçümler

1728×1117 sentetik tarayıcı boyutunda JS planı ve Python puanlayıcı birlikte denendi. 9 kalibrasyon ve 18/18 doğru merkez, A ve B %100. Kayıp, boşluk ve dışarı taşma birim testi geçti.

### Sınırlamalar

Merkez hedefleri sınırdaki okumaları temsil etmez. Kamera ve tam ekran uçtan uca denenmedi.

### Todo

- Tek panel kaydını iki panel için ayrı puanla.

### SRS için cümle

> The pilot records each code panel’s viewport bounds alongside the target timestamps.

## 13 Aralık 2026 · Hız ön planı

### Yöntem

Aynı dört 60 cm blok, gaze-nc. Referans her bloğun kendi kalibrasyonu. Önce her videonun yalnız ilk dokuzlusunu kullan. Sonra aynı ilk dokuzlu ile sıfırdan başlayarak her ikinci kareyi işle. Yalnız atlanan komşu kareye son tahmini taşı (en çok 50 ms, kayıp yüzü doldurma). Kalibrasyon kareleri tam hızda. L2CS I-DT sınırları sabit. Kayıp ve ekran dışı süre paydada, ilk 500 ms hariç. Önbellek benzetiminde her kol için referansa göre ortalama doğru süre kaybı ≤2 puan, her blokta ≤5 puan ve ≥36/48 dönüş şart. İkinci kol için ayrıca drift videosunda ilk 120 kareyi iki bağlam tam hız ve bir bağlam yarı hız ile CPU 4 iş parçacığında birer kez ölç, çıkarım süresi en az iki kat kısalmalı. Bağlam kurulumu ve video çözme zaman dışında. Tarama yok.

### Sonuç

İki kol da kalite sınırlarını geçti. İki bağlam ve tam hızdan tek bağlam ve yarı hıza geçince yalnız model çağrıları 4,02 kat hızlandı.

### Ölçümler

[kkspeed.py](../experiments/dec-115/kkspeed.py) üç mesh iziyle önbellek tekrarını, --benchmark drift.webm ile zamanlama işlemini içerir. CPU fp32 4 iş parçacığı. İlk 120 karede 240 çağrı 47,82 s, 60 çağrı 11,91 s. Blok başına kalibrasyonda %94,04 ve 38/48. İlk kalibrasyonda hem tam hem yarı hızda %95,83 ve 38/48. Sırasıyla %87,82 / 97,03 / 99,94 / 98,53. Yalnız paired değişti (önce %91,36).

### Sınırlamalar

Tek kişi. Zamanlama iki değişikliği birlikte ölçüyor. 30 fps kaydın 4 saniyesi için yalnız çıkarım bile yaklaşık 12 saniye. Atlanan karelerdeki kalite benzetimdir, tam hızlı yüz takibi ve L2CS sınırları kullanıldı. İlk kalibrasyonun genelde daha iyi olduğu çıkarılamaz.

### Todo

- Yeni kayıtta tam hız kontrolünü koru. Yeni modelin ön koşulu yayınlanmış ağırlık, açık kullanım koşulları ve incelenmiş girdi dönüşümü. Aynı dört blokta L2CS yerine adaylık için 12 Aralık pilot kuralı, gaze-nc yerine geçiş için ayrıca %94,04 doğru süre ve 38/48 dönüşe en az eşit sonuç, daha düşük çıkarım süresi. Tek sabit yapılandırma.
- Görsel kontrol için drift ve paired videolarını hedeflerle aynı saatten, L2CS ve gaze-nc için aynı beş kare medyanıyla üret. Başarı iki ayrı 1600×900, 30 fps, yalnız çizim içeren sessiz H.264 dosyası, süre farkı en çok bir kare. İlk 500 ms etiketi görünsün. Kliplerden yeni puan hesaplanmayacak.

### SRS için cümle

> Halving the sampling rate and retaining one calibration reduced model inference time fourfold in a short two-context benchmark.

## 13 Aralık 2026 · gaze-nc karşılaştırma videoları

### Sonuç

[replay.py](../experiments/dec-115/replay.py) --gaze-nc ile drift ikinci tur ve paired testleri yerel MP4 olarak üretildi.

### Yöntem

İkinci dokuzlu kalibrasyon, kkscore ile aynı L2CS afin haritası ve gaze-nc sütunları. İki tarafta aynı beş kare medyanı. Açılış yarım saniyesi etiketli. Görsellerde kamera veya ses yok.

### Ölçümler

ffprobe ile 1600×900 H.264, 30 fps, tek video akışı. rec/gaze-nc-drift.mp4 1766 ve rec/gaze-nc-paired.mp4 2307 kare. İki sayı da zaman damgalarından beklenenle aynı. İki klipten birer kare görsel kontrol edildi.

### Sınırlamalar

Gösterim anlık noktayı, pilot puanı I-DT sabitlemelerini kullanıyor. İki klip de tek kişilik geliştirme verisi.

### Todo

- Panel kaydı varsa panel sınırlarını da göster.

### Demo sürümü (26 Aralık 2026)

[demo_replay.py](../experiments/dec-115/demo_replay.py) aynı paired kaydını ilk karşılaştırma videosunun görünümüyle, yalnız gaze-nc için çizer: turuncu daire bakılacak yer, turkuaz çember webcam tahmini, aradaki çizgi hata. Çemberin yarıçapı bu kaydın medyan hatası: 16,23 mm, 60 cm'de 1,55° (54 hedef, ilk 500 ms hariç, ikinci kalibrasyon, beş kare medyanı). Karelerin %50'sinde hedefin merkezi dairenin içinde. P95 hata 35,02 mm, 3,34°. Değerler ve lejant sağ panelde. Çıktı `rec/gaze-nc-demo-panel.mp4` (git'te yok), 1920×1080, 30 fps, 2307 kare. Tek kişi, tek kayıt. Önceki denemeler: değerler altta `rec/gaze-nc-demo.mp4` (kod f2e03dd6), cam görünüm `rec/gaze-nc-glass.mp4` (kod 9f0acd6e), koyu sade görünüm `rec/gaze-nc-simple.mp4` (kod 76438345).

### SRS için cümle

> The replay visualizes synchronized predictions and targets without including camera frames.

## 13 Aralık 2026 · Aday model dosyaları

### Sonuç

İlk aday WebEyeTrack. Varsayılan JS çıktısı ekran dışı hataları gizliyor. FlexGaze-B için ekran eşlemesi, ST-Gaze için zaman dizisi ve kamera geometrisi ayrıca doğrulanmalı.

### Yöntem

Kaynak ve dosya incelemesi. Üçüncü taraf kodu çalıştırılmadı. Kayıtlar makinede kaldı.

### Ölçümler

- [WebEyeTrack](https://github.com/RedForestAI/WebEyeTrack/blob/64b8412ea7d9a174adb9d34ecd982462d15c5afe/js/src/WebEyeTrack.ts#L406-L440) MIT. TF.js manifestinde 128×512 RGB, üçlü baş vektörü ve üçlü yüz başlangıç noktası var. Beklenen ve gelen ağırlık uzunluğu 624072 bayt, SHA-256 c030a762a2d21ac0f3c59700a723b2d8790f2003b3f8e72fbe31129fcb234e58. Kalibrasyon afin dönüşüm ve gradyan adımları içeriyor. Kalman ve [−0,5, +0,5] kırpmasından önceki normPog gerekli. Kapalı gözde dönen sıfır çifti kayıp sayılmalı.
- [FlexGaze-B](https://github.com/ihp-lab/FlexGaze/tree/main/minimal-inference) USC Research License. [Model deposunda](https://huggingface.co/ZongjianLi/FlexGaze/tree/67a9c8527e42c2de32be3f051953035d05df193d/onnx) base-8set-seed0 ONNX listeleniyor. Baş kırpması ve kamera iç parametrelerinden 3B yön üretiyor. Ekran eşlemesi yalnız kalibrasyondan öğrenilmeli.
- [ST-Gaze](https://u0172623.pages.gitlab.kuleuven.be/ST-Gaze/) [MIT depo lisansı](https://gitlab.kuleuven.be/u0172623/ST-Gaze/-/blob/main/LICENSE). [best.pth](https://gitlab.kuleuven.be/u0172623/ST-Gaze/-/raw/main/weights/efficientnet_b3/best.pth) HTTP 200, 86803705 bayt bildiriyor. İlk 64 baytta ZIP ve best/data.pkl var. İçerik açılmadı.

### Sınırlamalar

Dosya erişimi doğruluk, çalışabilirlik veya ayrı ağırlık kullanım izni kanıtı sağlamaz. Adayların pilot puanı yok.

### Todo

- Önce WebEyeTrack için göz kesimi, baş vektörü, yüz başlangıcı ve kırpılmamış ekran dönüşümünü sentetik örnekte karşılaştır. Eşleşme sağlanmadan pilot puanı üretme.

### SRS için cümle

> Candidate models were screened for input requirements and unbounded output availability before pilot evaluation.

## 14 Aralık 2026 · Tam ekran hücre geçişleri

### Sonuç

100 ms kalış ve ±200 ms zaman toleransında gaze-nc, Tobii geçişlerinin 151/189’unu (%79,9) yakaladı. Ürettiği 249 geçişin 98’i eşleşmedi (%60,6 kesinlik). Kare uyumu %89,4 olsa da yol üzerinde fazladan veya farklı zamanda görünen geçişler var.

### Yöntem

Codex, önceki EOTT son nokta görevi, aynı m68 önbelleği ve eşit ortalama. MacBook Pro M4 Max, macOS 27.2.1, Python 3.12.14, NumPy 1.26.4. Yeni çekim veya model çıkarımı yok. [transitions.py](../experiments/dec-115/transitions.py) için experiments/dec-115 içinde `../dec-45/.venv/bin/python transitions.py rec`. Önceki [kkeott.py](../experiments/dec-115/kkeott.py) bitiş hizası, ±25 ms Tobii eşlemesi ve tahminlerde beş kare medyanı. 33 önbellekten p33 ve p54 için Tobii eşleşmedi. Kalan 31 kişide kare uyumu yeniden %57,06 ve %89,39.

Tam ekran 3×3 hücrede ilk ve son örnek arası en az 100 ms. Duyarlılık için iki tarafta da 200 ms tekrarlandı. Ardışık iki kalış arasında en çok 200 ms, kısa ara hücreler atlanabilir. Kayıp, ekran dışı örnek veya 80 ms üstü kare aralığı diziyi keser. Referans geçersizken tahmin de kesilir. Geçiş zamanı ikinci hücreye giriş. Aynı başlangıç ve bitiş hücreli ilk uygun tahmini kişi içinde tek kez eşleştir.

### Ölçümler

| Kalış | Yöntem | Tobii | Tahmin | Eşleşen ±100 / 200 / 300 ms | ±200 ms kesinlik / duyarlılık |
|---|---|---:|---:|---:|---:|
| 100 ms | Eşit ortalama | 189 | 196 | 53 / 75 / 80 | %38,3 / 39,7 |
| 100 ms | gaze-nc | 189 | 249 | 104 / 151 / 153 | %60,6 / 79,9 |
| 200 ms | Eşit ortalama | 145 | 113 | 28 / 44 / 49 | %38,9 / 30,3 |
| 200 ms | gaze-nc | 145 | 149 | 74 / 113 / 114 | %75,8 / 77,9 |

±200 ms kişi başına F1 = 2 × eşleşen / (Tobii + tahmin). En az bir referans geçişi olanlarda 100 ms kalışta ortalama %42,9 → %69,7 (24 artış, 1 eşit, 5 düşüş). 200 ms kalışta %36,0 → %77,5 (26 artış, 2 eşit, 1 düşüş).

### Sınırlamalar

Keşif analizi. 200 ms kalışta referans sayısı da değişiyor. Eşik seçilmedi. Tobii boşlukları geçişleri bölebilir. Sayılar örnekleme hızına ve saat hizasına bağlı. Bu görevdeki hücre kalışları I-DT sabitlemelerini, kod okumayı veya STA sınıflandırmasını doğrulamaz.

### Todo

- Gerçek panel pilotunda A ve B için ayrı ayrı hedef sırasını ve doğru hücrede geçen süreyi ölç. Hedef sırası tek başına göz hareketi referansı sağlamaz.

### SRS için cümle

> On a full-screen dot task, gaze-nc matched 151 of 189 reference transitions within 200 ms and produced 98 unmatched transitions.

### Sabit referansla ek kontrol · 14 Aralık 2026

Aynı makine, kişi kümesi ve [transitions.py](../experiments/dec-115/transitions.py). Tobii kalışı 100 ms ve geçiş sayısı 189 olarak sabit. İki ayrı müdahale yalnız gaze-nc üzerinde. Sınır payı önceki hücrenin her kenarını hücre boyunun %5’i kadar genişletiyor. Ekran dışı, kayıp veya 80 ms üstü boşluk belleği sıfırlıyor.

| Tahmin | Geçiş | Eşleşen ±100 / 200 / 300 ms | ±200 ms eşleşmeyen tahmin / kaçan referans | Kişi ortalaması F1 |
|---|---:|---:|---:|---:|
| 100 ms | 249 | 104 / 151 / 153 | 98 / 38 | %69,73 |
| 200 ms | 149 | 79 / 121 / 122 | 28 / 68 | %70,72 |
| 100 ms + sınır payı | 228 | 100 / 148 / 149 | 80 / 41 | %71,88 |

Sınır payıyla 30 kişinin 11’inde F1 arttı, 12’sinde aynı kaldı, 7’sinde düştü. Kazanç sınırlı. 200 ms ise 30 eşleşme kaybettirdi. Varsayılanı değiştirmedik.

Mehmet’in 12 Aralık dört 60 cm bloğunda ek kontrol (Codex). [kkscore.py](../experiments/dec-115/kkscore.py) blok kalibrasyonu, beş kare medyanı, her kare bir sonraki zaman damgasına kadar geçerli (80 ms üstü boşluğu atla). [offline.measure](../experiments/dec-115/offline.py) ile ilk 500 ms hariç baskın hücre. I-DT kullanılmadığı için önceki 38/48 ile doğrudan karşılaştırılmaz. Sınır payı olmadan → payla:

- Uzun hedef doğru süreleri blok sırasıyla %87,10 / 98,15 / 100 / 91,05 → %90,47 / 98,15 / 100 / 95,30. Hedef içi hücre değişimi 40 → 25, isabet 44 → 45 /45.
- Yakın dönüş 17 → 17, uzak 20 → 20. Blok başına toplam 10/9/7/11 → 10/8/9/10. Toplam aynı kalsa da iki blokta kayıp var. Tek kişi, tam ekran. Panel için kanıt yok.

## 14 Aralık 2026 · Referans STA ön planı

### Yöntem

Sınıflandırma sonuçlarına bakmadan sabitlendi. Amaç, webcam hatası eklenmeden önce DEC-87’de seçilmiş iki kodun grup ayrımını ölçmek. Her kod ayrı. Aynı kişinin iki kodu da eğitim ve seçim dışında kalacak. DEC-87’nin sabit >6 yıl etiketi kullanılacak. Grup sınırı ve kodlar tüm verinin özetinden geldiği için keşif değerlendirmesi.

- Peitek [hazırlama kodu](https://github.com/brains-on-code/NoviceVsExpert/blob/4e99950cbb43d3f4a249dd6915b4800372c77b11/dataEvaluation/utils/preparers.py) ile aynı olay sırası, göz saati başlangıca göre. Kod süresi PsychoPy ile 100 ms içinde uyuşmalı. Belirsiz kayıtları say ve dışarıda bırak.
- Geçerli gözlerin ortalaması, 1920×1080 piksel. DEC-84 I-DT, 100 ms, yatay ve dikey açıklık toplamı en fazla 75 px. 20 ms üstü veri boşluğunu aşma. Sabitleme merkezini medyanla bul. DEC-66 panel dışını at. Kod başına en az 3 panel içi sabitleme. 50 ve 100 px yalnız duyarlılık ölçümü.
- Her grup için DEC-63 STA-DS, tolerans %50–99, en yüksek eğitim medyanı, eşitlikte yüksek tolerans. Boş grup yolu veya eşit test benzerliği kararsız. Her iki gruba normalize düzenleme uzaklığı. Kapsama, sınıf başına doğru, yanlış ve kararsız sayıları, karar verilenlerde dengeli doğruluk, ayrıca tüm uygun kişilerde kararsızları başarısız sayan dengeli oran. Test kişisinin sonucu ayar seçmeyecek.

### Konum sapması için ek ön plan

Peitek sınıflandırmasını görmeden önce. Yalnız ana 75 px koşulunda, EOTT’deki 31 kişinin her birinin gaze-nc eksi Tobii imzalı medyan (x, y) hatasını [panel.py](../experiments/dec-115/panel.py) ile 1920×1080’e taşı. Her hata vektörünü ayrı ayrı, yalnız test kişisinin tüm sabitleme merkezlerine ekle. Panel dışındakileri kaydırma sonrasında ele. Süreler, eğitim yolları ve toleranslar aynı. Başlangıçta üç panel içi sabitlemesi olmayanları sınıflandırma. Aynı kişinin iki kodunu birleştirme. Aynı sınıfı koruma, ters sınıfa geçme ve karar kaybını başlangıçta karar verilenler üzerinde say. 31 senaryo bağımsız yeni katılımcılar sayılmayacak. Bu benzetim sadece sabit ötelemeye duyarlılığı ölçer.

## 14 Aralık 2026 · WebEyeTrack ve ST-Gaze

### Sonuç

WebEyeTrack’in yalnız afin dönüşüm kullanan kolu L2CS’ye göre +6,20 puan kazandı ancak önceki pilot kuralını geçemedi. gaze-nc’yi değiştirmek için kanıt yok. ST-Gaze için kalibre kamera geometrisi bulunmadığından ekran puanı üretmedik.

### Yöntem

Mehmet’in 12 Aralık üç videosu, dört 60 cm bloğu. 1920×1080, 30 fps MacBook Pro kamerası. Codex, Apple M4 Max, macOS 27.2.1, Python 3.12.14, OpenCV 4.11.0, MediaPipe 0.10.21 IMAGE, Node 24.19.0, TF.js 4.22.0 WASM iki iş parçacığı, ml-matrix 6.12.1. Önceki WebEyeTrack ağırlığı, [özgün geometri](https://github.com/RedForestAI/WebEyeTrack/blob/64b8412ea7d9a174adb9d34ecd982462d15c5afe/js/src/utils/mathUtils.ts) ve [girdi sırası](https://github.com/RedForestAI/WebEyeTrack/blob/64b8412ea7d9a174adb9d34ecd982462d15c5afe/js/src/WebEyeTrack.ts). MediaPipe Python dönüşümünün transpozu ile [JS paket sırası](https://github.com/google-ai-edge/mediapipe/blob/master/mediapipe/tasks/web/vision/face_landmarker/face_landmarker.ts) taklit edildi. Göz açıklığı oranı iki gözden birinde 0,2 altındaysa kayıp. RGB /255, ham model çıkışı, Kalman ve kırpma yok. Her blokta kendi dokuz kalibrasyon hedefinin medyanlarından [maps.affine](../experiments/dec-115/maps.py), sonra L2CS I-DT sınırları ve [drift.score](../experiments/dec-115/drift.py). Yerel tahminler rec/webeye altında.

### Ölçümler

- Sentetik 640×480 simetrik yüz, 200 px yüz ve 12 px iris genişliği. Kesim 512×128, merkez RGB (79,119,101), baş vektörü (0,0,−1), yüz başlangıcı (0,0,60) cm. Öteleme testi (0,2, 0,1) → (1,2, −0,9), kırpma yok.
- Video sırasıyla 4550 / 5096 / 3692 kare. Yüz kaybı yok, kapalı göz 89 / 30 / 7 kare. İlk kareden başlayan işlem 60,54 / 68,96 / 49,06 s (Python video okuma, MediaPipe, süreçler arası aktarım, JS tahmini, son tampon boşaltma hariç).
- Uzun hedef doğru süreleri %79,87 / 85,00 / 70,09 / 66,04, blok ortalaması %75,25. Kapsama %93,00. İsabet 34/45, çift 23/40, yakın 4/24, uzak 7/24. L2CS %69,04, 9/48 dönüş. gaze-nc %94,04, 38/48 dönüş.

### Sınırlamalar

Tek kişi. JS tarayıcı çalışmasıyla birebir eşdeğerlik doğrulanmadı. WebEyeTrack’in gradyanla uyarlaması denenmedi. Süreler donanıma bağlı. [Personnic ve ark., ST-Gaze, WACV 2026](https://openaccess.thecvf.com/content/WACV2026/papers/Personnic_Learning_Spatio-temporal_Feature_Representations_for_Video-based_Gaze_Estimation_WACV_2026_paper.pdf) için [evaluation.py](https://gitlab.kuleuven.be/u0172623/ST-Gaze/-/raw/main/evaluation.py) ve [ayarlar](https://gitlab.kuleuven.be/u0172623/ST-Gaze/-/raw/main/config/config_default.py) 10 Hz × 30 kare, göz başına durum, göz başlangıcı ve dönüşü, ters kamera dönüşümü ve piksel/mm kullanıyor. Bu protokolü 30 fps kamerada doğrudan çalıştırmak aynı koşulu sağlamaz.

### Todo

- Öncelik aynı kalibrasyonla gerçek panel kaydı. ST-Gaze için kamera ve ekran dönüşümü ayrıca ölçülmeli.

### SRS için cümle

> The affine-only WebEyeTrack pilot recovered 11 of 48 return sequences on a single participant.

## 14 Aralık 2026 · Panel kayıt hattı

### Sonuç

Sahte kamerayla tarayıcıdan WebM ve JSON alındı. Gerçek bakış doğruluğu açık.

### Yöntem

Codex, M4 Max macOS 27.2.1, Chromium headless shell 153.0.8010.12, Playwright, Node 24.19.0. [pilot.html](../experiments/dec-39/pilot.html) dosyası değişmeden panel modu, 1728×1117 tam ekran. Gerçek kamera yerine Chromium fake_device_0.

### Ölçümler

9 kalibrasyon, 18 panel hedefi, 57.053,6 ms. OpenCV 4.11.0 ile WebM 1920×1080, 1142 kare, medyan aralık 50 ms, son damga 57.050 ms. Ekran görüntülerinde A (491,341) 747×435 ve B (469,454) 791×210. JSON sol üstleri (490,5; 341) ve (468,5; 453,5). 18 hedefin sınırları ve merkezleri [panelpilot.py](../experiments/dec-115/panelpilot.py) doğrulamasını geçti. Kayıp tahminlerle iki panelde doğru süre sıfır.

### Sınırlamalar

Sahte kamera 20 fps. Gizli önizlemede fps alanı boş, video damgaları esas. Gerçek kamera, 30 fps ve kullanıcı davranışı bu testte ölçülmedi.

### Todo

- 60 cm, %100 tarayıcı yakınlaştırması, tek tam kayıt. Dosyadaki kare aralıklarını kontrol et.

### SRS için cümle

> The browser pilot exported synchronized target metadata and a video in a synthetic camera test.

## 14 Aralık 2026 · FlexGaze-B

### Sonuç

L2CS’ye karşı önceki dört blok kuralını geçti. gaze-nc’nin doğru süresini ve tam dönüş sayısını geçmedi. Tek başına değişiklik yok.

### Yöntem

Aynı üç Mehmet videosu ve makine, Codex. [FlexGaze minimal-inference 0407af6](https://github.com/ihp-lab/FlexGaze/tree/0407af6e19ad856b3663eacbb5a83f761dd19c74/minimal-inference). [FlexGaze-B 8set seed0](https://huggingface.co/ZongjianLi/FlexGaze/tree/67a9c8527e42c2de32be3f051953035d05df193d/onnx), SHA-256 b9296fe93d02c41e2b0e3b33337515d8812e21c2a4bd79b0d8a693f0592103ba, yayınlanan özetle aynı. ONNX Runtime 1.32.0 CPU dört iş parçacığı. DEIM-n arşivi TLS bağlantısı kurulamadığı için alınamadı. MediaPipe 0.10.21 VIDEO yüz noktalarının kutusuna her iki yanda %15, üstte %30, altta %4 pay eklendi. [head.py](../experiments/dec-115/head.py) varsayımıyla yatay 70° ve merkezde ana nokta. Paketle 224×224 RGB pencere ve kamera eksenine geri dönüş. Yaw ve pitch üzerinden blok başına dokuz hedefle afin harita. L2CS I-DT sınırları. Yerel koordinatlar rec/flexgaze altında.

### Ölçümler

- Merkezde kare kutunun dönüşümü birim matris, siyah görüntü kesimi sıfır. Üç videoda da tüm 13.338 karede baş kutusu ve birim bakış vektörü var. Zamanlar orijinal izlerle 0,1 ms içinde eşleşti.
- Doğru süre %88,726 / 83,633 / 99,941 / 98,952, ortalama %92,813. Kapsama %98,432, 44/45 isabet, 39/40 çift, 10 hedef içi değişim. 18 yakın ve 19 uzak dönüş, toplam 37/48.
- Video çözme, kesim ve çıkarım dahil, önceden hesaplanan kutular ve model yükü hariç. Drift 5096 kare 189,31 s, paired 3692 kare 137,09 s. İlk videonun tam süresi not recorded.

### Sınırlamalar

Kamera iç parametreleri ve saç çizgisi ölçülmedi. Model ve baş kutusu etkileri ayrıştırılamaz. Tek kişi, geliştirme verisi. Süre donanıma bağlı. Ağırlıkların USC Research ve DINOv3 lisansları gözetilmeli.

### Todo

- Tek keşif kontrolü olarak iki modelin ekran konumlarını eşit ortala. Aynı dört blok ve aynı I-DT ile doğru süre, konum hatası ve dönüşleri ayrı incele. Ağırlık arama. Varsayılanı yalnız bu kayıtlarla değiştirme.

### SRS için cümle

> FlexGaze-B recovered 37 of 48 return sequences with approximate head boxes and estimated camera intrinsics.

### Eşit ortalama ve dış veri ön planı

Aynı pilotta iki modelin ekran konumlarını eşit ortalayınca doğru süre %96,857 (bloklar %89,034 / 99,502 / 99,941 / 98,952), isabet 45/45, çift 40/40 ve hedef içi değişim 7. Tam dönüş 38/48 (16 yakın, 22 uzak), gaze-nc ile aynı toplam ama bir yakın kayıp. Blok başına medyan / P95 konum hatalarının ortalaması gaze-nc 17,84 / 37,60 mm, FlexGaze 15,08 / 32,06 mm, eşit ortalama 11,90 / 28,91 mm. [binocular.combine](../experiments/dec-115/binocular.py), [kkscore.position_error](../experiments/dec-115/kkscore.py) ve aynı yerel tahminler. Çift modelin hesap yükü daha yüksek.

Dış veri puanından önce. Aynı 31 EOTT kişisinde son videonun 200 ms kutularındaki ilk kare, başlangıçta her son hücre tıklamasından 100 ms önceye en yakın kare (önceki 200 ms içinde). FlexGaze aynı baş kutusu ve kamera varsayımı, dokuz nokta afin. Model başına ham ekran konumu, aynı anlarda eşit ortalama. Yumuşatma yok. Kayıp tahmin doğru sayılmaz, kalibrasyon kurulamazsa kişi paydada kalır. Bitişe göre Tobii, aynı yarım hücre kontrolü. Kişi ortalamasında gaze-nc’ye göre iki panel oranı da artmalı, tam ekran uyumu ve kapsama bir puandan fazla düşmemeli. Bu kontrol durağan konum içindir, geçiş ve hız ölçümü değildir.

## 14 Aralık 2026 · Peitek gerçek göz verisiyle kişi dışarıda STA

### Sonuç

Ana 75 px koşulunda LengthOfLast için 35/37 karar, 23 doğru ve %64,47 dengeli doğruluk. Palindrome için 25/36 karar, 11 doğru ve %44,23 dengeli doğruluk. Tek bir sabitleme eşiğinde iki kodda birden güvenilir ayrım gösterilemedi. Ölçüm webcam hatasından önceki referans aşaması.

### Yöntem

Codex, M4 Max macOS 27.2.1, DEC-45 Python 3.12.14, NumPy 1.26.4. Ön planlar 234c0b19 ve 33a73623. [DEC-87](dec-87-kod-secimi.md) etiketleri, Peitek ve ark. (2022), [makale](https://doi.org/10.1145/3540250.3549084), [OSF 4hjbd](https://osf.io/4hjbd/) erişim 14 Aralık 2026. Tobii uyumlu kayıt, yaklaşık 250 Hz, cihaz modeli not recorded. [STA-DS 8c3939e](https://github.com/SukruEraslan/sta/blob/8c3939e/sta-ds/sta-ds-custom-participantbased.py) ve [DEC-63](dec-63-sta-araci.md).

1. [73 zaman aralığı ve kaynaklar](../experiments/dec-115/peitek-windows.csv). EEG’nin ilk 64 KiB’ında FIFF 201 örnekleme hızı, 601 üçlüsünün üçüncü değeri ≤100 ise sonraki iki olayın ilk değerleri başlangıç ve bitiş örnekleri. Yazarların [preparers.py](https://github.com/brains-on-code/NoviceVsExpert/blob/4e99950cbb43d3f4a249dd6915b4800372c77b11/dataEvaluation/utils/preparers.py) sırasıyla. Her okuma süresi PsychoPy ile 100 ms içinde uyuştu. 38’de ilk EEG 24 olay grubu içerdi, ikinci dosya 32 gösterimle eşleşti. DEC-87’deki 19 → klasör 18, 46 → 46.
2. OSF experiment_data.csv başlıksız ve noktalı virgül ayrımlı. Sıfır tabanlı sütun 8’den ilk satırdaki zamanı çıkarıp 10⁶’ya böl. Başlangıç dahil, bitiş hariç satırları değiştirmeden rec/peitek/NNL.csv veya NNP.csv içine al (NN klasör numarası, L ve P kodun ilk harfi). HTTP aralıklarıyla alındı. 09 klasöründe göz dosyası yok, iki kodda da kararsız. Her kesitte zamanlar artıyor. Hedef süre ile ilk ve son örnek farkı arasındaki en büyük fark 7,695 ms.
3. [reference.py](../experiments/dec-115/reference.py) için experiments/dec-115 içinde `../dec-45/.venv/bin/python reference.py rec/peitek --eott rec`. STA deposu local/dec-63/sta altında. Sütun 1/2 geçerlilik, 6/7 göz konumu. Eğitimde aynı tamsayı katılımcı eşiğini veren toleransların en büyüğü kullanıldı. İki küçük grupta tüm 50 toleransla aynı yol doğrulandı. Test kişisi eğitimde yok. Kodlar birbirinden bağımsız değerlendirildi.

### Ölçümler

71 kesit, 837.631 örnek. En az bir geçerli göz bulunan örnekler A 577.692/607.778, B 212.221/229.853. Kesit başına geçerlilik medyanı %95,94, en düşük %14,30. Ana koşulda üretilen / panel içindeki sabitleme sayısı A 7458/6910 ve B 2381/1851. B’de 05, 36, 41 ve 60 üç panel içi sabitlemenin altında kaldı.

Her satırda **gerçek gruba göre tahminler** novice / experienced / kararsız sırasıyla. Dengeli doğruluk iki grubun ayrı doğru oranlarının ortalaması. Son sütunda kararsızlar başarısız sayılıyor.

| Kod, px | Yeterli yol | Gerçek novice | Gerçek experienced | Karar / uygun | Dengeli, karar | Dengeli, tümü |
|---|---:|---|---|---:|---:|---:|
| A 75 | 36 | 8 / 8 / 2 | 4 / 15 / 0 | 35/37 (%94,59) | %64,47 | %61,70 |
| B 75 | 31 | 5 / 8 / 5 | 6 / 6 / 6 | 25/36 (%69,44) | %44,23 | %30,56 |
| A 50 | 30 | 3 / 10 / 5 | 10 / 4 / 5 | 27/37 | %25,82 | %18,86 |
| B 50 | 26 | 6 / 4 / 8 | 9 / 3 / 6 | 22/36 | %42,50 | %25,00 |
| A 100 | 36 | 8 / 8 / 2 | 4 / 15 / 0 | 35/37 | %64,47 | %61,70 |
| B 100 | 34 | 13 / 3 / 2 | 9 / 8 / 1 | 33/36 | %64,15 | %58,33 |

75 px ile aynı kararı koruyan / iki ayarda da karar verilen kişi sayıları 50 px için A 10/26, B 9/17. 100 px için A 29/34, B 7/24. A’da 75 ve 100 px toplamları aynı görünse de 34 ortak kararın 5’i farklı. B’de 100 px ile daha yüksek doğruluk elde edilmesine rağmen 24 ortak kararın 17’si değişiyor.

Ana koşulda EOTT’nin 31 ayrı medyan sapması yalnız test kişisine uygulandı. A’da 35×31 = 1085 senaryoda 809 karar korundu, 212 tersine döndü, 64 kayboldu. B’de 25×31 = 775 senaryoda 341 korundu, 199 tersine döndü, 235 kayboldu. Korunan karar doğru olmak zorunda değil. Senaryolar tekrarlı, kişi sayısı artmadı.

### Sınırlamalar

- Sabitleme eşiği piksel cinsinden deney tercihi. 50/100 px duyarlılık sonuçlarına bakarak aynı kişilerde eşik seçilemez. Etiket öz bildirime, iki kodun seçimi tüm grubun özetine bağlı. Karar sayısı sınırlı. Kişi dışarıda değerlendirme yeni bir kohortta doğrulama sağlamaz.
- Göz ve EEG başlangıçları için yazarların varsayımı kullanıldı. Görev süresi eşleşmesi sabit saat farkını dışlamaz. Tek göz geçerli olabiliyor. EOTT nokta görevindeki sabit sapmalar Peitek kişileriyle eşleştirilmedi. Zamanla değişen hata, kayıp ve sabitleme tespiti üzerindeki etki bu benzetimde yok.
- Aynı girdilerde sayımların makineden bağımsız olması beklenir. Kamera, göz takipçisi, ekran çözünürlüğü ve panel boyutu değişince eşik ve sapma sonuçları değişebilir.

### Todo

- İki panelde aynı ölçekte gerçek webcam hatasını ayrı ölç. Yeni katılımcı grubuna geçmeden önce sabitleme kuralını bağımsız veride belirle.

### SRS için cümle

> With a fixed 75-pixel dispersion threshold, reference eye tracking yielded balanced accuracies of 64.5% and 44.2% among classified readers, at 94.6% and 69.4% coverage respectively.

## 14 Aralık 2026 · FlexGaze ve gaze-nc birleşimi, EOTT

### Sonuç

bf1bc24e kuralı geçilmedi. İki panelde yarım hücre payı yaklaşık yarım puan arttı ama kapsama 6,44 ve tam ekran uyumu 3,86 puan düştü. gaze-nc tek başına kalıyor.

### Yöntem

Codex, önceki FlexGaze-B ve gaze-nc sürümleri, aynı M4 Max ortamı. EOTT son görevde 31 kişi, 200 ms kutusunun ilk karesi. Başlangıç videosunda hücre başına son tıklamadan önceki 200 ms içinde −100 ms’ye en yakın kare. FlexGaze için MediaPipe VIDEO yalnız seçilen karelerde, gözlem başına ortalama 5 Hz. Sabit 70° yatay açı varsayımı. gaze-nc mevcut ham m68 çıktısı, iki model için aynı son video zamanları. [eott.py](../experiments/dec-115/eott.py) bitiş hizası son örneklenen kareye değil orijinal video sonuna göre. [panel.py](../experiments/dec-115/panel.py) hata aktarımı. Yerel izler rec/flexgaze/pNN.csv, puanlayıcı aynı dizinde score_external.py.

### Ölçümler

4096 seçilmiş kare, 4075 FlexGaze tahmini. 3508 ekrandaki Tobii eşleşmesi. Kişi ortalaması yüzdeleri:

| Yöntem | Ekranda tahmin | Tam ekran 3×3 uyum | Yarım hücre ekran / A / B |
|---|---:|---:|---:|
| gaze-nc | 99,42 | 87,09 | 83,61 / 43,24 / 23,11 |
| FlexGaze-B | 73,71 | 60,87 | 72,88 / 29,73 / 16,33 |
| Eşit ortalama | 92,98 | 83,24 | 85,35 / 43,74 / 23,77 |

Eşit ortalama ile gaze-nc’ye göre tam ekran uyumu 8 kişide, her panelin yarım hücre payı ayrı ayrı 20 kişide arttı. Ekran dışı tahminler kırpılmadı.

### Sınırlamalar

Önceki %89,4 tüm zamanlarda beş kare medyanıyla elde edildi. Buradaki %87,09 seyrek ve ham tahminlere ait. Panel oranları kod okuma isabeti değil. Baş kutuları, kalibrasyon ve kamera iç parametreleri olası hata kaynakları. EOTT geliştirme verisi.

### Todo

- Gerçek panel kaydında önce tek başına gaze-nc’yi puanla. Çift model için dış veri kuralını gevşetme.

### SRS için cümle

> Averaging two estimators reduced full-screen agreement from 87.1% to 83.2% on a time-matched sparse sample of 31 participants.

## 14 Aralık 2026 · İlk gerçek panel kaydı

### Sonuç

gaze-nc tek başına iki panel koşulunu geçemedi. A sınırın hemen üzerinde, B’de tahminler sistematik olarak yukarıda. FlexGaze-B aynı kayıtta iki eşiği de geçti. Bu ek karşılaştırma tek kişiyle sınırlı, ana model seçimi değişmedi.

### Yöntem

14 Aralık 2026, Mehmet, `pilot-2026-12-14T17-04-55`, analiz Codex. MacBook Pro M4 Max dahili kamera, macOS 27.2.1, Chrome 159 kullanıcı aracısı, gözlük, normal oda ışığı, beyan edilen 60 cm. Python 3.12.14, NumPy 1.26.4, MediaPipe 0.10.21, OpenCV 4.11.0, ONNX Runtime 1.32.0 CPU dört iş parçacığı. [pilot.html](../experiments/dec-39/pilot.html) panel modu, tek dokuzlu kalibrasyon, 18 merkez hedefi. [kkgaze.py](../experiments/dec-115/kkgaze.py) gaze-nc m68 ve [panelpilot.py](../experiments/dec-115/panelpilot.py). 13 Aralık ön planı uygulandı. Her hedefte ilk 500 ms dışarıda. İki ölçüt de her panelde ≥%50 olmalı. Ek keşif için aynı kayıtta yukarıdaki FlexGaze-B kutusu ve dokuz hedefli afin eşleme, ayrıca kırpılmamış ekran tahminlerinin eşit ortalaması. Test noktaları eğitimde yok.

### Ölçümler

- WebM yalnız video, 1920×1080, 1712 kare, 29,994 fps, son damga 57.044 ms, JSON 57.043,6 ms. En uzun kare aralığı 51 ms. 1712/1712 yüz. Tam ekran API kontrolü geçildi. `fullscreen_ok=false` çünkü ekran 1728×1117, kayıt alanı 1728×1084 CSS pikseli. Puanlama kaydedilen görünüm alanını kullanıyor. İptal veya boyut değişimi yok.
- Panel A 747×435, B 791×210. Hedefler merkezde olduğundan doğru hücre ve iki eksende yarım hücre koşulları sınırdaki eşitlik dışında aynı. Dikey tolerans A’da 72,5, B’de 35 CSS pikseli.

| Yöntem | A doğru süre | B doğru süre | En az %50 doğru hedef A / B (9’ar) | Medyan dikey hata A / B (CSS px, aşağı +) |
|---|---:|---:|---:|---:|
| gaze-nc | %50,42 | %3,43 | 5 / 0 | −59,98 / −84,24 |
| FlexGaze-B | %57,02 | %76,55 | 5 / 9 | +57,16 / −13,21 |
| Eşit ortalama | %83,98 | %19,81 | 9 / 0 | −0,06 / −49,16 |

- gaze-nc’de kullanılabilir pencere A 405, B 406 kare. Yatay / dikey yarım hücre içinde kalan kare oranı A %98,3 / %54,1 ve B %97,5 / %3,4. B’de dokuz hedefin dokuzunda da medyan dikey hata negatif. Karelerin %97,04’ünde tahmin yukarıda.
- Aynı merkez (864, 542) hedefinde A ve B başlangıcı 23,017 ve 43,033 s. Tahminin medyan y değeri 516,23 → 450,32. İki gösterim arasında 65,92 CSS px yukarı kayma var. Bu sırada MediaPipe baş kutusu merkezi kamera görüntüsünde yaklaşık 13 px aşağı kaydı. İlk kalibrasyon hedefinden son panel hedefine kadar toplam hareket yaklaşık 43 kamera pikseli.
- Gözlükte yeşilimsi yansıma özellikle üst sıradaki kalibrasyon karelerinde görüldü. Göz penceresinde gri ≥245 piksel yok. MediaPipe iris merkezinin çevresinde tahmini yarıçapın %70’lik iç diskinde görüntünün solundaki gözün medyan yeşil kanalı ilk üç kalibrasyon örneğinde 82 / 80 / 62, panel hedeflerinin kullanılabilir aralık orta karelerinde 40–45 (8 bit). Bu tanı renk farkını betimler, yansıma miktarını doğrudan ölçmez.
- gaze-nc yüz takibi ve kesim 14,5 s, model 348,2 s (203,4 ms/kare), kaydedilen dakika başına 381,4 s, model yükleme ve dosyaya yazma hariç. FlexGaze-B önceden hesaplanan kutularla video okuma, kesim ve çıkarım 77,50 s. Kısmen eşzamanlı çalıştılar. Süreler donanıma ve yüke bağlı.

### Sınırlamalar

Kayıt sırası hep A ardından B. Panel yüksekliği, zaman, poz ve ışık etkileri ayrılamaz. Tekrarlanan merkezde hedef aynı olsa da gerçek bakışı ölçen eşzamanlı referans yok. Hatanın nedeni olarak yansıma doğrulanmadı. Kod okuma veya STA sınıflandırması bu pilotta ölçülmedi.

### Todo

- Aynı protokolü başka kişilerde değişiklik yapmadan puanla. Mehmet’te gözlük ve mesafeyi koruyup önizlemede üst sıraya bakarken parlamayı azaltarak tekrar et. Yeni kayıtta baş konumu da değişebileceği için sonucu tek başına nedensel kanıt sayma.

### SRS için cümle

> In one participant’s first panel pilot, gaze-nc assigned 50.4% and 3.4% of usable target time to the intended cells, while FlexGaze-B assigned 57.0% and 76.6%.

## 14 Aralık 2026 · Aynı hedeflerle koyu zemin tekrarı

### Sonuç

Koyu kayıtta gaze-nc her iki panel için önceden belirlenen %50 doğru süre ve yarım hücre eşiğini geçti. B yalnızca 1,07 puan üzerinde. Beyaz kayda göre gaze-nc A’da 7/9, B’de 9/9 hedefte iyileşti. Üst kalibrasyon noktalarındaki yansıma azaldı. Tekrar sırası ve kadraj farkı nedeniyle doğruluk artışını yalnızca renk değişimine bağlayamıyoruz.

### Yöntem

14 Aralık 2026, Mehmet, `pilot-2026-12-14T20-36-17`, analiz Codex. Önceki beyaz kayıtla aynı MacBook Pro M4 Max, dahili 1920×1080 kamera, Chrome 159, macOS 27.2.1, gözlük, beyan edilen 60 cm ve normal oda ışığı. Önceki bölümdeki yazılım, modeller, tek dokuzlu kalibrasyon ve puanlama kuralı korundu. Her hedefte ilk 500 ms hariç. Panel başına doğru hücre ve yarım hücre sürelerinin ikisi de ≥%50 olmalı.

[pilot.html](../experiments/dec-39/pilot.html) dosyasının yerel koyu kopyası. Zemin #181818, panel #353535, hedef halkası #eee, kırmızı merkez aynı. Önceki seed 1937892573. İki JSON’da 27 hedefin sırası, konumu ve panel sınırları aynı. Her iki kayıtta görünüm 1728×1084 CSS pikseli, ekran 1728×1117. Tam ekran API kontrolü geçildi, boyut karşılaştırması nedeniyle fullscreen_ok false. WebM ve JSON yalnız yerelde.

### Ölçümler

- WebM yalnız video, 1712 kare, 29,988 fps, en uzun kare aralığı 48 ms. Son damga 57.057 ms, JSON 57.037,6 ms. İptal yok.
- İlk üç kalibrasyon örneğinde gözlükteki yeşilimsi yansıma görsel olarak azaldı. Önceki iris ölçümüyle görüntünün solundaki gözde medyan yeşil kanal 82/80/62 → 48/49/51. Panel hedeflerinin orta örneklerinde aralık 40–45 → 47–52. Renk değerleri yansımanın doğrudan ölçüsü değil.
- MediaPipe baş kutusu merkezi ilk kalibrasyondan son hedefe beyazda 42,8, koyuda 52,4 kamera pikseli aşağı kaydı. İlk hedefte kutu genişliği 408,7 → 435,5 kamera pikseli. Kadraj birebir aynı değil.

Kişi başına tek beyaz ve tek koyu oturum. Doğru hücre ve iki eksende yarım hücre içinde geçen süre oranları aynı çıktı. Son sütunda koyu kayıtta tek başına %50’yi geçen hedef sayıları var.

| Yöntem | A beyaz → koyu | B beyaz → koyu | A / B hedef (9’ar) |
|---|---:|---:|---:|
| gaze-nc | %50,42 → %78,72 | %3,43 → %51,07 | 9 / 5 |
| FlexGaze-B | %57,02 → %70,90 | %76,55 → %49,20 | 7 / 5 |
| Eşit ortalama | %83,98 → %80,17 | %19,81 → %58,83 | 9 / 8 |

- gaze-nc’de medyan mutlak dikey hata A’da 64,86 → 36,10 ve B’de 86,07 → 29,22 CSS px. B’de imzalı medyan hata −84,24 → +13,75 px (aşağı +). Aynı merkez hedefinin A ve B gösterimleri arasında medyan y farkı −65,92 → −32,17 px. Koyu B’de en zayıf hedef sağ alt (%7,9).
- gaze-nc 1712/1712 yüz. Takip ve kesim 14,2 s, model 344,4 s, kayıt dakikası başına 377,1 s. FlexGaze-B hazır baş kutularıyla 75,08 s. Öncekiyle aynı kapsam, kısmen eşzamanlı, donanım ve yüke bağlı.

### Sınırlamalar

Ekran parlaklığı ve kameranın otomatik pozlaması kaydedilmedi. Gözlük yansıması dışındaki ışık ve poz değişiklikleri ayrıştırılamaz. FlexGaze-B’de B sonucu ters yönde değişti. Eşit ortalamanın bu kayıtta daha yüksek sonuç vermesi önceki 31 kişilik dış veri kararını değiştirmiyor. Bu test hücre merkezlerini ölçüyor. Kod okuma ve deneyim sınıflandırması doğrulanmadı.

### Todo

- Başka kişilerde tema etkisini ölçmek için aynı kişide iki zemini eşleştir, ilk zemini kişiler arasında değiştir. Tek temalı kayıtları ayrı raporla.

### SRS için cümle

> In one paired pilot, gaze-nc met the 50% target dwell threshold on both dark panels, but session order and framing varied.
