# DEC-90 — Consent Dialog: Developer onayı olmadan kayıt yok

Durum: ilk sürüm hazır (14 Aralık 2026, İrem + agent). Bağımsız prototip sayfası; MiroTalk istemcisine eklenmedi.

## Sonuç

- **Sayfa:** `experiments/dec-90/consent.html`. SRS UI-1 ile aynı görünüm: MiroTalk Developer görünümü, sağda DECODE onay paneli.
- **Kayıt onaya bağlı:** kamera ve kayıt yalnız `startRecording()` içinde açılıyor; onu da yalnız *Accept* çağırıyor.
  - *Accept*, "I have read and agree" işaretlenmeden etkin değil.
  - *Accept* → kamera açılır, MediaRecorder 4 sn'lik parçalarla başlar (DEC-82 ile aynı), üst barda `REC` görünür.
  - *Decline* → kamera hiç istenmez, kayıt başlamaz; "analysis is cancelled and nothing is recorded" mesajı (SRS Run Analysis Session, alternatif akış).
  - Kamera açılamazsa (izin yok / kamera yok) onay kaydedilir ama kayıt yok; mesaj bunu söyler.
- Cevaptan sonra panel kilitlenir (onay oturumda bir kez sorulur). Durum `window.decodeConsent` içinde: `answer`, `cameraRequested`, `recording`, `answeredAt`. Kalibrasyon ve Code View bunu okuyabilir.

## Yöntem

- Metin SRS UI-1'den (`docs/srs/srs-1.4.1.2-taslak.md`) birebir alındı.
- Gerçek istemcide kayıt MiroTalk'un kendi recorder'ı (DEC-82, `/recSync`). Bu sayfada yerel MediaRecorder onun yerine geçiyor; yükleme yok.
- `?fake=1`: gerçek kamera yerine hareketli canvas kaydedilir (kamerasız makine, otomatik test).
- Yerel sunucu: `.claude/launch.json` içinde `dec-90-consent` (port 8090).
- Test (14 Aralık 2026, agent, Chromium 156 tabanlı tarayıcı, Windows 11, `?fake=1`): `getUserMedia` ve `MediaRecorder.start` sayaçla izlendi.

## Ölçümler

| Senaryo | Accept etkin mi (işaretsiz) | `getUserMedia` çağrısı | `MediaRecorder.start` | `REC` | `decodeConsent.answer` |
|---|---|---|---|---|---|
| Decline | hayır | 0 | 0 | yok | `declined` |
| İşaretle + Accept | — | canvas (fake) | recorder `recording` | var | `accepted` |

- Gerçek webcam ile Accept yolu denenmedi (not recorded).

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
