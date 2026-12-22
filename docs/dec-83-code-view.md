# DEC-83 — Code View: seçili Java kodunu Developer ekranında göster

Durum: ilk sürüm hazır (14 Aralık 2026, İrem + agent). Güncelleme 17 Aralık 2026: Code B `Palindrome` → `InsertSort` (karar Sude, DEC-87; uygulama İrem + agent). Kod ekranda, 3×3 hücre sınırları kayıtlı. Interviewer'ın kod seçme ekranı yok; seçim şimdilik URL parametresi.

## Sonuç

- **Sayfa:** `experiments/dec-83/code-view.html`. MiroTalk görünümünde (DEC-69 ile aynı kabuk) seçili kodu ekranın ortasında, sabit konumda gösterir.
- **Kod, veri setinin orijinal görseli:** Peitek vd. (2022) `LengthOfLast.png` ve `InsertSort.png` (DEC-87 seçimi, Sude). Böylece 3×3 grid, lab verisindeki hücrelerle birebir eşleşir.
- **Görsel oranı korunarak, sığabildiği en büyük boyutta gösterilir** (DEC-101: panel ekranın en az ~%60'ı olmalı).
- **Hücre sınırları iki yerde kayıtlı:**
  - `experiments/dec-83/aoi-grid.json`: iki kodun 9 hücresi, görsel pikseli ve görselin yüzdesi olarak. Ekran boyutundan bağımsız; DEC-66 bunu kullanabilir (fixation konumu kod paneline göre % → hücre).
  - Sayfa açıkken `window.decodeCodeView`: o ekrandaki panelin ve 9 hücrenin CSS piksel sınırları. Her yerleşimde konsola da yazılır.
- **İki kod da geçiyor:** 1536×864 görüntü alanında (HP 15.6", %125 ölçek) Code A görüntü alanının %76 × %78'ini kaplıyor; hücre ~8,3° × 4,8°. Code B %70 × %78; hücre ~7,7° × 4,8°. İkisinde de yarım hücre yüksekliği 2,4°, L2CS fixation hatasından (1,8–2,2°, DEC-84) büyük.
- **Code B neden değişti:** ilk seçim `Palindrome` (791×210) çok yatıktı: %98 × %46, hücre yüksekliği ~2,9°, yarısı 1,4°. Fixation'lar dikeyde komşu hücreye kayabilirdi.

## Yöntem

- Görseller GitHub `brains-on-code/NoviceVsExpert`, commit `4e99950`, `CodeSnippets/Snippets`'ten değiştirilmeden alındı (`LengthOfLast` 14 Aralık, `InsertSort` 17 Aralık 2026, İrem). Lisans CC BY-SA 4.0; atıf `experiments/dec-83/code/README.md`'de.
- Hücreler görselin eşit üçte birleri, satır satır: A B C / D E F / G H I (DEC-64 tanımı).
- Yerleşim: üst bar 48 px, kod başlığı 36 px, alt kontrol çubuğu 72 px; kalan alanda 16 px kenar boşluğuyla görsel ölçeklenir ve ortalanır.
- URL seçenekleri: `?code=A|B` (kod seçimi, Interviewer seçimi yerine), `?grid=1` (grid'i çiz; Developer görmez), `?debug=1` (panel boyutu ve hücre sınırları).
- `aoi_grid.py`: PNG başlığından boyutu okur, `aoi-grid.json` yazar. `--test` self-check (yalnız stdlib). Sayfadaki hücre hesabı aynı tanımı kullanır.
- Ekran görüntüleri headless Chrome ile (1536×864): `experiments/dec-83/screenshots/1-code-a.png`, `2-code-a-grid.png`, `3-code-b-grid.png` (17 Aralık'ta InsertSort ile yenilendi, Chrome 158.0.8127.108).
- Yerel sunucu: `.claude/launch.json` içinde `dec-83-code-view` (port 8083). Sayfa `file://` ile açılınca bazı tarayıcılarda görsel yüklenmeyebilir.

## Ölçümler

14 Aralık 2026 (`InsertSort` 17 Aralık 2026), İrem'in makinesinde (HP ProBook 450 G10, Windows 11 Pro 10.0.26300, Chrome), görüntü alanı 1536×864 CSS px (= 1920×1080 fiziksel, %125 ölçek). Derece hesabı DEC-101 ile aynı: ekran 34,5 × 19,4 cm, mesafe 60 cm.

| Kod | Görsel | Ölçek | Panel (CSS px) | Panelin görüntü alanındaki payı | Hücre (°) | Yarım hücre yüksekliği | L2CS fixation hatası 1,8–2,2° |
|---|---|---|---|---|---|---|---|
| A `LengthOfLast` | 747×435 | 1,55× | 1161×676 | %76 × %78 | 8,3 × 4,8 | 2,4° | yarım hücreden küçük |
| B `InsertSort` | 615×385 | 1,76× | 1080×676 | %70 × %78 | 7,7 × 4,8 | 2,4° | yarım hücreden küçük |
| `Palindrome` (eski B, çıkarıldı) | 791×210 | 1,90× | 1504×399 | %98 × %46 | 10,7 × 2,9 | 1,4° | **yarım hücreden büyük** |

- Code A'da sağ sütundaki hücrelerin (C, F, I) çoğu boş: kod satırları kısa. Bu, veri setinin kendi özelliği; lab verisinde de aynı.
- Code B'de (`InsertSort`) I hücresi boş, H hücresinde yalnız `return unsorted;` satırının sonu var. 5. satır (`int jMinusOneElement = ...`) ilk iki hücre sırasının sınırına değiyor; bu satıra bakan fixation'lar iki sıra arasında bölünebilir.

## Sınırlamalar

- **Görsel büyütülünce biraz bulanıklaşıyor** (Code A 1,55×, Code B 1,76×). Okunuyor, ama keskin değil. Daha keskin sürüm için kodu HTML metni olarak aynı yerleşimle çizmek gerekir; o zaman hücre eşleşmesi yeniden doğrulanmalı.
- **Pay, ekran değil görüntü alanı üzerinden hesaplanıyor.** Tarayıcı tam ekran değilse (sekme ve adres çubuğu) gerçek ekran payı biraz daha küçük olur.
- **Makineye bağımlı:** CSS piksel sınırları ekran boyutuna ve ölçeklemeye bağlı; olması gereken de bu, bu yüzden her oturumda sayfadan alınmalı. `aoi-grid.json`'daki yüzde değerleri makineden bağımsız.
- **Derece değerleri tek ekran için:** HP 15.6", 60 cm. Mesafe ±3 cm belirsiz (DEC-39).
- **Interviewer'ın seçim ekranı ve kayıtla bağlantı yok.** Sayfa kaydı başlatmıyor, `window.decodeCodeView` henüz hiçbir yere gönderilmiyor.
- **Code C ve D sayfada yok** (`ArrayAverage`, `DumpSorting`; DEC-106). Eklemek için `code/` altına görsel, `aoi_grid.py` ve sayfadaki `SNIPPETS` listelerine birer satır yeter.

## Todo

- [x] Kod görsellerini indir, atıf ekle.
- [x] `code-view.html`: kodu sabit konumda göster, %60 uyarısı, `?grid` / `?debug`.
- [x] Hücre sınırları: `aoi-grid.json` ve `window.decodeCodeView`.
- [x] Ekran görüntüleri.
- [x] Code B dikeyde %60'ın altındaydı: Sude `InsertSort`'u seçti (DEC-87, 15 Aralık), sayfa ve grid güncellendi (17 Aralık).
- [ ] Burcu'ya haber ver: hücre sınırları burada çıktı, DEC-64'te tekrar yapılmasın.
- [ ] Sonra: Interviewer seçim ekranı, kayıt (DEC-44) ve MiroTalk paneline bağlama (DEC-41).

## SRS için cümle

Developer'a kod, Peitek vd. (2022) veri setindeki orijinal görüntüsüyle, oranı korunarak büyütülmüş biçimde ve ekranın ortasında sabit konumda gösterilir; böylece 3×3 AOI grid'i lab verisindeki hücrelerle birebir eşleşir. 1920×1080'lik 15.6" bir ekranda LengthOfLast kodu görüntü alanının %76 × %78'ini kaplar ve bir hücre yaklaşık 8,3° × 4,8° görüş açısına denk gelir.

## Kaynaklar

- Peitek, N., Bergum, A., Rekrut, M., Mucke, J., Nadig, M., Parnin, C., Siegmund, J., & Apel, S. (2022). Correlates of programmer efficacy and their link to experience: A combined EEG and eye-tracking study. *Proceedings of the 30th ACM Joint European Software Engineering Conference and Symposium on the Foundations of Software Engineering (ESEC/FSE '22)*. https://doi.org/10.1145/3540250.3549084. Replikasyon paketi: github.com/brains-on-code/NoviceVsExpert (commit `4e99950`, CC BY-SA 4.0).
