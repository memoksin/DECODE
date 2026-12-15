# DEC-64: Kod görselini 3×3 AOI grid'e bölme

Durum: **bitti** (15 Aralık 2026). Projede kullanılan hücre tablosu DEC-83'teki `experiments/dec-83/aoi-grid.json` dosyasıdır.

## Sonuç

- `experiments/dec-64/grid.py` bir kod görselini 3×3 eşit hücreye böler. Hücreler satır satır `A B C / D E F / G H I`.
- Çıktı: hücre koordinat tablosu (`<görsel>_grid.csv`: `cell, x1, y1, x2, y2`) ve grid çizilmiş görsel (`<görsel>_grid.png`).
- Tek girdi görselin piksel boyutu. Grid görsel pikselindedir, ekran pikselinde değil: fixation koordinatları önce görsele çevrilmelidir.
- DEC-83 aynı tanımla hücre tablosunu ve grid çizilmiş görselleri üretti (`experiments/dec-83/`). İki görselde (LengthOfLast, Palindrome) `grid.py` sonucu bu tabloyla birebir aynı.
- DEC-104 converter'ı (`experiments/dec-104/convert.py`) fixation → AOI dönüşümünde aynı hücre tanımını kullanır.

## Yöntem

1. Görsel Pillow ile açılır, boyutu (genişlik × yükseklik) alınır.
2. Her eksende kenarlar `round(i × boyut / 3)`, i = 0..3. Hücreler bu kenarlardan oluşur.
3. `x1, y1` dahil, `x2, y2` hariç: hücreler görseli boşluksuz ve örtüşmesiz kaplar. Hücre boyları en fazla 1 px farklıdır.
4. Tablo CSV'ye yazılır; hücre sınırları ve harfleri görselin bir kopyasına kırmızı çizilir.

Çalıştırma:

```
python experiments/dec-64/grid.py <kod_gorseli.png> [--out <klasör>]
python experiments/dec-64/grid.py --test
```

## Ölçümler

- Self-test (`--test`): 99×99, 100×101, 1280×720, 7×5 boyutlarında 9 hücrenin görseli tam kapladığı, komşu hücrelerin kenar paylaştığı kontrol edildi; 100×60 px için CSV çıktısı denendi. Self-test Pillow istemez; PNG çizimi self-test dışında, gerçek görsellerle çalıştırıldı. Sonuç: geçti.
- Gerçek görseller (15 Aralık 2026, Burcu Baran'ın isteğiyle agent çalıştırdı): `experiments/dec-83/code/` altındaki iki görselin 9'ar hücresi `aoi-grid.json` ile karşılaştırıldı.

| Görsel | Boyut (px) | Hücre boyu (px) | `aoi-grid.json` ile |
|---|---|---|---|
| LengthOfLast.png | 747×435 | 249×145 | aynı |
| Palindrome.png | 791×210 | 263–264×70 | aynı |

- Script kaydı: 8 Aralık 2026, Burcu Baran. Çalışma süresi: kaydedilmedi.
- Donanım/yazılım: Dell G15 5510, Intel Core i7-10870H, Windows 11 Home (10.0.26300), Python 3.14.0, Pillow 12.1.1. Lint/format: Ruff 0.17.6.

## Sınırlamalar

- Makineye bağlı değil: yalnızca görsel boyutundan hesaplanır, rastgelelik yok; aynı görsel her makinede aynı tabloyu verir. Böyle olması da gerekir.
- Grid kodun içeriğine bakmaz: bir satır ya da blok iki hücreye bölünebilir. 3×3 seçimi 19 Kasım toplantısında hocaların kararı (blok AOI yerine).
- Görselde kod dışı boşluk (kenar boşluğu) varsa hücreler de onu içerir; kırpma yapılmıyor.
- Fixation koordinatları ekran pikselindeyse görsele çevrilmeden kullanılamaz.
- Code B 15 Aralık'ta Palindrome yerine InsertSort oldu (DEC-87). InsertSort hücreleri burada ölçülmedi.

## Todo

- [ ] `aoi-grid.json` içinde Palindrome yerine InsertSort (DEC-83 dosyası; Sude İrem'e bildirdi).
- [ ] Görselin kenar boşluğu kırpılmalı mı, karar.

## SRS için cümle

> Each code image is divided into a 3×3 grid of equal areas of interest (AOIs), labelled A–I row by row; a fixation is assigned to the cell that contains its image coordinates.

## Kaynaklar

1. Python Software Foundation. (2025). *Python* (Version 3.14.0) [Computer software]. https://www.python.org
2. Clark, J. A., & contributors. (n.d.). *Pillow* (Version 12.1.1) [Computer software]. https://python-pillow.org
