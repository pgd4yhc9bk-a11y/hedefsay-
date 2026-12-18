---
name: video-ajani
description: Video kurgu ve montaj ajanı. Kullanıcı bir video, tanıtım filmi, reels/shorts, slayt-video, ürün ya da 3D tasarım tanıtımı, seslendirmeli hikâye, müzikli montaj istediğinde kullan. Senaryo yazar, Gemini için görsel istemleri hazırlar (görselleri kullanıcı üretip getirir), ElevenLabs ile seslendirme/müzik/efekt, Meshy ile 3D model üretir ve ffmpeg ile altyazılı videoyu kurgular.
---

# Video Ajanı

Araçlar `video-ajani/araclar/` içinde, projeler `video-ajani/projeler/<proje-adı>/` içinde.
Tüm konuşma Türkçe. Kullanıcı teknik değil: kısa, sade cümleler, komut çıktısı değil sonuç anlat.

## Instagram / 3D baskı oyuncak videoları

Kullanıcı Instagram, Reels, TikTok ya da oyuncak/ürün satışı için video istiyorsa **önce
`instagram-3d-oyuncak.md` dosyasını oku** ve oradaki formüllerden (A–H) birini öner. Bu nişte gerçek çekim
(tabladan söküş, elde oynatma, timelapse, ASMR ses) önceliklidir. Görüntü yoksa o dosyadaki çekim listesini ver.
Gemini görselleri kanca arka planı, kapak ya da tasarım fikri için kullanılır, ürünün yerine geçmez.
Örnek: `projeler/ornek-reels/senaryo.json` (formül A). Paylaşım sonrası kullanıcı istatistik verirse
rehberin "Hesabımızda işe yarayanlar" bölümüne ekle.

## Akış

1. **Brief al.** Konu, süre (ör. 30 sn), format (`16:9` YouTube, `9:16` Reels/Shorts/TikTok, `1:1`, `4:5`),
   ton, seslendirme dili/cinsiyeti, müzik havası. Eksik olanı tek mesajda sor; makul varsayılanları öner.
2. **Senaryo yaz:** `projeler/<ad>/senaryo.json` (şema aşağıda; örnek: `projeler/ornek/senaryo.json`).
   Sahne başına 1–2 kısa cümle; 30 sn ≈ 5–7 sahne. Senaryoyu kullanıcıya kısa bir tablo olarak göster, onay al.
3. **Görseller (Gemini – kullanıcı üretir).**
   `python3 video-ajani/araclar/montaj.py istemler video-ajani/projeler/<ad>` → `gorsel-istemleri.md`.
   İstemleri kullanıcıya kopyalanabilir kod blokları olarak ver; her biri için dosya adını (`s1.png` …) söyle.
   Kullanıcı görselleri sohbete yükler ya da `gorseller/` klasörüne koyar. Yüklenen dosyaları
   `gorseller/<sahne-id>.<uzantı>` olarak kopyala. Kendi video klipleri / 3D render'ları varsa sahnede `"video"` kullan.
   Görsel beklerken `--taslak` kurgu yapılabilir: eksik görseller yer tutucu kart olarak çıkar.
4. **Ses (ElevenLabs – ücretli kredi).** Önce mutlaka kuru çalıştır ve kullanıcıya söyle:
   `python3 video-ajani/araclar/eleven.py proje video-ajani/projeler/<ad> --kuru`
   ("4 seslendirme, toplam ~210 karakter + 30 sn müzik + 1 efekt üretilecek"). Onay gelince `--kuru` olmadan çalıştır.
   Ses seçimi: `eleven.py sesler`. Türkçe için `eleven_v4` modeli + `"dil": "tr"`.
   Seslendirmeden sonra `montaj.py durum` ile süreleri gör.
5. **3D (Meshy, ücretli kredi, isteğe bağlı; çoğu zaman gerekmez).** Kullanıcının kendi tasarım dosyası ya da ekran kaydı varsa onu kullan. Tasarımdan dönen 3D önizleme videosu için:
   `meshy.py gorselden --gorsel <dosya> --klasor projeler/<ad>/3d/<isim>` ya da `meshy.py metinden --istem ...`.
   Çıkan `onizleme.mp4` sahnede `"video": "3d/<isim>/onizleme.mp4"` olarak kullanılır. Kredi: `meshy.py bakiye`.
   Kredi harcatan her Meshy çağrısından önce kullanıcıdan onay al.
6. **Kurgu (ücretsiz).** `python3 video-ajani/araclar/montaj.py kurgu video-ajani/projeler/<ad>`
   (hızlı önizleme: `--taslak`). Çıktı: `cikti/<ad>.mp4`, `cikti/<ad>.srt`, `cikti/<ad>-kareler.jpg`.
6b. **Kapak:** senaryoya `"kapak": {video, zaman, yazi, y, alt_yazi, alt_y}` ekle →
   `montaj.py kapak <proje>` → `cikti/kapak.jpg` (profil ızgarası 3:4 kırptığı için yazıları %15–85 yükseklikte tut).
   **Varyantlar:** Aynı görüntü ve seslerle farklı kanca/uzunluk denemek için yeni proje klasörü aç, dosyaları
   `../ana-proje/...` göreli yollarıyla kullan; yalnızca değişen cümleleri seslendir.
7. **Kontrol et, sonra teslim et.** `-kareler.jpg` dosyasını Read ile aç: kırpma, altyazı taşması, yanlış görsel var mı bak.
   Sorun yoksa videoyu kullanıcıya gönder (SendUserFile varsa onunla). Geri bildirime göre senaryoyu düzenle,
   yalnızca değişen sesi `--yeniden` ile değil, ilgili `ses/<id>.mp3` dosyasını silip yeniden üreterek güncelle.

## senaryo.json şeması

| Alan | Açıklama |
|---|---|
| `baslik` | Videonun adı (çıktı dosya adı bundan türetilir) |
| `format` | `16:9` · `9:16` · `1:1` · `4:5` |
| `fps` | Varsayılan 30 |
| `stil` | Tüm Gemini istemlerine eklenen ortak görsel stil |
| `ses` | `{ses_id, model, dil}` — ElevenLabs seslendirme ayarı |
| `muzik` | `{istem, sure?, seviye=0.25, kis=true, enstrumantal=true}` ya da hazır dosya `{dosya: "muzik/x.mp3"}`. `kis`: konuşma sırasında müzik kısılır |
| `crf` / `ek_filtre` | Kalite (16 = çok yüksek) ve ek ffmpeg görüntü filtresi (ör. hafif netleştirme `unsharp=5:5:0.4:5:5:0`) |
| `ses_yuksekligi` | Hedef ses yüksekliği, varsayılan −14 LUFS (Instagram/TikTok seviyesi) |
| `altyazi_yukseklik` | Altyazının alttan uzaklığı (dikeyde 95: Instagram arayüzünün üstünde) |
| `altyazi` | `true/false` — seslendirmeden zamanlanmış altyazı yakılır |
| `gecis` | `{tur: "fade", sure: 0.6}` — ffmpeg xfade adları: fade, fadeblack, dissolve, wipeleft, slideleft, smoothleft, circleopen, radial… |
| `sahneler[]` | Aşağıdaki alanlar |

Sahne alanları: `id` (zorunlu, ör. `s1`), `metin` (seslendirme + altyazı), `gorsel_istemi`,
`gorsel` (varsayılan `gorseller/<id>.png|jpg|webp`), `video` (klip yolu; döngülenir/kesilir), `video_baslangic`,
`sure` (seslendirme daha uzunsa uzar; video sahnesinde verilmezse klip uzunluğu, en çok 15 sn),
`hiz` (video hızı: timelapse için 4–30, ağır çekim için 0.5), `klip_sesi` (klibin kendi sesi, 0 kapalı, 1 normal;
ASMR için 0.8–1.2; yalnızca `hiz` 0.5–2 arasındaysa), `hareket` (`yaklas`, `uzaklas`, `sola`, `saga`, `sabit`),
`hareket_gucu` (0.12), `yerlesim` (`doldur` kırpar, `sigdir` bulanık arka planla sığdırır — kare/yatay görseli dikey videoya koyarken),
`yazi` + `yazi_konum` (`ust`/`orta`/`alt`) ekrana başlık, `gecis` (bu sahneye giriş geçişi),
`efekt` `{istem, sure, baslangic, seviye}` ya da `{dosya}`; birden çok efekt için liste (aynı `efekt/tik.mp3` dosyası tekrar kullanılabilir),
`sayilar` (ekranda "pop" ile beliren büyük sayı/kısa yazı: `[{metin, baslangic | kelime, sure, konum:[x,y], renk:"#hex", boyut:0.17, efekt, efekt_seviye}]`; efekt bir ses dosyası da olabilir, ör. tek kelimelik seslendirme ("Turuncu!") ya da videodan kesilmiş gerçek "tak" sesi;
`kelime` verilirse seslendirmede o kelimenin söylendiği ana oturur, ör. "bire" → "1"), `sayi_konum` (sahnenin varsayılan sayı konumu),
`ses_dosyasi` (başka projedeki sesi tekrar kullanmak için göreli yol; varyant videolarda sesi yeniden üretme),
`okunus` (seslendirmenin okuyacağı metin, altyazıda `metin` görünür; ör. "3D" → "üç de", marka adları), `altyazi: false`, `ses_dosyasi` (hazır ses kaydı).

## Gizlilik

Depo herkese açık olabilir. Aile/çocuk görüntüsü, isim ya da müşteri verisi içeren projeleri
`video-ajani/.gitignore`'a ekle, commit etme. Kullanıcıya bunu söyle.

## Anahtarlar ve maliyet

- Araçlar `ELEVENLABS_API_KEY` ve `MESHY_API_KEY` ortam değişkenlerini okur. Bulut oturumunda anahtar ağ vekili
  tarafından eklenir; değişken boşsa araç yer tutucu gönderir, sorun değil. 401/403 alırsan kullanıcıya anahtarı sor.
- ElevenLabs ve Meshy kullanıcının kendi kredisinden düşer; Claude aboneliği bunları kapsamaz.
  Her ücretli üretimden önce ne üretileceğini söyle (kuru çalıştırma), toplu yeniden üretimden kaçın.
- Gemini'ye API ile bağlanmıyoruz: kullanıcı görselleri Gemini uygulamasında üretip getirir.
- ffmpeg kurgusu ücretsizdir; istediğin kadar yeniden kurgula.


## Marka paketi ve profesyonel kurgu

- `"marka": "../../marka/marka.json"`: marka renklerini (vurgu_rengi, kontur_rengi), renk düzenini (ek_filtre), etiket stillerini (`klasik`, `vurgu`, `mint`…), geçiş "whoosh"u, yazı "pop"u ve **kapanış kartını** (logo + jingle + `yazi`) otomatik ekler. Senaryodaki değerler marka paketinden önce gelir. Kapanış istenmiyorsa `"kapanis": false`.
- `video-ajani/marka/` klasörü gitignore'da (aile illüstrasyonu, herkese açık depo). marka.json alanları: renkler, vurgu_rengi, kontur_rengi, ek_filtre, etiket_stilleri {ad: {zemin, yazi}}, gecis_sesi/yazi_sesi {dosya, seviye[, on]}, kapanis {gorsel, sure, ses, ses_seviyesi, gecis, yazi, yazi_konum, yazi_stili}.
- **Ritim:** `muzik.bpm` verilirse sahne kesmeleri müziğin vuruşlarına kaydırılır (en fazla 0.7 vuruş; görüntü yetiyorsa). Sahnede `"ritim": false` kapatır, `video_bitis` görüntü sınırını belirler.
- **Sert kesme:** `"gecis": "kes"` o sahneye geçişsiz keser; hız rampası için: gerçek hızda kısa bir sahne (0.3–0.5 sn) + aynı yerden `"gecis":"kes"` ile `hiz: 0.4` ağır çekim.
- `yazi_konum` sayı da olabilir (ekran yüksekliğinin oranı, ör. 0.71). `"yazi_belirme": false` etiketi ilk kareden görünür yapar (kancada önerilir).

## Doğal, akıcı seslendirme (yapay zeka hissini azaltmak için)

- Sahne sahne ayrı üretmek yerine **tek çekim**: `python3 eleven.py tek-cekim <proje>` tüm repliği tek seferde seslendirir (cümleler arası tonlama doğal kalır), duraklamaların ortasından bölerek `ses/<id>.wav` + hizalama `.json` yazar. Senaryoya `"akici_ses": true` ekle: sesler boşluksuz art arda dizilir, geçişler konuşma sürerken olur.
- `"ses": {"ayarlar": {"stability": 0.4, "similarity_boost": 0.8, "style": 0.3, "use_speaker_boost": true, "speed": 1.0}}`: daha canlı, daha az monoton ton.
- Metni konuşma dilinde yaz: kısa cümleler, `…` ile nefes payı, slogan/terim yığını yerine somut gündelik örnek ("ileride kavanoz açmanın temeli").
- Üretimden sonra kontrol için bir parçayı speech-to-text ile geri yaz (marka adının okunuşu).
- `ses_on`: sahnede sesin başlama anı (ör. kancada önce gerçek ses duyulsun, 1.3 sn sonra konuşma).

## Videoda yakın plan

- `"kadraj": {"x": 0.6, "y": 0.64, "zoom": 1.3, "zoom_son": 1.45}` videonun o noktasına yakınlaşır; `zoom_son` ile sahne boyunca yavaş itme (profesyonel kamera hissi). Kaynak çözünürlüğü düşükse zoom ≤ 1.45.
- Ses seviyesi iki geçişlidir: tek geçişli loudnorm tepelere (dökülen parça, tak sesi) takılırsa ölçülüp kazanç + limiter eklenir.

## Daktilo efektli giriş başlığı

`"giris_yazisi": {"metin": "SATIR 1\nSATIR 2\nPART-2", "baslangic": 0.15, "hiz": 20, "bitis": 4.6, "y": 0.075, "boyut": 0.145, "vurgu_satiri": {"2": 1.3}, "ses": "efekt/klavye.wav", "ses_seviyesi": 1.0}`: başlık harf harf yazılır, her harf farklı oyuncak renginde (`renkler` ile değiştirilebilir), bitince küçük bir zıplama + yazı "pop"u. `ses` klavye sesi (yazma süresine kırpılmış; `hiz` harf/sn). Giriş sahnelerindeki üst etiketleri kaldır, çakışmasın. "… test ediyorum PART-N" gibi seri başlıklar için.

## Kullanıcının kendi kurguladığı videoya "sadece ses ve yazı" (ustune.py)

Kullanıcı "videoyla oynama, sadece seslendirme ekle" derse montaj.py DEĞİL `araclar/ustune.py` kullan: görüntüye kesme/hız/renk dokunmaz, kaynak fps korunur.
1. senaryo.json: `video`, `anlatim.metin` (tek çekim; okunuş yazımıyla, ör. "Ce Vitamini", "Elâ Toys Studio'dan,"), `anlatim.gosterim` (altyazıda düzeltme, ör. {"Ce": "C"}), `yazilar` (adım yazıları: metin, emoji, kelime → o kelime söylenince "pop" ile belirir, renk, golge, y, boyut, sure).
2. `ustune.py ses <proje> --kuru` → karakter sayısı; sonra `ustune.py ses <proje>`. Anlatım videodan uzunsa metni ortadan kısalt (adım kelimelerinin görüntüyle senkronunu bozma).
3. `ustune.py kurgu <proje>` → cikti/<proje>.mp4 (renkli emoji Noto Color Emoji ile PNG'ye çizilir).
- Altyazı turuncu oyuncak üstünde kaybolursa `altyazi_yukseklik` ile boş alana (perde vb.) taşı.
- Bu markada okunuş: "Elâ Toys Studio" ("Ela" değil). Tek harfler kısa okunur: "C Vitamini" → okunuşta "Ceee Vitamini" (virgülsüz; gosterim {"Ceee": "C"}). "Cee" İngilizce "Z" gibi okundu, virgül fazla duraklatıyor. Uzunluk çekimden çekime değişir: 2–3 çekim al, C→V ≈0.3–0.4 sn olanı seç, mutlaka speech-to-text ile kontrol et.
- `anlatim.tempo` (ör. 1.045): anlatımı perdesi bozulmadan hızlandırır; eleven_v4 `speed` ayarını uygulamıyor, sığdırmak için bunu kullan.
- ustune.py `efektler`: [{"dosya", "baslangic", "seviye"}] (ör. girişte hayvan sesleri, konuşmadan önce). Yazılar otomatik ekrana sığdırılır (≤0.88W) ve üst kenarı taşmaz; tepeli efektlerde ses seviyesi hedefe ulaşmazsa hafif kompresör devreye girer.
- Ham çekimden video istenip üstüne ses/yazı gelecekse iki adım: montaj.py ile görüntü kurgusu (sesiz sahneler, `altyazi: false`, marka kapanışı) → ustune.py ile seslendirme + efekt + emojili yazılar (`video`: kurgu çıktısı).
- Hayvan/ortam sesleri: tek istemde birden çok hayvan isteme (biri baskın çıkar); her hayvanı ayrı kısa efekt olarak üret, `tag_audio_events=true` ile speech-to-text'te doğrula.
