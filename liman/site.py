"""Statik web sitesi (GitHub Actions bunu GitHub Pages'e yükler).

Ana sayfa bir harita uygulamasıdır; veriyi veri/harita/*.json dosyalarından okur. Diğer sayfalar
sunucu tarafında üretilen hafif HTML'dir. Harita kütüphanesi (MapLibre) ve yazı tipi vendor/
klasörüne iş akışında indirilir; yoksa tarayıcı kütüphaneyi CDN'den yükler.
"""
from __future__ import annotations

import hashlib
import html
import json
import logging
import os
import shutil
import urllib.parse
from collections import Counter
from pathlib import Path
from zoneinfo import ZoneInfo

from . import anasayfa, ekler, harita, makale, ozet, proof, rapor, tanker
from .db import get_meta
from .routes import CLASS_LABELS, vessel_keys
from .util import SHIP_GROUP_LABELS, add_hours, hazard_category, iso, now_utc, parse_iso, ship_group

E = html.escape
log = logging.getLogger("site")
HATALAR: list[str] = []  # bu çalıştırmada üretilemeyen sayfalar (iş sonunda başarısız gösterilir)


def _dene(ad: str, fn, *a, **k):
    """Bir sayfa grubunu üretir; hata verirse kaydedip devam eder, böylece sitenin geri kalanı ve arşiv etkilenmez."""
    try:
        return fn(*a, **k)
    except Exception:  # noqa: BLE001
        log.exception("Site: %s üretilemedi", ad)
        print(f"::error::Site: {ad} üretilemedi (ayrıntı iş kaydında)")
        HATALAR.append(ad)
        return None
WEB = Path(__file__).parent / "web"
ASSETS = ("stil.css", "ortak.js", "harita.js", "gemi.js")
AYLAR = ["Ocak", "Şubat", "Mart", "Nisan", "Mayıs", "Haziran", "Temmuz", "Ağustos", "Eylül", "Ekim", "Kasım", "Aralık"]
# Ana menü sade: özet, rapor, harita, gemiler, tankerler, yöntem. Diğer sayfalar (beyan testi, canlı takip, limanlar,
# geçmiş tarama, kanıt zinciri) Yöntem sayfasından ve ilgili yerlerden açılır; adresleri değişmez.
NAV = [("index.html", "Özet", "ozet"), ("rapor/index.html", "Rapor", "rapor"), ("harita.html", "Harita", "harita"),
       ("raporlar/index.html", "Gemiler", "raporlar"), ("raporlar/dunya.html", "Dünya", "dunya"),
       ("tankerler/index.html", "Tankerler", "tankerler"), ("yontem.html", "Yöntem", "yontem")]
# İngilizce ve Arapça ana sayfalarda menü: aynı bölümler, o dildeki sayfa varsa ona gider (rapor İngilizce)
NAV_DIL = {
    "en": {"ozet": ("en.html", "Summary"), "rapor": ("rapor/en.html", "Report"), "harita": (None, "Map"),
           "raporlar": (None, "Ships"), "dunya": (None, "World"), "tankerler": (None, "Tankers"), "yontem": (None, "Method")},
    "ar": {"ozet": ("ar.html", "الملخص"), "rapor": ("rapor/en.html", "التقرير"), "harita": (None, "الخريطة"),
           "raporlar": (None, "السفن"), "dunya": (None, "العالم"), "tankerler": (None, "الناقلات"),
           "yontem": (None, "المنهجية")},
}
DILLER = (("tr", "index.html", "Türkçe"), ("en", "en.html", "English"), ("ar", "ar.html", "العربية"))
ARAYUZ = {
    "tr": {"atla": "İçeriğe geç", "tema": "Gece", "bolumler": "Bölümler", "dil": "Dil"},
    "en": {"atla": "Skip to content", "tema": "Dark", "bolumler": "Sections", "dil": "Language"},
    "ar": {"atla": "انتقل إلى المحتوى", "tema": "داكن", "bolumler": "الأقسام", "dil": "اللغة"},
}
# menüde olmayan sayfaların menüde hangi bölümün altında görüneceği
NAV_UST = {"beyan": "ozet", "dunya-ulke": "dunya", "gemiler": "raporlar", "limanlar": "yontem", "gecmis": "yontem", "kanit": "yontem"}
TEMA = "<script>try{var t=localStorage.getItem('tema');if(t)document.documentElement.dataset.theme=t}catch(e){}</script>"
EVENT_LABELS = {"gap": "AIS sinyali kesildi", "stop": "Açık denizde uzun durdu", "sts": "Denizde başka bir gemiyle buluştu",
                "draught": "Limanda olmadan su çekimi değişti", "spoof": "Konum tutarsızlığı"}
OYNAT_SVG = '<svg viewBox="0 0 14 14" aria-hidden="true"><path d="M3 1.5v11l9-5.5z"/></svg>'


# --------------------------------------------------------------------------- yardımcılar
def _version() -> str:
    h = hashlib.sha256()
    for a in ASSETS:
        h.update((WEB / a).read_bytes())
    return h.hexdigest()[:10]


def _n(x) -> str:
    return f"{x:,}".replace(",", ".")


def _tarih(cfg, s, saat: bool = False) -> str:
    if not s:
        return "–"
    t = parse_iso(s).astimezone(ZoneInfo(cfg.tz))
    out = f"{t.day} {AYLAR[t.month - 1]} {t.year}"
    return f"{out}, {t:%H:%M}" if saat else out


def _ay(s: str) -> str:
    y, m = s[:7].split("-")
    return f"{AYLAR[int(m) - 1]} {y}"


def _write(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


def _tbl(head: list[str], rows: list[list[str]], num: tuple = (), bos: str = "Henüz kayıt yok.") -> str:
    if not rows:
        return f'<p class="not">{E(bos)}</p>'
    th = "".join(f'<th{" class=sayi" if i in num else ""} scope="col">{E(h)}</th>' for i, h in enumerate(head))
    tr = "".join("<tr>" + "".join(f'<td{" class=sayi" if i in num else ""}>{c}</td>' for i, c in enumerate(r)) + "</tr>"
                 for r in rows)
    return f'<div class="tablo"><table><thead><tr>{th}</tr></thead><tbody>{tr}</tbody></table></div>'


def ham_url(day: str) -> str:
    """Ham veri GitHub Releases'ta tutuluyorsa onun adresi (LIMAN_HAM_URL içinde {gun} yer tutucusu)."""
    tpl = os.environ.get("LIMAN_HAM_URL")
    return tpl.format(gun=day) if tpl else f"arsiv/{day}/ham.jsonl.gz"


# Simge: dalganın üstünde bir yüzücünün başı (adını Avvâm İsa'dan, "yüzücü İsa"dan alır)
SIMGE = ('<svg class="simge" viewBox="0 0 32 32" aria-hidden="true"><rect width="32" height="32" rx="7"/>'
         '<path d="M4.5 21c3.5 3.6 7.2 3.6 10.8 0s7.6-3.6 12.2 0"/><circle cx="21.2" cy="11.6" r="3"/></svg>')
FAVICON = ('data:image/svg+xml,' + urllib.parse.quote(
    '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 32 32"><rect width="32" height="32" rx="7" fill="#13283f"/>'
    '<path d="M4.5 21c3.5 3.6 7.2 3.6 10.8 0s7.6-3.6 12.2 0" fill="none" stroke="#fff" stroke-width="3" stroke-linecap="round"/>'
    '<circle cx="21.2" cy="11.6" r="3" fill="#fff"/></svg>'))


def _marka(cfg) -> tuple[str, str]:
    if ":" in cfg.name:
        a, b = cfg.name.split(":", 1)
        return a.strip(), b.strip()
    return cfg.name, ""


def _alt_bilgi(cfg, r: str, dil: str) -> str:
    son = E(_tarih(cfg, iso(now_utc()), True))
    if dil != "tr":
        from . import ozet as _oz
        t = now_utc().astimezone(ZoneInfo(cfg.tz))
        ay = (_oz.AY_AR if dil == "ar" else _oz.AY_EN)[t.month - 1]
        son = E(f"{t.day} {ay} {t.year}, {t:%H:%M}")
    if dil == "en":
        return (f'<footer class="alt-bilgi">Data: AIS messages broadcast by ships (<a href="https://aisstream.io">aisstream.io</a>). '
                'Historical scan: <a href="https://globalfishingwatch.org">Powered by Global Fishing Watch.</a> '
                'Map: OpenFreeMap, OpenMapTiles, OpenStreetMap contributors. Each day’s records are sealed, see '
                f'<a href="{r}kanit.html">Evidence chain</a>. Every mark on this site is a detection, not a verdict. '
                f'Last update: {son} (Türkiye time).</footer>')
    if dil == "ar":
        return (f'<footer class="alt-bilgi">البيانات: رسائل AIS التي تبثها السفن (<a href="https://aisstream.io">aisstream.io</a>). '
                'المسح التاريخي: <a href="https://globalfishingwatch.org">Powered by Global Fishing Watch.</a> '
                'الخريطة: OpenFreeMap وOpenMapTiles ومساهمو OpenStreetMap. تُختم سجلات كل يوم، انظر '
                f'<a href="{r}kanit.html">سلسلة الإثبات</a> (بالتركية). كل علامة في هذا الموقع رصدٌ لا حكم. '
                f'آخر تحديث: <bdi>{son}</bdi> (بتوقيت تركيا).</footer>')
    return (f'<footer class="alt-bilgi">Veri: gemilerin yayınladığı AIS mesajları (<a href="https://aisstream.io">aisstream.io</a>). '
            f'Geçmiş tarama: <a href="https://globalfishingwatch.org">Powered by Global Fishing Watch.</a> '
            f'Harita: OpenFreeMap, OpenMapTiles, OpenStreetMap katkıcıları. Her günün kayıtları mühürlenir, bkz. '
            f'<a href="{r}kanit.html">Kanıt zinciri</a>. Sitedeki işaretler tespittir, hüküm değildir. '
            f'Son güncelleme: {son}.</footer>')


def dil_secici(r: str, dil: str, yol: dict | None = None) -> str:
    """Dil seçici: yol = {dil: sayfa} (verilmezse ana sayfalar)."""
    yol = yol or {k: h for k, h, _a in DILLER}
    return (f'<nav class="dil-sec" aria-label="{E(ARAYUZ[dil]["dil"])}">'
            + "".join(f'<a href="{r}{yol[k]}" hreflang="{k}" lang="{k}"{" aria-current=true" if k == dil else ""}>{E(a)}</a>'
                      for k, _h, a in DILLER if k in yol) + '</nav>')


def _page(cfg, title: str, body: str, depth: int, active: str, *, app: bool = False, scripts=(), desc: str = "",
          head: str = "", dil: str = "tr", diller: dict | None = None) -> str:
    """diller: bu sayfanın başka dillerdeki karşılıkları {dil: yol}; verilirse menüde dil seçici ve hreflang bağlantıları."""
    r = "../" * depth
    v = cfg._surum
    aktif = NAV_UST.get(active, active)
    ui = ARAYUZ.get(dil, ARAYUZ["tr"])

    def ogeler():
        for h, t, k in NAV:
            if k in ("rapor", "ozet") and not cfg.directions:
                continue
            if dil != "tr":
                h2, t = NAV_DIL[dil][k]
                h = h2 or h
            yield h, t, k
    nav = "".join(f'<a href="{r}{h}"{" aria-current=page" if k == aktif else ""}>{E(t)}</a>' for h, t, k in ogeler())
    if diller:
        head += "".join(f'<link rel="alternate" hreflang="{k}" href="{r}{u}">' for k, u in diller.items())
    ad, alt = _marka(cfg)
    kurgu = ('<div class="kurgu">Kurgusal deneme verisi: limanlar, ülkeler ve gemiler test için uydurulmuştur; '
             'gerçek bir olayı göstermez.</div>') if cfg.fictional else ""
    foot = "" if app else _alt_bilgi(cfg, r, dil)
    js = "".join(f'<script src="{r}assets/{s}?v={v}" defer></script>' for s in scripts)
    yon = ' dir="rtl"' if dil == "ar" else ""
    return (f'<!doctype html><html lang="{dil}"{yon}><head><meta charset="utf-8">'
            f'<meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover">'
            f'<title>{E(title)} – {E(ad)}</title><meta name="description" content="{E(desc or cfg.description)}">'
            f'<meta property="og:type" content="website"><meta property="og:site_name" content="{E(ad)}">'
            f'<meta property="og:title" content="{E(title)}"><meta property="og:description" content="{E(desc or cfg.description)}">'
            f'<meta name="twitter:card" content="summary">'
            f'<link rel="icon" href="{FAVICON}"><meta name="color-scheme" content="light dark">{TEMA}'
            f'<link rel="stylesheet" href="{r}assets/stil.css?v={v}">{head}</head>'
            f'<body class="{"uyg" if app else "icerik"}" data-tz="{E(cfg.tz)}"><a class="atla" href="#icerik">{E(ui["atla"])}</a>'
            f'<header class="ust"><a class="marka" href="{r}{NAV_DIL[dil]["ozet"][0] if dil != "tr" else "index.html"}">{SIMGE}<b>{E(ad)}</b>'
            f'{f"<span>{E(alt)}</span>" if alt and dil == "tr" else ""}</a><nav aria-label="{E(ui["bolumler"])}">{nav}</nav>'
            f'{dil_secici(r, dil, diller) if diller else ""}'
            f'<button type="button" class="tema" id="tema">{E(ui["tema"])}</button></header>{kurgu}{body}{foot}'
            f'<script src="{r}assets/ortak.js?v={v}" defer></script>{js}</body></html>')


def _harita_head(r: str) -> str:
    return (f'<link rel="preload" href="{r}vendor/maplibre-gl.js" as="script">'
            f'<link rel="stylesheet" href="{r}vendor/maplibre-gl.css">'
            '<link rel="preconnect" href="https://tiles.openfreemap.org" crossorigin>')


def _draught(a, b) -> str:
    if a is None and b is None:
        return "–"
    s = f"{a if a is not None else '?'} → {b if b is not None else '?'} m"
    if a is not None and b is not None and abs(b - a) >= 0.5:
        s += f" ({'+' if b > a else ''}{round(b - a, 1)})"
    return s


def _isaret(cls: str) -> str:
    return f'<span class="isaret" style="--c:var(--c-{harita.FAMILY[cls]})">{E(harita.ALL_LABELS.get(cls, cls))}</span>'


# --------------------------------------------------------------------------- ana sayfa
def _manset(cfg, recs, y):
    a, b = y.split(">")
    sel = [r for r in recs if r["y"] == y]
    n = len(sel)
    dark = sum(1 for r in sel if r["a"] == "karanlik")
    ts = sorted(x for x in ((r.get("t1") or r.get("t0")) for r in sel) if x)
    head = f"{cfg.country_name(a)} limanlarından {cfg.country_name(b)} yönüne {_n(n)} sefer"
    if n:
        sub = f"{_tarih(cfg, ts[0])} ile {_tarih(cfg, ts[-1])} arasında, AIS kayıtlarına göre."
        if dark:
            sub += f" {_n(dark)} seferde gemi yolda sinyalini kapattı ya da varış limanı kayıtsız kaldı."
    else:
        sub = "Henüz sefer kaydı yok. Veri toplandıkça bu sayfa her saat güncellenir."
    return head, sub, sel


def _index(cfg, recs, meta) -> str:
    yonler = [f"{a}>{b}" for a, b in cfg.directions]
    y0 = yonler[0] if yonler else ""
    head, sub, sel = _manset(cfg, recs, y0) if y0 else (cfg.name, "Beyan testi kapalı; haritada takipteki gemiler görünür.", [])
    sayac = Counter(r["a"] for r in sel)
    aileler = "".join(
        f'<button type="button" class="sinif" data-a="{k}" aria-pressed="true" style="--c:var(--c-{k})">'
        f'<span class="cizgi"></span><b>{E(harita.FAMILY_LABELS[k])}</b><span class="sayi">{_n(sayac.get(k, 0))}</span>'
        f'<small>{E(harita.FAMILY_NOTES[k])}</small></button>' for k in harita.FAMILY_ORDER)
    yon_btn = "".join(f'<button type="button" data-y="{E(y)}" aria-pressed="{str(i == 0).lower()}">'
                      f'{E(cfg.country_name(y.split(">")[0]))} → {E(cfg.country_name(y.split(">")[1]))}</button>'
                      for i, y in enumerate(yonler))
    son = sorted(sel, key=lambda r: r.get("t1") or r.get("t0") or "", reverse=True)[:30]
    satirlar = "".join(
        f'<li><button type="button" class="satir" data-id="{r["id"]}" style="--c:var(--c-{r["a"]})">'
        f'<span class="serit{" g" if r["s"] == "g" else ""}"></span><b>{E(r.get("n") or "Adı bilinmiyor")}</b>'
        f'<time>{E(_tarih(cfg, r.get("t1") or r.get("t0")))}</time>'
        f'<span class="rota">{E(r.get("o") or "")} → {E(r.get("d") or "varış kayıtsız")}</span></button></li>' for r in son)
    hedef = json.loads(get_meta(cfg._con, "gecmis_hedef", "null") or "null")
    ts = sorted(x for x in ((r.get("t1") or r.get("t0")) for r in recs) if x)
    isaretler = sorted([{"gun": str(a["gun"])[:10], "etiket": a["etiket"]}
                        for a in (cfg.declaration.get("aciklamalar") or []) + (cfg.declaration.get("isaretler") or [])
                        if a.get("gun") and a.get("etiket")], key=lambda x: x["gun"])
    ayar = {"kok": "", "surum": cfg._surum, "yonler": yonler or [""], "isaretler": isaretler,
            "beyan": (hedef or {}).get("baslangic"),
            "baslangic": min(filter(None, [str(cfg.gecmis.get("erken_baslangic") or ""), (hedef or {}).get("baslangic")]),
                             default=None) or (ts[0][:10] if ts else iso(now_utc())[:10])}
    kaynak = Counter(r["s"] for r in sel)
    body = f'''<main class="uygulama" id="icerik">
<aside class="panel" id="panel" aria-label="Seferler">
  <div class="panel-bas"><button type="button" class="cekme" id="cekme" aria-expanded="false" aria-controls="panel">
    <span class="gizli">Listeyi aç ya da kapat</span></button>
    <h1 class="manset" id="manset">{E(head)}</h1><p class="manset-alt" id="manset-alt">{E(sub)}</p></div>
  <div class="panel-govde">
    <div class="kontrol">
      {f'<div class="dugmeler" role="group" aria-label="Yön">{yon_btn}</div>' if len(yonler) > 1 else ""}
      <div class="siniflar" id="siniflar" role="group" aria-label="Sefer türleri">{aileler}</div>
      <div class="dugmeler" role="group" aria-label="Kaynak">
        <button type="button" data-k="c" aria-pressed="true">Canlı kayıt <span class="sayi">{_n(kaynak.get("c", 0))}</span></button>
        <button type="button" data-k="g" aria-pressed="true">Geçmiş tarama <span class="sayi">{_n(kaynak.get("g", 0))}</span></button></div>
      <div class="dugmeler petrol" role="group" aria-label="Çıkış terminali">
        <button type="button" data-p="" aria-pressed="true">Hepsi <span class="sayi"></span></button>
        <button type="button" data-p="sv" aria-pressed="false">Petrol terminalleri <span class="sayi"></span></button>
        <button type="button" data-p="ceyhan" aria-pressed="false">Ceyhan çevresi <span class="sayi"></span></button></div>
      <label class="ara"><span class="gizli">Gemi ara</span><input type="search" id="ara" placeholder="Gemi adı, IMO ya da MMSI" autocomplete="off"></label>
      <div class="hat" id="hat" hidden></div>
    </div>
    <div id="liste"><ul class="liste">{satirlar}</ul></div>
    <div id="detay" hidden></div>
    <footer class="panel-alt">Renk sefer türünü, kavisli çizginin kalınlığı o hattaki sefer sayısını gösterir. Kavisli çizgi
    çıkış ve varış limanlarını bağlar, gerçek güzergâhı göstermez; ince düz çizgi bu sitenin kaydettiği gerçek AIS izidir.
    Yeşil daireler ara limanlardır, büyüklükleri oraya uğrayan sefer sayısıdır. Macenta noktalı çizgi AIS sinyalinin kesildiği
    aralıktır. Bir hatta ya da ara limana tıklarsan yalnızca oradan geçen seferler listelenir ve bütün bacakları çizilir.<br><br>
    Veri: AIS (aisstream.io). Geçmiş tarama: <a href="https://globalfishingwatch.org">Powered by Global Fishing Watch.</a>
    Harita: OpenFreeMap, OpenStreetMap. Son güncelleme: {E(_tarih(cfg, meta["olusturma"], True))}.
    <a href="kanit.html">Kanıt zinciri</a>, <a href="yontem.html">yöntem</a>.</footer>
  </div>
</aside>
<section class="harita" aria-label="Harita">
  <div id="harita"></div>
  <div class="katmanlar yuzer" role="group" aria-label="Katmanlar">
    <label><input type="checkbox" name="canli" checked> Takipteki gemiler</label>
    <label><input type="checkbox" name="olay"> Açık deniz olayları</label>
    <label><input type="checkbox" name="sahte"> Sahte konumlar</label></div>
  <div class="zaman yuzer"><button type="button" class="oynat" id="oynat" aria-label="Geçmişi oynat">{OYNAT_SVG}</button>
    <svg class="cizelge" id="cizelge" role="img" aria-label="Aylara göre sefer sayısı. Bir ayı seçmek için tıkla, aralık seçmek için sürükle."></svg>
    <button type="button" class="tumu" id="tumu">Tüm dönem</button></div>
  <div class="ipucu" id="ipucu" hidden></div>
  <div class="harita-mesaj yuzer" id="harita-mesaj" hidden></div>
</section>
</main>
<script id="ayar" type="application/json">{json.dumps(ayar, ensure_ascii=False)}</script>'''
    return _page(cfg, "Harita", body, 0, "harita", app=True, scripts=("harita.js",), head=_harita_head(""),
                 desc=f"{head}. {sub}")


def _ana(cfg, o, dil: str = "tr") -> str:
    d = next(iter(o["yonler"].values()), None)
    n = lambda x: anasayfa._sayi(x, dil)  # noqa: E731
    if d:
        desc = {"tr": f"Türkiye’nin İsrail’le ticareti durdurduğunu açıkladığı 2 Mayıs 2024’ten bu yana Türk limanlarından "
                      f"İsrail limanlarına {n(d['sonra'])} sefer, {n(d['gemi_sonra'])} gemi.",
                "en": f"Since Türkiye declared on 2 May 2024 that it had halted trade with Israel: {n(d['sonra'])} voyages "
                      f"from Turkish ports to Israeli ports, {n(d['gemi_sonra'])} ships.",
                "ar": f"منذ أن أعلنت تركيا في 2 مايو 2024 وقف التجارة مع إسرائيل: {n(d['sonra'])} رحلة من الموانئ التركية "
                      f"إلى الموانئ الإسرائيلية، {n(d['gemi_sonra'])} سفينة."}[dil]
    else:
        desc = cfg.description
    baslik = {"tr": "Beyan ve kayıt", "en": "Declaration and record", "ar": "التصريح والسجل"}[dil]
    return _page(cfg, baslik, anasayfa.build(cfg, o, E, dil), 0, "ozet", desc=desc, dil=dil, diller=dict(anasayfa.DOSYA))


# --------------------------------------------------------------------------- beyan
def _aylik(recs, y):
    sel = [r for r in recs if r["y"] == y]
    cnt = Counter(((r.get("t1") or r.get("t0") or "")[:7], r["a"]) for r in sel)
    months = sorted({m for m, _ in cnt if m}, reverse=True)
    rows = []
    for m in months:
        vals = [cnt.get((m, k), 0) for k in harita.FAMILY_ORDER]
        rows.append([E(_ay(m))] + [_n(v) if v else "–" for v in vals] + [f"<b>{_n(sum(vals))}</b>"])
    return rows


def _beyan(cfg, recs, live_routes, port_name) -> str:
    d = cfg.declaration
    b = ['<main class="sayfa" id="icerik"><header><h1>Beyan testi</h1><p class="giris">Resmî açıklamalar ve AIS kayıtlarına '
         'göre gerçekleşen gemi hareketleri yan yana. Sayılar gemi hareketidir; yükün kendisi yalnızca dayanaklarıyla '
         'birlikte “muhtemel” olarak verilir.</p></header>']
    if d.get("metin"):
        b.append(f'<blockquote class="alinti"><p>{E(d["metin"])}</p><footer>{E(d.get("tarih") or "")} {E(d.get("kaynak") or "")}</footer></blockquote>')
    for a in d.get("aciklamalar") or []:
        src = E(a.get("kaynak") or "kaynak")
        if a.get("url"):
            src = f'<a href="{E(a["url"])}" rel="noopener">{src}</a>'
        b.append(f'<blockquote class="alinti"><p>“{E(a.get("metin", ""))}”</p><footer>{E(a.get("kim") or "")}, '
                 f'{E(a.get("tarih") or "")}. Kaynak: {src}</footer></blockquote>')
    if d.get("karsi_gorus"):
        b.append(f'<h2>Resmî yanıtlar ve karşı görüş</h2><p>{E(d["karsi_gorus"])}</p>')
    head = ["Ay"] + [harita.FAMILY_LABELS[k] for k in harita.FAMILY_ORDER] + ["Toplam"]
    for (A, B) in cfg.directions:
        y = f"{A}>{B}"
        b.append(f'<h2>{E(cfg.country_name(A))} → {E(cfg.country_name(B))}</h2>'
                 f'<p class="not">Canlı kayıt ve geçmiş tarama birlikte. Ayrıntılar ve uydu bağlantıları için '
                 f'<a href="harita.html#y={E(y)}">haritada aç</a>.</p>')
        b.append(_tbl(head, _aylik(recs, y), num=(1, 2, 3, 4, 5)))
        rows = []
        for r in [x for x in live_routes if x["direction"] == y][:60]:
            rows.append([f'<a href="gemiler/{E(r["vkey"])}.html">{E(r["name"])}</a>',
                         f'{E(port_name.get(r["origin_port"], r["origin_port"]))}<br><span class="not">{E(_tarih(cfg, r["t_dep"]))}</span>',
                         (f'{E(port_name.get(r["dest_port"], r["dest_port"]))}<br><span class="not">{E(_tarih(cfg, r["t_arr"]))}</span>'
                          if r["dest_port"] else '<span class="uyari">Kayıtsız</span>'),
                         _isaret(r["cls"]), f'<a href="harita.html#sec=c{r["id"]}">Haritada</a>'])
        b.append("<h3>Canlı kayıttaki son seferler</h3>" + _tbl(["Gemi", "Çıkış", "Varış", "Tür", ""], rows,
                                                                 bos="Canlı kayıtta henüz sefer yok."))
    b.append("</main>")
    return _page(cfg, "Beyan testi", "".join(b), 0, "beyan")


# --------------------------------------------------------------------------- gemiler
def _gemi(cfg, con, key, mmsis, vessels, tracking, port_name, names) -> str:
    main = max(mmsis, key=lambda m: (vessels.get(m) or {}).get("last_seen") or "")
    vs = vessels.get(main) or {}
    q = ",".join("?" * len(mmsis))
    tr = next((tracking[m] for m in mmsis if m in tracking), None)
    group = ship_group(vs.get("type"))
    hz = hazard_category(vs.get("type"))
    routes = [dict(r) for r in con.execute(
        f"SELECT * FROM routes WHERE mmsi IN ({q}) OR via_mmsi IN ({q}) ORDER BY t_dep DESC", (*mmsis, *mmsis))]
    visits = [dict(v) for v in con.execute(
        f"SELECT * FROM visits WHERE mmsi IN ({q}) AND (transit IS NOT 1 OR status='open') ORDER BY t_in DESC LIMIT 300", mmsis)]
    evs = [dict(e) for e in con.execute(
        f"SELECT * FROM events WHERE (mmsi IN ({q}) OR mmsi2 IN ({q})) AND kind != 'spoof' ORDER BY t_start DESC LIMIT 300",
        (*mmsis, *mmsis))]
    spoofs = con.execute(f"SELECT count(*) FROM events WHERE mmsi IN ({q}) AND kind='spoof'", mmsis).fetchone()[0]
    hist = json.loads(vs.get("history") or "[]")
    ad = vs.get("name") or f"MMSI {main}"
    takip = "–"
    if tr:
        takip = (f"{'Takipte' if tr['status'] == 'active' else 'Takip bitti'}, {_tarih(cfg, tr['start'])} – "
                 f"{_tarih(cfg, tr['ended'] or tr['until'])}" + (f" ({tr['end_reason']})" if tr.get("end_reason") else ""))
    kim = [("IMO", vs.get("imo") or "–"), ("MMSI", ", ".join(map(str, mmsis))), ("Çağrı işareti", vs.get("callsign") or "–"),
           ("Tip", SHIP_GROUP_LABELS[group] + (f", tehlikeli yük kat. {hz}" if hz else "")),
           ("Boy", f"{vs['length']:.0f} m" if vs.get("length") else "–"),
           ("Son beyan edilen varış", vs.get("dest") or "–"), ("Takip", takip)]
    b = [f'<main class="sayfa" id="icerik"><header><h1>{E(ad)}</h1><p class="giris">{E(SHIP_GROUP_LABELS[group])}. '
         f'{_n(len(routes))} sefer kaydı, {_n(len(visits))} liman ziyareti, {_n(len(evs))} açık deniz olayı.'
         f'{f" {_n(spoofs)} konum tutarsızlığı (olası GPS karıştırma) analizden çıkarıldı." if spoofs else ""}</p></header>',
         '<dl class="kimlik-tablo">' + "".join(
             f'<div{" class=genis" if k == "Takip" else ""}><dt>{E(k)}</dt><dd>{E(str(v))}</dd></div>' for k, v in kim) + "</dl>",
         f'<h2>Geçmiş</h2><div class="mini-harita" id="gemi-harita" data-kok="../" data-anahtar="{E(key)}" data-surum="{cfg._surum}">'
         '<div class="harita-ic"></div></div><div class="oynatici"><button type="button" class="eylem" id="gemi-oynat">Oynat</button>'
         '<input type="range" id="kaydir" aria-label="Zaman"><output id="an" for="kaydir"></output></div>'
         '<p class="not">Kalın çizgi seçili ana kadar geçilen yolu, ince çizgi bütün izi gösterir. Macenta kesik çizgi AIS '
         'sinyalinin kesildiği aralıktır. Daireler uğradığı limanlardır.</p>']
    if routes:
        rows = [[f'{E(port_name.get(r["origin_port"], r["origin_port"]))}<br><span class="not">{E(_tarih(cfg, r["t_dep"]))}</span>',
                 (f'{E(port_name.get(r["dest_port"], r["dest_port"]))}<br><span class="not">{E(_tarih(cfg, r["t_arr"]))}</span>'
                  if r["dest_port"] else '<span class="uyari">Kayıtsız</span>'),
                 _isaret(r["cls"]) + (f'<br><span class="not">Yükü veren: {E(r["via_name"])}</span>'
                                       if r["via_mmsi"] and r["mmsi"] in mmsis else ""),
                 f'{E(r["cargo"] or "–")}<br><span class="not">güven: {E(r["cargo_conf"] or "–")}</span>',
                 f'<a href="../harita.html#sec=c{r["id"]}">Haritada</a>'] for r in routes]
        b.append("<h2>Seferler</h2>" + _tbl(["Çıkış", "Varış", "Tür", "Muhtemel yük", ""], rows))
    b.append("<h2>Liman ziyaretleri</h2>" + _tbl(["Liman", "Giriş", "Çıkış", "Terminal", "Su çekimi", "Beyan edilen varış"], [
        [E(port_name.get(v["port"], v["port"])), E(_tarih(cfg, v["t_in"], True)),
         E(_tarih(cfg, v["t_out"], True)) if v["t_out"] else "Limanda", E(v["terminal"] or "–"),
         E(_draught(v["draught_in"], v["draught_out"])), E(v["dest_out"] or "–")] for v in visits]))
    if evs:
        rows = []
        for e in evs:
            d = json.loads(e["detail"] or "{}")
            other = e["mmsi2"] if e["mmsi"] in mmsis else e["mmsi"]
            extra = f", {names.get(other) or other} ile" if e["kind"] == "sts" else ""
            rows.append([f'<span class="{"uyari" if e["kind"] == "gap" else ""}">{E(EVENT_LABELS.get(e["kind"], e["kind"]))}</span>',
                         E(_tarih(cfg, e["t_start"], True)), E(_tarih(cfg, e["t_end"], True)),
                         E(f'{d.get("saat", "–")} saat{extra}')])
        b.append("<h2>Açık deniz olayları</h2>" + _tbl(["Olay", "Başlangıç", "Bitiş", "Ayrıntı"], rows))
    if hist:
        b.append("<h2>Kimlik değişiklikleri</h2>" + _tbl(["Zaman", "Alan", "Eski", "Yeni"], [
            [E(_tarih(cfg, h["t"], True)), E(h["alan"]), E(str(h["eski"])), E(str(h["yeni"]))] for h in hist]))
    b.append("</main>")
    return _page(cfg, ad, "".join(b), 1, "gemiler", scripts=("gemi.js",), head=_harita_head("../"),
                 desc=f"{ad}: AIS izi, liman ziyaretleri ve seferleri.")


def _gemiler(cfg, con, keys, vessels, tracking) -> str:
    counts = Counter()
    for r in con.execute("SELECT vkey, via_vkey FROM routes"):
        counts[r["vkey"]] += 1
        if r["via_vkey"]:
            counts[r["via_vkey"]] += 1
    rows = []
    for key, mmsis in keys.items():
        main = max(mmsis, key=lambda m: (vessels.get(m) or {}).get("last_seen") or "")
        vs = vessels.get(main) or {}
        tr = next((tracking[m] for m in mmsis if m in tracking), None)
        active = bool(tr and tr["status"] == "active")
        rows.append((active, vs.get("last_seen") or "", [
            f'<a href="{E(key)}.html">{E(vs.get("name") or "MMSI " + str(main))}</a>', E(str(vs.get("imo") or "–")),
            E(", ".join(map(str, mmsis))), E(SHIP_GROUP_LABELS[ship_group(vs.get("type"))]),
            _n(counts.get(key, 0)) if counts.get(key) else "–", "Takipte" if active else "–",
            E(_tarih(cfg, vs.get("last_seen")))]))
    rows.sort(key=lambda x: (x[0], x[1]), reverse=True)
    body = ('<main class="sayfa" id="icerik"><header><h1>Gemiler</h1><p class="giris">Takip edilen, bir sefere ya da açık '
            'deniz olayına karışan gemiler. Gemiler IMO numarasıyla tanınır; adı veya MMSI numarası değişse de aynı sayfada '
            'kalır.</p></header><p><label class="ara"><span class="gizli">Gemi ara</span><input type="search" id="gemi-ara" '
            'placeholder="Gemi adı, IMO ya da MMSI" autocomplete="off"></label></p>'
            + _tbl(["Gemi", "IMO", "MMSI", "Tip", "Sefer", "Durum", "Son görülme"], [r[2] for r in rows], num=(4,),
                   bos="Henüz takip edilen gemi yok.")
            + '<script>document.getElementById("gemi-ara").addEventListener("input",function(){var q=this.value.toLocaleLowerCase("tr");'
              'document.querySelectorAll("tbody tr").forEach(function(r){r.hidden=q&&r.textContent.toLocaleLowerCase("tr").indexOf(q)<0})})'
              '</script></main>')
    return _page(cfg, "Gemiler", body, 1, "gemiler")


# --------------------------------------------------------------------------- limanlar
def _kapsama(cfg, con, kisa: bool = False) -> str:
    """Canlı kayıtta hiç ziyaret görülmeyen izlenen limanlar (kıyı alıcısı yoksa canlı veri gelmez)."""
    first = con.execute("SELECT min(t_in) FROM visits").fetchone()[0]
    if not first:
        return ""
    since = add_hours(iso(now_utc()), -24 * 7)
    cnt = Counter(r[0] for r in con.execute("SELECT port FROM visits WHERE t_in >= ?", (since,)))
    eksik = [p.name for p in cfg.ports if p.role == "izlenen" and not cnt.get(p.code)]
    if not eksik:
        return ""
    donem = "Son 7 günde" if first <= since else "Canlı toplama başladığından beri"
    neden = "" if kisa else ("aisstream.io gönüllülerin kıyıya kurduğu alıcılarla çalışır ve bu limanların çevresinde alıcısı "
                             "yok gibi görünüyor; ")
    return (f'<p class="not">{donem} canlı kayıtta hiç gemi görülmeyen izlenen limanlar: {E(", ".join(eksik))}. '
            f'{neden}{"B" if kisa else "b"}uralardan çıkan seferler yalnızca geçmiş taramada (Global Fishing Watch) görünür.</p>')


def _limanlar(cfg, con, days, keys) -> None:
    out = cfg.site_dir
    counts = Counter(r[0] for r in con.execute("SELECT port FROM visits WHERE transit IS NOT 1"))

    def map_day(code):
        for d in days:
            if (out / "arsiv" / d / f"{code}.png").exists():
                return d
        return None

    figs = []
    for p in cfg.ports:
        if p.role != "izlenen":
            continue
        md = map_day(p.code)
        img = (f'<img src="../arsiv/{md}/{p.code}.png" alt="{E(p.name)} limanındaki gemi izleri, {E(md)}" loading="lazy" '
               f'width="880" height="660">' if md else "")
        figs.append(f'<figure><a href="{p.code}.html">{img}</a><figcaption><a href="{p.code}.html"><b>{E(p.name)}</b></a>'
                    f'<span>{_n(counts.get(p.code, 0))} ziyaret{f", son harita {E(_tarih(cfg, md + "T12:00:00Z"))}" if md else ""}</span>'
                    '</figcaption></figure>')
    rol = {"izlenen": "İzlenen: uğrayan her gemi takibe alınır", "varis": "Varış kontrolü"}
    rows = [[f'<a href="{p.code}.html">{E(p.name)}</a>', E(cfg.country_name(p.country)),
             E("Kıyı yaklaşma alanı" if p.approach else rol.get(p.role, p.role)), _n(counts.get(p.code, 0))] for p in cfg.ports]
    body = ('<main class="sayfa" id="icerik"><header><h1>Limanlar</h1><p class="giris">İzlenen limanlara uğrayan her gemi '
            'takibe alınır. Diğer limanlar ve kıyı alanı, takipteki gemilerin nereye vardığını kaydetmek için dinlenir.'
            '</p></header>' + _kapsama(cfg, con) + (f'<div class="limanlar">{"".join(figs)}</div>' if figs else "")
            + "<h2>Bütün alanlar</h2>" + _tbl(["Liman", "Ülke", "Rol", "Ziyaret"], rows, num=(3,)) + "</main>")
    _write(out / "limanlar" / "index.html", _page(cfg, "Limanlar", body, 1, "limanlar"))
    names = {r["mmsi"]: r["name"] for r in con.execute("SELECT mmsi, name FROM vessels")}
    m2k, _ = vessel_keys(con)
    for p in cfg.ports:
        md = map_day(p.code)
        vis = [dict(v) for v in con.execute(
            "SELECT * FROM visits WHERE port=? AND (transit IS NOT 1 OR status='open') ORDER BY t_in DESC LIMIT 200", (p.code,))]
        vrows = []
        for v in vis:
            k = m2k.get(v["mmsi"], f"mmsi{v['mmsi']}")
            label = E(names.get(v["mmsi"]) or f"MMSI {v['mmsi']}")
            vrows.append([f'<a href="../gemiler/{E(k)}.html">{label}</a>' if k in keys else label,
                          E(_tarih(cfg, v["t_in"], True)), E(_tarih(cfg, v["t_out"], True)) if v["t_out"] else "Limanda",
                          E(v["terminal"] or "–"), E(_draught(v["draught_in"], v["draught_out"])), E(v["dest_out"] or "–")])
        arch = [[E(d), f'<a href="../arsiv/{d}/{p.code}.csv">CSV</a>, <a href="../arsiv/{d}/{p.code}.json">JSON</a>'
                 + (f', <a href="../arsiv/{d}/{p.code}.png">harita</a>' if (out / "arsiv" / d / f"{p.code}.png").exists() else "")]
                for d in days[:120]]
        terms = ", ".join(t.name for t in p.terminals) or "tanımlı değil"
        img = (f'<p><img src="../arsiv/{md}/{p.code}.png" alt="{E(p.name)} limanındaki gemi izleri, {E(md)}" width="880" '
               f'height="660" style="max-width:100%;height:auto;border:1px solid var(--rule);border-radius:8px"></p>') if md else ""
        body = (f'<main class="sayfa" id="icerik"><header><h1>{E(p.name)}</h1><p class="giris">{E(cfg.country_name(p.country))}. '
                f'{E("Kıyı yaklaşma alanı" if p.approach else rol.get(p.role, p.role))}. Terminaller: {E(terms)}.</p></header>'
                f'{img}<h2>Son ziyaretler</h2>'
                + _tbl(["Gemi", "Giriş", "Çıkış", "Terminal", "Su çekimi", "Beyan edilen varış"], vrows)
                + "<h2>Günlük arşiv</h2>" + _tbl(["Gün", "Dosyalar"], arch, bos="Henüz arşivlenmiş gün yok.") + "</main>")
        _write(out / "limanlar" / f"{p.code}.html", _page(cfg, p.name, body, 1, "limanlar"))


# --------------------------------------------------------------------------- geçmiş, kanıt, yöntem
def _gecmis(cfg, recs, st) -> str:
    t = st.get("hedef") or {}
    done, total = st.get("gorev") or [0, 0]
    pct = int(100 * done / total) if total else 0
    prog = ("Tarama tamamlandı." if st.get("tamam") else
            f"Tarama sürüyor: {_n(done)} / {_n(total)} sorgu tamamlandı (şimdiye kadar bilinen sorgular; yeni gemi "
            "bulundukça sayı artar). Her saatlik çalıştırmada kaldığı yerden devam eder.")
    retro = [r for r in recs if r["s"] == "g"]
    bas = _tarih(cfg, t["baslangic"] + "T12:00:00Z") if t.get("baslangic") else "?"
    son = st.get("son_dilim") or t.get("bitis")
    bit = _tarih(cfg, son + "T12:00:00Z") if son else "?"
    prog += (" Tarama her hafta yeni dönemi ekler; GFW verisi birkaç gün geç oluştuğu için son günler bir sonraki "
             "haftada gelir.")
    b = [f'<main class="sayfa" id="icerik"><header><h1>Geçmiş tarama</h1><p class="giris">{E(bas)} ile {E(bit)} arası. '
         'Global Fishing Watch’ın AIS verisinden ürettiği liman ziyaretleri ve AIS boşlukları üzerinden yapılır.</p></header>',
         f'<p>{E(prog)}</p><div class="ilerleme" role="progressbar" aria-valuenow="{pct}" aria-valuemin="0" aria-valuemax="100">'
         f'<i style="width:{pct}%"></i></div>',
         '<p class="not"><a href="https://globalfishingwatch.org">Powered by Global Fishing Watch.</a> Veri lisansı CC BY-NC 4.0, '
         'ticari olmayan kullanım. Bu kayıtlar GFW’nin hesapladığı olaylara dayanır ve bu sitenin kanıt zincirinde ham verisi '
         'yoktur; her kaydın uydu bağlantılarıyla elle doğrulanması önerilir.</p>',
         '<p class="eylemler"><a class="eylem ana" href="harita.html#k=g">Geçmiş taramayı haritada gör</a>'
         '<a class="eylem" href="veri/gecmis.json">Bütün kayıtlar (JSON)</a></p>']
    head = ["Ay"] + [harita.FAMILY_LABELS[k] for k in harita.FAMILY_ORDER] + ["Toplam"]
    for (A, B) in cfg.directions:
        b.append(f"<h2>{E(cfg.country_name(A))} → {E(cfg.country_name(B))}</h2>"
                 + _tbl(head, _aylik(retro, f"{A}>{B}"), num=(1, 2, 3, 4, 5), bos="Henüz kayıt yok."))
    b.append("</main>")
    return _page(cfg, "Geçmiş tarama", "".join(b), 0, "gecmis")


def _kanit(cfg, chain) -> str:
    rows = [[E(c["gun"]), f'<span class="kod">{c["gun_hash"]}</span>', f'<span class="kod">{c["kayit_hash"][:16]}…</span>',
             "var" if c.get("opentimestamps") else "yok",
             f'<a href="arsiv/{c["gun"]}/MANIFEST.sha256">manifest</a>, <a href="arsiv/{c["gun"]}/ozet.json">özet</a>, '
             f'<a href="arsiv/{c["gun"]}/izler.json">izler</a>, <a href="{ham_url(c["gun"])}">ham veri</a>'
             + (f', <a href="arsiv/{c["gun"]}/MANIFEST.sha256.ots">damga</a>' if c.get("opentimestamps") else "")]
            for c in reversed(chain)]
    body = ('<main class="sayfa" id="icerik"><header><h1>Kanıt zinciri</h1><p class="giris">Her gün bittiğinde o günün bütün '
            'dosyaları (ham AIS mesajları, ziyaret listeleri, gemi izleri, haritalar, olaylar) tek tek SHA-256 ile özetlenir. '
            'Bu listenin özeti “gün hash’i”dir. Her gün bir önceki günün kaydına bağlanır; geçmişteki tek bir bayt değişirse '
            'zincir kırılır. Gün hash’i ayrıca Bitcoin blok zincirine damgalanır (OpenTimestamps).</p></header>'
            '<h2>Bir günü kendin doğrula</h2><ol class="adim-liste">'
            '<li>Günün klasöründeki dosyaları, <code>MANIFEST.sha256</code> dosyasını ve “ham veri” bağlantısındaki '
            '<code>ham.jsonl.gz</code> dosyasını aynı klasöre indir.</li>'
            '<li>Klasörde <code>sha256sum -c MANIFEST.sha256</code> çalıştır; her satır OK olmalı.</li>'
            '<li><code>sha256sum MANIFEST.sha256</code> sonucu aşağıdaki gün hash’iyle aynı olmalı.</li>'
            '<li>Damga varsa <code>ots verify MANIFEST.sha256.ots</code> ile Bitcoin kaydını kontrol et.</li></ol>'
            '<p>Zincirin tamamı: <a href="kanit/zincir.jsonl">zincir.jsonl</a></p>'
            + _tbl(["Gün", "Gün hash’i (SHA-256)", "Zincir kaydı", "Bitcoin damgası", "Dosyalar"], rows,
                   bos="Henüz arşivlenmiş gün yok. İlk gün, gece yarısından sonraki ilk çalıştırmada mühürlenir.")
            + "</main>")
    return _page(cfg, "Kanıt zinciri", body, 0, "kanit")


def _yontem(cfg) -> str:
    th = cfg.th
    home = {p.country for p in cfg.ports if p.role == "izlenen"}
    aktarma = set(th.get("aktarma_ulkeleri") or []) or (set(cfg.countries) - home - cfg.dest_countries())
    ara_ulke = ", ".join(sorted(cfg.country_name(c) for c in aktarma)) or "yapılandırmadaki diğer ülkeler"
    bogaz = ", ".join(z["ad"] for z in th.get("gecis_bolgeleri") or [])
    body = f'''<main class="sayfa" id="icerik"><header><h1>Yöntem ve sınırlar</h1><p class="giris">Bu site gemilerin kendi
yayınladığı AIS mesajlarını toplar, liman ziyaretlerini ve açık denizdeki davranışları kurala dayalı olarak sınıflandırır.
Kurallar aşağıda; aynı veriden herkes aynı sonuca ulaşabilir.</p></header>
<nav class="alt-sayfalar" aria-label="Ayrıntılı sayfalar"><a href="rapor/index.html">Rapor (makale)</a>
<a href="beyan.html">Beyan testi: aylık karşılaştırma</a><a href="gemiler/index.html">Canlı takipteki gemiler</a>
<a href="limanlar/index.html">Limanlar ve kapsama</a>{'<a href="gecmis.html">Geçmiş tarama durumu</a>' if cfg._has_gecmis else ""}
<a href="kanit.html">Kanıt zinciri</a></nav>
<h2>Veri</h2><p>Canlı kayıt: AIS mesajları <a href="https://aisstream.io">aisstream.io</a> üzerinden toplanır. Kaydedilen her mesaj
değiştirilmeden günlük ham dosyaya yazılır; aynı geminin çok sık tekrarlanan konumları seyreltilir. Limanların çevresindeki
bütün gemiler ve takipteki gemiler dünyanın her yerinde dinlenir. Toplayıcının veri alamadığı süreler kesinti olarak kaydedilir.
aisstream.io gönüllülerin kıyıya kurduğu alıcılarla çalışır; alıcısı olmayan limanlardan canlı veri gelmez.</p>{_kapsama(cfg, cfg._con, kisa=True)}
<p>Geçmiş tarama: <a href="https://globalfishingwatch.org">Global Fishing Watch</a>’ın uydu ve kıyı alıcılarının AIS verisinden
hesapladığı liman ziyaretleri ve AIS boşlukları. Beyan tarihinden bu yana bütün dönem taranır, sonra her hafta yeni dönem eklenir;
GFW verisi birkaç gün geç oluştuğu için son günler bir sonraki haftada gelir.</p>
<h2>Ziyaret ve takip</h2><p>Bir gemi liman alanına girip en az {th["ziyaret_min_dakika"]} dakika kalır ve bu sürede en az bir kez
durursa ziyaret sayılır. İzlenen limana uğrayan her gemi {th["takip_gun"]} gün boyunca ya da hedef ülkeye varana kadar izlenir.
Denizde takipli bir gemiyle buluşan gemi de takibe alınır.</p>
<p>{E(bogaz)} içindeki demirlemeler liman uğrağı sayılmaz: Karadeniz’den gelen gemiler buralarda geçiş sırası bekler ve bu
bekleyiş Türk limanından çıkış gibi görünürdü.</p>
<h2>Sefer türleri</h2><p>Haritadaki renkler dört aileyi gösterir:</p><ul>
<li><span class="isaret" style="--c:var(--c-dogrudan)"><b>Doğrudan</b></span>: çıkış limanından arada başka limana uğramadan,
en fazla {th["dogrudan_max_gun"]} günde varış.</li>
<li><span class="isaret" style="--c:var(--c-liman)"><b>Ara limanlı</b></span>: arada en fazla {th["aktarma_max_liman"]} ara limana
uğrayıp en fazla {th["aktarma_max_gun"]} günde varış. Ara liman yalnızca şu ülkelerde sayılır: {E(ara_ulke)}. Başka bir
ülkenin limanına uğrayan geminin yükü oradan gelmiş olabileceği için o sefer sayılmaz.</li>
<li><span class="isaret" style="--c:var(--c-sts)"><b>Gemiden gemiye</b></span>: takipteki gemi limanlardan en az
{th.get("sts_liman_km", 10)} km uzakta başka bir gemiyle {th["sts_mesafe_m"]} m’den yakın ve duruk hâlde en az
{th["sts_sure_saat"]} saat kaldı; ya da çıkış limanından gelen gemi yükünü denizde başka bir gemiye verdi ve o gemi varış ülkesine gitti.</li>
<li><span class="isaret" style="--c:var(--c-karanlik)"><b>AIS kapatılmış</b></span>: yolda en az {th["ais_bosluk_saat"]} saat sinyal yok
(karanlık bacak); hedef ülkenin kıyı alanına girip hiçbir limana uğramadan en az {th["yaklasma_sessizlik_saat"]} saat sinyal vermedi
(kıyıda kayboldu); ya da varış ülkesinde hiç kaydı yok ama izlenen deniz bölgesinde en az {th["karanlik_sefer_saat"]} saat AIS boşluğu
var (karanlık sefer); ya da Türk limanından çıktıktan sonra, hiçbir limana uğramadan, AIS sinyali en az
{th.get("hedef_acik_bosluk_saat") or 12} saat kesildi ve sinyalin kesildiği ya da yeniden geldiği nokta hedef ülkenin açık denizinde
({E(_kutu(th.get("hedef_acik_deniz")))}) (varış ülkesi açıklarında AIS kapalı); ya da hedef ülkenin kıyı açığında limana hiç girmeden
en az 12 saat bekledi (olası şamandıra boşaltması ya da aktarma; Global Fishing Watch’ın AIS varlık verisinden, bir önceki uğrağıyla
eşleştirilerek).</li></ul>
<p>Basında adı geçen Ceyhan tankerleri (ör. <a href="https://www.middleeasteye.net/news/new-evidence-reveals-routine-oil-shipments-turkey-israel"
rel="noopener">Middle East Eye’ın</a> yazdığı KIMOLOS ve SEAVIGOUR, <a href="https://greekcitytimes.com/2025/10/07/greek-ship-transports-oil-turkey/"
rel="noopener">Greek City Times’ın</a> yazdığı NISSOS TINOS) Ceyhan’dan Mısır beyanıyla ya da varış yeri bildirmeden çıkıp AIS’i
Doğu Akdeniz’de kapatıyor, Aşkelon’dan ayrılınca yeniden açıyor. Global Fishing Watch kıyıya yakın kesintileri çoğu zaman
“kasıtlı kapatma” saymaz; bu kural o yüzden GFW’nin bu işaretine bakmaz, sinyalin nerede kesilip nerede geldiğine bakar.</p>
<p>GPS karıştırması: İsrail yakınındaki gemi ve uçakların sahte konumu çoğunlukla Beyrut havalimanında görünür
(<a href="https://npr.org/2024/04/22/1245847903/israel-gps-spoofing" rel="noopener">NPR, Nisan 2024</a>). Kara üzerindeki bu noktada
AIS konumu görünen gemi İsrail’in karıştırma menzilindedir; bu yüzden sinyalin Beyrut havalimanında kesildiği ya da geldiği AIS boşlukları
ve konumu orada görünen gemiler İsrail yakınında sayılır. Türk limanından çıkıp bir sonraki uğrağından önce konumu İsrail açıklarında ya
da bu sahte konum noktasında görünen gemi ayrıca işaretlenir. Ceyhan’dan çıkıp hiçbir limana uğramadan {th.get("limansiz_donus_gun") or 20}
gün içinde Ceyhan’a dönen tankerlerde yüklenen petrolün boşaltıldığı yer kayıtsızdır; tanker dosyalarında “limansız Ceyhan dönüşü”
olarak gösterilir.</p>
<p>Beyan tarihi kuralı: ihracatta Türk limanından çıkış, ithalatta Türk limanına varış beyan tarihinden sonra olmalıdır.</p>
<h2>Haritayı okumak</h2><p>Kavisli çizgi çıkış ve varış limanlarını bağlar, gerçek güzergâhı göstermez; kalınlığı o hattaki sefer
sayısıdır. Yeşil daireler ara limanlardır, büyüklükleri oraya uğrayan sefer sayısıdır. Bir hatta ya da ara limana tıklayınca
oradan geçen seferlerin bütün bacakları çizilir. İnce düz çizgi bu sitenin kaydettiği gerçek AIS izidir. Macenta noktalı çizgi AIS
sinyalinin kesildiği aralıktır; boş macenta daire sinyalin kesildiği, dolu daire yeniden geldiği yerdir. Zaman çizelgesindeki
kesik dikey çizgiler resmî açıklamaların tarihleridir.</p>
<h2>Konum tutarsızlıkları</h2><p>Geminin konumu bir önceki kayda göre fiziksel olarak imkânsız bir hızla (60 knot üstü) sıçrarsa
bu konum GPS karıştırma ya da sahte konum sayılır: ham arşive yazılır ama analizde kullanılmaz.</p>
<h2>Muhtemel yük</h2><p>Gemi tipi, yanaştığı terminal ve limanlardaki su çekimi değişiminden çıkarılır; dayanakları her
seferde listelenir. Üç ya da daha fazla dayanak uyuşuyorsa güven “yüksek”, iki ise “orta”, biri ise “düşük”tür. Su çekimini
mürettebat elle girer ve güncellenmeyebilir. Konteyner gemilerinin içeriği bu yöntemle bilinemez.</p>
<h2>Uydu görüntüleri</h2><p>Şüpheli seferlerde hedef ülke limanlarının o tarihlerdeki Sentinel-1 (radar) ve Sentinel-2 (optik)
görüntülerine bağlantı verilir. Uydular bir noktadan genellikle birkaç günde bir geçer; her tarih için görüntü olmayabilir.
Görüntülerin incelenmesi elle yapılmalıdır.</p>
<h2>Sınırlar</h2><ul><li>AIS’i tamamen kapalı olan ya da sahte konum yayınlayan gemiler görülmez; açık denizde alıcı kapsaması zayıf olabilir.</li>
<li>Ara limanlı seferlerin bir kısmı düzenli hat seferidir; ara limanda yükün el değiştirdiğini göstermez.</li>
<li>Kayıtlar gemi hareketini gösterir; yükün sahibini, satıcısını ya da ticaretin hukuki durumunu göstermez.</li>
<li>Bu sitedeki işaretler tespittir, hüküm değildir.</li></ul>{_ad_notu(cfg)}</main>'''
    return _page(cfg, "Yöntem", body, 0, "yontem")


def _kutu(b) -> str:
    """[[güney, batı], [kuzey, doğu]] kutusunu okunur yazar."""
    if not b:
        return "tanımlı değil"
    (la0, lo0), (la1, lo1) = b
    f = lambda x: f"{x:.1f}".replace(".", ",")  # noqa: E731
    return f"{f(la0)}–{f(la1)}° K, {f(lo0)}–{f(lo1)}° D"


def _ad_notu(cfg) -> str:
    if _marka(cfg)[0] != "Avvam":
        return ""
    return ('<h2>Adı</h2><p>Site adını Avvâm İsa’dan alır (“avvâm” Arapçada usta yüzücü demektir). Avvâm İsa, Haçlıların 1189–1191’de '
            'kuşattığı Akka’ya geceleri düşman gemilerinin arasından yüzerek kuşatılmışlara mektup ve para taşırdı. Bahâeddin '
            'İbn Şeddâd’ın aktardığına göre bir gece dönmedi; günler sonra cesedi Akka kıyısına vurduğunda taşıdığı para ve '
            'mektuplar hâlâ üzerindeydi.</p>')


def _share_drafts(cfg, routes, chain, port_name) -> list[dict]:
    """Paylaşım için hazır metinler (otomatik gönderilmez)."""
    out = []
    if chain:
        c = chain[-1]
        out.append({"tur": "gunluk_ozet", "gun": c["gun"],
                    "metin": f"{_marka(cfg)[0]}: {c['gun']} arşivi mühürlendi.\nGün hash'i: {c['gun_hash'][:16]}…"})
    for r in routes[:20]:
        out.append({"tur": "beyan_hareketi", "id": r["id"], "metin": (
            f"{r['name']}: {port_name.get(r['origin_port'])} ({_tarih(cfg, r['t_dep'])}) → "
            f"{port_name.get(r['dest_port']) or 'varış limanı kayıtsız (AIS kapalı)'} ({_tarih(cfg, r['t_arr'])})\n"
            f"Tür: {CLASS_LABELS[r['cls']]}\nMuhtemel yük: {r['cargo']} (güven: {r['cargo_conf']})\n"
            "Bu bir tespittir, hüküm değildir.")})
    return out


# --------------------------------------------------------------------------- hepsi
def build(cfg, con) -> None:
    out = cfg.site_dir
    out.mkdir(parents=True, exist_ok=True)
    cfg._surum = _version()
    cfg._con = con
    gecmis_state = json.loads(get_meta(con, "gecmis_durum", "{}") or "{}")
    cfg._has_gecmis = bool(gecmis_state) or con.execute("SELECT 1 FROM gecmis LIMIT 1").fetchone() is not None
    assets = out / "assets"
    assets.mkdir(parents=True, exist_ok=True)
    for a in ASSETS:
        shutil.copyfile(WEB / a, assets / a)
    (out / "_headers").unlink(missing_ok=True)

    recs = harita.voyages(cfg, con)
    meta = {"olusturma": iso(now_utc())}
    harita.build(cfg, con, out, recs=recs)
    port_name = {p.code: p.name for p in cfg.ports}
    days = sorted([r["day"] for r in con.execute("SELECT day FROM archived_days")], reverse=True)
    chain = proof.read_chain(cfg)
    live_routes = [dict(r) for r in con.execute("SELECT * FROM routes ORDER BY t_arr DESC")]

    _write(out / "harita.html", _index(cfg, recs, meta))
    if cfg.directions:
        _write(out / "beyan.html", _beyan(cfg, recs, live_routes, port_name))
    else:
        (out / "beyan.html").unlink(missing_ok=True)
    vessels = {r["mmsi"]: dict(r) for r in con.execute("SELECT * FROM vessels")}
    names = {m: v.get("name") for m, v in vessels.items()}
    tracking = {r["mmsi"]: dict(r) for r in con.execute("SELECT * FROM tracking")}
    keys = harita.relevant_keys(con)
    gdir = out / "gemiler"
    if gdir.exists():
        for f in gdir.glob("*.html"):
            if f.stem != "index" and f.stem not in keys:
                f.unlink()
    for key, mmsis in keys.items():
        _write(gdir / f"{key}.html", _gemi(cfg, con, key, mmsis, vessels, tracking, port_name, names))
    _write(gdir / "index.html", _gemiler(cfg, con, keys, vessels, tracking))
    _dene("raporlar", rapor.build, cfg, con, recs, out)
    ds = _dene("tanker dosyaları", tanker.build, cfg, con, recs, out) or []
    # özet: ana sayfa ve rapor aynı sayılardan
    o = _dene("özet", ozet.hesapla, cfg, con, recs, ds)
    if o is not None:
        for dil_, ad_ in anasayfa.DOSYA.items():
            _dene(f"ana sayfa ({dil_})", lambda dil_=dil_, ad_=ad_: _write(out / ad_, _ana(cfg, o, dil_)))
        _dene("rapor", makale.build, cfg, o, out)
        _dene("ekler", ekler.build, cfg, o, out)
    else:
        _write(out / "index.html", _index(cfg, recs, meta))
    _dene("limanlar", _limanlar, cfg, con, days, keys)
    if cfg._has_gecmis:
        _dene("geçmiş tarama", lambda: _write(out / "gecmis.html", _gecmis(cfg, recs, gecmis_state)))
        _write(out / "veri" / "gecmis.json", json.dumps(
            [dict(r) for r in con.execute("SELECT * FROM gecmis ORDER BY t_arr DESC")], ensure_ascii=False))
    _write(out / "kanit.html", _kanit(cfg, chain))
    _write(out / "yontem.html", _yontem(cfg))
    _write(out / "veri" / "guzergahlar.json", json.dumps(live_routes, ensure_ascii=False))
    _write(out / "veri" / "olaylar.json", json.dumps(
        [dict(e) for e in con.execute("SELECT * FROM events WHERE kind != 'spoof' ORDER BY t_start DESC")], ensure_ascii=False))
    _write(out / "veri" / "paylasim_taslaklari.json", json.dumps(
        _share_drafts(cfg, live_routes, chain, port_name), ensure_ascii=False, indent=1))
