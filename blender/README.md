# Hurda Arena: 3B modeller (Blender)

Bütün modeller `modeller_olustur.py` betiğiyle Blender içinde üretilir. Betiği değiştirip yeniden çalıştırınca `.blend`, `.glb` ve önizlemeler yeniden oluşur.

```
blender -b -P blender/modeller_olustur.py            # .blend + glb + araclar.json
blender -b -P blender/modeller_olustur.py -- --render  # ayrıca onizleme/*.png (Cycles, birkaç dakika)
```

Blender 5.2 ile üretildi. 4.2 ve üstünde de çalışması beklenir.

## İçerik

| Dosya | Ne |
|---|---|
| `hurda_arena.blend` | Hepsi tek dosyada. Koleksiyonlar: `Araclar`, `Arena_Parcalari`, `Zemin`, `Arena`, `Hasar_Onizleme` (gizli). |
| `glb/arac_tosun.glb` | Tosun, sedan. Önünde koç plakası var. ~1260 üçgen |
| `glb/arac_pasli.glb` | Paslı, kamyonet. Pas lekeleri, açık kasa, egzoz bacası. ~1300 üçgen |
| `glb/arac_bickin.glb` | Bıçkın, alçak spor araç. Arka kanat, çift egzoz. ~1310 üçgen |
| `glb/arac_kocabas.glb` | Kocabaş, arazi aracı. Koruma demiri, tavan lambaları, yedek teker. ~1460 üçgen |
| `glb/arena.glb` | 64 × 40 m arena: zemin, beton bariyerler, 5 lastik yığını |
| `glb/bariyer.glb`, `glb/lastik_yigini.glb` | Tek parça olarak arena elemanları |
| `glb/onarim_kutusu.glb`, `glb/nitro_tupu.glb` | Toplanabilirler |
| `araclar.json` | Her aracın kütlesi, çarpışma kutusu, tekerlek konumları ve yarıçapı |
| `onizleme/*.png` | Cycles önizlemeleri |

## Araç yapısı

Her araç tek bir kök nesnenin (`Arac_<ad>`) altındadır. Parçalar ayrı nesnedir, böylece oyunda ayrı ayrı hareket ettirilebilir:

- `Govde`, `Kabin`: hasar şekil anahtarlarını taşıyan parçalar
- `Teker_OnSol`, `Teker_OnSag`, `Teker_ArkaSol`, `Teker_ArkaSag`: pivot tekerlek merkezinde, dönme ekseni X
- `Tampon_On`, `Tampon_Arka`: oyunda kopup düşebilecek parçalar
- `Farlar`, `Stoplar`, `Izgara` ve araca özel parçalar (`Koc_Plakasi`, `Kanat`, `Kasa`...)

**Hasar:** `Govde` ve `Kabin` üzerinde dört şekil anahtarı (glTF'te morph target) var: `Hasar_On`, `Hasar_Arka`, `Hasar_Sol`, `Hasar_Sag`. 0 değeri sağlam, 1 değeri ezik demek. Oyunda çarpışmanın geldiği yöne göre ilgili anahtarın değeri artırılır.

**Renk:** Gövde boyasının malzemesi `Boya_<id>` adını taşır (`Boya_tosun` gibi). Oyuncu aracının rengini oyunda bu malzemeden değiştirebilirsin.

## Eksenler ve ölçek

- 1 birim = 1 metre.
- **Blender'da:** Z yukarı, aracın önü −Y, sürücünün solu +X.
- **glTF'te:** Y yukarı, aracın önü +Z. Godot 4.4+ ve Three.js'te araç kendi +Z yönüne gider.
- Kök nesne yerde ve gövde ortasının altında durur.

## Elle düzenleme

`.blend` dosyasını açıp istediğin gibi değiştirebilirsin. Değişikliği betiğe işlemezsen betiği yeniden çalıştırmak dosyanın üzerine yazar. Elle düzenlediğin sürümü korumak için ayrı bir adla kaydet. Dışa aktarırken: Dosya → Dışa Aktar → glTF 2.0, "Seçili nesneler" ve "Şekil anahtarları" işaretli olmalı.
