# DEC-90 — Consent Dialog: Developer onayı olmadan kayıt yok

Durum: ilk sürüm hazır (14 Aralık 2026, İrem + agent). Bağımsız prototip sayfası; MiroTalk istemcisine eklenmedi.

## Sonuç

- **Sayfa:** `experiments/dec-90/consent.html`. SRS UI-1 ile aynı görünüm: MiroTalk Developer görünümü, sağda DECODE onay paneli.
- **Kayıt onaya bağlı:** kamera ve kayıt yalnız `startRecording()` içinde açılıyor; onu da yalnız *Accept* çağırıyor.
  - *Accept*, "I have read and agree" işaretlenmeden etkin değil.
  - *Accept* → kamera açılır, MediaRecorder 4 sn'lik parçalarla başlar (DEC-82 ile aynı), üst barda `REC` görünür.
  - *Decline* → kamera hiç istenmez, kayıt başlamaz; "analysis is cancelled and nothing is recorded" mesajı (SRS Run Analysis Session, alternatif akış).
  - Kamera açılamazsa (izin yok / kamera yok / başka uygulama kullanıyor) onay kaydedilir ama kayıt yok. Developer tarayıcı hata adını (ör. `NotAllowedError`) değil, ne yapacağını söyleyen düz bir cümle görür; hata adı yalnız konsola yazılır (İrem isteği, 14 Aralık).
- Cevaptan sonra panel kilitlenir (onay oturumda bir kez sorulur). Durum `window.decodeConsent` içinde: `answer`, `cameraRequested`, `recording`, `answeredAt`. Kalibrasyon ve Code View bunu okuyabilir.

## Yöntem

- Metin SRS UI-1'den (`docs/srs/srs-1.4.1.2-taslak.md`) birebir alındı.
- Gerçek istemcide kayıt MiroTalk'un kendi recorder'ı (DEC-82, `/recSync`). Bu sayfada yerel MediaRecorder onun yerine geçiyor; yükleme yok.
- `?fake=1`: gerçek kamera yerine hareketli canvas kaydedilir (kamerasız makine, otomatik test).
- Yerel sunucu: `.claude/launch.json` içinde `dec-90-consent` (port 8090).
- Test (14 Aralık 2026, agent, Chromium 156 tabanlı tarayıcı, Windows 11, `?fake=1`): `getUserMedia` ve `MediaRecorder.start` sayaçla izlendi.
- Elle test (14 Aralık 2026, İrem): HP ProBook 450 G10, dahili kamera HP HD Camera (SunplusIT, USB 30c9:006d; DEC-39 ile aynı kamera), Windows 11 Pro 10.0.26300, Google Chrome 158.0.8127.108 (makinede yüklü sürüm), gerçek kamera (`?fake=1` yok). Gözle kontrol: izin istemi, `REC`, önizleme, kamera ışığı.

## Ölçümler

| Senaryo | Accept etkin mi (işaretsiz) | `getUserMedia` çağrısı | `MediaRecorder.start` | `REC` | `decodeConsent.answer` |
|---|---|---|---|---|---|
| Decline | hayır | 0 | 0 | yok | `declined` |
| İşaretle + Accept | — | canvas (fake) | recorder `recording` | var | `accepted` |

Gerçek kamera, Chrome 158 (İrem):

| Senaryo | Kamera izni soruldu mu | Kamera ışığı | `REC` ve önizleme | Panel |
|---|---|---|---|---|
| Decline | hayır | yanmadı | yok | gri sonuç metni, butonlar gizli |
| İşaretle + Accept | evet | yandı | var, görüntü geldi | "Recording has started" |

- Kaydedilen dosya boyutu ve süresi ölçülmedi (sayfa kaydı yüklemiyor).

## Sınırlamalar

- MiroTalk istemcisine entegre değil; kayıt yerel, sunucuya yüklenmiyor. Entegrasyon ve Interviewer'ın kaydı başlatması DEC-70 / DEC-82 tarafında.
- Interviewer'a "Developer reddetti" bildirimi yok; yalnız Developer tarafında mesaj var.
- Onayı oturum ortasında geri çekme yok (`docs/sdd/sdd-inatci-sorular.md` S7: ileriki sprint).
- Onay veritabanına (`Candidate.consentGiven`) yazılmıyor; yalnız sayfa durumunda.

## Todo

- MiroTalk Developer istemcisine panel olarak ekle; *Accept* sonrası MiroTalk recorder'ını başlat.
- *Accept* → Kalibrasyon (DEC-69) → Code View (DEC-83) akışını bağla.
- Reddedilince Interviewer'a bildirim.

## SRS için cümle

The webcam is opened and recording starts only after the developer ticks "I have read and agree" and clicks Accept; if the developer declines, the camera is never requested and nothing is recorded.
