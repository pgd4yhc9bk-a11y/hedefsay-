#!/usr/bin/env python3
"""Hazır (kullanıcının kendi kurguladığı) videoya DOKUNMADAN üstüne seslendirme, kelime kelime altyazı ve
"pop" ile beliren renkli adım yazıları (emoji destekli) ekler. Görüntüde kesme/hız/renk değişikliği yapılmaz.

  python3 ustune.py ses   <proje> [--kuru]   # repliği tek çekimde seslendirir (ses/anlatim.mp3 + .json)
  python3 ustune.py kurgu <proje>            # cikti/<proje>.mp4

senaryo.json:
{
  "video": "klipler/a.mp4", "klip_sesi": 1.0, "ses_yuksekligi": -14,
  "ses": {"ses_id": "...", "model": "eleven_v4", "dil": "tr", "ayarlar": {...}},
  "anlatim": {"metin": "okunacak metin", "baslangic": 0.25, "gosterim": {"Ce": "C"}},
  "altyazi": true, "vurgu_rengi": "#FF8A2B", "kontur_rengi": "#2E1C12",
  "yazilar": [{"metin": "Islat", "emoji": "💦", "kelime": "Islat", "sure": 1.4, "renk": "#FFD84D", "y": 0.62,
               "boyut": 0.12}]
}
"yazilar"da "kelime" verilirse yazı o kelime söylendiği an belirir (aynı kelime birden çok geçiyorsa "kacinci": 2);
yoksa "baslangic" (sn) kullanılır.
"""
import argparse
import json
import re
import subprocess
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter, ImageFont

sys.path.insert(0, str(Path(__file__).parent))
from eleven import VARSAYILAN_MODEL, VARSAYILAN_SES, seslendir_dosya  # noqa: E402
from montaj import kelimeler_hizalamadan  # noqa: E402
from ortak import hata, senaryo_oku, ses_suresi  # noqa: E402
from yazi import FONT_KLASORU, ass_olustur, kelime_gruplari  # noqa: E402

KALIN = FONT_KLASORU / "Poppins-ExtraBold.ttf"
EMOJI = Path("/usr/share/fonts/truetype/noto/NotoColorEmoji.ttf")


def ff(*args):
    r = subprocess.run(["ffmpeg", "-v", "error", "-y", *map(str, args)], capture_output=True, text=True)
    if r.returncode:
        hata("ffmpeg: " + r.stderr[-1500:])


def video_bilgi(yol):
    out = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries",
                          "stream=width,height,r_frame_rate", "-of", "json", str(yol)], capture_output=True, text=True)
    st = json.loads(out.stdout)["streams"][0]
    a, b = st["r_frame_rate"].split("/")
    return st["width"], st["height"], float(a) / float(b)


def ses(a):
    p = Path(a.klasor)
    s = senaryo_oku(p)
    an, sa = s["anlatim"], s.get("ses", {})
    print(f"{len(an['metin'])} karakter:\n{an['metin']}")
    if a.kuru:
        return
    js = seslendir_dosya(an["metin"], p / "ses" / "anlatim.mp3", sa.get("ses_id", VARSAYILAN_SES),
                         sa.get("model", VARSAYILAN_MODEL), sa.get("dil", "tr"), sa.get("ayarlar"), ham=True)
    (p / "ses" / "anlatim.json").write_text(json.dumps(js["alignment"], ensure_ascii=False), encoding="utf-8")
    print(f"✓ ses/anlatim.mp3 ({ses_suresi(p / 'ses' / 'anlatim.mp3'):.1f} sn)")


def yazi_png(metin, emoji, W, hedef: Path, renk="#FFD84D", kontur="#2E1C12", golge="#FF7A2F", boyut=0.12):
    """Çok satırlı olabilir ("\n"); emoji son satırın sonuna gelir. Satırlar ortalanır."""
    satirlar = metin.split("\n")
    parcalar = [_satir_png(st, emoji if i == len(satirlar) - 1 else None, W, renk, kontur, golge, boyut)
                for i, st in enumerate(satirlar)]
    ara = -round(W * boyut * 0.28)
    gw = max(x.width for x in parcalar)
    gh = sum(x.height for x in parcalar) + ara * (len(parcalar) - 1)
    im = Image.new("RGBA", (gw, gh), (0, 0, 0, 0))
    y = 0
    for x in parcalar:
        im.alpha_composite(x, ((gw - x.width) // 2, y))
        y += x.height + ara
    en_fazla = round(W * 0.88)  # ekrana sığdır
    if im.width > en_fazla:
        im = im.resize((en_fazla, round(im.height * en_fazla / im.width)), Image.LANCZOS)
    im.save(hedef)
    return hedef


def _satir_png(metin, emoji, W, renk, kontur, golge, boyut):
    """Kalın, kontürlü, gölgeli renkli yazı + renkli emoji (Instagram'daki 'büyük adım yazısı' görünümü)."""
    fs = round(W * boyut)
    font = ImageFont.truetype(str(KALIN), fs)
    kal = max(6, fs // 9)
    kutu = font.getbbox(metin, stroke_width=kal)
    tw, th = kutu[2] - kutu[0], kutu[3] - kutu[1]
    em = None
    if emoji:
        ef = ImageFont.truetype(str(EMOJI), 109)  # renkli emoji yalnızca bu boyutta
        ei = Image.new("RGBA", (160, 160), (0, 0, 0, 0))
        ImageDraw.Draw(ei).text((10, 10), emoji, font=ef, embedded_color=True)
        ei = ei.crop(ei.getbbox())
        es = round(th * 1.05)
        em = ei.resize((round(ei.width * es / ei.height), es), Image.LANCZOS)
    ara = round(fs * 0.18) if em else 0
    gw = tw + (ara + em.width if em else 0)
    pad = fs // 3
    im = Image.new("RGBA", (gw + 2 * pad, th + 2 * pad), (0, 0, 0, 0))
    # sert renkli gölge (aşağı-sağa), sonra yumuşak koyu gölge
    for (dx, dy, c, bl) in ((0, round(fs * 0.10), "#00000070", fs // 10), (round(fs * 0.04), round(fs * 0.06), golge, 0)):
        k = Image.new("RGBA", im.size, (0, 0, 0, 0))
        ImageDraw.Draw(k).text((pad - kutu[0] + dx, pad - kutu[1] + dy), metin, font=font, fill=c,
                               stroke_width=kal, stroke_fill=c)
        if bl:
            k = k.filter(ImageFilter.GaussianBlur(bl))
        im = Image.alpha_composite(im, k)
    ImageDraw.Draw(im).text((pad - kutu[0], pad - kutu[1]), metin, font=font, fill=renk,
                            stroke_width=kal, stroke_fill=kontur)
    if em:
        im.alpha_composite(em, (pad + tw + ara, pad + (th - em.height) // 2))
    return im


def kurgu(a):
    p = Path(a.klasor).resolve()
    s = senaryo_oku(p)
    video = p / s["video"]
    vw, vh, fps = video_bilgi(video)
    W, H = (1080, 1920) if vh > vw else (1920, 1080)
    calisma = p / ".calisma"
    calisma.mkdir(exist_ok=True)
    (p / "cikti").mkdir(exist_ok=True)
    toplam = ses_suresi(video)

    an = s.get("anlatim") or {}
    ses_yolu = p / "ses" / "anlatim.mp3"
    t0 = float(an.get("baslangic", 0.25))
    tempo = float(an.get("tempo", 1.0))  # anlatımı perdesini bozmadan hızlandır (videoya sığdırmak için, ≤1.08 önerilir)
    kel = []
    if ses_yolu.exists():
        kel = kelimeler_hizalamadan(json.loads(ses_yolu.with_suffix(".json").read_text(encoding="utf-8")))
        for eski, yeni in (an.get("gosterim") or {}).items():
            kel = [(re.sub(rf"^{re.escape(eski)}", yeni, k), b0, b1) for k, b0, b1 in kel]
        kel = [(k, b0 / tempo + t0, b1 / tempo + t0) for k, b0, b1 in kel]
        if t0 + ses_suresi(ses_yolu) / tempo > toplam + 0.05:
            print(f"! UYARI: anlatım ({t0 + ses_suresi(ses_yolu) / tempo:.1f} sn) videodan ({toplam:.1f} sn) uzun")

    # Adım yazıları: zaman (kelimeye bağlı ya da sabit) + PNG
    yazilar = []
    for i, y in enumerate(s.get("yazilar", [])):
        bas = float(y.get("baslangic", 0))
        if y.get("kelime"):
            n = int(y.get("kacinci", 1))
            eslesen = [b0 for k, b0, _ in kel if k.lower().strip(".,!?…:;").startswith(y["kelime"].lower())]
            if len(eslesen) >= n:
                bas = eslesen[n - 1] - 0.05
            else:
                print(f"! '{y['kelime']}' anlatımda bulunamadı; baslangic kullanılıyor")
        png = yazi_png(y["metin"], y.get("emoji"), W, calisma / f"yazi_{i}.png", y.get("renk", "#FFD84D"),
                       s.get("kontur_rengi", "#2E1C12"), y.get("golge", "#FF7A2F"), float(y.get("boyut", 0.12)))
        yazilar.append((bas, png, y))
    yazilar.sort(key=lambda x: x[0])
    plan = []
    for i, (bas, png, y) in enumerate(yazilar):
        son = bas + float(y.get("sure", 1.5))
        if not y.get("ust_uste") and i + 1 < len(yazilar):
            son = min(son, yazilar[i + 1][0])
        plan.append((bas, min(son, toplam), png, float(y.get("y", 0.62))))

    filtre = [f"[0:v]scale={W}:{H}:force_original_aspect_ratio=increase:flags=lanczos,crop={W}:{H},setsar=1"]
    if kel and s.get("altyazi", True):
        ass = ass_olustur([[k for k in g] for g in kelime_gruplari(kel)], W, H, calisma / "altyazi.ass",
                          vurgu=s.get("vurgu_rengi", "#FF8A2B"), alttan=s.get("altyazi_yukseklik"),
                          kontur=s.get("kontur_rengi", "#2E1C12"))
        kac = lambda x: str(x).replace("\\", "/").replace(":", "\\:").replace("'", "\\'")  # noqa: E731
        filtre[-1] += f",subtitles='{kac(ass)}':fontsdir='{kac(FONT_KLASORU)}'"
    filtre[-1] += "[v0]"
    girdiler = ["-i", video]
    onceki = "[v0]"
    for j, (bas, son, png, yo) in enumerate(plan):
        d = son - bas
        n = j + 1
        girdiler += ["-loop", 1, "-t", f"{d:.3f}", "-i", png]
        olcek = "if(lt(t,0.12),0.45+0.70*t/0.12,if(lt(t,0.24),1.15-0.15*(t-0.12)/0.12,1))"
        filtre.append(f"[{n}:v]format=rgba,scale=w='trunc(iw*{olcek}/2)*2':h=-2:eval=frame,"
                      f"fade=t=out:st={max(0, d - 0.18):.3f}:d=0.18:alpha=1,setpts=PTS+{bas:.3f}/TB[y{n}]")
        filtre.append(f"{onceki}[y{n}]overlay=x=(W-w)/2:y='max({round(H * 0.035)},{round(H * yo)}-h/2)':eval=frame:eof_action=pass[v{n}]")
        onceki = f"[v{n}]"

    # Ses: videonun kendi sesi + anlatım, iki geçişli ses yüksekliği
    ses_girdi, sf, katman = [], [], []
    k = len(plan) + 1
    if float(s.get("klip_sesi", 1.0)) > 0 and subprocess.run(
            ["ffprobe", "-v", "error", "-select_streams", "a", "-show_entries", "stream=index", "-of", "csv=p=0",
             str(video)], capture_output=True, text=True).stdout.strip():
        sf.append(f"[0:a]aresample=44100,aformat=channel_layouts=stereo,volume={s.get('klip_sesi', 1.0)}[ka]")
        katman.append("[ka]")
    if ses_yolu.exists():
        ses_girdi += ["-i", ses_yolu]
        ms = int(t0 * 1000)
        sf.append(f"[{k}:a]aresample=44100,aformat=channel_layouts=stereo,atempo={tempo},adelay={ms}|{ms}[an]")
        katman.append("[an]")
    for j, e in enumerate(s.get("efektler", [])):  # [{"dosya", "baslangic", "seviye"}] – ör. girişte hayvan sesleri
        ses_girdi += ["-i", p / e["dosya"]]
        ms = int(float(e.get("baslangic", 0)) * 1000)
        sf.append(f"[{k + (1 if ses_yolu.exists() else 0) + j}:a]aresample=44100,aformat=channel_layouts=stereo,"
                  f"volume={e.get('seviye', 0.8)},adelay={ms}|{ms}[ef{j}]")
        katman.append(f"[ef{j}]")
    if not katman:
        hata("Ses yok: önce `ustune.py ses` çalıştır.")
    sf.append(f"{''.join(katman)}amix=inputs={len(katman)}:normalize=0,apad,atrim=0:{toplam:.3f}[ham]")
    ham = calisma / "karisim_ham.wav"
    ff(*girdiler, *ses_girdi, "-filter_complex", ";".join(sf), "-map", "[ham]", ham)
    olc = subprocess.run(["ffmpeg", "-hide_banner", "-i", str(ham), "-af", "ebur128", "-f", "null", "-"],
                         capture_output=True, text=True).stderr
    m = re.findall(r"I:\s+(-?[\d.]+) LUFS", olc)
    fark = float(s.get("ses_yuksekligi", -14)) - float(m[-1]) if m else 0.0
    karisim = calisma / "karisim.m4a"
    if fark > 1.5:  # tepeler (efekt, hayvan sesi) yüzünden hedefe ulaşılamıyorsa hafif sıkıştır, yeniden ölç
        sik = calisma / "karisim_sik.wav"
        ff("-i", ham, "-af", "acompressor=threshold=0.1:ratio=3:attack=5:release=150:makeup=1", sik)
        olc = subprocess.run(["ffmpeg", "-hide_banner", "-i", str(sik), "-af", "ebur128", "-f", "null", "-"],
                             capture_output=True, text=True).stderr
        m = re.findall(r"I:\s+(-?[\d.]+) LUFS", olc)
        fark = float(s.get("ses_yuksekligi", -14)) - float(m[-1]) if m else fark
        ham = sik
    ff("-i", ham, "-af", f"volume={fark:.2f}dB,alimiter=limit=0.74:attack=2:release=50:level=0",
       "-c:a", "aac", "-b:a", "192k", karisim)

    cikti = p / "cikti" / f"{p.name}.mp4"
    ff(*girdiler, "-i", karisim, "-filter_complex", ";".join(filtre), "-map", onceki, "-map", f"{len(plan) + 1}:a",
       "-c:v", "libx264", "-preset", "slow", "-crf", str(s.get("crf", 16)), "-profile:v", "high",
       "-pix_fmt", "yuv420p", "-r", f"{fps:g}", "-c:a", "copy", "-movflags", "+faststart", "-shortest", cikti)
    print(f"✓ {cikti}  ({ses_suresi(cikti):.1f} sn, {W}x{H} @ {fps:g}fps)")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    alt = ap.add_subparsers(required=True)
    x = alt.add_parser("ses")
    x.add_argument("klasor")
    x.add_argument("--kuru", action="store_true")
    x.set_defaults(f=ses)
    x = alt.add_parser("kurgu")
    x.add_argument("klasor")
    x.set_defaults(f=kurgu)
    a = ap.parse_args()
    a.f(a)


if __name__ == "__main__":
    main()
