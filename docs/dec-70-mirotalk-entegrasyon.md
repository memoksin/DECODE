# DEC-70 — DECODE parçalarını MiroTalk'a birleştirme

Başlangıç: 25 Aralık 2026, İrem + agent. Görevi İrem, Mehmet ile konuşarak devraldı (İrem'in aktardığı karar, 25 Aralık).

## Sonuç

DECODE artık MiroTalk görüşmesinin içinde çalışıyor. Interviewer görüşmeden oturumu başlatıyor; Developer onay, kalibrasyon ve kod ekranlarını aynı sayfada görüyor. Video kaydedilirken sunucuya yükleniyor, analiz kendiliğinden başlıyor, rapor PDF olarak e-postayla gidiyor.

- Oturum adımları iki katılımcıyla otomatik denendi: ret, durdurma, kamera kaybı, tam oturum.
- İrem'in 23 Aralık'taki gerçek webcam kaydı aynı analiz hattından baştan sona geçti (aşağıda).
- Sınıflandırma doğruluğu bu işte ölçülmedi.

## Plan

### Hangi parça nereye gidiyor?

| Parça | Bugünkü yeri | MiroTalk içindeki yeri |
|---|---|---|
| Consent, Calibration, Code, bitiş ekranı (DEC-116) | `experiments/dec-116/` ayrı sayfa | `src/web/`: görüşme sayfasının üstünde açılan katman |
| Kod seçimi (DEC-87) | URL seçeneği `?code=A` | Interviewer panelindeki liste |
| Kayıt yükleme (DEC-82) | MiroTalk `/recSync` | Aynı uç; yükleme iznini yeni `src/server/Decode.js` verir |
| Bakış, fiksasyon (DEC-84), 3×3 AOI (DEC-66), sınıflandırma (DEC-68) | Ayrı komutlar | `src/analysis/analyze_session.py` sırayla çalıştırır |
| Rapor (DEC-85) | Sentetik veriyle elle PDF | Her oturum için kendiliğinden rapor, e-posta ayarlıysa gönderim |
| Interviewer bitiş ekranı (DEC-85) | Elle açılan sayfa | Interviewer panelindeki durum |

### Akış

1. Interviewer görüşmede **DECODE** düğmesine basar; Developer'ı ve kodu seçer, başlatır.
2. Developer'da onay ekranı açılır. Görüşme sürer. Reddederse hiçbir şey kaydedilmez.
3. Kabul ederse kayıt başlar ve 4 saniyelik parçalarla sunucuya yüklenir: 9 + 4 nokta, kod, 4 nokta.
4. Okumayı Interviewer bitirir (**End analysis**; İrem kararı, `docs/dec-96-diyagram-uyumu.md`). Developer son 4 noktaya bakar, kayıt durur, olay listesi (JSON) videonun yanına yazılır, analiz kendiliğinden başlar.
5. Analiz: bakış → fiksasyon → AOI dizisi → iki trending path'e benzerlik → rapor.
6. Interviewer panelde aşamayı görür, sonucu görmez (karar: canlı sonuç yok, `docs/dec-85-sonuc-raporu.md`).

### Kurallar

- MiroTalk dosyalarına en az satır eklenir; DECODE kodu kendi dosyalarında durur. Her ek `DECODE` yorumuyla işaretli.
- Başlatma yetkisi sunucuda kontrol edilir: yalnız presenter. `HOST_ONLY_RECORDING` varsayılanına döner (DEC-82 Todo).
- Analiz MiroTalk olmadan da komut satırından çalışır (AGENTS.md).
- Onay metni ne diyorsa sistem onu yapar: video analizden sonra silinir.
- Uydurma sayı gösterilmez: canlı gaze modeli olmadığı için simüle kalibrasyon hatası ekrandan kalkar, hata analizde ölçülür.

## Yöntem

- `src/web/`: ekranlar. Görüşme sayfasının üstünde ayrı bir katman (shadow DOM); MiroTalk'ın stilleriyle karışmaz. Kendi kamera akışını açar, görüşmenin görüntüsüne dokunmaz.
- `src/server/Decode.js`: oturum kuralları, analiz sırası (aynı anda tek analiz), PDF, e-posta, silme.
- `src/analysis/analyze_session.py`: video + olay listesi → `X-gaze.csv`, `X-fixations.csv`, `X-result.json`, `X-report.html`.
- MiroTalk'ın kendi dosyalarından yalnız `Server.js` ve `Room.html` değişti; her ek `DECODE` yorumuyla işaretli.

### Çalıştırma

`app/mirotalk` içinde bir kez `npm ci`, sonra `app/src/config.template.js` dosyası `config.js` adıyla kopyalanır. Analiz için `src/analysis` ortamı ve model ağırlıkları gerekir. Sunucu `RECORDING_ENABLED=true` ile başlatılır.

| Ortam değişkeni | Anlamı |
|---|---|
| `RECORDING_ENABLED=true` | Zorunlu; kapalıysa oturum başlatılamaz |
| `DECODE_MAIL_FILE` | Demo başlatıcısının seçtiği özel Gmail dosyası. Eksik veya geçersizse başka hesaba geçilmez. |
| `EMAIL_HOST`, `EMAIL_PORT`, `EMAIL_USERNAME`, `EMAIL_PASSWORD`, `EMAIL_FROM` | Raporun gideceği posta sunucusu; yoksa rapor sunucuda kalır |
| `DECODE_PYTHON` | Analizin Python'u; varsayılan `src/analysis/.venv` |
| `DECODE_CHROME` | PDF için Chrome veya Edge gerekir. PDF üretilemezse e-posta gönderilmez. |
| `DECODE_ANALYSIS=false` | Yalnız kayıt; analiz sonra komut satırından |

Kayıtlar ve sonuçlar `app/mirotalk/app/rec/` içinde (git'e girmez). Uçtan uca deneme: `experiments/dec-70/session-test.js`.

## Ölçümler

25 Aralık 2026, İrem'in bilgisayarında agent çalıştırdı.

- Donanım: HP ProBook 450 G10, Intel Core i7-1355U, GPU kullanılmadı, Windows 11 Pro 10.0.26300, HP HD Camera
- Yazılım: MiroTalk SFU 2.8.68, Node.js 24.14.1, Chrome 159.0.8154.113, Python 3.12.16 (DEC-45 ortamı)

### Gerçek kayıt: İrem, DEC-116 ekranları, 23 Aralık 2026

Komut: `analyze_session.py <video>`. Kayıt yerelde (`rec/`), git'te değil.

| Ölçü | Değer |
|---|---|
| Videodaki kare / analiz edilen kare | 3390 / 2875 |
| Okuma süresi | 81,4 s, 2425 kare; hepsinde yüz bulundu |
| Fiksasyon / kod üstünde | 200 / 167 |
| Okumadan önceki bakış hatası | 1,3° (15,6 inç ve 60 cm varsayımıyla) |
| Okumadan sonraki hata | Ölçülemedi: bu eski kayıtta son noktalar yok |
| Benzerlik: experienced / novice | %46,67 / %40,0 |
| Sonuç | Experienced, **unreliable** (son hata ölçülemediği için) |
| Süre | 1771 s; L2CS kare başına 601,8 ms (CPU) |

Yaklaşık 113 saniyelik video için 29,5 dakika: kaydedilen her dakika için yaklaşık 16 dakika. Aynı anda başka testler de çalıştığı için boş bilgisayarda daha kısa olabilir. Tek kişi, tek kayıt; doğruluk kanıtı değildir.

### Uçtan uca oturum (sahte kamera)

`session-test.js`: tek bilgisayar, aynı anda iki görüşme. Kontroller: yalnız Interviewer başlatabiliyor ve okumayı bitirebiliyor; reddedince video yok; durdurunca ve kamera kaybolunca oturum bitiyor; video kayıt sırasında yükleniyor; görüşmenin kamerası oturumdan sonra çalışıyor; tam oturumda video ve 17 nokta (9 + 4 + 4) sunucuda.

- Kontrol eklemeleri bitmeden önceki sürümle 7 tekrar: 5'i hatasız (12/12 kontrol), 2'si yarıda kaldı.
- Yarıda kalanların nedeni sahte kameranın kopması. Aynı kopma MiroTalk ve DECODE olmadan, boş bir sayfada da oldu: farklı çözünürlükle ikinci açılışta 38 denemenin 13'ü, aynı çözünürlükte 45'in 7'si, tek açılış + kopyada 44'ün 11'i sorunlu. Yani test aracının sorunu; gerçek kamera için bir şey söylemez.
- `main` ile birleştirdikten sonra yerleşik sahte kamerayla 4 tekrarın 4'ü yarıda kaldı; ekran görüntüsüne bakılan ilkinde neden kamera kopmasıydı. Boş sayfada yerleşik kamera 40 denemenin 10'unda koptu, dosyadan beslenen kamera 48 denemenin hiçbirinde kopmadı. Test artık kendi ürettiği video dosyasını kullanıyor: 3 tekrarın 3'ü hatasız (14/14 kontrol).
- Son sürümle analizli tam deneme (`--analyse`, İrem'in kaydından yapılmış kamera görüntüsü): bütün kontroller geçti. Rapor PDF olarak yereldeki sahte posta sunucusuna ulaştı, video silindi. Toplam 1024 s. Görüntü noktalarla eşleşmediği için sınıf sonucu anlamsız; bu deneme yalnız hattın çalıştığını gösterir.
- Bu denemenin bulduğu ve düzeltilen hata: MiroTalk'ın kendi `screen` değişkeni tarayıcınınkini gizliyordu, ekran boyutu kayda boş yazılıyor ve analiz duruyordu.

### Birim testleri

- `tests/test-Decode.js`: 12 test geçti (yetki, davet, ret, okumayı bitirme, durdurma, ayrılma, analiz hatası, silme, e-posta).
- MiroTalk'ın bütün testleri, LF kopyada: değişiklikten sonra 1177 geçti, 3 kaldı. Aynı 3 test değişiklikten önce de kalıyordu (ikisi yükleme dosya adı biçimi, biri Windows symlink izni).
- `python tools/check.py`: 90/90.
- PDF ve e-posta: Chrome'la PDF üretildi, yereldeki sahte posta sunucusu eki aldı. Gerçek posta sunucusu denenmedi.

### 28 Aralık 2026 — Rapor teslimi

Codex, Apple M4 Max, macOS 27.3, Node 24.19.0, Nodemailer 10.6.1, Chrome 159.0.8154.113. Kamera kullanılmadı. Süre ölçülmedi.

- Yerel MiroTalk ve başsız Chrome denemesinde geçersiz adres reddedildi. Geçerli adres yalnız görüşmeci paneline aktarıldı. Paylaşım bağlantısında adres yoktu.
- `node experiments/dec-70/report-test.js --check-text` iki sentetik bakış kaydını aynı odada sıraya aldı. İki yinelenen bitirme isteği reddedildi. Yerel SMTP alıcısı iki farklı adrese birer PDF aldı. Her ek ilgili dosyayla bayt bayt eşleşti ve metinde yalnız doğru oturumun sentetik katılımcısı vardı. Kamera ve bakış modeli bu testte simüle edildi.
- 54 DECODE testi geçti. Yapılandırma eksikliği, analiz, PDF ve SMTP hataları ayrı durumlara geçiyor.
- Demo başlatıcısında kayıt, otomatik analiz ve e-posta açık. Gmail SMTP kimlik doğrulaması TLS üzerinden geçti. 28 Aralık 2026'da bir test PDF'i gerçek gelen kutusuna ulaştı; gerçek bir oturumun raporu henüz gönderilmedi. [Google uygulama şifreleri](https://support.google.com/accounts/answer/185833).
- Sunucu yalnız bir kez gönderim dener. SMTP yanıtı kaybolursa kabul durumu belirsiz kalır. Yeniden başlatma bekleyen işi sürdürmez.

## Sınırlamalar

- **Doğruluk kanıtlanmadı.** Bu iş parçaları bağlar; sınıflandırmanın webcam ile doğru olduğunu göstermez.
- Uçtan uca denemede iki katılımcı da aynı bilgisayarda ve sahte kamerayla. İki ayrı bilgisayar, gerçek ağ ve gerçek bir kişiyle canlı oturum denenmedi.
- Sahte kamera, aynı kamerayı iki kez açmanın gerçek bir webcam'de görüşme görüntüsünü etkileyip etkilemediğini göstermez.
- Developer'ın ekranını paylaşması (DEC-96) otomatik değil: Developer oturumdan önce MiroTalk'ın kendi ekran paylaşımını açar. Ekran paylaşımı açıkken oturum denenmedi.
- Okuma sırasında panelde yalnız *End analysis* var; o anda silerek durdurmak için Developer görüşmeden çıkar.
- Kalibrasyon hatası oturum sırasında ölçülmüyor; Developer'a "tekrar kalibre et" uyarısı verilemiyor. DEC-116'daki simüle değer kaldırıldı.
- Rapor 15,6 inç ekran ve 60 cm uzaklık varsayar (`--screen-inch`, `--distance-cm`). Derece hatası buna bağlıdır; piksel sonuçları değildir.
- 2,0° sınırı yer tutucu; ekip kararı bekliyor (DEC-69).
- Analiz başarısız olursa video silinmez, elle yeniden analiz için sunucuda kalır. Onay metni "analizden sonra silinir" diyor; bu durum için saklama süresi kararı gerekiyor.
- Yüklenemeyen parça yeniden gönderilmez; bağlantı koparsa oturum biter ve video silinir.
- Sunucu yeniden başlarsa bekleyen analiz kaybolur; video ve JSON durur, komut satırından analiz edilebilir. Bu yolda video kendiliğinden silinmez.
- Süre makineye bağlı: bakış tahmini CPU'da çalışıyor.
- `npm test` Windows'ta CRLF satır sonları yüzünden hata verir; bu DECODE değişikliğinden bağımsız (aşağıdaki karşılaştırma LF kopyada).

## Todo

- [ ] İki ayrı bilgisayar ve gerçek webcam ile canlı oturum (DEC-86 provası)
- [ ] Kalibrasyon hatası sınırı (DEC-69) ve başarısız analizde video saklama süresi: ekip kararı
- [x] Yetkilendirilmiş alıcıyla gerçek gelen kutusu teslimini kontrol et: 28 Aralık 2026, Mehmet'in Mac'inden Gmail SMTP ile iCloud adresine test PDF'i. SMTP kabulü 2,4 s, mail Inbox'a düştü (Junk değil). Tek alıcı, tek deneme; ek gerçek rapor değildi.

## SRS için cümle

The Interviewer starts and ends the code reading session inside the meeting. After the Developer's consent, the system records the webcam, uploads the video during the session, analyses it offline and sends the classification report as a PDF by e-mail. The video is deleted after a successful analysis.
