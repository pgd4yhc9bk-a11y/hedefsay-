"""Ekran yazıları: Instagram 'Classic' tarzı etiketler (PNG) ve kelime kelime vurgulu altyazılar (ASS).

Araştırma (Aralık 2026): Reels'te en yaygın altyazı stili kalın geometrik sans-serif (Poppins / Montserrat),
beyaz yazı + koyu kontur, o an söylenen kelime tek bir vurgu rengiyle; 2–3 kelimelik gruplar.
Kanca/etiket yazılarında Instagram'ın 'Classic' stili: yuvarlak köşeli beyaz kutu içinde koyu yazı.
"""
import re
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter, ImageFont

FONT_KLASORU = Path(__file__).resolve().parent.parent / "fontlar"
ETIKET_FONTU = FONT_KLASORU / "Poppins-Bold.ttf"
ALTYAZI_FONTU = "Poppins ExtraBold"

ETIKET_STILLERI = {
    "klasik": {"zemin": (255, 255, 255, 245), "yazi": (22, 22, 22, 255)},   # Instagram Classic: beyaz kutu
    "koyu": {"zemin": (18, 18, 18, 205), "yazi": (255, 255, 255, 255)},
    "sari": {"zemin": (255, 216, 77, 250), "yazi": (22, 22, 22, 255)},
}


def _satirlara_bol(metin, font, en_genis):
    satirlar = []
    for paragraf in metin.split("\n"):
        satir = ""
        for kelime in paragraf.split():
            aday = f"{satir} {kelime}".strip()
            if satir and font.getlength(aday) > en_genis:
                satirlar.append(satir)
                satir = kelime
            else:
                satir = aday
        if satir:
            satirlar.append(satir)
    return satirlar


def etiket_png(metin: str, W: int, hedef: Path, stil: str = "klasik") -> Path:
    """Her satır için yuvarlak köşeli kutu çizilmiş, saydam arka planlı PNG üretir."""
    if isinstance(stil, dict):  # marka stili: {"zemin": "#hex", "yazi": "#hex"}
        renk = {k: tuple(int(v.lstrip("#")[i:i + 2], 16) for i in (0, 2, 4)) + (250,) for k, v in stil.items()}
    else:
        renk = ETIKET_STILLERI.get(stil, ETIKET_STILLERI["klasik"])
    boyut = round(W * 0.058)
    font = ImageFont.truetype(str(ETIKET_FONTU), boyut)
    satirlar = _satirlara_bol(metin, font, W * 0.80)
    pad_x, pad_y = round(boyut * 0.55), round(boyut * 0.30)
    yaricap = round(boyut * 0.40)
    yukseklik_satir = round(boyut * 1.18) + 2 * pad_y
    golge = round(boyut * 0.35)
    genislikler = [font.getlength(s) + 2 * pad_x for s in satirlar]
    gen = int(max(genislikler)) + 2 * golge
    yuk = yukseklik_satir * len(satirlar) - (len(satirlar) - 1) * round(pad_y * 0.9) + 2 * golge
    katman = Image.new("RGBA", (gen, yuk), (0, 0, 0, 0))
    golge_katmani = Image.new("RGBA", (gen, yuk), (0, 0, 0, 0))
    ciz, gciz = ImageDraw.Draw(katman), ImageDraw.Draw(golge_katmani)
    y = golge
    kutular = []
    for satir, g in zip(satirlar, genislikler):
        x0 = (gen - g) / 2
        kutu = (x0, y, x0 + g, y + yukseklik_satir)
        kutular.append((satir, kutu))
        gciz.rounded_rectangle((kutu[0], kutu[1] + golge * 0.35, kutu[2], kutu[3] + golge * 0.35),
                               yaricap, fill=(0, 0, 0, 70))
        y += yukseklik_satir - round(pad_y * 0.9)
    golge_katmani = golge_katmani.filter(ImageFilter.GaussianBlur(golge * 0.45))
    for satir, kutu in kutular:
        ciz.rounded_rectangle(kutu, yaricap, fill=renk["zemin"])
        ciz.text(((kutu[0] + kutu[2]) / 2, (kutu[1] + kutu[3]) / 2), satir, font=font, fill=renk["yazi"], anchor="mm")
    sonuc = Image.alpha_composite(golge_katmani, katman)
    hedef.parent.mkdir(parents=True, exist_ok=True)
    sonuc.save(hedef)
    return hedef


# ---------------------------------------------------------------- ASS altyazı

def _ass_renk(hex_renk: str) -> str:
    h = hex_renk.lstrip("#")
    r, g, b = h[0:2], h[2:4], h[4:6]
    return f"&H00{b}{g}{r}&".upper()


def _ass_zaman(t: float) -> str:
    t = max(0.0, t)
    cs = int(round(t * 100))
    return f"{cs // 360000}:{cs // 6000 % 60:02d}:{cs // 100 % 60:02d}.{cs % 100:02d}"


def _kacis(metin: str) -> str:
    return metin.replace("\\", "").replace("{", "(").replace("}", ")")


def kelime_gruplari(kelimeler, en_cok_kelime=3, en_cok_harf=18):
    """[(kelime, bas, son)] → kısa gruplar; noktalama işaretinden sonra grup biter."""
    gruplar, simdiki = [], []
    for k in kelimeler:
        uzunluk = sum(len(x[0]) + 1 for x in simdiki) + len(k[0])
        if simdiki and (len(simdiki) >= en_cok_kelime or uzunluk > en_cok_harf):
            gruplar.append(simdiki)
            simdiki = []
        simdiki.append(k)
        if re.search(r"[.!?…:,]$", k[0]):
            gruplar.append(simdiki)
            simdiki = []
    if simdiki:
        gruplar.append(simdiki)
    return gruplar


OYUNCAK_RENKLERI = ["#FF7A2F", "#8BC34A", "#FFD84D", "#4FC3F7", "#B388FF", "#FF5C8A"]


def giris_olaylari(g: dict, W, H, kontur="#2E1C12"):
    """Daktilo efektiyle yazılan, harf harf renkli giriş başlığı. g: {metin (\\n satır), baslangic, hiz (harf/sn),
    bitis, y (oran), boyut (W oranı), renkler, vurgu_satiri: {satır_no: boyut_carpani}}."""
    renkler = g.get("renkler") or OYUNCAK_RENKLERI
    satirlar = g["metin"].split("\n")
    t0, hiz = float(g.get("baslangic", 0.15)), float(g.get("hiz", 20))
    bitis = float(g.get("bitis", t0 + 4))
    carpan = {int(k): float(v) for k, v in (g.get("vurgu_satiri") or {}).items()}
    harfler = []  # (satır, karakter, renk)
    ri = 0
    for si, satir in enumerate(satirlar):
        for ch in satir:
            harfler.append((si, ch, renkler[ri % len(renkler)] if ch.strip() else None))
            if ch.strip():
                ri += 1
    gorunur = [i for i, (_, ch, _) in enumerate(harfler) if ch.strip()]
    adim = 1.0 / hiz
    yaz_son = t0 + len(gorunur) * adim

    def metin(n):  # ilk n görünür harf açık, kalanlar saydam (yerleşim sabit kalsın)
        parca, sinir = [], (gorunur[n - 1] if n else -1)
        for i, (si, ch, renk) in enumerate(harfler):
            if i and harfler[i - 1][0] != si:
                parca.append("\\N")
                if si in carpan:
                    parca.append("{\\fs%d}" % round(W * float(g.get("boyut", 0.08)) * carpan[si]))
            alfa = "&H00&" if i <= sinir else "&HFF&"
            renk_k = f"\\c{_ass_renk(renk)}" if renk else ""
            parca.append("{\\alpha%s%s}%s" % (alfa, renk_k, _kacis(ch)))
        return "".join(parca)

    konum = "{\\an8\\pos(%d,%d)}" % (W // 2, round(H * float(g.get("y", 0.1))))
    olaylar = []
    for n in range(1, len(gorunur) + 1):
        bas = t0 + (n - 1) * adim
        son = bas + adim if n < len(gorunur) else yaz_son
        olaylar.append(f"Dialogue: 2,{_ass_zaman(bas)},{_ass_zaman(son)},Giris,,0,0,0,,{konum}{metin(n)}")
    zipla = "{\\an8\\pos(%d,%d)\\fad(0,300)\\t(0,120,\\fscx110\\fscy110)\\t(120,260,\\fscx100\\fscy100)}" % (
        W // 2, round(H * float(g.get("y", 0.1))))
    olaylar.append(f"Dialogue: 2,{_ass_zaman(yaz_son)},{_ass_zaman(bitis)},Giris,,0,0,0,,{zipla}{metin(len(gorunur))}")
    stil = (f"Style: Giris,{ALTYAZI_FONTU},{round(W * float(g.get('boyut', 0.08)))},&H00FFFFFF,&H00FFFFFF,"
            f"{_ass_renk(kontur)},&H64000000,0,0,0,0,100,100,1,0,1,{max(4, round(W * 0.009))},"
            f"{max(2, round(W * 0.005))},8,0,0,0,1")
    return stil, olaylar, (t0, yaz_son)


def ass_olustur(gruplar_zamanli, W, H, hedef: Path, vurgu="#FFD84D", alttan=None, sayilar=None,
                kontur="#141414", giris=None) -> Path:
    """gruplar_zamanli: [[(kelime, mutlak_bas, mutlak_son), ...], ...]
    sayilar: [(bas, son, x_oran, y_oran, metin)] – ekranda "pop" ile beliren büyük sayı/kısa yazılar."""
    dikey = H > W
    boyut = round(W * (0.11 if dikey else 0.062))  # Poppins satır payı büyük: görünen harf ≈ boyut/1.4
    kalinlik = max(3, round(boyut * 0.07))
    golge = max(1, round(boyut * 0.03))
    if alttan is None:
        alttan = round(H * (0.27 if dikey else 0.08))
    vurgu_ass, beyaz = _ass_renk(vurgu), "&H00FFFFFF&"
    satirlar = [
        "[Script Info]", "ScriptType: v4.00+", f"PlayResX: {W}", f"PlayResY: {H}", "WrapStyle: 0",
        "ScaledBorderAndShadow: yes", "",
        "[V4+ Styles]",
        "Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, "
        "Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, "
        "MarginR, MarginV, Encoding",
        f"Style: Kelime,{ALTYAZI_FONTU},{boyut},&H00FFFFFF,&H00FFFFFF,{_ass_renk(kontur)},&H78000000,0,0,0,0,100,100,0,0,1,"
        f"{kalinlik},{golge},2,{round(W * 0.07)},{round(W * 0.07)},{alttan},1",
        f"Style: Sayi,{ALTYAZI_FONTU},{round(W * 0.30)},{vurgu_ass},&H00FFFFFF,&H00141414,&H64000000,0,0,0,0,100,100,0,0,1,"
        f"{round(W * 0.016)},{round(W * 0.006)},5,0,0,0,1",
    ]
    giris_olay = []
    if giris:
        stil, giris_olay, _ = giris_olaylari(giris, W, H, kontur)
        satirlar.append(stil)
    satirlar += ["", "[Events]", "Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text"]
    satirlar += giris_olay
    for gi, grup in enumerate(gruplar_zamanli):
        grup_sonu = grup[-1][2] + 0.15
        if gi + 1 < len(gruplar_zamanli):
            grup_sonu = min(grup_sonu, gruplar_zamanli[gi + 1][0][1] - 0.01)
        for j, (_, k_bas, _) in enumerate(grup):
            bas = grup[0][1] if j == 0 else k_bas
            son = grup[j + 1][1] if j + 1 < len(grup) else grup_sonu
            if son <= bas:
                continue
            parcalar = []
            for i, (kelime, _, _) in enumerate(grup):
                k = _kacis(kelime)
                parcalar.append(f"{{\\c{vurgu_ass}}}{k}{{\\c{beyaz}}}" if i == j else k)
            pop = "{\\fscx86\\fscy86\\t(0,110,\\fscx100\\fscy100)}" if j == 0 else ""
            satirlar.append(f"Dialogue: 0,{_ass_zaman(bas)},{_ass_zaman(son)},Kelime,,0,0,0,,{pop}{' '.join(parcalar)}")
    for olay in (sayilar or []):
        bas, son, xo, yo, metin = olay[:5]
        renk = olay[5] if len(olay) > 5 else None
        boyut_orani = olay[6] if len(olay) > 6 else None
        ek = (f"\\c{_ass_renk(renk)}" if renk else "") + (f"\\fs{round(W * boyut_orani)}" if boyut_orani else "")
        anim = ("{\\an5\\pos(%d,%d)%s\\fad(0,180)\\fscx30\\fscy30\\t(0,130,\\fscx118\\fscy118)"
                "\\t(130,240,\\fscx100\\fscy100)}" % (round(W * xo), round(H * yo), ek))
        satirlar.append(f"Dialogue: 1,{_ass_zaman(bas)},{_ass_zaman(son)},Sayi,,0,0,0,,{anim}{_kacis(metin)}")
    hedef.write_text("\n".join(satirlar) + "\n", encoding="utf-8")
    return hedef
