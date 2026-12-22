# DEC-91 — SRS ve SDD'nin final rapor şablonuna taşınması

Tarih: 22 Aralık 2026. Teslim: 29 Aralık 2026 22:59.

## Sonuç

- SRS ve SDD, ODTÜClass'taki final rapor şablonuna taşındı: 42 sayfa, 22 tablo, 16 şekil. Bütün şablon başlıkları var ve sırası şablonla aynı.
- Rapor henüz teslime hazır değil. Eksik 6 yer Word dosyasında sarı ile işaretli (bkz. Todo).
- AOI kararı: **3×3 grid**. SRS'teki "code blocks" bir denemeydi. 1.1–1.2, 1.5, 2.x, 3, 5 ve 6 buna göre yazıldı. 1.4 Related Work hâlâ "code blocks" diyor.
- Word dosyası depoda değil: `local/dec-91/CNG491-FinalReport-DECODE.docx` (Mehmet'in Mac'i).

## Yöntem

- Kaynaklar: Google Docs'tan indirilen teslim edilmiş SRS (27 Ekim) ve SDD (27 Kasım), `docs/final/*.md` ve final rapor şablonu.
- Araçlar: python-docx, docxcompose, LibreOffice (PDF kontrolü). Tablo ve şekil numaraları, metin içi atıflar ve içindekiler otomatik yenilendi.
- PDF'in bütün sayfaları gözle kontrol edildi. Dosya Microsoft Word'de açılıp denenmedi.

Şablona göre yerleşim:

| Bölüm | Kaynak |
|---|---|
| 1.1, 1.2 | `docs/final/1-introduction.md` (yeni) |
| 1.4 | SRS 1.3, metin değişmedi |
| 1.5 | SRS 1.4; 1.5.3 SDD 1.2'den, metin değişmedi |
| 2 | SRS 2 |
| 3 | `docs/final/3-software-estimation.md` (yeni; sayılar `docs/srs/estimation.py` çıktısı) |
| 4 | SDD 3 |
| 5 | `docs/final/schedule.md`, `gantt.svg` (DEC-97) |
| 6 | `docs/final/conclusion.md` (DEC-99) |
| 7, 8 | SRS ve SDD kaynakları, SRS kısaltmaları, SDD sözlüğü |

Rapordan çıkanlar: Sprint 1 ve Sprint 2 özetleri, SRS "Definitions" tablosu (SDD sözlüğü yerine geçti), Google Docs linkleri. Şablonda yerleri yok.

Uygulanan düzeltmeler:

- Aktör adları 1.5 ve 2.x'te "Developer" ve "Interviewer" oldu. Diyagramlarda ve veri tabanı varlıklarında "Candidate" kaldı; rapor bunu açıklıyor.
- F5, F6, PR-01, dış arayüzler ve Run Analysis Session adımları 3×3 grid'e göre yazıldı.
- MiroTalk SFU'nun neden seçildiği 1.5.1'e eklendi (4 Kasım toplantısı; kaynak DEC-16, DEC-44).
- Tahmin bölümü COCOMO II yerine Function Point + Basic COCOMO + Jones kullanıyor (DEC-61).
- Limitations ve Assumptions güncel: L2CS-Net seçildi, veri seti Peitek vd. (2022), MiroTalk 2.8.68'e (`363cbe2`) sabit.
- UI-3 ekranında blok kutuları yerine 3×3 grid var (`docs/srs/ui/`). Component Diagram metni ve UI-3, videonun kayıt sürerken 4 saniyelik parçalarla yüklendiğini söylüyor (DEC-82).

## Ölçümler

Yeni ölçüm yok. Rapordaki sayılar DEC-39, DEC-45, DEC-62, DEC-84, DEC-101, DEC-103, DEC-108, DEC-109 ve DEC-115 dosyalarından geliyor.

## Sınırlamalar

- İçindekiler sayfa numaraları LibreOffice'ten alındı. Word'de son düzenlemeden sonra içindekiler güncellenmeli (Ctrl+A, F9).
- Corbel yazı tipi dosyaya gömülü.
- 4. bölümün metni ve diyagramları SDD'deki gibi; Sequence Diagram 1 videonun sonda tek seferde yüklendiğini söylüyor, prototip kayıt sırasında 4 saniyelik parçalar yüklüyor (DEC-82).

## Todo

- [ ] 1.3 Constraints ve 1.5.3 ek paydaşlar (İrem, DEC-92)
- [ ] 1.4 veri seti seçimi ve 3×3 grid; "code blocks" ve "candidate" düzeltmesi (Sude, DEC-93, DEC-100)
- [ ] 2.6 Software system attributes (Sude, DEC-94)
- [ ] Context-level ve level-1 DFD (Sude, DEC-95)
- [ ] Kaynak, kısaltma ve sözlük son kontrolü: COCOMO II kısaltmaları çıkacak, Function Point kısaltmaları girecek (Sude, DEC-98)
- [ ] 4. bölüm diyagramları ve gerekçeleri (İrem, DEC-96)
- [ ] Son birleştirme, Word'de kontrol ve ODTÜClass yüklemesi (Mehmet)

## SRS için cümle

> Gaze is mapped to the cells of a 3×3 grid, not to lines. A cell can contain parts of more than one code block, so the result does not say which statement was read.
