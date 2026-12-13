# Video Ajanı

Claude Code içinde çalışan video kurgu/montaj ajanı. Ne istediğini anlat ("eşimin yeni 3D karakteri için 30 saniyelik dikey tanıtım videosu"), ajan:

1. Senaryoyu sahne sahne yazar,
2. Her sahne için **Gemini** görsel istemlerini hazırlar — görselleri sen Gemini'de üretip getirirsin,
3. **ElevenLabs** ile seslendirme, müzik ve ses efektlerini üretir,
4. İstersen **Meshy** ile tasarımdan 3D model ve dönen önizleme videosu çıkarır,
5. **ffmpeg** ile görselleri hareketlendirir (yakınlaşma/kaydırma), geçişleri, müziği (konuşurken kısılır), efektleri ve altyazıyı ekleyip videoyu kurgular.

## Kullanım

Claude Code'da bu depoyu açıp şöyle yazman yeterli:

> Video ajanını kullan: kedimiz hakkında 20 saniyelik komik bir Reels videosu yapalım.

Ya da ajanı doğrudan çağır: `@video-yonetmeni ...`

## Klasörler

```
video-ajani/
  araclar/
    montaj.py   – durum / istemler / kurgu (ücretsiz, ffmpeg)
    eleven.py   – sesler / seslendir / muzik / efekt / proje (ElevenLabs kredisi)
    meshy.py    – metinden / gorselden / bakiye (Meshy kredisi)
  projeler/<proje>/
    senaryo.json, gorsel-istemleri.md
    gorseller/  ses/  muzik/  efekt/  3d/
    cikti/      – bitmiş video, altyazı (.srt) ve kontrol kareleri
.claude/skills/video-ajani/SKILL.md   – ajanın çalışma talimatı ve senaryo şeması
.claude/agents/video-yonetmeni.md     – yönetmen alt ajanı
```

## Gereksinimler

- Python 3.9+ (ek paket gerekmez) ve `ffmpeg`
- `ELEVENLABS_API_KEY`, `MESHY_API_KEY` ortam değişkenleri (bulut oturumunda ortam ayarlarından gelir)
- Gemini anahtarı gerekmez: görselleri Gemini uygulamasında sen üretirsin.

## Maliyet

Claude aboneliği yalnızca Claude'u kapsar. ElevenLabs ve Meshy kendi kredinden düşer; ajan her ücretli üretimden önce ne üretileceğini söyleyip onay ister (`eleven.py proje ... --kuru`). ffmpeg kurgusu ücretsizdir.
