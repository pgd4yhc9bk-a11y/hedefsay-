"""Aktivite kupu FreeCAD belgesini olusturur (FreeCAD 1.0+).

Once:  cad run src/freecad_disari.py      (BREP parcalari + parcalar.json)
Sonra: QT_QPA_PLATFORM=offscreen freecad freecad/kup_olustur.py
       ya da FreeCAD icinde Makro > Calistir ile bu dosyayi acin.
Cikti: freecad/AktiviteKupu.FCStd
"""

import json
import os

import FreeCAD as App
import Part

BURASI = os.path.dirname(os.path.abspath(__file__))
KAYNAK = os.path.join(BURASI, "..", "tmp", "freecad")
CIKTI = os.path.join(BURASI, "AktiviteKupu.FCStd")

try:
    import FreeCADGui as Gui
    if not Gui.getMainWindow():
        Gui.showMainWindow()
    GUI = True
except Exception:
    GUI = False

veri = json.load(open(os.path.join(KAYNAK, "parcalar.json")))
doc = App.newDocument("AktiviteKupu")

# ------------------------------------------------------------ ayar tablosu
ayar = doc.addObject("Spreadsheet::Sheet", "Ayarlar")
satirlar = [
    ("aci", "0", "Disliler, cevirme dugmeleri, rulolar ve cark (derece). Disli B ve C oranla doner."),
    ("kizak", "0.25", "On yuz dalgali kizak konumu: 0 (sol) - 1 (sag). Yuvarlak dugme ters yonde."),
    ("surgu", "0", "Arka yuz blok surguler: 0 - 9 mm (9'da ortada birlesirler)."),
    ("kol", "0", "Arka yuz kol acisi: -19 ile +19 derece arasi (durdurucular)."),
]
ayar.set("A1", "Ayar")
ayar.set("B1", "Deger")
ayar.set("C1", "Aciklama")
for i, (ad, deger, aciklama) in enumerate(satirlar, start=2):
    ayar.set(f"A{i}", ad)
    ayar.set(f"B{i}", deger)
    ayar.set(f"C{i}", aciklama)
    ayar.setAlias(f"B{i}", ad)
doc.recompute()


def renk(hex_):
    h = hex_.lstrip("#")
    return tuple(int(h[i:i + 2], 16) / 255.0 for i in (0, 2, 4))


def yerlesim(y):
    ex, ey, ez = (App.Vector(*e) for e in y["eksenler"])
    m = App.Matrix(ex.x, ey.x, ez.x, y["konum"][0],
                   ex.y, ey.y, ez.y, y["konum"][1],
                   ex.z, ey.z, ez.z, y["konum"][2],
                   0, 0, 0, 1)
    return App.Placement(m)


YUZ_ADI = {"ust": "Ust", "alt": "Alt", "on": "On", "arka": "Arka", "sag": "Sag", "sol": "Sol"}
kaplar = {}
for ad, y in veri["yuzler"].items():
    p = doc.addObject("App::Part", f"Yuz_{YUZ_ADI[ad]}")
    p.Placement = yerlesim(y)
    kaplar[ad] = p
govde = doc.addObject("App::DocumentObjectGroup", "Govde")

for k in veri["parcalar"]:
    sekil = Part.Shape()
    sekil.read(os.path.join(KAYNAK, k["dosya"]))
    if not sekil.Placement.isIdentity():
        # sekle gomulu yerlesimi koru: nesnenin Placement'i ustune yazmasin
        sekil = Part.makeCompound([sekil])
    o = doc.addObject("Part::Feature", k["ad"])
    o.Shape = sekil
    h = k["hareket"]
    eksen = App.Vector(0, 1, 0) if h.get("tip") == "don_y" else App.Vector(0, 0, 1)
    o.Placement = App.Placement(App.Vector(*k["konum"]), App.Rotation(eksen, 0))
    if h.get("tip") in ("don", "don_y"):
        o.setExpression(".Placement.Rotation.Angle", h["ifade"])
    elif h.get("tip") == "kay":
        o.setExpression(".Placement.Base.x", h["x"])
        o.setExpression(".Placement.Base.y", h["y"])
    if k["yuz"]:
        kaplar[k["yuz"]].addObject(o)
    else:
        govde.addObject(o)
    if GUI and o.ViewObject:
        o.ViewObject.ShapeColor = renk(k["renk"])

doc.recompute()
if GUI:
    try:
        Gui.activeDocument().activeView().viewIsometric()
        Gui.SendMsgToActiveView("ViewFit")
    except Exception:
        pass
doc.saveAs(CIKTI)
with open(os.path.join(KAYNAK, "olustur.log"), "w") as f:
    f.write(f"OK {len(veri['parcalar'])} parca, GUI={GUI}, {CIKTI}\n")

if os.environ.get("KUP_CIKIS"):  # ekransiz calistirmada FreeCAD'i kapat
    os._exit(0)
