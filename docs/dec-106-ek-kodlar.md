# DEC-106 — Ek kodlar (Code C/D) ve grupları

Kayıt: 15 Aralık 2026, Sude (agent yardımıyla). DEC-87'nin devamı; amaç paper'da sonucun tek koda bağlı olmadığını göstermek.

## Sonuç

- **Code C: `ArrayAverage`** — 593×310 px, 21 dolu satır. Atlamadan okuyan: 17 experienced / 17 novice. Göz verisi olan: 17 / 16.
- **Code D: `DumpSorting`** — 736×735 px, 44 dolu satır. Atlamadan okuyan: 18 experienced / 16 novice. Göz verisi olan: 18 / 15.
- Göz verisi sayıları (22 Aralık 2026 eklendi): P09'un (novice) göz verisi dosyası yok (DEC-104), C ve D'yi okumuş; `code_participants.csv`'de `has_gaze = no`. Ayrıntı: `docs/dec-87-kod-secimi.md`.
- İkisi de grup başına 8 kişi sınırının çok üstünde ve 3×3 hücresi webcam hatasına yetecek büyüklükte (yarım hücre 2,4°).
- Sıralamada aradaki iki kod elendi:
  - `Palindrome` (18/18): yarım hücre 1,4° (DEC-87'de Code B'den çıkarıldı).
  - `Power` (16/19): görsel 593×185, yarım hücre 1,7° < 2,2°.
- Katılımcı listesi Code A/B ile aynı dosyada: `experiments/dec-87/code_participants.csv` (`code` sütunu C ve D). Biçim DEC-87 ile aynı; DEC-104 converter'ı ve DEC-102 koşucusu kodu bu sütundan alabilir.

## Yöntem

1. Sıralama ve gruplar DEC-87'deki ile aynı (`docs/dec-87-kod-secimi.md`): Peitek vd. (2022), 39 katılımcı, `yearsOfProgramming` medyanı 6 yıl → 19 experienced / 20 novice; kod puanı = min(experienced, novice) atlamadan okuyan.
2. Code A ve B'den sonra sıralamada ilerlenip iki kontrolü geçen ilk iki kod alındı (`pick_codes`, `experiments/dec-87/select_code.py`):
   - **Kişi:** her grupta en az 8 kişi (DEC-106 kuralı).
   - **Hücre:** görsel DEC-83'teki kod paneline sığdırıldığında yarım hücre yüksekliği > 2,2° (L2CS fixation hatası üst sınırı, DEC-84). Panel ve açı ölçüsü DEC-83'ten: 1504×676 CSS px panel, 1536×864 görüntü alanı, HP 15.6"; 1161 px = 3 hücre × 8,3°.
3. Görüntü boyutları PNG başlığından (GitHub `brains-on-code/NoviceVsExpert`, commit `4e99950`, `CodeSnippets/Snippets`); script içinde `IMAGE_SIZES`.
4. Çalıştırma (çıktılar `ranking.csv`, `groups.csv`, `code_participants.csv`):
   ```
   python3 experiments/dec-87/select_code.py <raw_data klasörü> experiments/dec-87
   ```
   Script seçilen kodları kontrollere göre yeniden bulur; `CHOSEN` ile farklıysa uyarı verir. Öz-kontrol: `--test`.

## Ölçümler

| Sıra | Kod | Atlamadı (E/N) | Puan | Görsel (px) | Satır | Yarım hücre | Karar |
|---|---|---|---|---|---|---|---|
| 1 | LengthOfLast | 19/18 | 18 | 747×435 | 27 | 2,4° | Code A |
| 2 | Palindrome | 18/18 | 18 | 791×210 | 13 | 1,4° | elendi (hücre) |
| 3 | InsertSort | 18/17 | 17 | 615×385 | 29 | 2,4° | Code B |
| 4 | **ArrayAverage** | 17/17 | 17 | 593×310 | 21 | 2,4° | **Code C** |
| 5 | Power | 16/19 | 16 | 593×185 | 18 | 1,7° | elendi (hücre) |
| 6 | **DumpSorting** | 18/16 | 16 | 736×735 | 44 | 2,4° | **Code D** |
| 7 | CheckIfLettersOnly | 16/18 | 16 | 791×285 | 20 | 1,9° | (gerek kalmadı; hücre de küçük) |

- Medyan okuma süresi: ArrayAverage 25,3 sn, DumpSorting 56,6 sn (`ranking.csv`).
- DumpSorting kare bir görsel (736×735): panele sığması için 0,92 kat küçülür; hücre ~4,8° × 4,8°, her hücre satırına ~15 kod satırı düşer.

## Sınırlamalar

- Kişi sayısı kontrolü makineye bağlı değil (saf Python, aynı girdi aynı çıktı).
- Hücre kontrolü **makineye bağlı**: açı, DEC-83'teki HP 15.6" ekran ve 60 cm için hesaplandı. Daha küçük ekranda veya uzak oturuşta hücreler küçülür; demo ekranı farklıysa yeniden hesaplanmalı.
- Göz verisi kalitesi bu kodlar için de kontrol edilmedi (DEC-87 ile aynı açık iş: `.fif` olay zamanları ve fixation tespiti; sahibi Mehmet'e soruldu).
- DumpSorting uzun (44 satır): okuma süresi uzun, scanpath daha zengin; ama hücre başına çok satır düştüğü için AOI'ler kaba.

## Todo

- [ ] Code C/D görsellerini DEC-83 kod paneline eklemek (İrem, gerekirse).
- [ ] Göz verisini koda bölme ve fixation tespiti (DEC-87 açık işi; Mehmet'in kararı bekleniyor).

## SRS için cümle

> To check that the result does not depend on a single snippet, we added two more snippets from the same ranking, ArrayAverage (17/17) and DumpSorting (18/16; with eye-tracking data 17/16 and 18/15), skipping snippets whose 3×3 cells would be smaller than twice the webcam gaze error on the Developer's screen (Palindrome and Power).

## Kaynaklar

1. Peitek, N., Bergum, A., Rekrut, M., Mucke, J., Nadig, M., Parnin, C., Siegmund, J., & Apel, S. (2022). Correlates of programmer efficacy and their link to experience: A combined EEG and eye-tracking study. In *Proceedings of the 30th ACM Joint European Software Engineering Conference and Symposium on the Foundations of Software Engineering (ESEC/FSE '22)* (pp. 120–131). ACM. https://doi.org/10.1145/3540250.3549084
2. Peitek, N., et al. (2022). *NoviceVsExpert* [Replication package]. GitHub. https://github.com/brains-on-code/NoviceVsExpert (commit 4e99950, 2 Mar 2026). CC BY-SA 4.0
3. Peitek, N., et al. (2022). *Raw data* [Data set]. OSF. https://osf.io/4hjbd (indirme: 7 Aralık 2026)
