# DEC-94 — Final rapor 2.6: Software system attributes

Kayıt: 24 Aralık 2026, Sude (agent yardımıyla).

## Sonuç

- Rapor metni: `docs/final/2-6-software-system-attributes.md`. 5 nitelik, 19 gereksinim; her birinin gerekçesi ve prototipteki durumu var.
- Durum (28 Aralık 2026, `main` `2d166d8`): 9 karşılanıyor, 8 kısmen, 2 test edilmedi (AV-01, SE-03).
- **28 Aralık değişiklikleri (İrem'in DEC-94 notu, kodla doğrulandı):** RE-02, RE-05 ve SE-02 artık karşılanıyor; AV-04 kısmen, çünkü sessiz ağ kopmasında kayıt sunucu fark edene kadar sürüyor (`docs/dec-86-uzaktan-baglanti.md`). SE-04 ve MA-01 kanıtları da yenilendi.
- **26 Aralık değişiklikleri (DEMO-25 S1, DEC-54 kararları):**
  - RE-01 tersine döndü: bağlantı kopunca parçalar saklanmaz, silinir. Sistem böyle çalışıyor; eski metin gizlilikle de çelişiyordu.
  - SE-02'ye 90 dakika sınırı ve ekip kaydı istisnası, RE-02'ye gizlenen sekme ve yüz oranı eklendi. RE-05 (kısa okuma) ve AV-04 (Interviewer çıkarsa) yeni.
  - RE-03'ün eski gerekçesi yanlıştı: 7.790 ile 7.799 fixation farkı bilgisayardan değil, I-DT'nin 100 ms kuralının değişmesinden geliyor (Burcu, Mehmet doğruladı; DEC-54).

## Yöntem

- Biçim SRS 2.4 ile aynı: kimlik, gereksinim, gerekçe.
- Dayanaklar: RE-01 DEC-82; RE-02 DEC-69, SDD activity 1; RE-03 DEC-108/109 ve `docs/final/conclusion.md`; RE-04 DEC-95; AV-03 ve PO-02 DEC-62; SE-01 DEC-90, DEC-116; SE-02 SDD S8, DEC-41, DEC-82, DEC-88, `experiments/dec-88/retention-check.js`; RE-05 DEC-70 (kırpma ölçümü); AV-03 süresi DEC-115 (gaze-nc, 377–381 sn/dk); MA-01 git geçmişi (`2547b2b`); MA-02 DEC-39, 66, 68, 84; MA-03 `tools/check.py`; PO-01 DEC-39, 41, 116; PO-03 DEC-66, 83, 84.
- **Bu metinle önerilen, ekipte daha önce kararlaştırılmamış değerler:** AV-01 %95, RE-04 e-postayı en az 3 kez deneme, SE-02 kaydın sessiz olması, PO-01 telefonun desteklenmemesi.

## Ölçümler

- `app/mirotalk` farkı, testler hariç: 5 dosya, +210/−21 satır; testler ayrıca 6 dosya, +793 satır (`git diff --shortstat f8963da HEAD`, 28 Aralık 2026).
- `app/mirotalk/tests/test-Decode*.js`: 55/55 geçti (28 Aralık 2026, agent, bulut ortamı, Linux, Node.js 22.24.0). Video saklama durumları: `docs/dec-88-kayit-protokolu.md`.

## Sınırlamalar

- Durum tablosu belgelere ve koda dayanır; kabul testi (DEC-89) henüz yapılmadı.
- RE-02'nin eşiği belli değil (DEC-69'daki 2,0° yer tutucu).
- Makineye bağlı olanlar: AV-03 ve PO-02 süreleri.

## Todo

- [ ] Önerilen dört değer için ekip onayı.
- [x] Rapor teslim edilmeden önce durum tablosunu yeniden kontrol et (28 Aralık 2026).

## SRS için cümle

> DECODE is a proof of concept on one server: the interview must always continue, and data that is not needed for the result is deleted.

## Kaynaklar

- Rescorla, E. (2021). *WebRTC security architecture* (RFC 8827). Internet Engineering Task Force. https://doi.org/10.17487/RFC8827 (künye Crossref'ten; tam metin okunmadı)
