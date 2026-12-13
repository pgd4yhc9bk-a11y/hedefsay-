"""Araçların ortak yardımcıları: HTTP istekleri, anahtarlar, senaryo okuma."""
import json
import os
import subprocess
import sys
import urllib.error
import urllib.request
from pathlib import Path

# Bulut oturumunda anahtarı ağ vekili ekler; değişken boşsa yer tutucu gönderilir.
YER_TUTUCU = "proxy-injected"


def anahtar(ad: str) -> str:
    deger = os.environ.get(ad, "").strip()
    return deger or YER_TUTUCU


def hata(mesaj: str, kod: int = 1):
    print(f"HATA: {mesaj}", file=sys.stderr)
    sys.exit(kod)


def istek(url, yontem="GET", basliklar=None, govde=None, zaman_asimi=300):
    """JSON gövdesi alır; (durum, içerik_türü, bayt) döndürür. HTTP hatalarında anlaşılır mesajla çıkar."""
    basliklar = dict(basliklar or {})
    veri = None
    if govde is not None:
        veri = json.dumps(govde).encode("utf-8")
        basliklar.setdefault("Content-Type", "application/json")
    req = urllib.request.Request(url, data=veri, headers=basliklar, method=yontem)
    try:
        with urllib.request.urlopen(req, timeout=zaman_asimi) as yanit:
            return yanit.status, yanit.headers.get("Content-Type", ""), yanit.read()
    except urllib.error.HTTPError as e:
        icerik = e.read().decode("utf-8", "replace")[:800]
        if e.code in (401, 403):
            hata(f"{url} yetki hatası ({e.code}). API anahtarını kontrol et.\n{icerik}")
        hata(f"{url} isteği başarısız ({e.code}):\n{icerik}")
    except urllib.error.URLError as e:
        hata(f"{url} adresine ulaşılamadı: {e.reason}")


def indir(url: str, hedef: Path):
    hedef.parent.mkdir(parents=True, exist_ok=True)
    with urllib.request.urlopen(url, timeout=600) as yanit:
        hedef.write_bytes(yanit.read())
    return hedef


def senaryo_oku(proje: Path) -> dict:
    yol = proje / "senaryo.json"
    if not yol.exists():
        hata(f"{yol} bulunamadı.")
    return json.loads(yol.read_text(encoding="utf-8"))


def ses_suresi(dosya: Path) -> float:
    cikti = subprocess.run(
        ["ffprobe", "-v", "error", "-show_entries", "format=duration",
         "-of", "default=nw=1:nk=1", str(dosya)],
        capture_output=True, text=True, check=True).stdout.strip()
    return float(cikti)
