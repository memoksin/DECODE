# DEC-82 — Developer kaydını sunucuya yükle

Durum: çalışıyor (3 Aralık 2026, Mehmet + agent).

## Sonuç

- Developer kamerasının tarayıcı kaydı MiroTalk sunucusuna yükleniyor. MiroTalk'un hazır `/recSync` özelliği kullanıldı, yeni yükleme kodu yazılmadı.
- Yükleme **parça parça**: kayıt sürerken her 4 sn'de bir parça gönderiliyor, sunucu dosyaya ekliyor. Oturum sonunda dosya tam. Bağlantı koparsa o ana kadarki kısım sunucuda kalır.
- **SDD farkı:** SDD Sequence 1 "oturum sonunda tek yükleme" diyor. Prototip parça parça yüklüyor. Final raporda Sequence 1 notu güncellenmeli (Mehmet onayı, 3 Aralık).
- Dosya adı oturum ve Developer ile eşleşiyor: `Rec_<oda>_<tarih>_<sessionId>_<Developer>_<nonce>.webm`. Developer adı eklendi (tek değişiklik, `app/mirotalk/app/src/Server.js` `createRecFileName`). Ad ASCII'ye çevriliyor (ğ→g, ı→i), çünkü MiroTalk dosya adı doğrulaması yalnızca `[a-zA-Z0-9_.-]` kabul ediyor.
- 12 sn'lik test kaydı tam geldi: 12,0 sn, 240 kare, hiç kayıp yok.

## Yöntem

1. MiroTalk SFU repoya alındı: `app/mirotalk/` (git subtree, 2.8.68, commit `363cbe2`).
2. Sunucu: `JWT_SECRET=$(openssl rand -hex 32) RECORDING_ENABLED=true STATS_ENABLED=false HOST_ONLY_RECORDING=false npm start`.
   - `HOST_ONLY_RECORDING=false`: varsayılan ayarda yalnız host kayıt yapabiliyor. Interviewer'ın Developer tarafında kaydı başlatması DEC-70 işi.
3. Test: `experiments/dec-82/rec-test.js` (Playwright, headless Chrome, Chrome'un sahte kamerası). Odaya "Yiğit Developer" adıyla girer, server-sync açıkken 12 sn kayıt alır, durdurur.
4. Kontrol: sunucu logu (`[Upload] Saved …`) ve `ffprobe -count_frames`.

## Ölçümler

| | |
|---|---|
| Dosya | `Rec_dec82test_2026_12_03_17_36_58_9230e44d-…_YigitDeveloper_75988f6340e7.webm` |
| Boyut | 886 KB, 3 parça (0,27 + 0,30 + 0,29 MB) |
| Süre | 12,014 sn |
| Video | VP9, 1280×720, 240 kare (Chrome sahte kamerası, 20 fps) |
| Ses | Opus |

Donanım ve yazılım: MacBook Pro, Apple M4 Max, 36 GB RAM, macOS 27.2.1; Google Chrome 158.0.8127.107 (headless); Node.js 24.19.0; MiroTalk SFU 2.8.68; playwright-core (npm, son sürüm).

## Sınırlamalar

- Sahte kamera kullanıldı: gerçek kamera, fps ve çözünürlük ölçülmedi (gerçek kamera ölçümü DEC-41'de).
- Tek katılımcı, localhost. Gerçek ağ, uzak sunucu ve iki kişilik görüşme denenmedi.
- Makineye bağımlılık: yükleme mantığı makineden bağımsız. Parça boyutu ve süresi ağ hızına bağlı; yavaş ağda parçalar gecikir.
- Kayıt sesi de içeriyor; analizde gerekmiyor (DEC-41 notu).
- Developer adı dosya adında okunur; adı aynı olan iki Developer'ı sessionId ve nonce ayırır.

## Todo

- [ ] DEC-70: Interviewer komutuyla kaydı Developer tarafında başlat, `HOST_ONLY_RECORDING` varsayılanına dön.
- [ ] Final rapor: SDD Sequence 1'e "chunked upload" notu.

## SRS için cümle

> The developer's webcam recording is uploaded to the self-hosted MiroTalk SFU server in 4-second chunks while the session runs, and is stored as one WebM file named after the session and the developer.

## Kaynaklar

1. Pejic, M. (2026). *MiroTalk SFU* (Version 2.8.68) [Computer software]. GitHub. https://github.com/miroslavpejic85/mirotalksfu (commit 363cbe2)
2. Microsoft. (2026). *Playwright* [Computer software]. https://playwright.dev
3. DEC-41 MiroTalk ilk deneme: `docs/dec-41-mirotalk.md`
