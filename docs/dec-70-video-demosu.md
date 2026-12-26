# DEC-70 — Uçtan uca prototip: onaydan sonuç JSON'una

Durum: akış bağlandı ve sentetik kamerayla baştan sona geçti (22 Aralık 2026, Mehmet + agent). **Gerçek kamerayla oturum henüz yok.** 16–19 Aralık'taki video demosu dosyanın sonunda.

## Sonuç

- **Tek akış:** `experiments/dec-70/web/session.html`. Onay (DEC-90) → oda ve kayıt (MiroTalk, DEC-82) → 9 kalibrasyon noktası → 4 kontrol noktası → kod okuma (DEC-83) → 4 kontrol noktası → yükleme.
- **Tek komutla analiz:** `experiments/dec-70/analyze_video_demo.py`. Video, yanındaki oturum JSON'u ve repodaki Code A yolları yeterli. Sunucu gerekmez.
- **Ortak kimlik:** oturum JSON'u videoyla aynı ada sahip (`Rec_….webm`, `Rec_….json`). MiroTalk oturum kimliğini (`session_id`) sunucu yazar.
- **Kalibrasyon hatası artık ölçülüyor**, simüle değil. Kalibrasyona girmeyen 4 noktada, okumadan önce ve sonra.
- **Kısa okuma:** Dizi iki referans yolun kısasından da kısaysa demo sonucu `unreliable` sayar. Aşağıdaki kırpma deneyi eski yollarla yapıldı.
- İki benzerlik skoru kişinin deneyimini kanıtlamaz. Güncel testlerde başarı tutarlı değil ([DEC-102](dec-102-leave-one-out.md)).

## Yöntem

**Kamera ve mikrofon.** MiroTalk oda sayfası açılır açılmaz kamerayı, `audio=0` olsa bile mikrofonu da açıyor. Bu yüzden oda çerçevesi ancak *Accept*'ten sonra yaratılır ve mikrofon tarayıcı politikasıyla kapatılır (`microphone 'none'`). Kayıtta ses yok. Oturum bitince çerçeve silinir, kamera kapanır.

**Sunucu** (`app/mirotalk/app/src/Server.js`, iki ek):
- `/decode/dec-70`, `/decode/dec-83`, `/decode/dec-90` sayfaları sunar.
- `POST /recSession` oturum JSON'unu videonun yanına yazar. Yetki, videonun yükleme token'ı ile aynı.

**Saat.** Tüm zamanlar kayıt başlangıcından beri ms. Videonun ilk karesi başlangıç anından oturuma göre farklı miktarda sapıyor. Analiz bu yüzden iki saati kaydın sonunda birleştirir (`recording_stopped_ms` = son kare).

**Güvenilirlik kuralı** (deney seçimi, ekip kararı değil). Şunlardan biri varsa `status: "unreliable"`, `closer_to: null` ve nedeni `reasons` içinde:
- Kontrol noktalarında medyan hata yarım hücreden büyük (x veya y; önce veya sonra). Dayanak DEC-101; ekran yüzdesi olduğu için mesafe ölçüsü gerekmez.
- Noktaların yarısından çoğunda fixation yok.
- Kalibrasyonda yüz bulunan kare 60'tan az.
- Dizi, iki referans yolun kısasından kısa (26 Aralık Code A JSON’unda 43 harf).

**Karşılaştırma (26 Aralık 2026).** Bağımsız demo ve MiroTalk analizi Code A için aynı `experiments/dec-68/trending_paths.json` dosyasını ve `predict.py` fonksiyonunu kullanır. STA girdisinde her fixation ayrı kalır. Bireysel karşılaştırma dizisinde ardışık tekrarlar tek harfe iner. Aynı dizi için iki skor aynı olmalı. Oturum formatları ve güvenilirlik kuralları farklıdır.

`--reference fixations.csv` yalnız özel denemeler içindir. Code A yollarını verilen veriden W4A uyarlamasıyla yeniden üretir. Görsel dışını atar. Farklı girdi farklı yol verebilir. Bu seçenek kayıtlı JSON'u değiştirmez.

Çalıştırma:

```
cd app/mirotalk
JWT_SECRET=$(openssl rand -hex 32) RECORDING_ENABLED=true STATS_ENABLED=false HOST_ONLY_RECORDING=false npm start
```

Chrome'da `https://localhost:3010/decode/dec-70/session.html`. Seçenekler: `?read=SANİYE` (en uzun okuma, varsayılan 60), `?room=`, `?name=`. Sonra repo kökünde:

```
uv run --project experiments/dec-45 --python 3.12 python experiments/dec-70/analyze_video_demo.py app/mirotalk/app/rec/Rec_X.webm
```

### Sunucusuz kayıt (ekip için)

`python experiments/dec-70/build_standalone.py`, aynı sayfayı onay ve kod sayfalarıyla tek HTML'e paketler: `local/dec-70/dec-70-session.zip`. Çift tıkla açılır; sunucu ve kurulum gerekmez. Farkları:
- Kamera doğrudan tarayıcıdan (istenen 1920×1080, 30 fps, 8 Mbps). Video bilgisayarda kalır.
- Sonda tek ZIP iner (WebM + JSON). DEC-115'te iki ayrı indirmeden ikincisini Chrome engellemişti.
- Kod 60 saniyenin tamamında görünür, erken bitirme düğmesi yok (dizi uzunluğu etkisi).
- Onay metninin iki maddesi bu duruma göre değişir: video bilgisayarda kalır ve Mehmet'e elle gönderilir; Mehmet onu yalnız bu araştırma için saklar. İrem'in sayfası değişmedi.

ZIP'i `experiments/dec-70/rec/` içine çıkar, `analyze_video_demo.py`'ye WebM'i ver.

### Sonuç JSON'u (DEC-85 için öneri)

`Rec_X-result.json`. Ekran için gereken alanlar:

| Alan | Anlam |
|---|---|
| `status` | `ok` veya `unreliable` |
| `reasons` | `unreliable` nedenleri, düz cümle listesi |
| `closer_to` | `novice`, `experienced`, `undecided`; `unreliable` ise `null` |
| `similarity_pct` | `{novice, experienced}`, 0–100; dizi yoksa `null` |
| `sequence`, `trending_paths` | A–I harfleriyle okuma ve iki grup yolu |
| `fixations[]` | `start_ms` (kod açıldığından beri), `dur_ms`, `x_pct`, `y_pct` (ekran %), `aoi` (kod dışıysa `null`) |
| `panel_pct` | kod görselinin sol, üst, sağ, alt kenarı (ekran %) |
| `gaze_error` | sınır ve `before_reading` / `after_reading` hataları (ekran %) |
| `reading` | süre, kare, yüz bulunan kare, fixation, kod dışı fixation |
| `disclaimer` | sonuçla birlikte gösterilmesi gereken uyarı |

## Ölçümler

22 Aralık 2026, agent. MacBook Pro M4 Max, 36 GB, macOS 27.3, Chrome 159.0.8154.113 (headless), Node 24.19.0, MiroTalk SFU 2.8.68, FFmpeg 9.1, Python 3.12, numpy 1.26.4.

**Tarayıcı akışı** (`video-demo-test.js`, sunuculu ve `file` ile tek dosya; kamera yerine her saniye renk değiştiren canvas, 640×360). *Decline* sonrası ve *Accept* öncesi kamera isteği 0; mikrofon açılmadı; kayıtta yalnız video var; 17 nokta ve kod zamanları JSON'da; oda sonda kapandı. Tek dosyada ZIP bir kez indi, açıldı ve analizden geçti (yüz yok: `unreliable`).

**Saat hatası** (videodaki renk değişimi ile JSON saati arasındaki medyan fark):

| Yöntem | Oturum sayısı | Hata (ms) |
|---|---|---|
| Baş: recorder `start` olayı | 1 | 177 |
| Baş: kayıt çağrısı | 5 | 0, 171, 23, 103, 14 |
| **Son: durdurma anı (kullanılan)** | 5 | 60, 44, 46, 59, 46 |

Oturum içinde hata en çok 6 ms oynuyor, yani kayma yok. Aynı baş hatası `pilot.html` kayıtlarında da olabilir; orada ölçülmedi.

**Gerçek bakış verisiyle analiz.** Oturum yerine DEC-84 pilot kaydı (`pilot-2026-12-05T16-26-22`, Mehmet) kullanıldı; 2. turun kalibrasyon noktaları "okuma" yerine geçti. Bu bir kod okuma değil, yalnız zinciri sınar. Model önbelleksiz çalıştı.

| | |
|---|---|
| Kare | 2133 karenin 1483'ü işlendi (yalnız nokta ve okuma pencereleri), okumada yüz %100 |
| Süre | 364 sn, 240,5 ms/kare (CPU) |
| Kontrol hatası, okumadan önce (8 nokta) | %1,8 genişlik, %4,8 yükseklik |
| Kontrol hatası, okumadan sonra (4 nokta) | %1,9 genişlik, %9,3 yükseklik (sınır %12,7 × %13,0) |
| Dizi | 8 ziyaret, bu yüzden `unreliable` |

Yüz olmayan sunucu kaydında da çökmedi: `unreliable`, neden "a face was found in only 0 frames".

**Dizi uzunluğunun etkisi.** Referans okuyucuların dizisi ilk N ziyarete kırpıldı, tüm okuyuculardan kurulan yollarla karşılaştırıldı (okuyucular yolların içinde, yani doğruluk ölçümü değil). Hücreler: "novice" çıkan / "experienced" çıkan.

| İlk N ziyaret | 19 experienced | 17 novice |
|---|---|---|
| 5 | 15 / 4 | 17 / 0 |
| 10 | 19 / 0 | 17 / 0 |
| 20 | 19 / 0 | 15 / 2 |
| 30 | 15 / 4 | 14 / 3 |
| 40 | 8 / 11 | 7 / 10 |
| 50 | 11 / 8 | 11 / 6 |
| 75 | 3 / 14 (2 kararsız) | 5 / 10 (2 kararsız) |
| tümü | 2 / 14 (3 kararsız) | 5 / 10 (2 kararsız) |

Bu eski deneyde yollar experienced 51, novice 41 harfti. Uzun dizilerde yön tersine dönüyor. Referans okuyucularda medyan ziyaret 89 (experienced) ve 75 (novice); kişi başına toplam fixation süresi medyan 51 sn (8–135).

## Sınırlamalar

- **Gerçek kamerayla oturum yapılmadı.** Tam ekran da denenmedi: headless Chrome izin vermiyor, testte taklit edildi.
- **Onay metni akışla tam uyuşmuyor** (sayfa İrem'de): "uploaded after the session" yazıyor ama video kayıt sürerken yükleniyor; "deleted after analysis" yazıyor ama hiçbir adım videoyu silmiyor.
- Dizi uzunluğu etkisi 41 harfin üstünde de sürüyor. Kural yalnız en kötü durumu ayıklar.
- Hata sınırı 4 noktanın medyanı; ekran kenarı sınanmıyor. Başarısız kalibrasyon oturum içinde tekrarlanmıyor, çünkü hata ancak analizde biliniyor.
- Tek kod (Code A) ve tek katılımcılı oda. Interviewer'ın aynı odada olduğu durum denenmedi. Kayıt sırasında Developer'ın sesi görüşmeye gitmez.
- Kare hızı ve çözünürlük MiroTalk'un seçimine bağlı; kullanılan değer JSON'da (`camera.settings`).
- Analiz süresi CPU'ya bağlı. Referans veri yalnız Mehmet'in Mac'inde.
- `HOST_ONLY_RECORDING=false` hâlâ gerekli.

## Todo

- [ ] İrem, Sude, Burcu: sunucusuz sayfayla birer kayıt; sonuç ve ölçümler buraya.
- [ ] Mehmet: gerçek kamerayla sunuculu bir oturum (yükleme yolu bununla sınanır).
- [ ] Mehmet: JSON biçimini İrem'e bildir (DEC-85).
- [ ] Ekip: güvenilirlik kuralları ve videoyu silme sorumluluğu.
- [ ] Sonra: ekipten kişilerle webcam ile kod okuma; sonra analizi hızlandırma.

## SRS için cümle

> In one session the prototype asks for consent, records the webcam, measures the gaze error on points not used for calibration before and after the code is read, and compares the reading with the novice and experienced trending paths; the result is marked unreliable, with the reason, when the error exceeds half a grid cell or the reading is too short.

## Önceki adım: video demosu (16–19 Aralık 2026)

### Sonuç

Yerel sunum dosyası `experiments/dec-70/rec/demo.mp4` (35,63 sn, sessiz). Üstte yatay ve dikey bakış açıları, altta beyaz şeritlerle fiksasyonlar gösterilir. İmleç kayıt boyunca ilerler. 18. saniyede 60. fiksasyonun toplam süresi 267 ms. Yüz görüntüsü ve ses kullanılmadı.

### Yöntem

Mehmet’in 24 Kasım 2026 tarihli [MiroTalk SFU kaydı](dec-41-mirotalk.md) ile yerel `experiments/dec-84/rec/dec41-1080p.webm` bayt düzeyinde aynı. 16 Aralık 2026’da Codex, [DEC-84](dec-84-fixation.md) L2CS-Net açılarını kullanarak I-DT sonucunu ayrı dizinde yeniden üretti. CSV önceki çıktıyla bayt düzeyinde eşleşti. Açılar ve zamanlar OpenCV 4.11.0 ile çizildi, FFmpeg 9.1 ile H.264 olarak kodlandı.

### Ölçümler

MacBook Pro M4 Max, 36 GB, dahili kamera, macOS 27.2.1, Python 3.12.14. Girdi VP9, 1920×1080, 30 fps. 1.069 açı örneği, 123 fiksasyon, toplam 27.041 ms. Çıktı 1280×720, 30 fps, 1.069 kare.

#### 19 Aralık 2026 • Yerel kayıt ve oynatma

Codex, M4 Max, macOS 27.2.1, Chrome 159.0.8154.108, Node 24, FFmpeg 9.1. Playwright Core erişilebilirken kökten `node experiments/dec-70/record-local.js` çalıştır. Chrome çevrimdışı. Canvas akışı gerçek RoomClient.startRecording ve stopRecording yolundan geçer. Oda arayüzü, ses karıştırıcı ve indirme adımı testte taklit edilir. Yerel çıktı `local/check/synthetic.webm`. 4 parça, 640×360 VP9, 82 kare, 2,807 sn. Yapay akış yüz içermiyor. DEC-84 fixations.py 82 kareyi işledi, 0 yüz ve 0 fiksasyon bildirdi. Bu negatif kontroldür.

Önceki DEC-41 kaydının saklanan açılarıyla --reuse 123 fiksasyonu tekrar üretti. CSV arşivle aynı. ffprobe kaynak WebM için boyut uyarısı verdi ve 1.069 görüntü karesini okudu. Sessiz MP4 baştan sona hatasız çözüldü. Yerel demo sayfası Chrome’da 18. saniyeden 18,5’e oynatıldı. 60. fiksasyon 17,843–18,110 sn. Kamera, gerçek görüşme ve sunucu aktarımı denenmedi.

### Sınırlamalar

Kayıt sonrası analizdir. Canlı entegrasyonu, ekran koordinatlarını veya deneyim sınıflandırmasını göstermez. Kalibrasyon yok. Hesaplama süresi donanıma bağlıdır. Oynatma hızı modelin işleme hızı değildir.

### Todo

PE-III provasında yerel dosyayı oynat. Ham kayıt ve demo Git dışında kalır.

### SRS için cümle

The prototype extracts gaze angles and fixation intervals from a recorded Developer video after the session.
