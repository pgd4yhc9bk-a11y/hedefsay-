# Hurda Arena: Godot projesi (Android)

Blender'da üretilen modellerle (`../blender/`) yapılmış 3B araba savaşı. Araçlar birbirine çarpar, gövdesi biten hurdaya döner, sona kalan kazanır.

- **Motor:** Godot 4.7.2
- **Görüntü modu:** GL Compatibility (OpenGL ES 3), çoğu Android telefonda çalışır
- **Fizik:** GodotPhysics3D, saniyede 60 adım

## Açmak ve çalıştırmak

1. Godot 4.7'yi indir (godotengine.org).
2. Godot'da **İçe Aktar** → bu klasördeki `project.godot` dosyasını seç.
3. F5 ile çalıştır. Masaüstünde klavye kullanılır, telefonda dokunmatik düğmeler çıkar.

## Telefona APK

Editörde: **Proje → Dışa Aktar → Android → Projeyi Dışa Aktar**.

Önce şunlar gerekir:
- Android dışa aktarma şablonları (Godot'da **Editör → Dışa Aktarma Şablonlarını Yönet**)
- Android SDK yolu (**Editör Ayarları → Dışa Aktar → Android**)

Komut satırından:

```
GODOT_ANDROID_KEYSTORE_RELEASE_PATH=hurda.keystore \
GODOT_ANDROID_KEYSTORE_RELEASE_USER=hurda \
GODOT_ANDROID_KEYSTORE_RELEASE_PASSWORD=... \
godot --headless --path godot --export-release "Android" ../build/hurda_arena.apk
```

Paket adı `com.hurdaarena.oyun`. APK hem `arm64-v8a` hem `armeabi-v7a` içerir.

**İmza anahtarı:** Telefondaki uygulamayı silmeden güncelleyebilmek için her sürüm aynı anahtarla imzalanmalı. Anahtar (`.keystore`) depoya konmaz; güvenli bir yerde sakla.

## Kontroller

| | Telefon | Klavye |
|---|---|---|
| Gaz | sağ alttaki **GAZ** | W / ↑ |
| Fren / geri | **FREN** | S / ↓ |
| Direksiyon | sol alttaki ◀ ▶ | A D / ← → |
| Nitro | **NİTRO** (altındaki mavi çizgi doluluğu gösterir) | Boşluk / Shift |

Parmağını bir düğmeden diğerine kaydırabilirsin; aynı anda birden çok düğmeye basılabilir.

## Oyun kuralları

- **Hasar çarpışmanın yerine göre değişir.** Çarpışmadaki hız değişimi 1,6 m/s'nin altındaysa hasar yok. Üstündeyse hasar = (hız değişimi − 1,6) × 6 × bölge çarpanı.
  - Bölge çarpanları: ön ×0,35 (zırhlı), arka ×1,1, yanlar ×1,35.
  - Duvar ve lastik yığınlarına çarpmak bunun %55'i kadar hasar verir.
- **Görsel ezilme:** Her çarpışma ilgili bölgenin şekil anahtarını (`Hasar_On`, `Hasar_Arka`, `Hasar_Sol`, `Hasar_Sag`) artırır.
- **Kopan parçalar:**
  - Ön veya arka ezilme 0,55'i geçince o taraftaki tampon kopar.
  - Yan ezilme 0,5'i geçince aynalar kopar.
  - Çok sert darbede koç plakası ya da kanat da kopabilir.
- **Duman ve ateş:** Gövde 55'in altına inince araç tütmeye, 25'in altına inince yanmaya başlar. Sıfıra inince patlar ve hurdaya döner.
- **Leş kredisi:** Son 4 saniye içinde çarpan araca yazılır. Duvara itilerek ölmek de buna dahil.
- **Toplanabilirler** (8–12 saniyede bir, en fazla 3 tane): onarım kutusu +28 gövde, nitro tüpü nitroyu doldurur.
- **Botlar:**
  - Hedef seçerken yakın ve zayıf rakibi tercih ederler, kendilerine vuranın peşine düşerler.
  - Canları azalınca onarım kutusuna giderler.
  - Rakip yakında ama önlerinde değilse geri geri açılıp hız alarak vururlar.
  - Takılınca geri vites yaparlar.
  - Takla atan araç 1,6 saniye sonra kendiliğinden düzelir.

## Dosyalar

| Dosya | Ne |
|---|---|
| `betikler/oyun.gd` | Arena, ışık, menü, maç akışı, arayüz, parçacık efektleri, toplanabilirler |
| `betikler/arac.gd` | `VehicleBody3D` aracı: sürüş, hasar, ezilme, kopan parçalar, bot yapay zekâsı |
| `betikler/dokunmatik.gd` | Çoklu dokunuş kontrolleri |
| `betikler/kamera.gd` | Takip kamerası, menü vitrini |
| `betikler/ses.gd` | Dosyasız sesler: çarpma ve patlama gürültüsü üretilir, motor sesi sentezlenir |
| `modeller/*.glb` | `../blender/glb/` klasöründen kopya. Modeli değiştirince buraya tekrar kopyala. |
| `veri/araclar.json` | Kütle, çarpışma kutusu, tekerlek konumları (`../blender/araclar.json` kopyası) |
| `test/mac_testi.gd` | Ekransız tam maç testi |
| `test/ekran_goruntusu.gd` | Sanal ekranda ekran görüntüsü alır |
| `test/fizik_deneyi.gd` | Motor gücü ve direksiyon yönü ölçümü |

## Testler

```
godot --headless --fixed-fps 60 --path godot -s res://test/mac_testi.gd
xvfb-run godot --rendering-driver opengl3 --resolution 1280x720 --path godot -s res://test/ekran_goruntusu.gd -- /çıktı/klasörü
```

Son ekransız testte 6 araçlı "Zor" maç 214 saniyede bitti.

## Ayar noktaları

- **Hız ve ivme:** `arac.gd` → `kur()` içinde `motor_gucu` ve `suruklenme`.
- **Yol tutuş ve süspansiyon:** `wheel_friction_slip` ve `suspension_*` değerleri.
- **Hasar:** `HASAR_ESIGI` ve `HASAR_KATSAYI`.
- **Bot zorluğu:** `oyun.gd` → `ZORLUKLAR`.
