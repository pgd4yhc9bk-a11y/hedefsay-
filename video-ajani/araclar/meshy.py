#!/usr/bin/env python3
"""Meshy aracı: metinden veya görselden 3D model üretir; GLB, küçük resim ve
(varsa) 360° dönen önizleme videosunu indirir. Önizleme videosu montajda sahne videosu olarak kullanılabilir.

Örnekler:
  python3 meshy.py metinden --istem "ahşap oyuncak robot" --klasor ../projeler/ornek/3d/robot
  python3 meshy.py metinden --istem "..." --klasor ... --incelt     # doku/kalite için ikinci aşama (ek kredi)
  python3 meshy.py gorselden --gorsel tasarim.png --klasor ../projeler/ornek/3d/tasarim
  python3 meshy.py bakiye
"""
import argparse
import base64
import json
import mimetypes
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from ortak import anahtar, hata, indir, istek  # noqa: E402

API = "https://api.meshy.ai/openapi"


def b():
    return {"Authorization": f"Bearer {anahtar('MESHY_API_KEY')}"}


def bekle(uc: str, gorev_id: str):
    while True:
        _, _, veri = istek(f"{API}/{uc}/{gorev_id}", basliklar=b())
        g = json.loads(veri)
        durum = g.get("status")
        print(f"  {durum} %{g.get('progress', 0)}", flush=True)
        if durum == "SUCCEEDED":
            return g
        if durum in ("FAILED", "CANCELED", "EXPIRED"):
            hata(f"Meshy görevi {durum}: {g.get('task_error')}")
        time.sleep(8)


def kaydet(g: dict, klasor: Path):
    klasor.mkdir(parents=True, exist_ok=True)
    (klasor / "gorev.json").write_text(json.dumps(g, ensure_ascii=False, indent=2), encoding="utf-8")
    for tur, url in (g.get("model_urls") or {}).items():
        if url and tur in ("glb", "fbx", "obj", "usdz"):
            print("✓", indir(url, klasor / f"model.{tur}"))
    if g.get("thumbnail_url"):
        print("✓", indir(g["thumbnail_url"], klasor / "kucuk_resim.png"))
    if g.get("video_url"):
        print("✓", indir(g["video_url"], klasor / "onizleme.mp4"))


def metinden(a):
    govde = {"mode": "preview", "prompt": a.istem, "should_remesh": True}
    if a.stil:
        govde["art_style"] = a.stil
    _, _, veri = istek(f"{API}/v2/text-to-3d", "POST", b(), govde)
    gid = json.loads(veri)["result"]
    print("Önizleme görevi:", gid)
    g = bekle("v2/text-to-3d", gid)
    if a.incelt:
        _, _, veri = istek(f"{API}/v2/text-to-3d", "POST", b(), {"mode": "refine", "preview_task_id": gid})
        rid = json.loads(veri)["result"]
        print("İnceltme görevi:", rid)
        g = bekle("v2/text-to-3d", rid)
    kaydet(g, Path(a.klasor))


def gorselden(a):
    kaynak = a.gorsel
    if not kaynak.startswith("http"):
        yol = Path(kaynak)
        if not yol.exists():
            hata(f"{yol} bulunamadı")
        tur = mimetypes.guess_type(yol.name)[0] or "image/png"
        kaynak = f"data:{tur};base64," + base64.b64encode(yol.read_bytes()).decode()
    _, _, veri = istek(f"{API}/v1/image-to-3d", "POST", b(), {"image_url": kaynak, "should_texture": True})
    gid = json.loads(veri)["result"]
    print("Görev:", gid)
    kaydet(bekle("v1/image-to-3d", gid), Path(a.klasor))


def bakiye(_):
    _, _, veri = istek(f"{API}/v1/balance", basliklar=b())
    print(json.loads(veri))


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    alt = ap.add_subparsers(dest="komut", required=True)
    x = alt.add_parser("metinden"); x.add_argument("--istem", required=True); x.add_argument("--klasor", required=True)
    x.add_argument("--stil", choices=["realistic", "sculpture"]); x.add_argument("--incelt", action="store_true"); x.set_defaults(f=metinden)
    x = alt.add_parser("gorselden"); x.add_argument("--gorsel", required=True); x.add_argument("--klasor", required=True); x.set_defaults(f=gorselden)
    alt.add_parser("bakiye").set_defaults(f=bakiye)
    a = ap.parse_args()
    a.f(a)


if __name__ == "__main__":
    main()
