"""Derleme sonrası (Quarto post-render) düzeltmeleri. Quarto, derlenen dosyaları
QUARTO_PROJECT_OUTPUT_FILES ortam değişkeninde verir; yalnızca .html dosyaları işlenir.

1. Gece teması stillerini başlangıçta yükletme (hız).
   Quarto açık ve gece temasının stil dosyalarını <head> içinde ikisi de etkin (rel="stylesheet")
   yazar; ikisi de sayfa görünmeden önce indirilir. Gece teması isteğe bağlı olduğu için alternatif
   dosyaları rel="disabled-stylesheet" yaparız: tarayıcı onları indirmez. Ziyaretçi gece temasını
   seçince Quarto'nun kendi betiği (toggleColorMode → enableStylesheet) rel'i yeniden "stylesheet"
   yapar ve dosya o anda iner.

2. Boş listelerde konsol hatası.
   Quarto her liste için `new List(...)` (list.js) kurar; hiç kaydı olmayan listede list.js
   "The list needs to have at least one item on init" hatası verir. Boş listelerin kurulum satırı
   kaldırılır (filtre/sıralama zaten gerekmez; "henüz kayıt yok." metni CSS ile gösterilir).
"""
import os
import re

ALTERNATIF = re.compile(r'<link\b[^>]*\bquarto-color-alternate\b[^>]*>')
BOS_LISTE = re.compile(r'<div id="(listing-[^"]+)" class="quarto-listing[^"]*">\s*<div class="list[^"]*">\s*</div>')


def gece_ertele(html):
    return ALTERNATIF.sub(lambda m: m.group(0).replace('rel="stylesheet"', 'rel="disabled-stylesheet"'), html)


def bos_listeler(html):
    for kimlik in BOS_LISTE.findall(html):
        satir = "window['quarto-listings']['%s'] = new List('%s', options);" % (kimlik, kimlik)
        html = html.replace(satir, "// %s: kayıt yok, list.js kurulmadı" % kimlik)
    return html


# 3. Kullanılmayan stil kurallarını ayıkla (hız).
#    Quarto her sayfaya Bootstrap'ın tamamını (açık ve gece teması için ~540 KB'lık iki dosya) ve
#    Bootstrap Icons'ın 2.000 simgelik sınıf listesini (~100 KB) koyar; sitede bunların küçük bir kısmı
#    kullanılır. PurgeCSS, derlenmiş bütün HTML ve JS dosyalarında geçmeyen seçicileri siler.
#    Görünüş değişmez: JS'in çalışırken eklediği sınıflar (açık menü, arama penceresi, gece teması,
#    gizlenen başlık) betiklerde metin olarak geçtiği için korunur; emin olunamayan sınıf aileleri
#    aşağıdaki güvenli listededir. Değişiklik, bütün sayfalar önce/sonra piksel piksel
#    karşılaştırılarak doğrulandı (2026-11-29).
#    Kısmi derlemede (tek sayfa) Quarto stil dosyasını yeniden yazmayabilir; ayıklanmış dosyayı tekrar
#    ayıklamak yeni sayfanın sınıflarını kaybettirir. Bu yüzden özgün dosyalar .quarto/recep-css/
#    altında saklanır ve ayıklama her seferinde özgünden yapılır.
#    Gerekli: Node.js (npx). Yoksa adım atlanır ve site ayıklanmamış stillerle çalışır.
import glob
import hashlib
import json
import shutil
import subprocess

PURGECSS = "purgecss@7.0.2"
ISARET = "/* recep: kullanılmayan kurallar ayıklandı (_araclar/derleme-sonrasi.py) */\n"
GUVENLI = [
    # Betiklerde metin olarak geçen sınıflar zaten korunur. Burada yalnızca betiğin parçalardan
    # birleştirerek ürettiği (hiçbir dosyada tam adıyla geçmeyen) sınıflar var:
    r"^bi$", r"^bi-file-richtext$",   # arama sonucu simgesi: quarto-search.js `bi bi-${icon}`
    r"^aa-",                          # arama kutusu (autocomplete.js, "aa-" + ad)
    r"^tippy-",                       # açılır ipuçları (tippy.js, "tippy-" + ad)
]


# PurgeCSS'in API'si küçük bir çalıştırıcıyla çağrılır (komut satırı yapılandırma dosyasını
# Windows'ta "C:/..." yolundan yükleyemiyor). Paket sabit sürümle .quarto/recep-css/ altına bir kez
# kurulur; CI'da her derlemede (birkaç saniye).
CALISTIRICI = r"""
import { PurgeCSS } from "purgecss";
import { readFileSync, writeFileSync } from "node:fs";
const o = JSON.parse(readFileSync(process.argv[2], "utf8"));
const res = await new PurgeCSS().purge({
  content: o.content, css: o.css, variables: false, keyframes: false, fontFace: false,
  safelist: { standard: o.safelist.map((r) => new RegExp(r)) },
});
for (const r of res) writeFileSync(r.file, r.css);
console.log(res.length);
"""


def _yol(yol, saklama):
    return os.path.join(saklama, hashlib.sha1(os.path.abspath(yol).encode()).hexdigest()[:10] + "-" + os.path.basename(yol))


def stilleri_ayikla(cikti):
    if not (shutil.which("node") and shutil.which("npm")):
        print("derleme-sonrasi: Node.js yok, stiller ayıklanmadı")
        return
    css = sorted(glob.glob(os.path.join(cikti, "site_libs", "bootstrap", "bootstrap*.css")))
    if not css:
        return
    saklama = os.path.abspath(os.path.join(".quarto", "recep-css"))
    os.makedirs(saklama, exist_ok=True)
    if not os.path.exists(os.path.join(saklama, "node_modules", "purgecss")):
        r = subprocess.run(["npm", "install", "--silent", "--no-audit", "--no-fund", "--prefix", saklama, PURGECSS],
                           capture_output=True, text=True, shell=(os.name == "nt"))
        if r.returncode != 0:
            print("derleme-sonrasi: PurgeCSS kurulamadı, stiller ayıklanmadı:", r.stderr.strip()[:300])
            return
    for yol in css:
        ozgun = _yol(yol, saklama)
        with open(yol, encoding="utf-8") as f:
            icerik = f.read()
        if icerik.startswith(ISARET) and os.path.exists(ozgun):
            shutil.copyfile(ozgun, yol)          # önceki ayıklamadan değil, özgünden başla
        elif not icerik.startswith(ISARET):
            shutil.copyfile(yol, ozgun)
    cikti_js = os.path.abspath(cikti).replace("\\", "/")
    with open(os.path.join(saklama, "secenek.json"), "w", encoding="utf-8") as f:
        json.dump({"content": [cikti_js + "/**/*.html", cikti_js + "/**/*.js"],
                   "css": [os.path.abspath(p).replace("\\", "/") for p in css], "safelist": GUVENLI}, f)
    with open(os.path.join(saklama, "ayikla.mjs"), "w", encoding="utf-8") as f:
        f.write(CALISTIRICI)
    once = sum(os.path.getsize(p) for p in css)
    r = subprocess.run(["node", "ayikla.mjs", "secenek.json"], cwd=saklama, capture_output=True, text=True)
    if r.returncode != 0:
        for yol in css:                          # yarım kalan ayıklama siteyi bozmasın
            shutil.copyfile(_yol(yol, saklama), yol)
        print("derleme-sonrasi: PurgeCSS başarısız, özgün stiller korundu:", r.stderr.strip()[:300])
        return
    for yol in css:
        with open(yol, encoding="utf-8") as f:
            icerik = f.read()
        with open(yol, "w", encoding="utf-8", newline="\n") as f:
            f.write(ISARET + icerik)
    sonra = sum(os.path.getsize(p) for p in css)
    print(f"derleme-sonrasi: stiller {once // 1024} KB -> {sonra // 1024} KB ({len(css)} dosya)")


dosyalar = [f for f in os.environ.get("QUARTO_PROJECT_OUTPUT_FILES", "").splitlines() if f.endswith(".html")]
degisen = 0
for yol in dosyalar:
    if not os.path.exists(yol):
        continue
    with open(yol, encoding="utf-8") as f:
        eski = f.read()
    yeni = bos_listeler(gece_ertele(eski))
    if yeni != eski:
        with open(yol, "w", encoding="utf-8") as f:
            f.write(yeni)
        degisen += 1
print(f"derleme-sonrasi: {degisen}/{len(dosyalar)} sayfa düzenlendi")

cikti = os.environ.get("QUARTO_PROJECT_OUTPUT_DIR")
if cikti and os.path.isdir(cikti):
    stilleri_ayikla(cikti)
