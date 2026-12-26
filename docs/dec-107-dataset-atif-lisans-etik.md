# DEC-107 — Dataset atıf, lisans ve etik notu

Kayıt: 20 Aralık 2026, Sude (agent yardımıyla); 21 Aralık düzeltme: atıfta doğrulanmamış konferans adı kaldırıldı, kişisel veri satırı eklendi; 22 Aralık: makale künyesinin tam konferans adı ve sayfaları eklendi (Mehmet Crossref'te doğruladı, DEC-93 yorumu). Paper ve final rapor için. Hukuki görüş değildir; lisans metinlerinin okunmasına dayanır.

## Sonuç

- **Veri (OSF `4hjbd`, ham göz/EEG + anketler): CC BY 4.0.** Yayında kullanmaya, türetmeye ve türetilmiş dosyaları paylaşmaya izin verir; koşul: atıf, lisansa bağlantı, değişikliğin belirtilmesi.
- **Replication package (GitHub `brains-on-code/NoviceVsExpert`: kod, snippet görselleri, Java kaynakları): CC BY-SA 4.0.** Kullanım serbest; bu dosyalardan türetilip paylaşılan her şey (ör. snippet görselleri, `experiments/dec-83/code/`) aynı lisansla ve atıfla paylaşılmalı.
- **Burcu'nun sorusu (DEC-104):** Dataset'ten türetilen fixation listeleri ve STA girdi dosyaları (koordinat, AOI dizisi, süre; anonim katılımcı numarası) CC BY 4.0'a göre repoya konabilir. Dosyanın yanına atıf + "Peitek et al. (2022) ham verisinden türetildi, fixation algoritması: …" notu yazılmalı. Ham `experiment_data.csv`, `.fif` ve anket dosyaları (yaş, cinsiyet) repoya girmez (AGENTS.md: kayıtlar yerelde; ayrıca gerek yok).
- **Kişisel veri:** CC lisansı telif içindir, gizliliği kapsamaz. Türetilmiş dosyalarda yalnız anonim katılımcı numarası, koordinat, AOI ve süre olmalı; anket alanları (yaş, cinsiyet, deneyim yılı dışında kişisel bilgi) ve yüz/ham göz verisi olmamalı. `groups.csv`'deki programlama yılı kişiyi tanımlamaz ama gerekmedikçe türetilmiş dosyalara eklenmemeli.
- **Etik (dataset):** Makalenin 3.5 Participants bölümünde (Sude, 21 Aralık, arXiv 2303.07071 sayfa görüntüsü) **katılımcı onayı veya etik kurul onayı cümlesi yok.** Yazan: katılımcılar Saarland Üniversitesi e-posta listeleri ve duyuru panolarından, kişi başı 10 € ödeme, 39 davet → 38 tamamladı → 37 analizde. Makalenin başka bölümünde olabilir; bulunana kadar raporda "etik onay alındı" yazılmaz, yalnız "public, anonymized dataset" denir.
- **Etik (bizim demo kayıtları, DEC-88):** Uygulama içi onay metni SRS UI-1'deki metin; DEC-90 onay penceresi (`experiments/dec-90/consent.html`) onay olmadan kamerayı açmıyor. Demo için ayrıca yazılı bir katılımcı onay metni DEC-88'de hazırlanacak.

## Atıf (APA)

1. Makale: Peitek, N., Bergum, A., Rekrut, M., Mucke, J., Nadig, M., Parnin, C., Siegmund, J., & Apel, S. (2022). Correlates of programmer efficacy and their link to experience: A combined EEG and eye-tracking study. In *Proceedings of the 30th ACM Joint European Software Engineering Conference and Symposium on the Foundations of Software Engineering (ESEC/FSE '22)* (pp. 120–131). ACM. https://doi.org/10.1145/3540250.3549084 (tam ad ve sayfalar: Mehmet, Crossref, 22 Aralık 2026)
2. Veri: Peitek, N., Bergum, A., Mucke, J., Nadig, M., Rekrut, M., Parnin, C., Siegmund, J., & Apel, S. (2023). *Correlates of programmer efficacy and their link to experience* [Data set]. OSF. https://doi.org/10.17605/OSF.IO/4HJBD
3. Replication package: Peitek, N., Bergum, A., Rekrut, M., Mucke, J., Nadig, M., Parnin, C., Siegmund, J., & Apel, S. (2022). *NoviceVsExpert* (Version 1.0.0) [Computer software]. GitHub. https://github.com/brains-on-code/NoviceVsExpert

- Yazarların istediği atıf: `CITATION.cff` (GitHub) "If you use our data or replication package, please cite it as below" → makale (1).
- Paper için önerilen kısa cümle: *"We use the public eye-tracking data of Peitek et al. (2022) [1, 2] (CC BY 4.0) and their code snippets [3] (CC BY-SA 4.0)."*

## Yöntem

- OSF lisansı ve sürüm: OSF API `api.osf.io/v2/nodes/4hjbd/` (20 Aralık 2026): lisans "CC-By Attribution 4.0 International", proje oluşturma 4 Mayıs 2022, son değişiklik 23 Mart 2023, DOI `10.17605/OSF.IO/4HJBD`. APA atfı OSF'in kendi atıf servisinden (`/citation/apa/`).
- GitHub lisansı: depo `README.md` "License" bölümü ve `LICENSE` dosyası (commit `4e99950`, 2 Mart 2026): CC BY-SA 4.0. `CITATION.cff`: sürüm 1.0.0, yayın 1 Ekim 2022.
- İndirme tarihleri: küçük dosyalar (anketler, PsychoPy kayıtları) 7 Aralık 2026 (Sude, DEC-87); göz verisi DEC-104'te Burcu tarafından (tarih `docs/dec-104-converter.md`).
- Bizim onay metni: SRS UI-1 (`docs/srs/srs-1.4.1.2-taslak.md`), uygulaması DEC-90 (`docs/dec-90-consent-dialog.md`).

## Ölçümler

Ölçüm yok (kaynak ve lisans kontrolü).

## Sınırlamalar

- Makinelerden bağımsız; lisanslar ve sürümler kontrol tarihindeki durumdur (OSF ve GitHub sonradan değişebilir).
- Makale atfının tam konferans adı ve sayfaları Crossref'ten (Mehmet, 22 Aralık); ACM DL sayfası bu ortamdan açılamadı.
- Etik/onay cümlesi Participants bölümünde yok; makalenin geri kalanı taranmadı.
- OSF API'deki telif sahibi alanı boş (`copyright_holders: [""]`, yıl 2022); atıf yazarlar üzerinden yapılır.
- Hukuki değerlendirme değildir; şüphede danışmana sorulmalı.

## Todo

- [x] Participants bölümü okundu (21 Aralık): onay/etik kurul cümlesi yok.
- [ ] Makalenin geri kalanında (Threats to Validity, Acknowledgments) onay/etik kurul cümlesi var mı?
- [x] Makale atfının tam konferans adı ve sayfa numaraları (Crossref, Mehmet, 22 Aralık): s. 120–131.
- [x] DEC-88: demo kayıtları için yazılı katılımcı onay metni (`docs/dec-88-kayit-protokolu.md`, 24 Aralık).
- [ ] Türetilmiş dosyalar repoya girerse (DEC-104) yanına atıf + lisans notu (`README.md`) ekle.

## SRS için cümle

> We use the public eye-tracking data of Peitek et al. (2022), released on OSF under CC BY 4.0, and their code snippets, released under CC BY-SA 4.0; derived fixation and AOI files are shared with attribution, and no raw gaze or questionnaire data is redistributed.
