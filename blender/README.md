# Hurda Arena: 3B modeller (Blender)

Bütün modeller `modeller_olustur.py` betiğiyle Blender içinde üretilir. Betiği değiştirip yeniden çalıştırınca `.blend`, `.glb` ve önizlemeler baştan oluşur.

```
blender -b -P blender/modeller_olustur.py               # .blend + glb + araclar.json (birkaç saniye)
blender -b -P blender/modeller_olustur.py -- --render   # ayrıca onizleme/*.png (Cycles, ~10 dakika)
```

Blender 5.2 ile üretildi. 4.2 ve üstünde de çalışması beklenir.

## Araçlar

Her araç 17–21 bin üçgen.

| Araç | Tip | No | Kendine özgü parçalar |
|---|---|---|---|
| **Tosun** | Sedan, kırmızı | 13 | Cıvatalı, destekli koç plakası (üstünde "TOSUN" yazıyor), tavanda numara |
| **Paslı** | Kamyonet, turuncu | 66 | Yoğun pas, hurdalıktan takılmış astarlı kapı, kasa koruma kafesi, kasada sandık, varil ve eski lastik, krom egzoz bacası |
| **Bıçkın** | Spor, mavi | 7 | Yarış şeritleri, arka kanat, kaput hava alımı, ön splitter, difüzör, marşpiyel, çift egzoz, 10 kollu jant |
| **Kocabaş** | Arazi, yeşil | 4 | Vinçli koruma demiri, şnorkel, tavan bagajı ve bidonlar, LED bar, anten bayrağı, çamurluk genişleticileri, arkada yedek teker |

Bütün araçlarda ortak olanlar:

- **Gövde:** Çamurluk kavisli ve tekerlek yuvaları oyulmuş. Gövdede kapı derzleri, kapı kolları ve kapılarda yarış numarası var. Önde ve arkada Türkiye tipi plaka bulunuyor: mavi TR şeridi ve araca özel yazı (`34 HRD 13` gibi).
- **Kabin ve iç mekân:** Pah kırılmış kabin, siyah fitilli şeffaf camlar ve silecekler. İçeride koltuklar, torpido ve direksiyon var. Kasklı ve tulumlu bir sürücü oturuyor, etrafında takla kafesi var.
- **Lambalar:** Çift farlar ve sinyaller. Arkada stop lambası, sinyal ve geri vites lambası.
- **Tamponlar:** Cıvatalı, lastik şeritli, sis farlı ve çeki halkalı.
- **Tekerlekler:** Diş desenli lastik, kollu jant, bijonlar, fren diski ve renkli kaliper.
- **Kir ve pas:** `Kir` köşe rengi katmanında tutuluyor. Altta toprak ve tekerlek çevresinde çamur var. Paslı'da yoğun pas lekeleri de bu katmanda.

### Araç parçaları

Her araç `Arac_<id>` kök nesnesinin altındadır:

| Nesne | Not |
|---|---|
| `Govde`, `Kabin` | Hasar şekil anahtarlarını taşır. Derz, numara, plaka ve şerit de gövdeye dahil, birlikte ezilirler. |
| `Ic_Mekan` | Koltuklar, sürücü, direksiyon, kafes |
| `Teker_OnSol`, `Teker_OnSag`, `Teker_ArkaSol`, `Teker_ArkaSag` | Pivot tekerlek merkezinde, dönme ekseni X. Jant yüzü dışa bakar. |
| `Tampon_On`, `Tampon_Arka`, `Aynalar` | Oyunda kopup düşebilecek parçalar |
| `Farlar`, `Stoplar` | Ayrı nesneler, oyunda yakıp söndürmek için |
| `Sasi_Alt` | Akslar, alt şasi, çamurluk lastikleri |
| Araca özel | `Koc_Plakasi`, `Kasa`, `Astar_Kapi`, `Egzoz_Bacasi`, `Kanat`, `Kaput_Hava_Alimi`, `Aero_Parcalar`, `Egzozlar`, `Koruma_Demiri`, `Snorkel`, `Tavan_Bagaji`, `Yedek_Teker` |

**Hasar:** `Govde` ve `Kabin` üzerinde dört şekil anahtarı var (glTF'te morph target): `Hasar_On`, `Hasar_Arka`, `Hasar_Sol`, `Hasar_Sag`. 0 sağlam, 1 tam ezik. Sol, sürücünün solu (+X) demek.

**Renk:** Boya malzemesinin adı `Boya_<id>` (`Boya_tosun` gibi). Kir köşe renginde ayrı durduğu için boyayı değiştirince kir ve pas korunur. glTF'te `baseColorFactor × COLOR_0` olarak çalışır.

## Arena

`glb/arena.glb` yaklaşık 138 bin üçgen. İçinde:

- 64 × 40 m toprak alan, yağ lekeleri ve dışında çakıl zemin
- Sarı-siyah şeritli beton bariyerler: kaldırma halkaları, forklift boşluğu ve seri numarası var
- 5 lastik yığını
- 4 ışık kulesi
- "HURDA ARENA" afişi
- Varil grupları
- Üç ezik araçtan oluşan hurda yığını

Toplanabilirler:
- `onarim_kutusu.glb`: mandallı, saplı, "TAMİR" yazılı kutu
- `nitro_tupu.glb`: vanalı, manometreli, "N2O" yazılı tüp

**Telefon için not:** Arenanın en ağır kısmı zemin, çünkü toprak rengi için sık örgü kullanılıyor. Performans sorunu olursa `build_ground` içindeki `res` değerini 0.5'ten 1.0'a çıkar; üçgen sayısı dörtte birine düşer.

## Eksenler ve ölçek

- 1 birim = 1 metre.
- **Blender'da:** Z yukarı, aracın önü −Y, sürücünün solu +X.
- **glTF'te:** Y yukarı, aracın önü +Z.
- Kök nesne yerde ve gövde ortasının altında durur.
- `araclar.json` dosyasında her aracın kütlesi, çarpışma kutusu, tekerlek konumları ve yarıçapı var.

## Elle düzenleme

`.blend` dosyasını açıp istediğin gibi değiştirebilirsin. Ancak betiği yeniden çalıştırmak dosyanın üzerine yazar. Elle düzenlediğin sürümü korumak için başka bir adla kaydet.

Dışa aktarırken: Dosya → Dışa Aktar → glTF 2.0. "Seçili nesneler" ve "Şekil anahtarları" işaretli olsun, köşe rengi için "Use Vertex Color: Active" seçili olsun.
