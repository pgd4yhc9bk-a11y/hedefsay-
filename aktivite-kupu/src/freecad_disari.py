"""FreeCAD belgesi icin parcalari BREP + hareket bilgisi (JSON) olarak disari verir.

Calistir:  cad run src/freecad_disari.py   ->  tmp/freecad/*.brep + parcalar.json
Sonra:     freecadcmd freecad/kup_olustur.py
"""

import json
import math
from pathlib import Path

import build123d as bd

import kup

OUT = Path(__file__).resolve().parent.parent / "tmp" / "freecad"
OUT.mkdir(parents=True, exist_ok=True)
kayit = []


def ekle(ad, shape, renk, yuz=None, x=0.0, y=0.0, z=0.0, hareket=None, grup=None):
    """shape yerel koordinatta, hareket ekseni orijinde."""
    dosya = f"{ad}.brep"
    bd.export_brep(shape, str(OUT / dosya))
    kayit.append(dict(ad=ad, dosya=dosya, renk=renk, yuz=yuz, konum=[x, y, z],
                      hareket=hareket or {}, grup=grup))


# yuz yerlesimleri (4x4 matris, satir satir)
yuzler = {}
for ad, loc in kup._yuz_rotlari().items():
    L = loc * bd.Pos(0, 0, kup.KUP / 2 - kup.GOMME)
    o = L.position
    eks = [tuple((L * bd.Pos(*e)).position - o) for e in ((1, 0, 0), (0, 1, 0), (0, 0, 1))]
    yuzler[ad] = {"konum": list(tuple(o)), "eksenler": [list(e) for e in eks]}

# govde
alt = kup.govde_yarim_sekli()
ekle("govde_alt", alt, kup.KREM, grup="Govde")
ekle("govde_ust", bd.Rot(180, 0, 0) * alt, kup.KREM, grup="Govde")

# paneller
for ad, f in kup.PANELLER.items():
    ekle(f"panel_{ad}", f(), kup.KREM, yuz=ad)

# ust: disliler
merk = kup._disli_merkezleri()
ax, ay = merk["disli_a"]
za = kup.DISLILER["disli_a"][0]
for ad, (x, y) in merk.items():
    z, _, renk, _ = kup.DISLILER[ad]
    g = kup.disli_sekli(ad)
    if ad != "disli_a":
        t = math.atan2(y - ay, x - ax)
        b = t + math.pi - math.pi / z + t * za / z
        g = bd.Rot(0, 0, math.degrees(b)) * g
    oran = 1.0 if ad == "disli_a" else -za / z
    ekle(ad, g, renk, "ust", x, y, hareket={"tip": "don", "ifade": f"Ayarlar.aci * {oran:.6f}"})
    ekle(f"{ad}_pim", kup.pim_sekli(), kup.KREM, "ust", x, y)
    ekle(f"{ad}_tutucu", kup.tutucu_sekli(), kup.KREM, "ust", x, y)

# on: dalgali kizak
for i, (y0, parca, kiz) in enumerate(((kup.DALGA_Y, kup.yildiz_dugme(), "Ayarlar.kizak"),
                                     (-kup.DALGA_Y, kup.yuvarlak_dugme(), "(1 - Ayarlar.kizak)"))):
    xi = f"(-{kup.DALGA_X} + {2 * kup.DALGA_X} * {kiz})"
    hk = {"tip": "kay", "x": xi,
          "y": f"{y0} + {kup.DALGA_A} * sin(360 * {xi} / {kup.DALGA_L})"}
    ekle(parca.label, parca, kup.SARI if i == 0 else kup.KIRMIZI, "on", hareket=hk)
    ekle(f"{parca.label}_tutucu", kup.tutucu_sekli(), kup.KREM, "on", hareket=hk)

# arka: surguler, kol, dugme
for ad, renk, ifade in (("surgu_kirmizi", kup.KIRMIZI, "-18 + Ayarlar.surgu"),
                        ("surgu_mavi", kup.MAVI, "18 - Ayarlar.surgu")):
    hk = {"tip": "kay", "x": ifade, "y": str(kup.SURGU_Y)}
    ekle(ad, kup.blok_surgu(renk, ad), renk, "arka", hareket=hk)
    ekle(f"{ad}_tutucu", kup.tutucu_sekli("kare"), kup.KREM, "arka", hareket=hk)
hk = {"tip": "don", "ifade": "Ayarlar.kol"}
ekle("kol", kup.kol(), kup.YESIL, "arka", *kup.KOL_XY, hareket=hk)
ekle("kol_tutucu", kup.tutucu_sekli("altigen", 8.0, 18.0, kanat=True), kup.KREM, "arka", *kup.KOL_XY, hareket=hk)
hk = {"tip": "don", "ifade": "Ayarlar.aci"}
ekle("dugme_mavi", kup.cevirme_dugmesi(kup.MAVI, "dugme_mavi", 28.0), kup.MAVI, "arka", *kup.ARKA_DUGME_XY, hareket=hk)
ekle("dugme_mavi_tutucu", kup.tutucu_sekli("yuvarlak", 8.0, 18.0), kup.KREM, "arka", *kup.ARKA_DUGME_XY, hareket=hk)

# sag: rulolar + dugme
for sx, renk, ad in ((-1, kup.YESIL, "rulo_yesil"), (1, kup.KIRMIZI, "rulo_kirmizi")):
    x = sx * kup.RULO_X
    ekle(ad, bd.Rot(90, 0, 0) * kup.rulo(renk, ad), renk, "sag", x, kup.RULO_Y, kup.RULO_Z,
         hareket={"tip": "don_y", "ifade": f"Ayarlar.aci * {2.0 * sx}"})
    ekle(f"{ad}_mili", bd.Rot(90, 0, 0) * kup.rulo_mili(), kup.KREM, "sag", x, kup.RULO_Y, kup.RULO_Z)
    for j, yy in enumerate((kup.RULO_Y - kup.RULO_L / 2 - 2.9, kup.RULO_Y + kup.RULO_L / 2 + 2.9)):
        ekle(f"{ad}_kapak{j + 1}", kup.rulo_kapagi(), kup.KREM, "sag", x, yy, -kup.PANEL_T)
hk = {"tip": "don", "ifade": "-Ayarlar.aci"}
ekle("dugme_kirmizi", kup.cevirme_dugmesi(kup.KIRMIZI, "dugme_kirmizi"), kup.KIRMIZI, "sag", *kup.SAG_DUGME_XY, hareket=hk)
ekle("dugme_kirmizi_tutucu", kup.tutucu_sekli("yuvarlak", 8.0, 18.0), kup.KREM, "sag", *kup.SAG_DUGME_XY, hareket=hk)

# sol: mandal carki
hk = {"tip": "don", "ifade": "Ayarlar.aci"}
ekle("mandal_carki", kup.mandal_carki(), kup.SARI, "sol", hareket=hk)
ekle("mandal_yildizi", kup.mandal_yildizi(), kup.KREM, "sol", hareket=hk)

(OUT / "parcalar.json").write_text(json.dumps({"yuzler": yuzler, "parcalar": kayit}, indent=1))
print(f"{len(kayit)} parca -> {OUT}")
