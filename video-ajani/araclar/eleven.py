#!/usr/bin/env python3
"""ElevenLabs aracı: seslendirme, müzik, ses efekti, ses listesi ve proje toplu üretimi.

Örnekler:
  python3 eleven.py sesler
  python3 eleven.py seslendir --metin "Merhaba" --cikti ses.mp3
  python3 eleven.py muzik --istem "sakin lo-fi piyano" --sure 30 --cikti muzik.mp3
  python3 eleven.py efekt --istem "kapı gıcırtısı" --sure 2 --cikti kapi.mp3
  python3 eleven.py proje ../projeler/ornek --kuru     # ne üretileceğini ve karakter sayısını gösterir
  python3 eleven.py proje ../projeler/ornek            # eksik sesleri üretir
"""
import argparse
import base64
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from ortak import anahtar, hata, istek, senaryo_oku, ses_suresi  # noqa: E402

API = "https://api.elevenlabs.io/v1"
VARSAYILAN_SES = "JBFqnCBsd6RMkjVDRZzb"  # "George" – hazır ses; `sesler` ile değiştir
VARSAYILAN_MODEL = "eleven_v4"


def b():
    return {"xi-api-key": anahtar("ELEVENLABS_API_KEY")}


def sesler(_):
    _, _, veri = istek(f"{API}/voices", basliklar=b())
    for s in json.loads(veri).get("voices", []):
        etiket = s.get("labels") or {}
        ek = ", ".join(f"{k}={v}" for k, v in etiket.items() if v)
        print(f"{s['voice_id']}  {s['name']:<24} {ek}")


def seslendir_dosya(metin, cikti: Path, ses_id=VARSAYILAN_SES, model=VARSAYILAN_MODEL, dil="tr"):
    """Seslendirir; mümkünse harf zamanlamasını (altyazı için) cikti.json'a yazar."""
    cikti.parent.mkdir(parents=True, exist_ok=True)
    govde = {"text": metin, "model_id": model}
    if dil:
        govde["language_code"] = dil
    _, tur, veri = istek(f"{API}/text-to-speech/{ses_id}/with-timestamps?output_format=mp3_44100_128",
                         "POST", b(), govde)
    js = json.loads(veri)
    cikti.write_bytes(base64.b64decode(js["audio_base64"]))
    hizalama = js.get("normalized_alignment") or js.get("alignment")
    if hizalama:
        cikti.with_suffix(".json").write_text(json.dumps(hizalama, ensure_ascii=False), encoding="utf-8")
    return cikti


def muzik_dosya(istem, sure, cikti: Path, enstrumantal=True, model="music_v2_5"):
    cikti.parent.mkdir(parents=True, exist_ok=True)
    govde = {"prompt": istem, "music_length_ms": int(max(3, min(600, sure)) * 1000),
             "model_id": model, "force_instrumental": enstrumantal}
    _, _, veri = istek(f"{API}/music?output_format=mp3_44100_128", "POST", b(), govde, zaman_asimi=900)
    cikti.write_bytes(veri)
    return cikti


def efekt_dosya(istem, sure, cikti: Path):
    cikti.parent.mkdir(parents=True, exist_ok=True)
    govde = {"text": istem, "model_id": "eleven_text_to_sound_v3"}
    if sure:
        govde["duration_seconds"] = max(0.5, min(30, float(sure)))
    _, _, veri = istek(f"{API}/sound-generation?output_format=mp3_44100_128", "POST", b(), govde)
    cikti.write_bytes(veri)
    return cikti


def proje(a):
    p = Path(a.klasor)
    s = senaryo_oku(p)
    ses = s.get("ses", {})
    ses_id = ses.get("ses_id", VARSAYILAN_SES)
    model = ses.get("model", VARSAYILAN_MODEL)
    dil = ses.get("dil", "tr")
    isler, karakter = [], 0
    for sh in s["sahneler"]:
        if sh.get("metin"):
            hedef = p / "ses" / f"{sh['id']}.mp3"
            okunus = sh.get("okunus") or sh["metin"]
            if a.yeniden or not hedef.exists():
                isler.append(("seslendirme", sh["id"], lambda o=okunus, h=hedef: seslendir_dosya(o, h, ses_id, model, dil)))
                karakter += len(okunus)
        ef = sh.get("efekt")
        liste = ef if isinstance(ef, list) else ([ef] if ef else [])
        for k, e in enumerate(liste):
            if e.get("istem") and not e.get("dosya"):
                ad = f"{sh['id']}_{k + 1}" if isinstance(ef, list) else sh["id"]
                hedef = p / "efekt" / f"{ad}.mp3"
                if a.yeniden or not hedef.exists():
                    isler.append(("efekt", ad, lambda e=e, h=hedef: efekt_dosya(e["istem"], e.get("sure"), h)))
    m = s.get("muzik") or {}
    if m.get("istem") and not m.get("dosya"):
        hedef = p / "muzik" / "muzik.mp3"
        if a.yeniden or not hedef.exists():
            # Süre bilinmiyorsa sahne sürelerinin toplamı tahmin edilir; montaj müziği döngüler/keser.
            tahmini = m.get("sure") or sum(max(sh.get("sure", 0), len(sh.get("metin", "")) / 14 + 1.2, 3) for sh in s["sahneler"]) + 2
            isler.append(("müzik", f"{tahmini:.0f} sn", lambda h=hedef: muzik_dosya(m["istem"], tahmini, h, m.get("enstrumantal", True))))
    if not isler:
        print("Üretilecek eksik ses yok.")
        return
    print(f"Üretilecek: {len(isler)} dosya, seslendirme toplam {karakter} karakter.")
    for tur, ad, _ in isler:
        print(f"  - {tur}: {ad}")
    if a.kuru:
        print("(kuru çalıştırma: hiçbir şey üretilmedi, kredi harcanmadı)")
        return
    for tur, ad, is_ in isler:
        yol = is_()
        print(f"✓ {tur} {ad} → {yol} ({ses_suresi(yol):.1f} sn)")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    alt = ap.add_subparsers(dest="komut", required=True)
    alt.add_parser("sesler").set_defaults(f=sesler)
    x = alt.add_parser("seslendir"); x.add_argument("--metin", required=True); x.add_argument("--cikti", required=True)
    x.add_argument("--ses-id", default=VARSAYILAN_SES); x.add_argument("--model", default=VARSAYILAN_MODEL); x.add_argument("--dil", default="tr")
    x.set_defaults(f=lambda a: print(seslendir_dosya(a.metin, Path(a.cikti), a.ses_id, a.model, a.dil)))
    x = alt.add_parser("muzik"); x.add_argument("--istem", required=True); x.add_argument("--sure", type=float, default=30)
    x.add_argument("--cikti", required=True); x.add_argument("--sozlu", action="store_true", help="vokal/söz içerebilir")
    x.set_defaults(f=lambda a: print(muzik_dosya(a.istem, a.sure, Path(a.cikti), not a.sozlu)))
    x = alt.add_parser("efekt"); x.add_argument("--istem", required=True); x.add_argument("--sure", type=float); x.add_argument("--cikti", required=True)
    x.set_defaults(f=lambda a: print(efekt_dosya(a.istem, a.sure, Path(a.cikti))))
    x = alt.add_parser("proje"); x.add_argument("klasor"); x.add_argument("--kuru", action="store_true"); x.add_argument("--yeniden", action="store_true")
    x.set_defaults(f=proje)
    a = ap.parse_args()
    a.f(a)


if __name__ == "__main__":
    main()
