# DEC-70 — MiroTalk kaydından bakış zaman çizelgesi

## Sonuç

Yerel sunum dosyası `experiments/dec-70/rec/demo.mp4` (35,63 sn, sessiz). Üstte yatay ve dikey bakış açıları, altta beyaz şeritlerle fiksasyonlar gösterilir. İmleç kayıt boyunca ilerler. 18. saniyede 60. fiksasyonun toplam süresi 267 ms. Yüz görüntüsü ve ses kullanılmadı.

## Yöntem

Mehmet’in 24 Kasım 2026 tarihli [MiroTalk SFU kaydı](dec-41-mirotalk.md) ile yerel `experiments/dec-84/rec/dec41-1080p.webm` bayt düzeyinde aynı. 16 Aralık 2026’da Codex, [DEC-84](dec-84-fixation.md) L2CS-Net açılarını kullanarak I-DT sonucunu ayrı dizinde yeniden üretti. CSV önceki çıktıyla bayt düzeyinde eşleşti. Açılar ve zamanlar OpenCV 4.11.0 ile çizildi, FFmpeg 9.1 ile H.264 olarak kodlandı.

## Ölçümler

MacBook Pro M4 Max, 36 GB, dahili kamera, macOS 27.2.1, Python 3.12.14. Girdi VP9, 1920×1080, 30 fps. 1.069 açı örneği, 123 fiksasyon, toplam 27.041 ms. Çıktı 1280×720, 30 fps, 1.069 kare.

## Sınırlamalar

Kayıt sonrası analizdir. Canlı entegrasyonu, ekran koordinatlarını veya deneyim sınıflandırmasını göstermez. Kalibrasyon yok. Hesaplama süresi donanıma bağlıdır. Oynatma hızı modelin işleme hızı değildir.

## Todo

PE-III provasında yerel dosyayı oynat. Ham kayıt ve demo Git dışında kalır.

## SRS için cümle

The prototype extracts gaze angles and fixation intervals from a recorded Developer video after the session.
