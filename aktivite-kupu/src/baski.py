"""Aktivite kupu - her parca baski yonunde (tablaya oturur, XY'de ortalanir).

Check: cad model dfm "$ID" --process printing --technology fdm --material pla --build-volume 256x256x256
"""

import build123d as bd
from cad import model

import kup


def tabla(shape, ters=False, yatir=False):
    """Parcayi baski yonune cevir: ters = ust yuzu tablaya, yatir = mili yatik."""
    label, color = shape.label, shape.color
    if ters:
        shape = bd.Rot(180, 0, 0) * shape
    if yatir:
        shape = bd.Rot(-90, 0, 0) * shape
    bb = shape.bounding_box()
    shape = bd.Pos(-bb.center().X, -bb.center().Y, -round(bb.min.Z, 3)) * shape
    shape.label, shape.color = label, color
    return shape


# govde ve paneller kup.py'de baski yonunde tanimli; burada yeniden adlandiriliyor
@model
def p01_govde_yarim_x2():
    return tabla(kup.govde_yarim().shape)


@model
def p02_panel_ust():
    return tabla(kup.panel_ust_m().shape)


@model
def p03_panel_on():
    return tabla(kup.panel_on_m().shape)


@model
def p04_panel_sag():
    return tabla(kup.panel_sag_m().shape)


@model
def p05_panel_arka():
    return tabla(kup.panel_arka_m().shape)


@model
def p06_panel_sol():
    return tabla(kup.panel_sol_m().shape)


@model
def p07_panel_alt():
    return tabla(kup.panel_alt_m().shape)


@model
def p08_disli_a_sari():
    return tabla(kup.disli_sekli("disli_a"))


@model
def p09_disli_b_kirmizi():
    return tabla(kup.disli_sekli("disli_b"))


@model
def p10_disli_c_mavi():
    return tabla(kup.disli_sekli("disli_c"))


@model
def p11_pim_x3():
    return tabla(kup.pim_sekli(), ters=True)


@model
def p12_tutucu_x5():
    return tabla(kup._named(kup.tutucu_sekli(), "tutucu", kup.KREM))


@model
def p13_tutucu_kare_x2():
    return tabla(kup._named(kup.tutucu_sekli("kare"), "tutucu_kare", kup.KREM))


@model
def p14_dugme_tutucu_x2():
    return tabla(kup._named(kup.tutucu_sekli("yuvarlak", 8.0, 18.0), "dugme_tutucu", kup.KREM))


@model
def p15_kol_tutucu():
    return tabla(kup._named(kup.tutucu_sekli("altigen", 8.0, 18.0, kanat=True), "kol_tutucu", kup.KREM))


@model
def p16_yildiz_dugme_sari():
    return tabla(kup.yildiz_dugme(), ters=True)


@model
def p17_yuvarlak_dugme_kirmizi():
    return tabla(kup.yuvarlak_dugme(), ters=True)


@model
def p18_surgu_kirmizi():
    return tabla(kup.blok_surgu(kup.KIRMIZI, "surgu_kirmizi"), ters=True)


@model
def p19_surgu_mavi():
    return tabla(kup.blok_surgu(kup.MAVI, "surgu_mavi"), ters=True)


@model
def p20_kol_yesil():
    return tabla(kup.kol(), ters=True)


@model
def p21_dugme_kirmizi():
    return tabla(kup.cevirme_dugmesi(kup.KIRMIZI, "dugme_kirmizi"), ters=True)


@model
def p22_dugme_mavi():
    return tabla(kup.cevirme_dugmesi(kup.MAVI, "dugme_mavi", 28.0), ters=True)


@model
def p23_mandal_carki_sari():
    return tabla(kup.mandal_carki(), ters=True)


@model
def p24_mandal_yildizi():
    return tabla(kup.mandal_yildizi())


@model
def p25_rulo_yesil():
    return tabla(kup.rulo(kup.YESIL, "rulo_yesil"))


@model
def p26_rulo_kirmizi():
    return tabla(kup.rulo(kup.KIRMIZI, "rulo_kirmizi"))


@model
def p27_rulo_mili_x2():
    return tabla(kup.rulo_mili(), yatir=True)


@model
def p28_rulo_kapagi_x4():
    return tabla(kup.rulo_kapagi())


PARCALAR = [v for k, v in sorted(globals().items()) if k.startswith("p") and k[1:3].isdigit()]

if __name__ == "__main__":
    for f in PARCALAR:
        f()
