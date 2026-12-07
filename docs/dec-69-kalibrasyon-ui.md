# DEC-69 — Kalibrasyon UI: Developer'ın gördüğü ilk ekran

Durum: ilk sürüm hazır (2 Aralık 2026, İrem). Kaynak: Toplantı 4 (19 Kasım), hoca: "Kalibrasyonda UI, buton vb. görsün."

## Sonuç

- Tek sayfa çalışıyor: `experiments/dec-69/calibration.html`. Ekranlar: başlangıç → 9 nokta → doğrulama noktası → sonuç (tamam / tekrar dene / uyarı).
- Akış SDD Activity 1 ile aynı (`docs/sdd/activity-1-calibration.drawio`).
- Görünüm SRS UI-2 taslağıyla aynı (MiroTalk çerçevesi, mavi nokta, "Point X of 9", Restart).
- **Gaze bağlı değil.** Doğrulamadaki hata değeri **simüle**. Sayfada da "Prototype: no eye tracker connected yet. Error value is simulated." yazıyor.
- Ekran görüntüleri (1280×800): `experiments/dec-69/screenshots/1-start.png` … `6-warn.png`.

## Yöntem

- Düz HTML/CSS/JS; kütüphane yok, ağ bağlantısı gerekmiyor. Dosyayı Chrome'da açmak yeterli.
- Noktalar: 3×3 ızgara, x ve y ∈ {%10, %50, %90}, başlık ve alt çubuk arasında kalan alanda. Her nokta 2 sn (DEC-39 pilotuyla aynı), nokta 0.45 sn'de yeni yerine kayar ve durduğu sürede küçülür.
- Doğrulama noktası (%70, %30) 9 noktadan biri değil; DEC-39'daki değerlendirme noktaları gibi kalibrasyon dışı tutuluyor. Rengi mor, böylece Developer farkı görür.
- Karar: hata ≤ eşik → "Calibration done"; değilse ve deneme < N → "Let's try again"; N denemede de olmazsa → "Calibration not accurate" ve Interviewer'a uyarı (Activity 1'deki "Warn interviewer").
- URL seçenekleri: `?sim=fail` her deneme başarısız, `?sim=retry` ilk deneme başarısız; `?shot=start|point|validate|ok|retry|warn` tek ekranı dondurur (ekran görüntüsü için).
- Ekran görüntüleri headless Chrome ile alındı: `chrome --headless=new --window-size=1280,800 --screenshot=... calibration.html?shot=X`.

## Ölçümler

Ölçüm yok (UI işi). Denetim, 2 Aralık 2026, İrem'in makinesi:

- Başarılı yol uçtan uca tıklanarak denendi: 9 nokta → doğrulama → "Calibration done", konsolda hata yok.
- Tekrar ve uyarı ekranları sayfa fonksiyonları doğrudan çağrılarak açıldı; "Tries: 3 of 3" doğru.
- Cihaz: HP ProBook 450 G10, Windows 11 Pro 10.0.26200, Google Chrome 158.0.8127.88.

## Sınırlamalar

- **Gaze modeli bağlı değil; hata değeri rastgele üretiliyor** (başarılı: 0.8–1.2°, başarısız: 3.1–3.5°). Gerçek kalibrasyon yapılmıyor.
- **Eşik 2.0° ve N = 3 yer tutucu.** SRS "N" diyor; ekip henüz sabitlemedi. DEC-39 pilotunda L2CS nokta başına ~0.9° ölçtü, bu yüzden 2° makul bir başlangıç ama karar değil.
- Interviewer'a gerçekten mesaj gitmiyor; sadece Developer'a gösteriliyor.
- MiroTalk'a bağlı değil (DEC-41); MiroTalk çerçevesi (üst çubuk, alt butonlar) sadece görüntü.
- Tam ekran istenmiyor. Gerçek kalibrasyonda nokta konumları ekran pikseline göre bilinmeli (DEC-39'da tam ekran kullanıldı).
- Görünüm sadece Chrome'da ve 1280×800'de denendi; makineye bağlı bir sonuç yok.
- Metinler İngilizce (SRS UI taslakları gibi). Üst çubukta SRS UI-2'deki "Candidate view" yerine "Developer view" yazıyor (AGENTS.md "Actors": metinde "candidate" denmez).

## Todo

- [x] Sayfa: başlangıç, 9 nokta, doğrulama, sonuç ekranları.
- [x] Ekran görüntüleri.
- [ ] Ekip: eşik ve N değerine karar ver.
- [ ] Sonra: MiroTalk'a bağla (DEC-41) ve gerçek gaze modelini (DEC-39 önerisi L2CS) kalibrasyon verisine bağla.

## SRS için cümle

Kalibrasyon ekranının ilk sürümünde Developer, 3×3 ızgaradaki dokuz noktayı sırayla izler; ardından kalibrasyonda kullanılmayan bir doğrulama noktasıyla hata ölçülür, hata eşiğin üzerindeyse kalibrasyon en fazla N kez tekrarlanır, yine başarısız olursa Interviewer uyarılır (prototipte hata değeri henüz simüle edilmektedir).
