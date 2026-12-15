#!/usr/bin/env python3
"""Ayri renkteki govdeleri (STL) tek bir 3MF dosyasinda birlestirir.

Kullanim:
    python3 multicolor_3mf.py cikti.3mf govde_beyaz.stl govde_siyah.stl ...

Govdeler ayni koordinat sisteminde modellenmis olmali (konumlari korunur).
Bambu Studio'da acarken "tek nesne, cok parca olarak yukle" sorusuna Evet
deyin; sonra her parcaya AMS yuvasi atayin.
Gereken paketler: trimesh numpy networkx lxml.
"""
import os
import sys

import trimesh


def main():
    if len(sys.argv) < 3:
        sys.exit(__doc__)
    out, parts = sys.argv[1], sys.argv[2:]
    scene = trimesh.Scene()
    for p in parts:
        mesh = trimesh.load(p, force="mesh")
        name = os.path.splitext(os.path.basename(p))[0]
        scene.add_geometry(mesh, node_name=name, geom_name=name)
        print(f"+ {name}: {mesh.extents.round(1)} mm, watertight={mesh.is_watertight}")
    scene.export(out)
    print(f"Yazildi: {out} ({len(parts)} parca)")


if __name__ == "__main__":
    main()
