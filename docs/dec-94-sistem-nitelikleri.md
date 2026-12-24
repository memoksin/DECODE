# DEC-94 — Final rapor 2.6: Software system attributes

Kayıt: 24 Aralık 2026, Sude (agent yardımıyla).

## Sonuç

- Rapor metni: `docs/final/2-6-software-system-attributes.md`. 5 nitelik, 17 gereksinim; her birinin gerekçesi ve prototipteki durumu var.
- Durum: 6 karşılanıyor, 5 kısmen, 2 karşılanmıyor (RE-03, SE-02), 2 yapılmadı (RE-04, SE-04), 2 test edilmedi (AV-01, SE-03).

## Yöntem

- Biçim SRS 2.4 ile aynı: kimlik, gereksinim, gerekçe.
- Dayanaklar: RE-01 DEC-82; RE-02 DEC-69, SDD activity 1; RE-03 DEC-108/109 ve `docs/final/conclusion.md`; RE-04 DEC-95; AV-03 ve PO-02 DEC-62; SE-01 DEC-90, DEC-116; SE-02 SDD S8, DEC-41, DEC-82; MA-01 git geçmişi (`2547b2b`); MA-02 DEC-39, 66, 68, 84; MA-03 `tools/check.py`; PO-01 DEC-39, 41, 116; PO-03 DEC-66, 83, 84.
- **Bu metinle önerilen, ekipte daha önce kararlaştırılmamış değerler:** AV-01 %95, RE-04 e-postayı en az 3 kez deneme, SE-02 kaydın sessiz olması, PO-01 telefonun desteklenmemesi.

## Ölçümler

Yeni ölçüm yok. `app/mirotalk` farkı: 1 dosya, +12/−4 satır (`git diff --stat f8963da HEAD`, 24 Aralık 2026).

## Sınırlamalar

- Durum tablosu belgelere ve koda dayanır; kabul testi (DEC-89) henüz yapılmadı.
- RE-02'nin eşiği belli değil (DEC-69'daki 2,0° yer tutucu).
- Makineye bağlı olanlar: AV-03 ve PO-02 süreleri.

## Todo

- [ ] Önerilen dört değer için ekip onayı.
- [ ] Rapor teslim edilmeden önce durum tablosunu yeniden kontrol et.

## SRS için cümle

> DECODE is a proof of concept on one server: the interview must always continue, and data that is not needed for the result is deleted.

## Kaynaklar

- Rescorla, E. (2021). *WebRTC security architecture* (RFC 8827). Internet Engineering Task Force. https://doi.org/10.17487/RFC8827 (künye Crossref'ten; tam metin okunmadı)
