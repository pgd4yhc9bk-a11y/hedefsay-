#!/usr/bin/env python3
"""Montaj motoru: senaryo.json'daki sahnelerden (görsel / video klip / yer tutucu kart),
seslendirme, müzik ve efektlerden altyazılı bir video kurgular. Yalnızca ffmpeg kullanır, ücretsizdir.

Komutlar:
  python3 montaj.py durum    ../projeler/ornek   # hangi görsel/ses hazır, hangisi eksik
  python3 montaj.py istemler ../projeler/ornek   # Gemini için görsel istemleri dosyası yazar
  python3 montaj.py kurgu    ../projeler/ornek   # videoyu üretir (cikti/<ad>.mp4)
  python3 montaj.py kurgu    ../projeler/ornek --taslak   # yarı çözünürlük, hızlı önizleme

Eksik görseller için sahne numarası ve istemi yazan yer tutucu kart kullanılır;
böylece görseller gelmeden kurgu ve zamanlama denenebilir.
"""
import argparse
import json
import re
import shutil
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from ortak import hata, senaryo_oku, ses_suresi  # noqa: E402
from yazi import FONT_KLASORU, ass_olustur, etiket_png, kelime_gruplari  # noqa: E402

FORMATLAR = {"16:9": (1920, 1080), "9:16": (1080, 1920), "1:1": (1080, 1080), "4:5": (1080, 1350)}
HAREKETLER = ["yaklas", "uzaklas", "sola", "saga"]
GORSEL_UZANTI = (".png", ".jpg", ".jpeg", ".webp")
YAZI_TIPI = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"


def ff(*arglar):
    komut = ["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", *map(str, arglar)]
    sonuc = subprocess.run(komut, capture_output=True, text=True)
    if sonuc.returncode != 0:
        hata("ffmpeg başarısız:\n" + " ".join(komut)[:1500] + "\n" + sonuc.stderr[-2500:])


def gorsel_bul(p: Path, sh: dict):
    if sh.get("gorsel"):
        yol = p / sh["gorsel"]
        return yol if yol.exists() else None
    for uz in GORSEL_UZANTI:
        yol = p / "gorseller" / f"{sh['id']}{uz}"
        if yol.exists():
            return yol
    return None


def video_bul(p: Path, sh: dict):
    if sh.get("video"):
        yol = p / sh["video"]
        return yol if yol.exists() else None
    return None


def ses_bul(p: Path, sh: dict):
    yol = p / (sh.get("ses_dosyasi") or f"ses/{sh['id']}.mp3")
    if not sh.get("ses_dosyasi") and not yol.exists() and (p / f"ses/{sh['id']}.wav").exists():
        yol = p / f"ses/{sh['id']}.wav"
    return yol if yol.exists() else None


def efekt_listesi(sh: dict):
    """Sahnenin efektleri: tek nesne ya da liste. (efekt, dosya_yolu_göreli) çiftleri döndürür."""
    ef = sh.get("efekt")
    if not ef:
        return []
    liste = ef if isinstance(ef, list) else [ef]
    sonuc = []
    for k, e in enumerate(liste):
        varsayilan = f"efekt/{sh['id']}.mp3" if not isinstance(ef, list) else f"efekt/{sh['id']}_{k + 1}.mp3"
        sonuc.append((e, e.get("dosya") or varsayilan))
    return sonuc


def efekt_bul(p: Path, sh: dict):
    """Hazır efektler: (efekt, mutlak_yol) listesi."""
    return [(e, p / yol) for e, yol in efekt_listesi(sh) if (p / yol).exists()]


def muzik_bul(p: Path, s: dict):
    m = s.get("muzik") or {}
    yol = p / (m.get("dosya") or "muzik/muzik.mp3")
    return yol if m and yol.exists() else None


# ---------------------------------------------------------------- durum / istemler

def durum(a):
    p = Path(a.klasor)
    s = senaryo_oku(p)
    eksik_gorsel = 0
    print(f"{s.get('baslik', p.name)} – {len(s['sahneler'])} sahne, format {s.get('format', '16:9')}")
    for sh in s["sahneler"]:
        if video_bul(p, sh):
            g = "video ✓"
        elif gorsel_bul(p, sh):
            g = "görsel ✓"
        else:
            g = "görsel ✗"
            eksik_gorsel += 1
        sesd = ses_bul(p, sh)
        ses = f"ses ✓ {ses_suresi(sesd):.1f}sn" if sesd else ("ses ✗" if sh.get("metin") else "ses –")
        toplam_ef, hazir_ef = len(efekt_listesi(sh)), len(efekt_bul(p, sh))
        ef = f"efekt {hazir_ef}/{toplam_ef}" if toplam_ef else ""
        print(f"  {sh['id']:<6} {g:<10} {ses:<14} {ef}")
    if s.get("muzik"):
        print("  müzik", "✓" if muzik_bul(p, s) else "✗")
    if eksik_gorsel:
        print(f"\n{eksik_gorsel} görsel eksik → `montaj.py istemler` ile Gemini istemlerini çıkar.")


def istemler(a):
    p = Path(a.klasor)
    s = senaryo_oku(p)
    fmt = s.get("format", "16:9")
    stil = s.get("stil", "")
    satirlar = [f"# {s.get('baslik', p.name)} – Gemini görsel istemleri", "",
                f"Her görseli **{fmt}** en-boy oranında üret ve belirtilen adla kaydet.",
                "Görselleri sohbete yükleyebilir ya da `gorseller/` klasörüne koyabilirsin.", ""]
    if stil:
        satirlar += [f"**Ortak stil (her isteme ekle):** {stil}", ""]
    for sh in s["sahneler"]:
        if video_bul(p, sh) or gorsel_bul(p, sh):
            continue
        istem = sh.get("gorsel_istemi") or "(istem yazılmamış)"
        tam = f"{istem}. {stil}".strip() if stil else istem
        satirlar += [f"## {sh['id']} → `gorseller/{sh['id']}.png`", "", "```", f"{tam} Aspect ratio {fmt}.", "```", ""]
        if sh.get("metin"):
            satirlar += [f"_Bu sahnede söylenen: {sh['metin']}_", ""]
    hedef = p / "gorsel-istemleri.md"
    hedef.write_text("\n".join(satirlar), encoding="utf-8")
    print(hedef)


# ---------------------------------------------------------------- altyazı

def kelimeler_hizalamadan(hizalama: dict):
    harfler = hizalama["characters"]
    bas = hizalama["character_start_times_seconds"]
    son = hizalama["character_end_times_seconds"]
    kelimeler, kelime, k_bas, k_son = [], "", None, None
    for h, t0, t1 in zip(harfler, bas, son):
        if h.isspace():
            if kelime:
                kelimeler.append((kelime, k_bas, k_son))
            kelime, k_bas = "", None
            continue
        if k_bas is None:
            k_bas = t0
        kelime += h
        k_son = t1
    if kelime:
        kelimeler.append((kelime, k_bas, k_son))
    return kelimeler


def kelimeler_tahmini(metin: str, sure: float):
    parcalar = metin.split()
    toplam = sum(len(k) + 1 for k in parcalar) or 1
    t, sonuc = 0.0, []
    for k in parcalar:
        d = sure * (len(k) + 1) / toplam
        sonuc.append((k, t, t + d))
        t += d
    return sonuc


def grupla(kelimeler, en_cok_kelime=6, en_cok_harf=40):
    gruplar, simdiki = [], []
    for k in kelimeler:
        uzunluk = sum(len(x[0]) + 1 for x in simdiki) + len(k[0])
        if simdiki and (len(simdiki) >= en_cok_kelime or uzunluk > en_cok_harf):
            gruplar.append(simdiki)
            simdiki = []
        simdiki.append(k)
        if re.search(r"[.!?…]$", k[0]):
            gruplar.append(simdiki)
            simdiki = []
    if simdiki:
        gruplar.append(simdiki)
    return [(" ".join(x[0] for x in g), g[0][1], g[-1][2]) for g in gruplar]


def zaman(t: float):
    t = max(0.0, t)
    ms = int(round(t * 1000))
    return f"{ms // 3600000:02d}:{ms // 60000 % 60:02d}:{ms // 1000 % 60:02d},{ms % 1000:03d}"


# ---------------------------------------------------------------- sahne klipleri

def yerlesim_zinciri(W, H, yerlesim):
    if yerlesim == "sigdir":
        return (f"split[a][b];[a]scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H},"
                f"boxblur=30:3,eq=brightness=-0.08[bg];[b]scale={W}:{H}:force_original_aspect_ratio=decrease[fg];"
                f"[bg][fg]overlay=(W-w)/2:(H-h)/2")
    return f"scale={W}:{H}:force_original_aspect_ratio=increase:flags=lanczos,crop={W}:{H}"


def hareket_ifadesi(hareket, N, guc=0.12):
    orta_x, orta_y = "iw/2-(iw/zoom/2)", "ih/2-(ih/zoom/2)"
    if hareket == "yaklas":
        return f"1+{guc}*on/{N}", orta_x, orta_y
    if hareket == "uzaklas":
        return f"{1 + guc}-{guc}*on/{N}", orta_x, orta_y
    if hareket == "sola":
        return f"{1 + guc}", f"(iw-iw/zoom)*on/{N}", orta_y
    if hareket == "saga":
        return f"{1 + guc}", f"(iw-iw/zoom)*(1-on/{N})", orta_y
    return "1", "0", "0"


def sahne_klibi(p, sh, sira, sure, W, H, fps, calisma: Path, kodlama, ek_filtre="", etiket_stilleri=None):
    cikti = calisma / f"sahne_{sira:03d}.mp4"
    N = max(1, round(sure * fps))
    yerlesim = sh.get("yerlesim", "doldur")
    son = ",".join(([ek_filtre] if ek_filtre else []) + [f"fps={fps}", "format=yuv420p"])
    ek_girdi, cikis = [], "[v]"
    if sh.get("yazi"):
        stil = sh.get("yazi_stili", "klasik")
        stil = (etiket_stilleri or {}).get(stil, stil)
        png = etiket_png(sh["yazi"], W, calisma / f"etiket_{sira:03d}.png", stil)
        konum = sh.get("yazi_konum", "alt")
        y = str(round(H * konum)) if isinstance(konum, (int, float)) else \
            {"ust": str(round(H * 0.13)), "orta": "(H-h)/2"}.get(konum, str(round(H * 0.60)))
        ek_girdi = ["-loop", 1, "-i", png]
        belir = "fade=t=in:st=0.08:d=0.3:alpha=1," if sh.get("yazi_belirme", True) else ""
        cikis = f"[b];[1:v]format=rgba,{belir}null[t];" \
                f"[b][t]overlay=(W-w)/2:{y}:shortest=1,format=yuv420p[v]"
    video, gorsel = video_bul(p, sh), gorsel_bul(p, sh)
    if video:
        bas = float(sh.get("video_baslangic", 0))
        hiz = float(sh.get("hiz", 1))
        k = sh.get("kadraj")
        if k:  # videoda bir noktaya yakınlaş; zoom_son verilirse sahne boyunca yavaşça ilerler
            z0 = float(k.get("zoom", 1.25))
            z1 = float(k.get("zoom_son", z0))
            cx, cy = float(k.get("x", 0.5)), float(k.get("y", 0.5))
            zincir = (f"fps={fps},{yerlesim_zinciri(W * 2, H * 2, yerlesim)},setsar=1,"
                      f"zoompan=z='{z0}+({z1 - z0})*on/{N}':x='max(0,min(iw-iw/zoom,{cx}*iw-iw/zoom/2))':"
                      f"y='max(0,min(ih-ih/zoom,{cy}*ih-ih/zoom/2))':d=1:s={W}x{H}:fps={fps}")
        else:
            zincir = yerlesim_zinciri(W, H, yerlesim)
        ff("-ss", bas, "-stream_loop", -1, "-i", video, *ek_girdi, "-t", f"{sure:.3f}",
           "-filter_complex", f"[0:v]setpts=PTS/{hiz},{zincir},setsar=1,{son}{cikis}",
           "-map", "[v]", "-an", *kodlama, cikti)
    elif gorsel:
        hareket = sh.get("hareket") or HAREKETLER[sira % len(HAREKETLER)]
        z, x, y = hareket_ifadesi(hareket, N, float(sh.get("hareket_gucu", 0.12)))
        ff("-i", gorsel, *ek_girdi, "-filter_complex",
           f"[0:v]{yerlesim_zinciri(W * 2, H * 2, yerlesim)},setsar=1,"
           f"zoompan=z='{z}':x='{x}':y='{y}':d={N}:s={W}x{H}:fps={fps},setsar=1,{son}{cikis}",
           "-map", "[v]", "-frames:v", N, *kodlama, cikti)
    else:
        kart = f"[{sh['id']}] GÖRSEL BEKLENİYOR\n\n" + (sh.get("gorsel_istemi") or "")[:160]
        satirli = "\n".join(_sar(kart, 34))
        dosya = calisma / f"kart_{sira:03d}.txt"
        dosya.write_text(satirli, encoding="utf-8")
        boyut = max(18, int(min(W, H) * 0.035))
        ff("-f", "lavfi", "-i", f"color=c=0x1f2a38:s={W}x{H}:d={sure:.3f}:r={fps}", *ek_girdi, "-filter_complex",
           f"[0:v]drawtext=fontfile={YAZI_TIPI}:textfile={dosya}:fontsize={boyut}:fontcolor=0xd8e1ea:"
           f"line_spacing={boyut // 2}:x=(w-text_w)/2:y=(h-text_h)/2,{son}{cikis}",
           "-map", "[v]", "-frames:v", N, *kodlama, cikti)
    return cikti


def _sar(metin, genislik):
    satirlar = []
    for paragraf in metin.split("\n"):
        satir = ""
        for kelime in paragraf.split():
            if len(satir) + len(kelime) + 1 > genislik and satir:
                satirlar.append(satir)
                satir = kelime
            else:
                satir = f"{satir} {kelime}".strip()
        satirlar.append(satir)
    return satirlar


# ---------------------------------------------------------------- marka ve ritim

def marka_uygula(p: Path, s: dict) -> dict:
    """senaryo["marka"] → marka.json: renkler, etiket stilleri, renk tonu, efekt sesleri, kapanış kartı."""
    if not s.get("marka"):
        return s
    yol = (p / s["marka"]).resolve()
    if not yol.exists():
        hata(f"marka dosyası yok: {yol}")
    m = json.loads(yol.read_text(encoding="utf-8"))
    kok = yol.parent
    for anahtar in ("vurgu_rengi", "kontur_rengi", "ek_filtre", "etiket_stilleri"):
        if anahtar in m and anahtar not in s:
            s[anahtar] = m[anahtar]
    for anahtar in ("gecis_sesi", "yazi_sesi"):
        if m.get(anahtar) and anahtar not in s:
            s[anahtar] = dict(m[anahtar], dosya=str(kok / m[anahtar]["dosya"]))
    k = m.get("kapanis")
    if k and s.get("kapanis", True) is not False:
        sahne = {"id": "kapanis", "gorsel": str(kok / k["gorsel"]), "yerlesim": "sigdir", "hareket": "yaklas",
                 "hareket_gucu": k.get("hareket_gucu", 0.06), "sure": k.get("sure", 2.6), "gecis": k.get("gecis", "fade")}
        if k.get("ses"):
            sahne["efekt"] = [{"dosya": str(kok / k["ses"]), "baslangic": 0.1, "seviye": k.get("ses_seviyesi", 0.9)}]
        if k.get("yazi"):
            sahne.update(yazi=k["yazi"], yazi_konum=k.get("yazi_konum", "alt"), yazi_stili=k.get("yazi_stili", "vurgu"))
        sahne.update(s.get("kapanis_ayar") or {})
        s["sahneler"] = list(s["sahneler"]) + [sahne]
    return s


def vuruslar(muzik: Path, bpm: float, toplam: float):
    """Müziğin vuruş zamanları: bpm biliniyor, faz enerji tepelerinden bulunur."""
    import numpy as np
    sr = 11025
    ham = subprocess.run(["ffmpeg", "-v", "error", "-i", str(muzik), "-ac", "1", "-ar", str(sr), "-f", "s16le", "-"],
                         capture_output=True, check=True).stdout
    x = np.frombuffer(ham, dtype=np.int16).astype(np.float32)
    pencere = 256
    n = len(x) // pencere
    enerji = np.sqrt((x[: n * pencere].reshape(n, pencere) ** 2).mean(axis=1))
    baslangic = np.maximum(0, np.diff(enerji, prepend=enerji[0]))
    adim = pencere / sr
    aralik = 60.0 / bpm
    en_iyi, faz = -1, 0.0
    for f in np.arange(0, aralik, 0.01):
        idx = ((np.arange(f, n * adim, aralik)) / adim).astype(int)
        idx = idx[idx < n]
        skor = baslangic[idx].sum()
        if skor > en_iyi:
            en_iyi, faz = skor, f
    return [faz + k * aralik for k in range(int((toplam + 5) / aralik) + 1)]


# ---------------------------------------------------------------- kurgu

def kurgu(a):
    if not shutil.which("ffmpeg"):
        hata("ffmpeg kurulu değil.")
    p = Path(a.klasor).resolve()
    s = marka_uygula(p, senaryo_oku(p))
    W, H = FORMATLAR.get(s.get("format", "16:9"), FORMATLAR["16:9"])
    fps = int(s.get("fps", 30))
    if a.taslak:
        W, H, fps = W // 2 // 2 * 2, H // 2 // 2 * 2, min(fps, 24)
    kodlama = (["-c:v", "libx264", "-preset", "ultrafast", "-crf", "28"] if a.taslak
               else ["-c:v", "libx264", "-preset", "slow", "-crf", str(s.get("crf", 18)), "-profile:v", "high"])
    gecis = s.get("gecis") or {}
    T = float(gecis.get("sure", 0.5))
    varsayilan_gecis = gecis.get("tur", "fade")
    sahneler = s["sahneler"]
    if not sahneler:
        hata("Senaryoda sahne yok.")
    if len(sahneler) == 1:
        T = 0.0

    calisma = p / ".calisma"
    if calisma.exists():
        shutil.rmtree(calisma)
    calisma.mkdir()

    # Zamanlama: sahne i, bas[i]'de başlar; önceki sahneyle Tg[i] saniye üst üste biner
    # ("gecis": "kes" → sert kesme, örtüşme yok; hız rampası için ardışık sahnelerde kullanılır).
    Tg = [0.0] + [0.0 if sh.get("gecis") == "kes" else T for sh in sahneler[1:]]
    muzik_yolu = muzik_bul(p, s)
    bpm = (s.get("muzik") or {}).get("bpm")
    vurus = vuruslar(muzik_yolu, float(bpm), 600) if (bpm and muzik_yolu and s.get("ritim", True)) else []
    plan, t = [], 0.0
    for i, sh in enumerate(sahneler):
        ses = ses_bul(p, sh)
        ssure = ses_suresi(ses) if ses else 0.0
        son_sahne = i == len(sahneler) - 1
        T_cikis = 0.0 if son_sahne else Tg[i + 1]
        # akici_ses: tek çekimden bölünmüş sesler boşluksuz art arda gelir (doğal akış)
        akici = bool(s.get("akici_ses"))
        on = 0.35 if i == 0 else Tg[i] + (0.0 if akici else 0.1)
        on = float(sh.get("ses_on", on))
        kuyruk = 0.0 if akici else 0.35
        gerekli = on + ssure + kuyruk + (T_cikis if not son_sahne else 0.6)
        varsayilan = 3.5
        vid = video_bul(p, sh)
        if vid and not sh.get("sure"):
            kalan = ses_suresi(vid) - float(sh.get("video_baslangic", 0))
            varsayilan = max(1.0, min(15.0, kalan / float(sh.get("hiz", 1))))
        if ses:
            sure = max(float(sh.get("sure") or 0), gerekli, 1.5)
        else:
            sure = float(sh.get("sure") or varsayilan)
        # Ritim: kesme anını bir sonraki müzik vuruşuna kadar uzat (görüntü yetiyorsa).
        if vurus and not (akici and ses) and not son_sahne and sh.get("ritim", True) and sahneler[i + 1].get("gecis") != "kes":
            kesme = t + sure - T_cikis / 2
            sonraki = next((v for v in vurus if v >= kesme - 0.02), None)
            en_fazla = 99.0
            if vid:
                kaynak_son = float(sh.get("video_bitis") or ses_suresi(vid))
                en_fazla = (kaynak_son - float(sh.get("video_baslangic", 0))) / float(sh.get("hiz", 1)) - 0.02
            if sonraki is not None and sonraki - kesme <= 0.7 * (60.0 / float(bpm)):
                sure = min(sure + max(0.0, sonraki - kesme), max(sure, en_fazla))
        plan.append({"sh": sh, "bas": t, "sure": sure, "ses": ses, "ses_bas": t + on, "ses_sure": ssure,
                     "T_giris": Tg[i]})
        t += sure - T_cikis
    toplam = plan[-1]["bas"] + plan[-1]["sure"]

    print(f"{len(plan)} sahne, toplam {toplam:.1f} sn, {W}x{H} @ {fps}fps")
    klipler = []
    for i, pl in enumerate(plan):
        print(f"  sahne {pl['sh']['id']} ({pl['sure']:.1f} sn)…", flush=True)
        klipler.append(sahne_klibi(p, pl["sh"], i, pl["sure"], W, H, fps, calisma, kodlama, s.get("ek_filtre", ""),
                                   s.get("etiket_stilleri")))

    # Altyazı
    srt, ass_gruplari, sayilar, ek_efektler = [], [], [], []
    for pl in plan:  # ekranda beliren sayılar: sahneye göre saniye ya da seslendirmedeki bir kelimeye göre
        sh = pl["sh"]
        for e in sh.get("sayilar", []):
            t0 = pl["bas"] + float(e.get("baslangic", 0))
            if e.get("kelime") and pl["ses"] and pl["ses"].with_suffix(".json").exists():
                kel = kelimeler_hizalamadan(json.loads(pl["ses"].with_suffix(".json").read_text(encoding="utf-8")))
                aranan = e["kelime"].lower()
                for k, b0, _ in kel:
                    if k.lower().strip(".,!?…:;").startswith(aranan):
                        t0 = pl["ses_bas"] + b0
                        break
            x, y = e.get("konum", sh.get("sayi_konum", [0.5, 0.42]))
            sayilar.append((t0, t0 + float(e.get("sure", 0.9)), x, y, e["metin"], e.get("renk"), e.get("boyut")))
            if e.get("efekt"):
                ek_efektler.append((p / e["efekt"], t0, float(e.get("efekt_seviye", 0.8))))
    for i, pl in enumerate(plan):
        if i and pl["T_giris"] > 0 and s.get("gecis_sesi"):
            g = s["gecis_sesi"]
            ek_efektler.append((Path(g["dosya"]), max(0.0, pl["bas"] + pl["T_giris"] / 2 - float(g.get("on", 0.18))),
                                float(g.get("seviye", 0.5))))
        if pl["sh"].get("yazi") and s.get("yazi_sesi"):
            y = s["yazi_sesi"]
            ek_efektler.append((Path(y["dosya"]), pl["bas"] + 0.08, float(y.get("seviye", 0.4))))
    g = s.get("giris_yazisi")
    if g:
        from yazi import giris_olaylari
        _, _, (y0, y1) = giris_olaylari(g, W, H)
        if g.get("ses"):
            ek_efektler.append((p / g["ses"], y0, float(g.get("ses_seviyesi", 0.7))))
        if s.get("yazi_sesi"):
            ek_efektler.append((Path(s["yazi_sesi"]["dosya"]), y1, float(s["yazi_sesi"].get("seviye", 0.4)) + 0.2))
    if any(pl["sh"]["id"] == "kapanis" for pl in plan):
        s["_muzik_bitis"] = next(pl["bas"] for pl in plan if pl["sh"]["id"] == "kapanis") + 0.6
    if s.get("altyazi", True):
        for pl in plan:
            sh = pl["sh"]
            if not sh.get("metin") or sh.get("altyazi") is False:
                continue
            hiz = pl["ses"].with_suffix(".json") if pl["ses"] else None
            if hiz and hiz.exists() and not sh.get("okunus"):
                kel = kelimeler_hizalamadan(json.loads(hiz.read_text(encoding="utf-8")))
            else:
                kel = kelimeler_tahmini(sh["metin"], pl["ses_sure"] or max(1.0, pl["sure"] - T - 0.5))
            for metin, b0, b1 in grupla(kel):
                srt.append((pl["ses_bas"] + b0, pl["ses_bas"] + b1 + 0.15, metin))
            for grup in kelime_gruplari(kel):
                ass_gruplari.append([(k, pl["ses_bas"] + b0, pl["ses_bas"] + b1) for k, b0, b1 in grup])
    ass_gruplari.sort(key=lambda g: g[0][1])
    srt.sort()
    for i in range(len(srt) - 1):  # üst üste binmeyi önle
        if srt[i][1] > srt[i + 1][0]:
            srt[i] = (srt[i][0], srt[i + 1][0] - 0.02, srt[i][2])
    srt_yolu = calisma / "altyazi.srt"
    srt_yolu.write_text("\n".join(f"{i + 1}\n{zaman(b0)} --> {zaman(b1)}\n{m}\n" for i, (b0, b1, m) in enumerate(srt)),
                        encoding="utf-8")

    # Ses karışımı
    ses_yolu = calisma / "karisim.m4a"
    ses_karisimi(p, s, plan, toplam, ses_yolu, ek_efektler)

    # Birleştirme + geçişler + altyazı + ses
    girdiler, filtre = [], []
    for k in klipler:
        girdiler += ["-i", k]
    onceki = "[a0]"
    filtre.append(f"[0:v]settb=1/{fps * 1000}[a0]")
    for i in range(1, len(klipler)):
        tur = plan[i]["sh"].get("gecis") or varsayilan_gecis
        etiket = f"[x{i}]"
        if plan[i]["T_giris"] > 0:
            filtre.append(f"[{i}:v]settb=1/{fps * 1000}[g{i}]")
            filtre.append(f"{onceki}[g{i}]xfade=transition={tur}:duration={plan[i]['T_giris']}:"
                          f"offset={plan[i]['bas']:.3f}{etiket}")
        else:
            filtre.append(f"{onceki}[{i}:v]concat=n=2:v=1:a=0,settb=1/{fps * 1000}{etiket}")
        onceki = etiket
    if ass_gruplari or sayilar or s.get("giris_yazisi"):
        ass_yolu = ass_olustur(ass_gruplari, W, H, calisma / "altyazi.ass",
                               vurgu=s.get("vurgu_rengi", "#FFD84D"), alttan=s.get("altyazi_yukseklik"),
                               sayilar=sayilar, kontur=s.get("kontur_rengi", "#141414"), giris=s.get("giris_yazisi"))

        def kac(x):
            return str(x).replace("\\", "/").replace(":", r"\:").replace("'", r"\'")
        filtre.append(f"{onceki}subtitles='{kac(ass_yolu)}':fontsdir='{kac(FONT_KLASORU)}'[vs]")
        onceki = "[vs]"
    filtre.append(f"{onceki}format=yuv420p[vout]")
    ses_girdi = len(klipler)
    cikti_klasoru = p / "cikti"
    cikti_klasoru.mkdir(exist_ok=True)
    ad = "taslak" if a.taslak else re.sub(r"[^a-z0-9]+", "-", s.get("baslik", "video").lower()
                                           .translate(str.maketrans("çğıöşüâî", "cgiosuai"))).strip("-") or "video"
    hedef = cikti_klasoru / f"{ad}.mp4"
    print("  birleştiriliyor…", flush=True)
    ff(*girdiler, "-i", ses_yolu, "-filter_complex", ";".join(filtre), "-map", "[vout]", "-map", f"{ses_girdi}:a",
       *kodlama, "-c:a", "aac", "-b:a", "192k", "-t", f"{toplam:.3f}", "-movflags", "+faststart", hedef)
    shutil.copy(srt_yolu, cikti_klasoru / f"{ad}.srt")

    # Her sahnenin ortasından bir kare: hızlı görsel kontrol için kontak sayfası
    kareler = cikti_klasoru / f"{ad}-kareler.jpg"
    for i, pl in enumerate(plan):
        ff("-ss", f"{pl['bas'] + pl['sure'] / 2:.2f}", "-i", hedef, "-frames:v", 1, "-vf", "scale=480:-2",
           calisma / f"kare_{i:03d}.png")
    sutun = min(4, len(plan))
    satir = (len(plan) + sutun - 1) // sutun
    ff("-framerate", 1, "-i", calisma / "kare_%03d.png", "-vf", f"tile={sutun}x{satir}:padding=6:color=white",
       "-frames:v", 1, kareler)
    if not a.calismayi_tut:
        shutil.rmtree(calisma)
    print(f"✓ {hedef}  ({toplam:.1f} sn)\n✓ {kareler}")


def ses_var_mi(dosya: Path) -> bool:
    cikti = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "a", "-show_entries", "stream=index",
                            "-of", "csv=p=0", str(dosya)], capture_output=True, text=True).stdout.strip()
    return bool(cikti)


def ses_karisimi(p, s, plan, toplam, hedef, ek_efektler=()):
    girdiler, filtre, sesler, efektler = [], [], [], []
    n = 0
    for yol, t0, seviye in ek_efektler:
        girdiler += ["-i", yol]
        ms = int(t0 * 1000)
        filtre.append(f"[{n}:a]aresample=44100,aformat=channel_layouts=stereo,volume={seviye},adelay={ms}|{ms}[e{n}]")
        efektler.append(f"[e{n}]")
        n += 1
    for pl in plan:
        if pl["ses"]:
            girdiler += ["-i", pl["ses"]]
            ms = int(pl["ses_bas"] * 1000)
            filtre.append(f"[{n}:a]aresample=44100,aformat=channel_layouts=stereo,adelay={ms}|{ms}[s{n}]")
            sesler.append(f"[s{n}]")
            n += 1
        sh = pl["sh"]
        vid = video_bul(p, sh)
        klip_sesi = float(sh.get("klip_sesi", 0))
        hiz = float(sh.get("hiz", 1))
        if vid and klip_sesi > 0 and 0.5 <= hiz <= 2 and ses_var_mi(vid):
            girdiler += ["-ss", float(sh.get("video_baslangic", 0)), "-stream_loop", -1, "-i", vid]
            ms = int(pl["bas"] * 1000)
            filtre.append(f"[{n}:a]aresample=44100,aformat=channel_layouts=stereo,atempo={hiz},atrim=0:{pl['sure']:.3f},"
                          f"volume={klip_sesi},afade=t=in:d=0.15,afade=t=out:st={max(0, pl['sure'] - 0.3):.3f}:d=0.3,"
                          f"adelay={ms}|{ms}[e{n}]")
            efektler.append(f"[e{n}]")
            n += 1
        for ef, ef_yol in efekt_bul(p, pl["sh"]):
            girdiler += ["-i", ef_yol]
            ms = int((pl["bas"] + float(ef.get("baslangic", 0))) * 1000)
            filtre.append(f"[{n}:a]aresample=44100,aformat=channel_layouts=stereo,volume={ef.get('seviye', 0.8)},"
                          f"adelay={ms}|{ms}[e{n}]")
            efektler.append(f"[e{n}]")
            n += 1
    katmanlar = []
    if sesler:
        filtre.append(f"{''.join(sesler)}amix=inputs={len(sesler)}:normalize=0,asplit=2[konusma][yan]")
        katmanlar.append("[konusma]")
    if efektler:
        filtre.append(f"{''.join(efektler)}amix=inputs={len(efektler)}:normalize=0,acompressor=threshold=0.08:ratio=6:attack=1:release=60:makeup=1,alimiter=limit=0.35:attack=1:release=40[efektler]")
        katmanlar.append("[efektler]")
    muzik = muzik_bul(p, s)
    if muzik:
        m = s["muzik"]
        girdiler += ["-stream_loop", -1, "-i", muzik]
        muzik_son = min(toplam, float(s.get("_muzik_bitis", toplam)))
        bitis = max(0.0, muzik_son - 2.0)
        filtre.append(f"[{n}:a]aresample=44100,aformat=channel_layouts=stereo,atrim=0:{toplam:.3f},"
                      f"volume={m.get('seviye', 0.25)},afade=t=in:d=1,afade=t=out:st={bitis:.3f}:d=2.0[m0]")
        if sesler and m.get("kis", True):
            filtre.append("[m0][yan]sidechaincompress=threshold=0.02:ratio=6:attack=30:release=500[muzik]")
        else:
            if sesler:
                filtre.append("[yan]anullsink")
            filtre.append("[m0]anull[muzik]")
        katmanlar.append("[muzik]")
        n += 1
    elif sesler:
        filtre.append("[yan]anullsink")
    if not katmanlar:
        ff("-f", "lavfi", "-i", "anullsrc=r=44100:cl=stereo", "-t", f"{toplam:.3f}", "-c:a", "aac", hedef)
        return
    filtre.append(f"{''.join(katmanlar)}amix=inputs={len(katmanlar)}:normalize=0,"
                  f"apad,atrim=0:{toplam:.3f},loudnorm=I={s.get('ses_yuksekligi', -14)}:TP=-1.5:LRA=11,"
                  f"aresample=44100[out]")
    ham = hedef.with_name("karisim_ham.wav")
    ff(*girdiler, "-filter_complex", ";".join(filtre), "-map", "[out]", ham)
    # İkinci geçiş: tek geçişli loudnorm tepe sınırına takılırsa hedefin altında kalır; ölç, kazancı ekle, sınırla.
    hedef_lufs = float(s.get("ses_yuksekligi", -14))
    olcum = subprocess.run(["ffmpeg", "-hide_banner", "-i", str(ham), "-af", "ebur128", "-f", "null", "-"],
                           capture_output=True, text=True).stderr
    m = re.findall(r"I:\s+(-?[\d.]+) LUFS", olcum)
    fark = (hedef_lufs - float(m[-1])) if m else 0.0
    af = f"volume={fark:.2f}dB,alimiter=limit=0.74:attack=2:release=50:level=0" if fark > 0.4 else "anull"
    ff("-i", ham, "-af", af, "-c:a", "aac", "-b:a", "192k", hedef)


def kapak(a):
    """Instagram kapağı: videodan bir kare + Classic etiket. Profil ızgarası 3:4 kırptığı için yazı ortada."""
    p = Path(a.klasor).resolve()
    s = marka_uygula(p, senaryo_oku(p))
    stiller = s.get("etiket_stilleri") or {}
    k = s.get("kapak") or hata("senaryoda 'kapak' alanı yok: {video, zaman, yazi}")
    W, H = FORMATLAR.get(s.get("format", "9:16"), FORMATLAR["9:16"])
    (p / "cikti").mkdir(exist_ok=True)
    kare = p / "cikti" / "_kare.png"
    ek = s.get("ek_filtre", "")
    ff("-ss", k.get("zaman", 0), "-i", p / k["video"], "-frames:v", 1, "-vf",
       f"{yerlesim_zinciri(W, H, 'doldur')}" + (f",{ek}" if ek else ""), kare)
    from PIL import Image
    taban = Image.open(kare).convert("RGBA")
    etiket = Image.open(etiket_png(k["yazi"], W, p / "cikti" / "_etiket.png", stiller.get(k.get("stil", "klasik"), k.get("stil", "klasik"))))
    taban.alpha_composite(etiket, ((W - etiket.width) // 2, round(H * float(k.get("y", 0.30)))))
    if k.get("alt_yazi"):
        alt_stil = k.get("alt_stil", "koyu")
        alt = Image.open(etiket_png(k["alt_yazi"], W, p / "cikti" / "_alt.png", stiller.get(alt_stil, alt_stil)))
        taban.alpha_composite(alt, ((W - alt.width) // 2, round(H * float(k.get("alt_y", 0.72)))))
    hedef = p / "cikti" / "kapak.jpg"
    taban.convert("RGB").save(hedef, quality=93)
    for x in ("_kare.png", "_etiket.png", "_alt.png"):
        (p / "cikti" / x).unlink(missing_ok=True)
    print(hedef)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    alt = ap.add_subparsers(dest="komut", required=True)
    x = alt.add_parser("durum"); x.add_argument("klasor"); x.set_defaults(f=durum)
    x = alt.add_parser("istemler"); x.add_argument("klasor"); x.set_defaults(f=istemler)
    x = alt.add_parser("kapak"); x.add_argument("klasor"); x.set_defaults(f=kapak)
    x = alt.add_parser("kurgu"); x.add_argument("klasor"); x.add_argument("--taslak", action="store_true")
    x.add_argument("--calismayi-tut", action="store_true", help="ara dosyaları (.calisma) silme")
    x.set_defaults(f=kurgu)
    a = ap.parse_args()
    a.f(a)


if __name__ == "__main__":
    main()
