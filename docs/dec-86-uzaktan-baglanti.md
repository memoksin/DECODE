# DEC-86: Linkle katılım ve oturum güvenliği

Tarih: 26 Aralık 2026. Interviewer: görüşmeyi yürüten kişi (İK çalışanı olması gerekmez). Developer: görüşülen kişi.

## Sonuç

- Interviewer kendi bilgisayarında "Open session" düğmesine basar ve linki gönderir. Developer linki tarayıcıda açar, bir şey kurmaz.
- Toplantı MiroTalk'ın kendi toplantısıdır. DECODE paneli değişmedi: Interviewer katılımdan sonra DECODE düğmesine basar, kodu seçer, "Start" der. Kayıt, Developer onay verince başlar.
- MiroTalk'a iki şey eklendi: başka ağdan erişim ve oda kuralları (aşağıda).
- **İnternet üzerinden iki gerçek bilgisayarla deneme henüz yapılmadı.** Aşağıdaki ölçümler tek bilgisayarda, iki ayrı tarayıcıyla alındı.

## Kullanım

Bir kez: `scripts/macos/setup.sh` veya `scripts\windows\setup.ps1` ([komutlar](../src/README.md)) ve bir Tailscale hesabı. Başlatmak için aynı klasördeki `run` betiği. macOS betikleri 28 Aralık 2026'da temiz bir klonda çalıştı (büyük model dosyası indirilmeden). Windows betikleri yalnız Mac'te PowerShell 7.7.1 ve sahte programlarla denendi.

1. `node src/server/open.js` (aynı Wi-Fi için `--local`, ekip kaydı için ayrıca `--team`)
2. İlk açılışta terminal bir giriş adresi yazar. Funnel kapalıysa ikinci bir adres daha yazar. İkisi de tarayıcıda onaylanır.
3. `http://localhost:3010/decode/open.html` → "Open session" → linki kopyala → "Join as Interviewer"
4. Ctrl+C her şeyi kapatır.

Windows'ta Funnel yolu çalışmaz (coturn ve Unix soketi gerekir). Orada `node src/server/open.js --address=<Tailscale IP>` kullanılır: iki bilgisayarda da Tailscale uygulaması kurulu ve aynı ağda olmalıdır. 28 Aralık 2026'da yalnız Mac'te, Wi-Fi adresiyle denendi (link 200); Windows'ta ve Tailscale adresiyle denenmedi.

`--local` ve `--address` linkinde Developer bir sertifika uyarısı görür. Tailscale linkinde görmez.

## Yöntem

| Parça | Seçim | Neden |
|---|---|---|
| Web adresi | Tailscale Funnel, port 443 | Sabit https adresi; Developer kurulum yapmaz. Kamera için https şart |
| Kamera ve ses | coturn, TURN/TCP, aynı tünelde port 8443 | Tünel yalnız TCP taşır; WebRTC normalde UDP kullanır |
| Tailscale süreci | DECODE'a özel, kullanıcı alanında | Yönetici şifresi istemez, bilgisayarın ağ ayarını değiştirmez |

Oda kuralları (`src/server/DecodeRooms.js`):

- Oda yalnız sunucunun kendi bilgisayarında açılır. Tünelden gelen istek reddedilir. Açılmamış odaya girilemez.
- Interviewer rolü tarayıcıdaki gizli anahtara bağlıdır. Anahtar linkte yoktur; ilk katılan kişi rolü alamaz.
- Linkle giren kişi kamera ve mikrofon izni vermeden de odaya girer. İzin daha önce verilmediyse kapalı girer; tarayıcı, düğmeye basınca sorar.
- Interviewer bilerek ayrılırsa toplantı herkes için hemen kapanır.
- Bağlantı koparsa veya sayfa yenilenirse kayıt hemen durur ve silinir. Aynı tarayıcının dönmesi için 30 saniye vardır, sonra toplantı kapanır. Kayıt kendiliğinden yeniden başlamaz.

Video kuralları (`src/server/Decode.js`):

- Video, analizi bittikten en geç 90 dakika sonra silinir. Analiz başarılıysa hemen, başarısızsa 90 dakika sonra silinir. Analiz kuyrukta beklerken veya çalışırken video saklanır.
- 12 saat süren analiz iptal edilir ve başarısız sayılır.
- Analiz sırasında veya kuyruktayken sunucu yeniden başlarsa video ilk yeniden başlatmadan 90 dakika sonra silinir. Sonraki başlatmalar süreyi uzatmaz.
- Bu kuraldan önceki, işaretsiz videolara dokunulmaz.
- "Team recording" videoyu saklar. Yalnız `--team` ile görünür, varsayılanı kapalıdır ve onay metninde yazar. **Yayından önce kaldırılacak.**
- "Analysis off" o oturumun analizini başlatmaz, rapor çıkmaz (demo sırasında pil için). Yalnız `--team` ile görünür. Analiz olmadığı için video kayıt bittikten en geç 90 dakika sonra silinir; "Team recording" da seçiliyse saklanır.

Rapor uyarıları (`src/analysis/analyze_session.py`):

- Birleştirilmiş okuma dizisi, iki referans yolundan kısa olanından daha kısaysa sınıf verilmez, "insufficient reading" yazılır. Sınır referans JSON'undan okunur.
- Sekme gizlendiyse sonuç güvenilmez sayılır.
- Yüzün bulunduğu karelerin payı gösterilir. Eşik yoktur; değer kalite onayı değildir.

## Ölçümler

Donanım ve sürümler: Apple M4 Max, macOS 27.3, Node 24.19.0, Chrome 159.0.8154.113, Tailscale 1.106.7, coturn 4.19.2, MiroTalk SFU 2.8.68.

| Denetim | Sonuç |
|---|---|
| `experiments/dec-86/rooms-test.js`: 5 toplantı, 13 kontrol | 13/13 |
| Aktarma yolu | iki yönde görüntü, seçilen yol `relay/tcp` |
| Interviewer yenileme | kayıt hemen durdu, toplantı 35 sn sonra açıktı |
| Interviewer dönmedi | 20. saniyede açık, 45. saniyeden önce kapandı |
| `open.js --local` | ağdan oda açma 403, açılmamış oda 404, link 200 |

## Sınırlamalar

- Denenmedi: Tailscale Funnel üzerinden gerçek bağlantı, iki gerçek bilgisayar, gerçek webcam ile uzaktan oturum.
- Aktarma testi aynı bilgisayardadır; internet gecikmesini ve görüntü kalitesini ölçmez.
- Sessiz ağ kopması ancak sunucu bağlantıyı düşmüş sayınca veya Interviewer yeniden bağlanınca fark edilir. Kayıt o ana kadar sürer.
- Sunucu olan bilgisayar açık, uyanık ve internete bağlı kalmalıdır.
- Kamera karelerinde yüzler görünür. İsimler linkten gelir ("Interviewer", "Developer").
- Sistem ayarı makineye bağlıdır: başlatıcı yalnız macOS'ta denendi.

## Todo

- İki bilgisayar ve gerçek webcam ile internet üzerinden prova
- Yayından önce "Team recording" seçeneğini kaldır

Issue adayları (Mehmet, 28 Aralık 2026; Linear'da henüz açılmadı):

- Interviewer, video gönderiminin yüzdesini panelde görsün.
- Developer'ın "Sending the recording" ekranı küçültülebilsin; gönderim sürerken konuşmaya devam edebilsin.
- Kod okuma bitince Developer mümkün olduğunca az rahatsız edilsin ve ekrandan hemen çıkabilsin. Açık nokta: gönderim Developer'ın tarayıcısında çalışır, sekme erken kapanırsa video eksik kalır.

## SRS için cümle

The Interviewer shall be able to open a session and invite one Developer with a link; the Developer shall need only a web browser and a webcam.
