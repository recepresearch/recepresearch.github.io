"""TR-Energy Policy Tracker atlasını siteye kopyala / güncelle.

Atlas ayrı bir depodadır (TR-Energy-Policy-Tracker, MIT, Selahattin İlhan). Site
onun sunucusuz web sürümünün (web/) sabit bir kopyasını assets/atlas/ altında
taşır: dışarıdan betik yüklenmez (sitenin güvenlik kuralı) ve sitedeki sürüm
hangi commit'ten geldiğiyle birlikte kaydedilir.

Kullanım (proje kökünden):
    python _araclar/atlas-guncelle.py                  # aracın main dalı
    python _araclar/atlas-guncelle.py web-js-atlas     # dal, etiket ya da commit
    python _araclar/atlas-guncelle.py --yerel ../TR-Energy-Policy-Tracker

Kopyalanan: web/atlas.js, web/atlas-core.js, web/atlas.css, web/data/, web/icons/
ve lisans dosyaları (LICENSE, CITATION.cff). Veri kaynaklarının atfı (CC BY 4.0)
atlasın "Veri Kaynakları" sekmesindedir.
"""
import os
import shutil
import subprocess
import sys
import tempfile
from datetime import date

DEPO = "https://github.com/ilhanselahattin/TR-Energy-Policy-Tracker.git"
HEDEF = os.path.join("assets", "atlas")
WEB = ["atlas.js", "atlas-core.js", "atlas.css"]
KLASORLER = ["data", "icons"]
KOK = ["LICENSE", "CITATION.cff"]


def calistir(*komut):
    return subprocess.run(komut, check=True, capture_output=True, text=True).stdout.strip()


def kopyala(kaynak, commit):
    web = os.path.join(kaynak, "web")
    if not os.path.exists(os.path.join(web, "atlas.js")):
        sys.exit(f"{web} içinde atlas.js yok: bu sürümde web/ klasörü bulunmuyor.")
    if os.path.isdir(HEDEF):
        shutil.rmtree(HEDEF)
    os.makedirs(HEDEF)
    for f in WEB:
        shutil.copy2(os.path.join(web, f), os.path.join(HEDEF, f))
    for d in KLASORLER:
        shutil.copytree(os.path.join(web, d), os.path.join(HEDEF, d))
    for f in KOK:
        shutil.copy2(os.path.join(kaynak, f), os.path.join(HEDEF, f))
    with open(os.path.join(HEDEF, "KAYNAK.txt"), "w", encoding="utf-8", newline="\n") as f:
        f.write("Türkiye Karbon Atlası (TR-Energy Policy Tracker) — sunucusuz web sürümü\n")
        f.write("Copyright (c) 2026 Selahattin İlhan · MIT (bkz. LICENSE)\n")
        f.write("Veri: Climate TRACE, Global Energy Monitor, Ember (CC BY 4.0), Natural Earth\n")
        f.write(f"Kaynak kod: {DEPO.removesuffix('.git')}\n")
        f.write(f"Commit: {commit}\n")
        f.write(f"Kopyalandı: {date.today().isoformat()} (_araclar/atlas-guncelle.py)\n")
        f.write("Bu klasörü elle düzenlemeyin; değişiklikler aracın deposunda yapılır.\n")
    adet = sum(len(d[2]) for d in os.walk(HEDEF))
    print(f"assets/atlas: {adet} dosya, commit {commit[:12]}")


def main():
    if not os.path.exists("_quarto.yml"):
        sys.exit("Proje kökünden çalıştırın: python _araclar/atlas-guncelle.py")
    args = sys.argv[1:]
    if args[:1] == ["--yerel"]:
        kaynak = args[1]
        return kopyala(kaynak, calistir("git", "-C", kaynak, "rev-parse", "HEAD"))
    ref = args[0] if args else "main"
    with tempfile.TemporaryDirectory() as gecici:
        calistir("git", "clone", "--quiet", DEPO, gecici)
        calistir("git", "-C", gecici, "checkout", "--quiet", ref)
        kopyala(gecici, calistir("git", "-C", gecici, "rev-parse", "HEAD"))


if __name__ == "__main__":
    main()
