#!/usr/bin/env python3
"""Bambu Lab A1 / P1S icin basilabilirlik kontrolu.

Kullanim:
    python3 check_model.py model.stl [--printer a1|p1s] [--material pla]

Kontroller: kapali (watertight) mi, tablaya sigiyor mu, yaklasik filament
miktari, 45 derecden fazla sarkan yuzey orani, yukseklik/taban orani.
Gereken paketler: trimesh numpy (3MF icin networkx lxml).
"""
import argparse
import sys

import numpy as np
import trimesh

BED = {"a1": (256.0, 256.0, 256.0), "p1s": (256.0, 256.0, 256.0)}
SAFE_MARGIN = 6.0  # mm, purge/brim payi
DENSITY = {"pla": 1.24, "petg": 1.27, "abs": 1.04, "asa": 1.07, "tpu": 1.21, "pc": 1.20}


def load(path):
    m = trimesh.load(path, force="mesh")
    if m.is_empty:
        sys.exit(f"HATA: {path} bos ya da okunamadi")
    return m


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("model")
    ap.add_argument("--printer", choices=BED, default="a1")
    ap.add_argument("--material", choices=DENSITY, default="pla")
    ap.add_argument("--infill", type=float, default=0.15, help="dolgu orani (0-1)")
    a = ap.parse_args()

    m = load(a.model)
    warn = []
    ext = m.extents
    print(f"Model: {a.model}")
    print(f"Boyut (X x Y x Z): {ext[0]:.1f} x {ext[1]:.1f} x {ext[2]:.1f} mm")

    # 1) kapali / manifold
    if m.is_watertight:
        print("Kapali (watertight): EVET")
    else:
        warn.append("Mesh kapali degil (delik/acik kenar var); dilimleyici onarir ama modeli duzelt.")
    if not m.is_winding_consistent:
        warn.append("Yuz yonleri tutarsiz (ters normaller).")

    # 2) tablaya sigma (XY'de en iyi donus dahil)
    bx, by, bz = BED[a.printer]
    lim = np.array([bx, by, bz]) - SAFE_MARGIN
    fits = ext[2] <= lim[2] and (
        (ext[0] <= lim[0] and ext[1] <= lim[1]) or (ext[1] <= lim[0] and ext[0] <= lim[1])
    )
    if fits:
        print(f"{a.printer.upper()} tablasina sigiyor: EVET (guvenli alan {lim[0]:.0f} mm)")
    else:
        diag = np.hypot(ext[0], ext[1])
        hint = " (45 derece dondurulerek sigabilir)" if diag <= lim[0] * 1.41 and ext[2] <= lim[2] else ""
        warn.append(f"Tablaya sigmiyor{hint}; parcayi bol veya kucult.")

    # 3) filament tahmini (duvar/kabuk ~ yuzey*1.2mm, gerisi dolgu)
    if m.is_watertight:
        vol = abs(m.volume) / 1000.0  # cm3
        shell = min(vol, m.area * 1.2 / 1000.0)
        used = shell + (vol - shell) * a.infill
        g = used * DENSITY[a.material]
        print(f"Hacim: {vol:.1f} cm3 | Tahmini filament (%{a.infill*100:.0f} dolgu, {a.material.upper()}): ~{g:.0f} g")

    # 4) sarkan yuzeyler (tabla ustundeki yuzler haric)
    n = m.face_normals
    zmin = m.bounds[0][2]
    on_bed = m.triangles_center[:, 2] < zmin + 0.05
    # tam 45 derece yuzeyler basilabilir: sayisal gurultu icin 1 derece pay
    asagi = (n[:, 2] < -np.sin(np.radians(46))) & ~on_bed
    tavan = asagi & (n[:, 2] < -0.995)          # yatay tavan: koprulenir
    egik = asagi & ~tavan                       # egik sarkma: destek ister
    a_egik, a_tavan = m.area_faces[egik].sum(), m.area_faces[tavan].sum()
    ratio = a_egik / m.area * 100
    print(f"45 dereceden fazla egik sarkma: %{ratio:.1f} ({a_egik:.0f} mm2) | "
          f"yatay tavan/kopru: {a_tavan:.0f} mm2")
    if ratio > 2:
        warn.append("Kayda deger egik sarkma var: destek gerekebilir; pah ekle veya yonlendirmeyi degistir.")
    if a_tavan > 0:
        print("  Not: yatay tavanlar kopru olarak basilir; 10-15 mm'ye kadar sorunsuz, "
              "daha uzunsa dilimleyicide destek kontrol et.")

    # 5) yukseklik / taban orani (A1 bed slinger icin onemli)
    base = m.triangles[on_bed]
    if len(base):
        pts = base.reshape(-1, 3)[:, :2]
        bw = min(np.ptp(pts[:, 0]), np.ptp(pts[:, 1]))
        if bw > 0:
            r = ext[2] / bw
            print(f"Yukseklik / en dar taban: {r:.1f}")
            if r > 4:
                warn.append("Uzun-ince parca: P1S'te bas veya brim ekle (A1'de tabla hareketi sallar).")
    else:
        warn.append("Tablaya oturan duz yuz yok: modeli bir duz yuzu Z=0'a gelecek sekilde dondur.")

    print()
    if warn:
        print("UYARILAR:")
        for w in warn:
            print(" - " + w)
    else:
        print("Sorun bulunmadi.")
    return 1 if warn else 0


if __name__ == "__main__":
    sys.exit(main())
