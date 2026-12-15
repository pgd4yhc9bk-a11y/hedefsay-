# Aktivite Küpü (0–3 yaş) – v1

100 mm, tamamen plastik, yapıştırmalı aktivite küpü. Bambu Lab A1 Combo ve P1S Combo
için hazırlandı. Bütün hareketli parçalar **tutsak**: dıştaki her parçanın mili panelden
geçer, içeriden büyük bir tutucuya yapıştırılır. Küp kapandıktan sonra çocuk hiçbir
parçayı söküp ağzına alamaz.

![Ön](gorseller/kup_on.png)

| Yüz | Mekanizma |
|---|---|
| Üst | 3 dişli (sarı/kırmızı/mavi), sarıda çevirme kolu |
| Ön | 2 dalgalı kızak: yıldız ve yuvarlak düğme |
| Sağ | 2 çevirmeli rulo + tırtıllı çevirme düğmesi |
| Arka | Aynı kızakta 2 blok sürgü, ±20° oynayan kol, çevirme düğmesi |
| Sol | Büyük çark; arkasındaki esnek mandal her diş geçişinde **tık** sesi çıkarır |
| Alt | Oyma şekiller (daire, kare, üçgen, altıgen) |

## Parça listesi ve baskı (STL klasörü: `stl/`)

Dosya adındaki `x2`, `x5` gibi ekler o parçadan kaç adet basılacağını gösterir.

| Renk | Parçalar |
|---|---|
| Krem | p01 gövde yarımı **x2**, p02–p07 paneller, p11 pim x3, p12 tutucu x5, p13 kare tutucu x2, p14 düğme tutucu x2, p15 kol tutucu, p24 mandal yıldızı, p27 rulo mili x2, p28 rulo kapağı x4 |
| Sarı | p08 dişli A, p16 yıldız düğme, p23 mandal çarkı |
| Kırmızı | p09 dişli B, p17 yuvarlak düğme, p18 sürgü, p21 düğme, p26 rulo |
| Mavi | p10 dişli C, p19 sürgü, p22 düğme |
| Yeşil | p20 kol, p25 rulo |

Toplam yaklaşık **310 g PLA** (%15 dolgu).

Her parça tek renk. Bu yüzden AMS'te renk değişimi ve atık yok; **her renk için ayrı plaka**
hazırlayın. Önerilen plakalar (256 × 256 tabla):
1. Krem: 2 gövde yarımı + 2 panel
2. Krem: 4 panel
3. Krem: küçük parçalar (pim, tutucu, mil, kapak, mandal yıldızı)
4. Sarı, 5. Kırmızı, 6. Mavi + Yeşil (renkli küçük parçalar)

**Bambu Studio ayarları**
- Filament: Bambu PLA Basic veya PLA Matte (hazır profil). Karbon/cam elyaf katkılı filament **kullanmayın**.
- İşlem profili: `0.20mm Standard`. Destek: **kapalı.** Hiçbir parça destek gerektirmeyecek şekilde tasarlandı.
- Gövde ve paneller: 3 duvar, %15 gyroid. Textured PEI tablası panel yüzlerine güzel bir doku verir.
- Dişli, düğme, sürgü, kol, çark: 4 duvar, %25 dolgu.
- Pim, tutucu, mil: 4 duvar, %40 dolgu. Bu parçalar küçük, yazıcı zaten büyük ölçüde dolu basar.
- Parçalar dosyadaki yönleriyle basılmalı, yön değiştirmeyin:
  - Gövde yarımları dış yüzü tablada.
  - Paneller ön yüzü tablada.
  - Düğmeler ters basılır, sapı yukarı bakar.
- İki yazıcı da olur. Gövde yarımları ve paneller büyük ve düz olduğu için önce P1S'i kullanın, küçük parçaları A1'e verin.

## Montaj

Yapıştırıcı: küçük parçalar için **Japon yapıştırıcısı (CA)**. Gövde dikişi ve panel
flanşları için iki bileşenli epoksi daha dayanıklıdır. Havalandırılan ortamda çalışın.

1. **Önce yapıştırmadan deneyin.** Bütün parçaları kuru takın, her mekanizmanın rahat döndüğünü
   veya kaydığını kontrol edin. Delik sıkıysa 6,5 mm matkap ucunu elle çevirerek açın.
2. **Tutucular:** Parçanın milini öndeki delikten geçirin. Arkadan tutucuyu mile, sonuna kadar
   bastırın. Yapıştırıcıyı **yalnızca tutucunun deliğine** bir damla koyun, panele değmesin.
   Mil boyları 0,4 mm boşluk kalacak şekilde ayarlı: tutucuyu dibine kadar ittiğinizde boşluk kendiliğinden oluşur.
   - Dişliler: pim → dişli → panel → yuvarlak tutucu.
   - Ön kızak: yıldız ve yuvarlak düğme → yuvarlak tutucu (p12).
   - Arka sürgüler: kare saplı sürgü → kare tutucu (p13).
   - Arka kol: kanatlı tutucunun kanadı, panelin arkasındaki **iki durdurucu çubuğun arasına** gelsin.
   - Çevirme düğmeleri: düğme tutucu (p14).
   - Sol çark: altıgen sap → mandal yıldızı. Yıldızı takarken esnek kolu hafifçe kenara itin.
3. **Rulolar (sağ panel):** Ruloyu milin üzerine geçirin. Mili, düz yüzleri panele paralel olacak şekilde panelin
   arkasındaki kanala yerleştirin. Kanal uçlarına birer rulo kapağı yapıştırın.
4. **Gövde:**
   - Alt yarımı açık tarafı yukarı bakacak şekilde masaya koyun.
   - Alt paneli içeriden tabandaki açıklığa oturtun.
   - Ön, arka, sağ ve sol panelleri içeriden yan açıklıklara yerleştirin. Panellerin "yukarısı", oyma şekillerin
     ve kızakların resimdeki duruşuna göre.
   - Üst paneli üst yarıma içeriden oturtup flanşını yapıştırın, kuruyunca üst yarımı ters çevirip pimler
     eşleşecek şekilde alt yarıma indirin.
5. Her şey çalışıyorsa panel flanşlarının çevresini ve iki yarımın birleşme yüzeyini yapıştırın,
   sıkıştırıp **24 saat** kurumaya bırakın.

## Güvenlik notları

- Bu bir ev yapımı oyuncaktır, oyuncak güvenlik testlerinden geçmemiştir. Çocuk **gözetim altında** oynasın.
- Vermeden önce her düğmeyi, dişliyi ve ruloyu **sertçe çekip çevirin**. Gevşeyen yapıştırma
  varsa küpü kullanmayın.
- Dişlilerin birbirine geçtiği yerde parmak sıkışabilir. Dişliler hafif döner ve kuvvet düşüktür, ama
  çok küçük bebeklerde dikkat edin.
- PLA 55 °C civarında yumuşar: bulaşık makinesine koymayın, güneşte arabada bırakmayın.
  Nemli bezle silerek temizleyin. Katman çizgileri kir tutabilir, düzenli silin.

## FreeCAD'de inceleme

`freecad/AktiviteKupu.FCStd` dosyasını FreeCAD 1.0 veya daha yeni bir sürümle açın.

- Model ağacında her yüz ayrı bir **App::Part** (`Yuz_Ust`, `Yuz_On` …) ve içinde o yüzün paneli ile
  mekanizmaları var. Gövde yarımları `Govde` grubunda.
- **Mekanizmalar çalışıyor:** `Ayarlar` tablosunu açın (çift tık), B sütunundaki değerleri değiştirin.
  Model kendiliğinden güncellenmezse Ctrl+R ile yeniden hesaplatın.
  - `aci`: dişliler doğru oranla döner (A 18 diş, B 14, C 16). Çevirme düğmeleri, rulolar ve çark da döner.
  - `kizak` (0–1): ön yüzdeki yıldız ve yuvarlak düğme dalgalı kızakta kayar.
  - `surgu` (0–9): arka yüzdeki iki blok sürgü birbirine doğru kayar.
  - `kol` (−19…+19): arka yüzdeki kol, durdurucular arasında döner.
- Bir parçanın içini görmek için: Görünüm › Kesit düzlemi (Clipping plane) ya da parçayı Boşluk tuşuyla gizleyin.

Bu belgedeki parçalar düz katı (STEP benzeri) olarak geliyor. Ölçüleri değiştirmek için
`src/kup.py` dosyasındaki parametreleri düzenleyip belgeyi yeniden üretin:
`cad run src/freecad_disari.py` ardından FreeCAD'de `freecad/kup_olustur.py` makrosunu çalıştırın.

## Düzenleme

Model parametrik (`src/kup.py`, build123d / text-to-cad). Ölçüler dosyanın başında:
`KUP`, `DUVAR`, `ACIKLIK`, `BOSLUK`, `OYUN`, dişli modülü `MODUL` vb.
`src/baski.py` her parçayı baskı yönünde verir.

```bash
cad run src/kup.py      # montaj
cad run src/baski.py    # baskı parçaları
```
