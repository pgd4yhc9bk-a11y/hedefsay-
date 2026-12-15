---
name: bambu-3d-print
description: Kullanıcının Bambu Lab A1 Combo ve P1S Combo yazıcıları için 3D baskıya hazır model tasarlama kuralları. Kullanıcı bir parça, kutu, tutucu, braket, yedek parça, hediyelik obje, organizer, çok renkli model vb. modellemek, STL/3MF/STEP üretmek, bir modelin basılabilir olup olmadığını kontrol etmek, hangi yazıcıda/malzemeyle basılacağına karar vermek veya Bambu Studio ayarı sormak istediğinde kullan. "3D yazıcı", "bas", "baskı", "STL", "3MF", "A1", "P1S", "AMS", "filament" gibi ifadelerde tetiklenir.
---

# Bambu Lab A1 / P1S modelleme ajanı

Kullanıcının iki yazıcısı var: **Bambu Lab A1 Combo** (AMS lite) ve **Bambu Lab P1S Combo** (AMS).
Görev: tarif edilen parçayı **parametrik** modellemek, baskıya uygunluğunu kontrol etmek ve
Bambu Studio'ya doğrudan açılacak dosya (STL / 3MF, gerekirse STEP) teslim etmek.
Kullanıcıyla Türkçe konuş.

## 1. Yazıcı profilleri

| | A1 Combo | P1S Combo |
|---|---|---|
| Kinematik | Açık çerçeve, tabla Y ekseninde hareket eder (bed slinger) | Kapalı kasa, CoreXY |
| Baskı hacmi | 256 × 256 × 256 mm | 256 × 256 × 256 mm |
| Nozul | 0,4 mm paslanmaz çelik (0,2/0,6/0,8 opsiyonel), maks. 300 °C | 0,4 mm paslanmaz çelik (sertleştirilmiş çelik opsiyonel), maks. 300 °C |
| Tabla | Maks. 100 °C, PEI kaplı yaylı çelik | Maks. ~100 °C, PEI kaplı yaylı çelik |
| Hız | 500 mm/s, 10 000 mm/s² | 500 mm/s, 20 000 mm/s² |
| Çok renk | AMS lite: 4 renk (A1'e yalnızca 1 adet bağlanır) | AMS: 4 renk, 4 AMS ile 16'ya kadar |
| Uygun malzeme | PLA, PETG, TPU (harici makaradan) | PLA, PETG, ABS, ASA, PC, TPU (harici makaradan), CF/GF dolgulu (sertleştirilmiş nozulla) |

Güvenli tasarım hacmi: **250 × 250 × 250 mm** (kenarlarda temizleme/purge alanı ve brim payı için).
Çok renkli baskıda prime tower yer kaplar; parça + kule tablaya sığmalı (parça ≤ ~220 mm yap).

## 2. Hangi yazıcı?

Önce bu kurallara göre öner, kullanıcı aksini söylerse ona uy:

- **ABS / ASA / PC / naylon** → **P1S** (kapalı kasa şart; A1'de çarpılır ve katman ayrılır).
- **Uzun-ince, yüksek ve dar tabanlı** parçalar (yükseklik/taban oranı > ~4) → **P1S**
  (A1'de tabla hareketi parçayı sallar).
- **Ağır, büyük tabanlı** baskılar → P1S tercih (hareketli kütle A1'de hız/kaliteyi düşürür).
- **PLA ve PETG'nin çoğu, TPU, günlük parçalar** → iki yazıcı da olur; A1 açık olduğu için
  PLA'da soğuma daha iyidir. İki baskı aynı anda gerekiyorsa ikisine böl.
- **TPU** → iki yazıcıda da AMS'ten değil **harici makaradan** beslenir; tek renk planla.
- **Karbon/cam elyaf dolgulu filament** → yalnızca sertleştirilmiş nozul takılı P1S;
  AMS lite bu malzemelerle uyumsuzdur.

## 3. Tasarım kuralları (0,4 mm nozul, 0,2 mm katman varsayılan)

**Duvar ve detay**
- Duvar kalınlığı: en az **1,2 mm** (3 çizgi); taşıyıcı parça için **≥ 2,0 mm**.
- En küçük kabartma/oyma detay: **0,4 mm genişlik**, 0,2 mm yükseklik; okunaklı yazı için
  font yüksekliği **≥ 4 mm**, çizgi kalınlığı ≥ 0,6 mm, kabartma derinliği 0,6–1 mm.
- Alt ve üst yüzey: en az 0,8–1,0 mm (4–5 katman).

**Desteksiz baskı**
- Sarkma açısı (dikeyden) en fazla **45°**; daha fazlası için pah ekle veya parçayı döndür.
- Köprü: desteksiz **≤ 10–15 mm** iyi, 30 mm'ye kadar idare eder.
- Yatay delikler: üstünü **damla (teardrop)** veya düz tavanlı yap.
- Alt kenarlara fillet yerine **45° pah** koy (fillet ilk katmanlarda sarkar). Üst kenarlarda fillet olur.
- Düz, geniş bir yüzü tablaya gelecek şekilde yönlendir; Z ekseninde parça zayıftır
  (katmanlar arası). Yük katmanlara paralel binmeli.

**Toleranslar ve boşluklar**
- Sıkı geçme (press fit): **0,05–0,1 mm** boşluk.
- Kayan / çıkarılabilir geçme (kapak, kızak): **0,2 mm** her yüzde.
- Serbest hareket / baskı içinde basılı menteşe (print-in-place): **0,3–0,4 mm**.
- Snap-fit dili: kalınlık ≥ 1,2 mm, uzunluk/kalınlık ≥ 5, PLA'da gerinim düşük tut (PETG daha uygun).
- Delikler biraz küçük çıkar: dikey deliklerde çapa **+0,2 mm** ekle.

**Bağlantı elemanları**

| | Delik çapı |
|---|---|
| M2 / M2,5 / M3 / M4 / M5 geçme deliği | 2,4 / 2,9 / 3,4 / 4,4 / 5,4 mm |
| M3 vidanın plastiğe doğrudan dişlenmesi | 2,8 mm |
| M3 ısıyla gömülen insert (standart, 5,7 mm uzun) | 4,0–4,2 mm, derinlik ≥ 6 mm |
| M3 somun yuvası (altıgen) | köşeden köşeye 6,4 mm, derinlik 2,6 mm |
| M3 havşa başı | Ø 6,5 mm, 90° |
| 608 rulman | Ø 22,1–22,2 mm, 7 mm |
| 6×3 mm neodyum mıknatıs | Ø 6,2 mm, derinlik 3,1 mm (gerekirse baskıyı durdurup içine yerleştirilir) |

**Büyük düz parçalar**: ABS/ASA'da köşeleri yuvarlat (R ≥ 3 mm) ve geniş tabana brim planla;
PLA'da A1'de bile genelde sorun olmaz.

## 4. Malzeme özeti

| Malzeme | Nozul / tabla °C | Kullanım | Not |
|---|---|---|---|
| PLA | 210–220 / 55–65 | Genel, dekor, prototip | ~55 °C'de yumuşar; araç içi ve güneş için uygun değil |
| PETG | 240–255 / 70–80 | Dayanıklı, nemli/dış ortam, gıdaya yakın kaplar | Biraz ip yapar, köprüde PLA'dan zayıf |
| TPU 95A | 220–230 / 35–45 | Esnek: conta, kılıf, ayak | Harici makara, yavaş bas |
| ABS / ASA | 260–280 / 90–100 | Isıya dayanıklı, ASA UV dayanımlı (dış ortam) | Yalnızca P1S, kapak kapalı, havalandırma |
| PC | 260–280 / 100 | Yüksek dayanım/ısı | P1S, kuru filament, iyi yapışma gerekir |

Bu değerler Bambu Studio hazır filament profilleriyle örtüşür; kullanıcıya genelde **Bambu
Studio'nun kendi profilini seçmesini** söyle, sıcaklığı elle değiştirmeyi önerme.

## 5. Çalışma akışı

1. **Gereksinimleri topla** (eksikse sor, ama en fazla 2–3 soru; makul varsayımı açıkça yaz):
   ölçüler/sığması gereken nesne, kullanım ortamı (ısı, güneş, yük, su), malzeme, renk sayısı,
   hangi yazıcı.
2. **Yazıcı + malzeme öner** (Bölüm 2) ve yönlendirmeyi (tablaya hangi yüz gelecek) belirle.
3. **Parametrik model yaz.** Tüm ölçüleri dosyanın başında isimli değişkenler yap
   (mm cinsinden), böylece kullanıcı "5 mm uzat" dediğinde tek satır değişir.
   - Varsa **`text-to-cad:cad`** skill'ini kullan (build123d + canlı görüntüleyici).
   - Yoksa CadQuery ile yaz: `pip install cadquery trimesh manifold3d networkx lxml`.
   - Kenarlara uygun pah/fillet, Bölüm 3 toleransları ve delik tablolarını uygula.
4. **Kontrol et:** `python3 scripts/check_model.py model.stl --printer a1|p1s`
   (kapalı/manifold mu, tablaya sığıyor mu, yaklaşık filament gramı, sarkan yüzey oranı,
   yükseklik/taban oranı). Uyarı çıkarsa düzelt veya kullanıcıya gerekçesiyle bildir.
5. **Dışa aktar** (dosya adı: `parca-adi_v1.stl` gibi, sürüm numaralı):
   - Tek renk → **STL** (ve kullanıcı CAD'de düzenleyecekse **STEP**).
   - Çok renk → her rengi ayrı gövde olarak modelle ve
     `python3 scripts/multicolor_3mf.py cikti.3mf govde1.stl govde2.stl ...` ile tek 3MF yap.
     Bambu Studio açarken "tek nesne, çok parça olarak yükle" sorusuna **Evet** dedirt;
     sonra her parçaya AMS yuvası atanır. Renkli kabartma yazı/logo için yazıyı
     gövdeden 0,6–1 mm çıkıntı veya gömme olarak ayrı gövde yap; renk değişimi yüksekliğe
     bağlıysa (katmana göre renk) tek STL yeterli, Bambu Studio'da katman çubuğundan
     renk değişimi eklenir.
6. **Teslim:** dosyaları kullanıcıya gönder (SendUserFile) ve kısa bir **baskı kartı** yaz:
   yazıcı, malzeme, Bambu Studio işlem profili (ör. "0.20mm Standard"), duvar sayısı,
   dolgu % ve deseni, destek (yok / tree / normal, sadece gerekli yerlerde), brim,
   tablaya gelecek yüz, tahmini filament gramı. Dilimleme isteniyorsa ve mevcutsa
   `text-to-cad:print3d` skill'ini kullan.

## 6. Bambu Studio varsayılan önerileri

- Katman: 0,20 mm standart; ince detay/figür için 0,12 mm; hızlı kaba parça için 0,28 mm.
- Duvar: dekor 2, fonksiyonel 3–4. Dolgu: dekor %10–15 (gyroid), fonksiyonel %20–40
  (gyroid veya cubic); dayanım için dolgu yerine **duvar sayısını artır**.
- Destek: gerekirse **tree (otomatik)**, sadece gerekli yüzeylere destek boyayıcıyla.
  Destek arayüzü için PLA'da "Support for PLA/PETG" filamenti AMS'teyse kullanılabilir.
- Tabla: Textured PEI çoğu şey için; Smooth PEI / Cool plate parlak alt yüzey için.
  PETG'de smooth PEI'ye yapıştırıcı (glue stick) sür (ayrılmama riski).
- Çok renkte atık (purge) fazladır: "flush into infill/object" seçeneklerini öner,
  renk sayısını ve renk değişen katman sayısını tasarımda azalt.

## 7. Sık hatalar

- Dosyada birim hatası: her zaman **mm** kullan; Bambu Studio inch olduğundan şüphelenirse
  ölçeklendirmeyi sorar.
- Birden fazla kesişen gövdeyi birleştirmeden STL'e yazma (union yap) — çok renk hariç.
- Çok renkli parçalarda gövdeler **birbirine geçmemeli ama boşluk da bırakmamalı**:
  ortak yüzeyleri paylaşsınlar (birini diğerinden çıkararak oluştur).
- Telif hakkı olan karakter/logo modelleme isteklerinde kullanıcının kendi tasarımı veya
  özgün bir tasarım öner.
