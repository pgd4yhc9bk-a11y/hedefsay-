"""Aktivite kupu (busy cube) - 0-3 yas, tamamen plastik, yapistirmali.

Yapi
----
* Govde: 100 mm kup, ortadan (z=0) ikiye bolunmus. Iki yarim AYNI parcadir,
  ikisi de dis yuzu tablaya gelecek sekilde basilir (destek gerekmez).
* 6 panel ICERIDEN takilir: panelin flansi govdenin 45 derece pahli
  acikligina oturur, disari cikamaz. Paneller yerlestirilir, iki yarim
  pimlerle hizalanip yapistirilir. Cocuk acamaz.
* Butun hareketli parcalar tutsaktir: on yuzdeki parcanin mili panelden
  gecer, arkadan buyuk bir tutucu mile yapistirilir.

Koordinatlar
------------
Panel yerel: on yuz z=0, panelin arkasi z=-PANEL_T, +z disari bakar.
Mekanizma parcalari da ayni yerel koordinatta tanimlanir; montaj bunlari
kupun yuzlerine yerlestirir. Her parcanin @model'i baski yonunde dondurur.

Check: cad model dfm "$ID" --process printing --technology fdm --material pla --build-volume 256x256x256
"""

import math

import build123d as bd
from cad import model

# ---------------------------------------------------------------- olculer
KUP = model.param("kup", 100.0, min=80, max=150, unit="mm")  # kup kenari
DUVAR = 6.0          # govde duvar kalinligi
DIS_R = 8.0          # dis kenar yuvarlatma
ACIKLIK = 76.0       # yuz acikligi (duz kisim)
PAH = 3.7            # acikligin ic tarafindaki 45 derece pah
GOMME = 1.0          # panel yuzunun govde yuzunden iceride kalma miktari
KOSE_R = 4.0         # aciklik koselerinin yaricapi
BOSLUK = 0.2         # kayar gecme boslugu (her yuz)
OYUN = 0.4           # donen parcalarin eksenel oyunu
PANEL_T = GOMME * 0 + (DUVAR - GOMME) + 2.0   # 7 mm: on yuzden panel arkasina
FLANS = 83.0         # panel flans olcusu (ic tarafta)
PIM_Y = 43.0         # hizalama pimlerinin konumu
PIM_D = 3.0

# renkler
KREM, SARI, KIRMIZI, YESIL, MAVI = "#EFE6D6", "#E9C46A", "#D4735E", "#8DB596", "#7FA7C9"

# mil / tutucu ortak olculeri
MIL_D = 6.0                       # pim ve yuvarlak sap capi
DELIK = MIL_D + 0.6               # panel / disli delik capi (serbest donus)
TUTUCU_D, TUTUCU_H = 16.0, 6.5
KOR_DELIK = 5.0                                 # tutucudaki yapistirma deligi derinligi
SAP_ALT = -(PANEL_T + OYUN + KOR_DELIK - 0.2)   # sapin bittigi z (delik dibinden 0.2 once)


def _named(shape, label, color):
    shape.label = label
    shape.color = color
    return shape


# ================================================================ govde
def govde_tam():
    """Tam kup govde (montaj icin); yarimlar bundan kesilir."""
    s = KUP / 2
    dis = bd.fillet(bd.Box(KUP, KUP, KUP).edges(), DIS_R)
    # ust ve alt yuzde yuvarlatmanin tablaya degen ilk ~2.3 mm'si 45 derece pah
    # (her iki yarim da dis yuzu tablada basilir; desteksiz)
    ic = DIS_R * (2 - math.sqrt(2))
    taban = bd.extrude(bd.RectangleRounded(KUP - 2 * ic, KUP - 2 * ic, DIS_R - ic), ic + 0.5, taper=-45)
    taban = taban & bd.Box(KUP, KUP, ic / 2, align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN))
    for rot in (bd.Rot(0, 0, 0), bd.Rot(180, 0, 0)):
        dis = dis + rot * bd.Pos(0, 0, -s) * taban
    ic = bd.Box(KUP - 2 * DUVAR, KUP - 2 * DUVAR, KUP - 2 * DUVAR)
    govde = dis - ic
    # her yuze aciklik: duz kisim + ice dogru genisleyen 45 derece pah
    kesici = bd.extrude(bd.RectangleRounded(ACIKLIK, ACIKLIK, KOSE_R), DUVAR + 2)
    kesici = bd.Pos(0, 0, -DUVAR - 1) * kesici
    tek = kesici + bd.Pos(0, 0, -(DUVAR - PAH)) * bd.Rot(180, 0, 0) * bd.extrude(
        bd.RectangleRounded(ACIKLIK, ACIKLIK, KOSE_R), PAH, taper=-45)
    tek = bd.Pos(0, 0, s) * tek          # +z yuzunde
    for rot in _yuz_rotlari().values():
        govde = govde - rot * tek
    return govde


def _yuz_rotlari():
    """Panel yerel eksenlerini kupun yuzune ceviren konumlar (yerel +y hep yukari)."""
    def L(x, z):
        return bd.Location(bd.Plane(origin=(0, 0, 0), x_dir=x, z_dir=z))
    return {
        "ust": L((1, 0, 0), (0, 0, 1)),
        "alt": L((1, 0, 0), (0, 0, -1)),
        "on": L((1, 0, 0), (0, -1, 0)),
        "arka": L((-1, 0, 0), (0, 1, 0)),
        "sag": L((0, 1, 0), (1, 0, 0)),
        "sol": L((0, -1, 0), (-1, 0, 0)),
    }


def govde_yarim_sekli():
    """Alt yarim (z<0), baski yonunde: dis yuz tablada."""
    s = KUP / 2
    yarim = govde_tam() & bd.Pos(0, 0, -s / 2) * bd.Box(KUP + 2, KUP + 2, s)
    # hizalama: iki pim (+y), iki delik (-y). 180 derece X donusunde eslesir.
    x = s - DUVAR / 2
    for sx in (-1, 1):
        yarim = yarim + bd.Pos(sx * x, PIM_Y, 0) * bd.Cylinder(
            PIM_D / 2, 3.0, align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN))
        yarim = yarim - bd.Pos(sx * x, -PIM_Y, 0) * bd.Cylinder(
            (PIM_D + 0.4) / 2, 3.5, align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MAX))
    return yarim


@model
def govde_yarim():
    return _named(bd.Pos(0, 0, KUP / 2) * govde_yarim_sekli(), "govde_yarim", KREM)


# ================================================================ panel
def panel_bos():
    """Bos panel, yerel koordinatta (on yuz z=0)."""
    on = ACIKLIK - 2 * BOSLUK                      # 75.6
    duz_h = DUVAR - GOMME - PAH                    # 1.3
    duz = bd.Pos(0, 0, -duz_h) * bd.extrude(bd.RectangleRounded(on, on, KOSE_R), duz_h)
    pah = bd.Pos(0, 0, -duz_h) * bd.Rot(180, 0, 0) * bd.extrude(
        bd.RectangleRounded(on, on, KOSE_R), PAH, taper=-45)
    flans_h = PANEL_T - (DUVAR - GOMME)            # 2.0
    flans = bd.Pos(0, 0, -PANEL_T) * bd.extrude(
        bd.RectangleRounded(FLANS, FLANS, KOSE_R + 3), flans_h)
    p = duz + pah + flans
    # on yuz kenari hafif pah (bebek eli icin)
    return bd.chamfer(p.edges().group_by(bd.Axis.Z)[-1], 0.6)


def delik(x, y, d):
    return bd.Pos(x, y, -PANEL_T - 1) * bd.Cylinder(
        d / 2, PANEL_T + 2, align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN))


def baski_yonu(panel):
    """Paneli on yuzu tablaya gelecek sekilde cevir."""
    return bd.Rot(180, 0, 0) * panel


# ---------------------------------------------------------------- disliler
MODUL = 2.0
DISLI_H = 6.0
DISLILER = {  # ad: (dis sayisi, merkez, renk, kol_var)
    "disli_a": (18, (14.0, 16.0), SARI, True),
    "disli_b": (14, None, KIRMIZI, False),
    "disli_c": (16, None, MAVI, False),
}


def _disli_merkezleri():
    za, (ax, ay) = DISLILER["disli_a"][0], DISLILER["disli_a"][1]
    ab = MODUL * (za + DISLILER["disli_b"][0]) / 2 + 0.25
    ac = MODUL * (za + DISLILER["disli_c"][0]) / 2 + 0.25
    b = (ax + ab * math.cos(math.radians(195)), ay + ab * math.sin(math.radians(195)))
    c = (ax + ac * math.cos(math.radians(-95)), ay + ac * math.sin(math.radians(-95)))
    return {"disli_a": (ax, ay), "disli_b": b, "disli_c": c}


def _inv(a):
    return math.tan(a) - a


def disli_profili(z, m=MODUL, alfa=20.0, geri=0.15):
    r = m * z / 2
    rb = r * math.cos(math.radians(alfa))
    ra = r + m
    rf = r - 1.25 * m
    yarim = math.pi / (2 * z) + _inv(math.radians(alfa)) - geri / (2 * r)
    pts = []
    n = 8
    for i in range(z):
        c = 2 * math.pi * i / z
        yan = []
        r0 = max(rb, rf)
        for k in range(n + 1):
            R = r0 + (ra - r0) * k / n
            phi = math.acos(min(1.0, rb / R))
            yan.append((R, yarim - _inv(phi)))
        sol = [(rf, c - yan[0][1])] + [(R, c - t) for R, t in yan]
        sag = [(R, c + t) for R, t in reversed(yan)] + [(rf, c + yan[0][1])]
        for R, t in sol + sag:
            pts.append((R * math.cos(t), R * math.sin(t)))
    return pts


def disli_sekli(ad):
    z, _, renk, kol = DISLILER[ad]
    yuz = bd.Face(bd.Wire.make_polygon([bd.Vector(x, y) for x, y in disli_profili(z)]))
    g = bd.extrude(yuz, DISLI_H)
    g = g - bd.Cylinder(DELIK / 2, 50)
    if kol:  # cevirme kolu
        rk = 10.5
        g = g + bd.Pos(rk, 0, DISLI_H) * bd.Cylinder(
            3.5, 10, align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN))
    return _named(g, ad, renk)


@model
def disli_a():
    return disli_sekli("disli_a")


@model
def disli_b():
    return disli_sekli("disli_b")


@model
def disli_c():
    return disli_sekli("disli_c")


# pim: disliyi tutar (bas disli ustunde, sap panelden gecip tutucuya yapisir)
PIM_BAS_D, PIM_BAS_H = 11.0, 2.5


def pim_sekli():
    ust = DISLI_H + OYUN                   # basin alt yuzu
    sap = bd.Pos(0, 0, SAP_ALT) * bd.Cylinder(
        MIL_D / 2, ust - SAP_ALT, align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN))
    bas = bd.Pos(0, 0, ust) * bd.Cylinder(
        PIM_BAS_D / 2, PIM_BAS_H, align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN))
    p = sap + bas
    p = bd.chamfer(p.edges().group_by(bd.Axis.Z)[-1], 0.8)
    return _named(p, "pim", KREM)


@model
def pim():
    p = pim_sekli()
    return _named(bd.Rot(180, 0, 0) * p.moved(bd.Pos(0, 0, -(DISLI_H + OYUN + PIM_BAS_H))), "pim", KREM)


def tutucu_sekli(delik_tipi="yuvarlak", d=MIL_D, dis_d=TUTUCU_D, kanat=False):
    """Panelin arkasinda mile yapistirilan tutucu. Yerel z: -PANEL_T-OYUN'dan asagi."""
    t = bd.Cylinder(dis_d / 2, TUTUCU_H, align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MAX))
    if kanat:  # kol icin durdurma kanadi
        t = t + bd.Pos(0, -dis_d / 2 - 4, 0) * bd.Box(
            6, 12, TUTUCU_H, align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MAX))
    if delik_tipi == "yuvarlak":
        k = bd.Cylinder((d + 0.1) / 2, KOR_DELIK, align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MAX))
    elif delik_tipi == "kare":
        k = bd.Box(d + 0.2, d + 0.2, KOR_DELIK, align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MAX))
    else:  # altigen, d = anahtar agzi
        k = bd.extrude(bd.RegularPolygon((d + 0.2) / math.sqrt(3), 6), -KOR_DELIK)
    return bd.Pos(0, 0, -PANEL_T - OYUN) * (t - k)


@model
def tutucu():
    return _named(bd.Pos(0, 0, PANEL_T + OYUN + TUTUCU_H) * tutucu_sekli(), "tutucu", KREM)


# ---------------------------------------------------------------- saplı parcalar
def sap(tip, d):
    """Parcanin altindan inen sap (z=0'dan SAP_ALT'a)."""
    h = -SAP_ALT
    if tip == "yuvarlak":
        s = bd.Cylinder(d / 2, h, align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MAX))
    elif tip == "kare":
        s = bd.Box(d, d, h, align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MAX))
    else:
        s = bd.extrude(bd.RegularPolygon(d / math.sqrt(3), 6), -h)
    return s


def yildiz_dugme():
    pts = []
    for i in range(10):
        r = 13.0 if i % 2 == 0 else 7.5
        a = math.pi / 2 + i * math.pi / 5
        pts.append((r * math.cos(a), r * math.sin(a)))
    yuz = bd.Face(bd.Wire.make_polygon([bd.Vector(*p) for p in pts]))
    k = bd.extrude(yuz, 10)
    k = bd.fillet(k.edges().filter_by(bd.Axis.Z), 1.5)
    k = bd.chamfer(k.edges().group_by(bd.Axis.Z)[-1], 1.2)
    return _named(k + sap("yuvarlak", MIL_D), "yildiz_dugme", SARI)


def yuvarlak_dugme():
    k = bd.Cylinder(11, 10, align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN))
    k = bd.chamfer(k.edges().group_by(bd.Axis.Z)[-1], 2.0)
    return _named(k + sap("yuvarlak", MIL_D), "yuvarlak_dugme", KIRMIZI)


def blok_surgu(renk, ad):
    k = bd.Box(18, 14, 10, align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN))
    k = bd.fillet(k.edges().filter_by(bd.Axis.Z), 3.0)
    k = bd.chamfer(k.edges().group_by(bd.Axis.Z)[-1], 1.2)
    for i in (-1, 0, 1):  # kavrama cizgileri
        k = k - bd.Pos(i * 4.5, 0, 10) * bd.Box(1.6, 16, 1.6)
    return _named(k + sap("kare", MIL_D), ad, renk)


def cevirme_dugmesi(renk, ad, d=32.0):
    k = bd.Cylinder(d / 2, 9, align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN))
    for i in range(16):  # tirtil
        a = 2 * math.pi * i / 16
        k = k - bd.Pos(d / 2 * math.cos(a), d / 2 * math.sin(a), 0) * bd.Cylinder(
            1.6, 30)
    k = bd.chamfer(k.edges().group_by(bd.Axis.Z)[-1], 1.0)
    # ok isareti (oyuk)
    ok = bd.extrude(bd.Triangle(a=7, b=7, c=7), 1.2)
    k = k - bd.Pos(0, d / 2 - 6.5, 9 - 1.2) * ok
    return _named(k + sap("yuvarlak", 8.0), ad, renk)


def kol():
    gobek = bd.Cylinder(9, 8, align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN))
    sap_ = bd.Pos(0, 11, 0) * bd.Box(13, 22, 8, align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN))
    uc = bd.Pos(0, 22, 0) * bd.Cylinder(8, 8, align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN))
    k = gobek + sap_ + uc
    k = bd.chamfer(k.edges().group_by(bd.Axis.Z)[-1], 1.5)
    return _named(k + sap("altigen", 8.0), "kol", YESIL)


def mandal_carki():
    """Sol yuz: buyuk tirtikli cark; arkada mandal yildizini dondurur."""
    d = 56.0
    pts = []
    n = 24
    for i in range(2 * n):
        r = d / 2 if i % 2 == 0 else d / 2 - 3
        a = math.pi * i / n
        pts.append((r * math.cos(a), r * math.sin(a)))
    k = bd.extrude(bd.Face(bd.Wire.make_polygon([bd.Vector(*p) for p in pts])), 8)
    for i in range(5):  # parmak delikleri
        a = math.pi / 2 + 2 * math.pi * i / 5
        k = k - bd.Pos(16 * math.cos(a), 16 * math.sin(a), 0) * bd.Cylinder(5.5, 30)
    k = bd.fillet(k.edges().group_by(bd.Axis.Z)[-1].filter_by(bd.GeomType.CIRCLE), 1.0)
    return _named(k + sap("altigen", 10.0), "mandal_carki", SARI)


def mandal_yildizi():
    pts = []
    n = 12
    for i in range(n * 8):
        a = 2 * math.pi * i / (n * 8)
        r = 15.0 + 2.0 * math.cos(n * a)
        pts.append((r * math.cos(a), r * math.sin(a)))
    y = bd.extrude(bd.Face(bd.Wire.make_polygon([bd.Vector(*p) for p in pts])), -TUTUCU_H)
    y = y - bd.extrude(bd.RegularPolygon(10.2 / math.sqrt(3), 6), -KOR_DELIK)
    return _named(bd.Pos(0, 0, -PANEL_T - OYUN) * y, "mandal_yildizi", KREM)


# rulolar
RULO_D, RULO_L, RULO_Z = 20.0, 24.0, -4.5
MIL_R = 2.5          # rulo mili yaricapi
RULO_X, RULO_Y = 14.0, 14.0


def rulo(renk, ad):
    r = bd.Cylinder(RULO_D / 2, RULO_L)
    for i in range(10):
        a = 2 * math.pi * i / 10
        r = r - bd.Pos(RULO_D / 2 * math.cos(a), RULO_D / 2 * math.sin(a), 0) * bd.Cylinder(1.6, 40)
    r = r - bd.Cylinder(MIL_R + 0.35, 40)
    return _named(r, ad, renk)


def rulo_mili():
    m = bd.Cylinder(MIL_R, RULO_L + 10)
    m = m & bd.Box(10, 2 * MIL_R - 0.8, RULO_L + 12)   # iki duzluk: yatik basilir
    return _named(m, "rulo_mili", KREM)


def rulo_kapagi():
    return _named(bd.Box(9, 4.4, 3, align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MAX)),
                  "rulo_kapagi", KREM)


# ---------------------------------------------------------------- paneller
def panel_ust():
    p = panel_bos()
    for ad, (x, y) in _disli_merkezleri().items():
        p = p - delik(x, y, DELIK)
    return p


DALGA_A, DALGA_L, DALGA_X, DALGA_Y = 6.0, 26.0, 23.0, 16.0
OLUK = MIL_D + 1.0


def dalga_noktalari(y0):
    n = 92
    return [(-DALGA_X + 2 * DALGA_X * i / n,
             y0 + DALGA_A * math.sin(2 * math.pi * (-DALGA_X + 2 * DALGA_X * i / n) / DALGA_L))
            for i in range(n + 1)]


def dalga_olugu(y0):
    pts = dalga_noktalari(y0)
    w = bd.Wire.make_polygon([bd.Vector(*q) for q in pts], close=False)
    sk = bd.Face(w.offset_2d(OLUK / 2, kind=bd.Kind.ARC, side=bd.Side.BOTH, closed=True))
    return bd.Pos(0, 0, -PANEL_T - 1) * bd.extrude(sk, PANEL_T + 2)


def panel_on():
    p = panel_bos()
    for y0 in (DALGA_Y, -DALGA_Y):
        p = p - dalga_olugu(y0)
    return p


def duz_oluk(y, x0, x1):
    s = bd.Pos((x0 + x1) / 2, y, -PANEL_T - 1) * bd.extrude(
        bd.SlotOverall(x1 - x0 + OLUK, OLUK), PANEL_T + 2)
    return s


SURGU_Y, SURGU_X = 20.0, 27.0
KOL_XY, ARKA_DUGME_XY = (-17.0, -20.0), (17.0, -17.0)


def panel_arka():
    p = panel_bos()
    p = p - duz_oluk(SURGU_Y, -SURGU_X, SURGU_X)
    p = p - delik(*KOL_XY, 8.0 / math.cos(math.pi / 6) + 0.6)
    p = p - delik(*ARKA_DUGME_XY, 8.6)
    # kol durdurucular (panel arkasinda, +-35 derece)
    kx, ky = KOL_XY
    for s in (-1, 1):
        a = math.radians(-90 + s * 38)
        r = 17.0
        p = p + bd.Pos(kx + r * math.cos(a), ky + r * math.sin(a), -PANEL_T) * bd.Cylinder(
            2.5, TUTUCU_H + OYUN, align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MAX))
    return p


SAG_DUGME_XY = (0.0, -18.0)


def panel_sag():
    p = panel_bos()
    for sx in (-1, 1):
        x = sx * RULO_X
        # rulo penceresi: ruloyu saran silindir + arkaya acik kutu
        pencere = bd.Pos(x, RULO_Y, RULO_Z) * bd.Rot(90, 0, 0) * bd.Cylinder(
            RULO_D / 2 + 0.4, RULO_L + 1)
        pencere += bd.Pos(x, RULO_Y, RULO_Z) * bd.Box(
            RULO_D + 0.8, RULO_L + 1, 20, align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MAX))
        # mil kanali (arkaya acik)
        kanal = bd.Pos(x, RULO_Y, RULO_Z) * bd.Rot(90, 0, 0) * bd.Cylinder(MIL_R + 0.2, RULO_L + 10.6)
        kanal += bd.Pos(x, RULO_Y, RULO_Z) * bd.Box(
            2 * MIL_R + 0.4, RULO_L + 10.6, 10, align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MAX))
        p = p - pencere - kanal
    p = p - delik(*SAG_DUGME_XY, 8.6)
    return p


MANDAL_KOL_Y = -15.8


def panel_sol():
    p = panel_bos()
    p = p - delik(0, 0, 10.0 / math.cos(math.pi / 6) + 0.6)
    # esnek mandal kolu (panel arkasinda, katman duzleminde esner)
    h = TUTUCU_H + OYUN
    kol_ = bd.Pos(9, MANDAL_KOL_Y, -PANEL_T) * bd.Box(
        30, 1.6, h, align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MAX))
    kok = bd.Pos(26, MANDAL_KOL_Y - 2, -PANEL_T) * bd.Box(
        6, 6, h, align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MAX))
    return p + kol_ + kok


def panel_alt():
    p = panel_bos()
    # basit kabartma desen: dort sekil (oyuk, 0.6 mm)
    sekiller = [bd.Circle(7), bd.Rectangle(13, 13), bd.Triangle(a=15, b=15, c=15),
                bd.RegularPolygon(8, 6)]
    for (x, y), sk in zip([(-17, 17), (17, 17), (-17, -17), (17, -17)], sekiller):
        p = p - bd.Pos(x, y, -0.6) * bd.extrude(sk, 1.0)
    return p


PANELLER = {"ust": panel_ust, "alt": panel_alt, "on": panel_on,
            "arka": panel_arka, "sag": panel_sag, "sol": panel_sol}


def _panel_model(ad):
    return _named(bd.Pos(0, 0, PANEL_T) * baski_yonu(PANELLER[ad]()), f"panel_{ad}", KREM)


@model
def panel_ust_m():
    return _panel_model("ust")


@model
def panel_alt_m():
    return _panel_model("alt")


@model
def panel_on_m():
    return _panel_model("on")


@model
def panel_arka_m():
    return _panel_model("arka")


@model
def panel_sag_m():
    return _panel_model("sag")


@model
def panel_sol_m():
    return _panel_model("sol")


# ---------------------------------------------------------------- montaj
def mekanizmalar():
    """Her yuz icin (parca, yerel konum) listesi."""
    m = {k: [] for k in PANELLER}
    merk = _disli_merkezleri()
    ax, ay = merk["disli_a"]
    za = DISLILER["disli_a"][0]
    for ad, (x, y) in merk.items():
        g = disli_sekli(ad)
        if ad != "disli_a":  # dis fazi: A'nin disi bu dislinin boslugunu gorsun
            z = DISLILER[ad][0]
            t = math.atan2(y - ay, x - ax)
            b = t + math.pi - math.pi / z + t * za / z
            g = bd.Rot(0, 0, math.degrees(b)) * g
            g.label, g.color = ad, DISLILER[ad][2]
        m["ust"] += [(g, (x, y, 0)), (pim_sekli(), (x, y, 0)),
                     (_named(tutucu_sekli(), "tutucu", KREM), (x, y, 0))]
    faz = 0.25
    for y0, parca in ((DALGA_Y, yildiz_dugme()), (-DALGA_Y, yuvarlak_dugme())):
        x = -DALGA_X + 2 * DALGA_X * faz
        y = y0 + DALGA_A * math.sin(2 * math.pi * x / DALGA_L)
        m["on"] += [(parca, (x, y, 0)), (_named(tutucu_sekli(), "tutucu", KREM), (x, y, 0))]
        faz = 0.7
    for x, renk, ad in ((-SURGU_X + 9, KIRMIZI, "surgu_kirmizi"), (SURGU_X - 9, MAVI, "surgu_mavi")):
        m["arka"] += [(blok_surgu(renk, ad), (x, SURGU_Y, 0)),
                      (_named(tutucu_sekli("kare"), "tutucu_kare", KREM), (x, SURGU_Y, 0))]
    m["arka"] += [(kol(), (*KOL_XY, 0)),
                  (_named(tutucu_sekli("altigen", 8.0, 18.0, kanat=True), "kol_tutucu", KREM), (*KOL_XY, 0)),
                  (cevirme_dugmesi(MAVI, "dugme_mavi", 28.0), (*ARKA_DUGME_XY, 0)),
                  (_named(tutucu_sekli("yuvarlak", 8.0, 18.0), "dugme_tutucu", KREM), (*ARKA_DUGME_XY, 0))]
    for sx, renk, ad in ((-1, YESIL, "rulo_yesil"), (1, KIRMIZI, "rulo_kirmizi")):
        x = sx * RULO_X
        rot = bd.Pos(x, RULO_Y, RULO_Z) * bd.Rot(90, 0, 0)
        m["sag"] += [(rot * rulo(renk, ad), (0, 0, 0)), (rot * rulo_mili(), (0, 0, 0))]
        for yy in (RULO_Y - RULO_L / 2 - 2.9, RULO_Y + RULO_L / 2 + 2.9):
            m["sag"].append((rulo_kapagi(), (x, yy, -PANEL_T)))
    m["sag"] += [(cevirme_dugmesi(KIRMIZI, "dugme_kirmizi"), (*SAG_DUGME_XY, 0)),
                 (_named(tutucu_sekli("yuvarlak", 8.0, 18.0), "dugme_tutucu", KREM), (*SAG_DUGME_XY, 0))]
    m["sol"] += [(mandal_carki(), (0, 0, 0)), (mandal_yildizi(), (0, 0, 0))]
    return m


@model
def montaj():
    s = KUP / 2
    rots = _yuz_rotlari()
    cocuklar = []
    alt = govde_yarim_sekli()
    alt.label, alt.color = "govde_alt", KREM
    ust = bd.Rot(180, 0, 0) * govde_yarim_sekli()
    ust.label, ust.color = "govde_ust", KREM
    cocuklar += [alt, ust]
    mek = mekanizmalar()
    yuz_z = s - GOMME
    for ad, rot in rots.items():
        p = PANELLER[ad]()
        p.label, p.color = f"panel_{ad}", KREM
        cocuklar.append(rot * bd.Pos(0, 0, yuz_z) * p)
        for i, (parca, (x, y, z)) in enumerate(mek[ad]):
            q = rot * bd.Pos(0, 0, yuz_z) * bd.Pos(x, y, z) * parca
            q.label, q.color = f"{ad}_{parca.label}_{i}", parca.color
            cocuklar.append(q)
    return bd.Compound(children=cocuklar, label="aktivite_kupu")


if __name__ == "__main__":
    montaj()
