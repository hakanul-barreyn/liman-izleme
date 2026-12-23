"""Ana sayfa: resmî açıklama ve kayıt yan yana. Veri analisti olmayan biri de ilk ekranda sonucu görmeli.

Üç dilde üretilir: Türkçe (index.html), İngilizce (en.html), Arapça (ar.html, sağdan sola). Sayılar aynı veriden gelir;
yalnız metin değişir. Resmî açıklamaların İngilizce ve Arapça metinleri gayriresmî çeviridir ve öyle belirtilir.

Sayfa sırası: açıklama (alıntı) ve tek cümlelik sonuç, aylık sefer grafiği, açıklamalar ve kayıtlar (her açıklamaya
verinin cevabı), gemiler nasıl gidiyor, dünyadan İsrail'e (Türkiye'nin yeri), en çok sefer yapan gemiler, kayıtların
kaynağı ve sınırları.
"""
from __future__ import annotations

from . import ozet as oz
from .ulkeler import ISO3_AD, bayrak, ulke_adi

YON_SVG = {
    "dogrudan": '<svg viewBox="0 0 120 24" aria-hidden="true"><circle cx="8" cy="12" r="5"/><path d="M14 12H106"/>'
                '<circle cx="112" cy="12" r="5" class="dolu"/></svg>',
    "liman": '<svg viewBox="0 0 120 24" aria-hidden="true"><circle cx="8" cy="12" r="5"/><path d="M14 12H54M66 12H106"/>'
             '<rect x="54.5" y="6.5" width="11" height="11" transform="rotate(45 60 12)" class="ara"/>'
             '<circle cx="112" cy="12" r="5" class="dolu"/></svg>',
    "karanlik": '<svg viewBox="0 0 120 24" aria-hidden="true"><circle cx="8" cy="12" r="5"/><path d="M14 12H36"/>'
                '<path d="M40 12H100" class="kesik"/><circle cx="112" cy="12" r="5" class="bos"/></svg>',
}
DOSYA = {"tr": "index.html", "en": "en.html", "ar": "ar.html"}
ISO2_3 = {"TR": "TUR", "IL": "ISR", "EG": "EGY", "GR": "GRC", "CY": "CYP", "KK": "CYN", "BG": "BGR"}


def _ts(s: str | None) -> float:
    import datetime as dt
    try:
        return dt.datetime.fromisoformat((s or "").replace("Z", "+00:00")).timestamp()
    except ValueError:
        return 0.0


def _sayi(n, dil: str = "tr") -> str:
    if isinstance(n, int):
        return f"{n:,}".replace(",", "." if dil == "tr" else ",")
    return str(n).replace(".", ",") if dil == "tr" else str(n)


def _gun(s: str | None, dil: str = "tr") -> str:
    if not s:
        return "?"
    y, m, d = s[:10].split("-")
    ay = (oz.AY_AR if dil == "ar" else oz.AY_EN if dil == "en" else oz.AY)[int(m) - 1]
    return f"{int(d)} {ay} {y}"


def _ay(m: str, dil: str = "tr") -> str:
    return f"{(oz.AY_AR if dil == 'ar' else oz.AY_EN if dil == 'en' else oz.AY)[int(m[5:7]) - 1]} {m[:4]}"


def _lim(ad: str, dil: str = "tr") -> str:
    from .makale import liman_en, liman_tr
    return liman_tr(ad) if dil == "tr" else liman_en(ad)


def _ulke(cfg, c2: str, dil: str) -> str:
    """Yapılandırmadaki iki harfli ülke kodu → o dilde ad."""
    if dil == "tr":
        return cfg.country_name(c2)
    return ulke_adi(ISO2_3.get(c2, ""), dil) or cfg.country_name(c2)


def _alan(t: dict, ad: str, dil: str) -> str:
    return (t.get(f"{ad}_{dil}") if dil != "tr" else None) or (t.get(f"{ad}_en") if dil == "ar" else None) or t.get(ad) or ""


def build(cfg, o: dict, E, dil: str = "tr") -> str:
    """Ana sayfanın gövdesi (main), istenen dilde."""
    tr, en, ar = dil == "tr", dil == "en", dil == "ar"

    def L(t, e, a):  # o dildeki metin
        return t if tr else e if en else a

    def n_(x):
        return _sayi(x, dil)
    y = next(iter(o["yonler"]), None)
    d = o["yonler"].get(y) if y else None
    if not d or not o.get("beyan"):
        return ('<main class="ozet" id="icerik"><section class="iddia"><h1 class="sonuc">'
                + L("Henüz yeterli kayıt yok.", "Not enough records yet.", "لا توجد سجلات كافية بعد.")
                + '</h1></section></main>')
    geri = [x for x in o["yonler"].values() if not x["ihracat"]]
    ithal = geri[0] if geri else None
    A, B = _ulke(cfg, d["A"], dil), _ulke(cfg, d["B"], dil)
    test = {t["kimlik"]: t for t in o.get("testler") or []}
    t0 = test.get("ticaret") or {}
    aile = d["aile_sonra"]
    karanlik = aile.get("karanlik", 0) + aile.get("sts", 0)
    rapor = "rapor/index.html" if tr else "rapor/en.html"
    ceviri = "" if tr else L("", " Unofficial translation.", " ترجمة غير رسمية.")
    kaynak_s = L("Kaynak", "Source", "المصدر")
    q0, q1 = ("«", "»") if ar else ("“", "”")
    vg = "، " if ar else ", "
    # 1) açıklama ve sonuç
    alinti = (f'<figure class="belge"><blockquote><p>{q0}{E(_alan(t0, "metin", dil))}{q1}</p></blockquote>'
              f'<figcaption>{E(_alan(t0, "kim", dil))}{vg}<bdi>{E(_gun(t0.get("gun"), dil))}</bdi>. '
              f'<a href="{E(t0.get("url"))}" rel="noopener">{kaynak_s}</a>.{E(ceviri)}</figcaption></figure>') if t0 else ""
    aralik = ""
    if d["min_ay"] and d["max_ay"]:
        aralik = L(f' Ticaretin durdurulduğu açıklanan günden sonra hiçbir ay sıfıra inmedi: ayda en az {d["min_ay"][0]}, '
                   f'en çok {d["max_ay"][0]} sefer.',
                   f' Since the day trade was declared halted, no month has fallen to zero: at least {d["min_ay"][0]} and '
                   f'at most {d["max_ay"][0]} voyages a month.',
                   f' منذ يوم إعلان وقف التجارة لم ينخفض أي شهر إلى الصفر: {d["min_ay"][0]} رحلة على الأقل و'
                   f'{d["max_ay"][0]} رحلة على الأكثر في الشهر.')
    baslik = L(f'O günden bu yana {E(A)} limanlarından {E(B)} limanlarına <b>{n_(d["sonra"])} sefer</b> yapıldı.',
               f'Since that day, ships have made <b>{n_(d["sonra"])} voyages</b> from ports in {E(A)} to ports in {E(B)}.',
               f'منذ ذلك اليوم سُجّلت <b>{n_(d["sonra"])} رحلة</b> من موانئ {E(A)} إلى موانئ {E(B)}.')
    alt = L(f'{n_(d["gemi_sonra"])} farklı gemi.{aralik} Kayıtlar gemilerin kendi yayınladığı konum sinyallerinden (AIS) '
            f'çıkarıldı; son veri {E(_gun(o["son_gun"], dil))}.',
            f'{n_(d["gemi_sonra"])} different ships.{aralik} The records come from the position signals (AIS) the ships '
            f'broadcast themselves; latest data {E(_gun(o["son_gun"], dil))}.',
            f'{n_(d["gemi_sonra"])} سفينة مختلفة.{aralik} استُخرجت السجلات من إشارات الموقع (AIS) التي تبثها السفن '
            f'نفسها؛ آخر بيانات <bdi>{E(_gun(o["son_gun"], dil))}</bdi>.')
    iddia = f'<section class="iddia">{alinti}<h1 class="sonuc">{baslik}</h1><p class="sonuc-alt">{alt}</p></section>'
    # 2) grafik
    fam = {"tr": {"dogrudan": "Doğrudan", "liman": "Üçüncü ülke limanı üzerinden", "sts": "Gemiden gemiye",
                  "karanlik": "AIS kapatılmış"}, "en": oz.FAM_EN, "ar": oz.FAM_AR}[dil]
    lejant = "".join(f'<span class="isaret" style="--c:var(--c-{k})">{E(fam[k])}</span>'
                     for k in ("dogrudan", "liman", "sts", "karanlik") if aile.get(k) or k == "dogrudan")
    kaps = o["kapsama"]
    eksik = "" if (kaps.get("erken") or 0) >= 95 or kaps.get("tamam") else L(
        " Gölgeli dönemin (beyandan önce) taraması sürüyor; o aylardaki sayılar artacak.",
        " The scan of the shaded period (before the declaration) is still running; counts for those months will rise.",
        " مسح الفترة المظللة (قبل الإعلان) مستمر؛ ستزداد أعداد تلك الأشهر.")
    csv = f'raporlar/{y.replace(">", "-").lower()}-seferler.csv'
    grafik = (f'<section class="grafik-bolum" aria-labelledby="g-baslik"><h2 id="g-baslik" class="gizli">'
              f'{L("Aylara göre seferler", "Voyages by month", "الرحلات حسب الشهر")}</h2>'
              f'<div class="grafik-kaydir" dir="ltr">{oz.aylik_svg(o, y, dil=dil, kimlik="ana-grafik")}</div>'
              f'<div class="grafik-alt"><p class="lejant">{lejant}</p><p class="not">'
              + L(f'Her sütun bir ay: o ay {E(A)} limanından çıkıp {E(B)} limanına varan seferler. Kesik çizgiler resmî '
                  f'açıklamaların tarihleri. Son sütun içinde bulunduğumuz ay, eksik.',
                  f'Each bar is a month: voyages that left a port in {E(A)} and arrived at a port in {E(B)} that month. '
                  'Dashed lines mark the dates of official statements. The last bar is the current month and is incomplete.',
                  f'كل عمود شهر: الرحلات التي غادرت ميناءً في {E(A)} ووصلت إلى ميناء في {E(B)} في ذلك الشهر. '
                  'الخطوط المتقطعة تواريخ التصريحات الرسمية. العمود الأخير هو الشهر الجاري وبياناته ناقصة. '
                  'الأرقام أسفل الأعمدة أرقام الأشهر.')
              + f'{eksik}</p></div><p class="eylemler"><a class="eylem ana" href="{rapor}">'
              + L("Raporu oku", "Read the report", "اقرأ التقرير (بالإنجليزية)") + '</a>'
              f'<a class="eylem" href="harita.html">{L("Haritada gör", "See on the map", "على الخريطة")}</a>'
              f'<a class="eylem" href="{csv}">{L("Bütün seferleri indir (CSV)", "Download all voyages (CSV)", "تنزيل كل الرحلات (CSV)")}'
              '</a></p></section>')
    # 3) açıklamalar ve kayıtlar
    satir = []

    def ekle(t, kayit_html, link):
        if not t:
            return
        m = _alan(t, "metin", dil)
        q = f'{q0}{E(m)}{q1}' if not t.get("aktarim") else E(m)
        notlar = ("" if not t.get("aktarim") else L(" (özet)", " (summary)", " (ملخص)")) + ("" if tr else
                                                                                         L("", " Unofficial translation.", " ترجمة غير رسمية."))
        satir.append(f'<li><div class="beyan"><p class="soz">{q}</p><p class="kim">{E(_alan(t, "kim", dil))}{vg}'
                     f'<bdi>{E(_gun(t["gun"], dil))}</bdi>. <a href="{E(t["url"])}" rel="noopener">{kaynak_s}</a>.{notlar}</p></div>'
                     f'<div class="kayit">{kayit_html}<p class="git">{link}</p></div></li>')
    ekle(test.get("ticaret"),
         L(f'<p><b>{n_(d["sonra"])} sefer</b> {E(A)} limanından çıkıp {E(B)} limanına vardı ({n_(aile.get("dogrudan", 0))} '
           f'doğrudan, {n_(aile.get("liman", 0))} üçüncü ülke limanı üzerinden). Ayda ortalama {n_(d["ort_sonra"])} sefer.</p>',
           f'<p><b>{n_(d["sonra"])} voyages</b> left a port in {E(A)} and arrived at a port in {E(B)} '
           f'({n_(aile.get("dogrudan", 0))} direct, {n_(aile.get("liman", 0))} via a third-country port). '
           f'An average of {n_(d["ort_sonra"])} voyages a month.</p>',
           f'<p><b>{n_(d["sonra"])} رحلة</b> غادرت ميناءً في {E(A)} ووصلت إلى ميناء في {E(B)} '
           f'({n_(aile.get("dogrudan", 0))} مباشرة، و{n_(aile.get("liman", 0))} عبر ميناء دولة ثالثة). '
           f'بمعدل {n_(d["ort_sonra"])} رحلة في الشهر.</p>'),
         f'<a href="raporlar/index.html">{L("Gemi gemi liste", "Ship-by-ship list (Turkish)", "قائمة السفن (بالتركية)")}</a>')
    tk = o["tanker"]
    cey = d["ceyhan"]
    if test.get("ceyhan"):
        ek = ""
        if o["ceyhan"]["il_acik"]:
            ek = L(f' Ayrıca {n_(o["ceyhan"]["il_acik"])} Ceyhan çıkışında AIS sinyali İsrail açıklarında kesildi ya da orada '
                   'yeniden geldi.',
                   f' In addition, on {n_(o["ceyhan"]["il_acik"])} departures from Ceyhan the AIS signal stopped or resumed off Israel.',
                   f' وفي {n_(o["ceyhan"]["il_acik"])} مغادرة أخرى من جيهان انقطعت إشارة AIS أو عادت قبالة سواحل إسرائيل.')
        adaylar = sorted(tk.get("ceyhan_ornek") or [], key=lambda x: ("Aşkelon" not in (x.get("d") or ""),
                                                                       not x.get("dogrulandi"), -_ts(x.get("t1"))))
        orn = adaylar[0] if adaylar else None
        ornek = ""
        if orn:  # Türkçe tarih eki tarihe göre değişir: "… tarihinde" kalıbı her tarihte doğru
            ad_h = f'<a href="tankerler/{E(orn["anahtar"])}.html">{E(orn["ad"])}</a>'
            ornek = L(f' Örnek: {ad_h} {E(_gun(orn["t0"]))} tarihinde Ceyhan’dan çıktı, {E(_gun(orn["t1"]))} tarihinde '
                      f'{E(_lim(orn["d"]))} limanına vardı.',
                      f' Example: {ad_h} left Ceyhan on {E(_gun(orn["t0"], dil))} and arrived at {E(_lim(orn["d"], dil))} on '
                      f'{E(_gun(orn["t1"], dil))}.',
                      f' مثال: غادرت <bdi>{ad_h}</bdi> جيهان في <bdi>{E(_gun(orn["t0"], dil))}</bdi> ووصلت إلى '
                      f'<bdi>{E(_lim(orn["d"], dil))}</bdi> في <bdi>{E(_gun(orn["t1"], dil))}</bdi>.')
        pt = {x["yil"]: x for x in (o.get("petrol") or {}).get("yillar") or []}.get("2025") or {}
        if pt.get("beklenen"):
            az = "rapor/index.html#azerbaycan" if tr else "rapor/en.html#azerbaijan"
            ek += L(f' İzleme verisine göre 2025’te Ceyhan’dan İsrail’e günde {n_(pt["varil_gun"])} varil Azerbaycan petrolü gitti; '
                    f'bu yaklaşık {n_(pt["beklenen"])} tanker seferi demek. Azerbaycan gümrüğünün 2025 listesinde İsrail yok. '
                    f'<a href="{az}">Resmî kaynaklar ve kayıp yük</a>.',
                    f' According to tracking data, {n_(pt["varil_gun"])} barrels a day of Azerbaijani oil went from Ceyhan to Israel '
                    f'in 2025, about {n_(pt["beklenen"])} tanker voyages. Israel is absent from Azerbaijani customs’ 2025 list. '
                    f'<a href="{az}">Official sources and the missing cargo</a>.',
                    f' وفق بيانات التتبع، ذهب في 2025 من جيهان إلى إسرائيل {n_(pt["varil_gun"])} برميل يومياً من النفط الأذربيجاني، '
                    f'أي نحو {n_(pt["beklenen"])} رحلة ناقلة. ولا تظهر إسرائيل في قائمة الجمارك الأذربيجانية لعام 2025. '
                    f'<a href="{az}">المصادر الرسمية والشحنات المفقودة (بالإنجليزية)</a>.')
        ekle(test["ceyhan"],
             L(f'<p><b>{n_(cey)} sefer</b> Ceyhan terminallerinin önünden çıkıp {E(B)} limanına ya da açıklarına gitti; '
               f'{n_(tk.get("ceyhan_kayitli", 0))} tanker ya da muhtemel tanker İsrail limanına kayıtlı olarak vardı.{ornek}{ek}</p>',
               f'<p><b>{n_(cey)} voyages</b> left the Ceyhan terminals for a port in {E(B)} or its offshore waters; '
               f'{n_(tk.get("ceyhan_kayitli", 0))} tankers or probable tankers arrived at an Israeli port on record.{ornek}{ek}</p>',
               f'<p><b>{n_(cey)} رحلة</b> انطلقت من أمام محطات جيهان إلى ميناء في {E(B)} أو إلى مياهها قبالة الساحل؛ '
               f'ووصلت {n_(tk.get("ceyhan_kayitli", 0))} ناقلة أو ناقلة محتملة إلى ميناء إسرائيلي بشكل مسجّل.{ornek}{ek}</p>'),
             f'<a href="tankerler/index.html">{L("Tanker dosyaları", "Tanker files (Turkish)", "ملفات الناقلات (بالتركية)")}</a>')
    if test.get("bayrak") and o.get("liman_kisit"):
        ekle(test["bayrak"],
             L(f'<p><b>{n_(d["kisit_sonra"])} sefer</b> bu açıklamadan sonra {E(A)} limanından {E(B)} limanına vardı. '
               f'Bunların {n_(d["tr_bayrak_kisit"])} tanesinde gemi Türk bayraklıydı; beyandan bu yana Türk bayraklı gemilerle '
               f'{n_(d["tr_bayrak"])} sefer.</p>',
               f'<p><b>{n_(d["kisit_sonra"])} voyages</b> from {E(A)} arrived in {E(B)} after this statement. In '
               f'{n_(d["tr_bayrak_kisit"])} of them the ship flew the Turkish flag; since the declaration, '
               f'{n_(d["tr_bayrak"])} voyages by Turkish-flagged ships.</p>',
               f'<p><b>{n_(d["kisit_sonra"])} رحلة</b> من {E(A)} وصلت إلى {E(B)} بعد هذا التصريح، منها '
               f'{n_(d["tr_bayrak_kisit"])} على متن سفن ترفع العلم التركي؛ ومنذ الإعلان '
               f'{n_(d["tr_bayrak"])} رحلة بسفن ترفع العلم التركي.</p>'),
             f'<a href="raporlar/index.html">{L("Bayrağa göre bak", "By flag (Turkish)", "حسب العلم (بالتركية)")}</a>')
    if test.get("hepsi") and ithal:
        ekle(test["hepsi"],
             L(f'<p><b>{n_(ithal["sonra"])} sefer</b> {E(B)} limanından çıkıp {E(A)} limanına vardı ({n_(ithal["gemi_sonra"])} '
               f'gemi); ayda ortalama {n_(ithal["ort_sonra"])}. Gemi hareketi yükün nereden geldiğini (Filistin mi, {E(B)} mi) '
               'göstermez; bu ayrım için raporda sefer sayısı savaş öncesiyle karşılaştırılıyor.</p>',
               f'<p><b>{n_(ithal["sonra"])} voyages</b> left a port in {E(B)} and arrived at a port in {E(A)} '
               f'({n_(ithal["gemi_sonra"])} ships), {n_(ithal["ort_sonra"])} a month on average. Ship movements do not show '
               f'where the cargo came from (Palestine or {E(B)}); for that, the report compares voyage counts with the pre-war '
               'period.</p>',
               f'<p><b>{n_(ithal["sonra"])} رحلة</b> غادرت ميناءً في {E(B)} ووصلت إلى ميناء في {E(A)} '
               f'({n_(ithal["gemi_sonra"])} سفينة)، بمعدل {n_(ithal["ort_sonra"])} في الشهر. حركة السفن لا تبيّن مصدر '
               f'الحمولة (فلسطين أم {E(B)})؛ ولهذا يقارن التقرير عدد الرحلات بفترة ما قبل الحرب.</p>'),
             f'<a href="{"rapor/index.html#tartisma" if tr else "rapor/en.html#discussion"}">'
             f'{L("Raporda tartışma", "Discussion in the report", "النقاش في التقرير (بالإنجليزية)")}</a>')
    karsi = (f'<section class="karsi" aria-labelledby="k-baslik"><h2 id="k-baslik">'
             f'{L("Açıklamalar ve kayıtlar", "Statements and records", "التصريحات والسجلات")}</h2>'
             f'<p class="giris-kisa">{L("Her resmî açıklamanın yanında, aynı dönemde gemi kayıtlarının gösterdiği.", "Next to each official statement, what the ship records show for the same period.", "إلى جانب كل تصريح رسمي، ما تُظهره سجلات السفن للفترة نفسها.")}</p>'
             f'<ol class="defter-liste">{"".join(satir)}</ol></section>') if satir else ""
    # 4) nasıl gidiyorlar
    ara = ("، " if ar else ", ").join(f"\u2068{_lim(a, dil)}\u2069" if ar else _lim(a, dil) for a, _n in d["ara"][:3])
    yollar = [
        ("dogrudan", L("Doğrudan", "Direct", "مباشرة"), aile.get("dogrudan", 0),
         L(f"{A} limanından çıkan gemi bir sonraki durağında {B} limanına giriyor.",
           f"The ship leaves a port in {A} and its next call is a port in {B}.",
           f"تغادر السفينة ميناءً في {A} وتكون محطتها التالية ميناءً في {B}.")),
        ("liman", L("Üçüncü ülke limanı üzerinden", "Via a third-country port", "عبر ميناء دولة ثالثة"), aile.get("liman", 0),
         L("Arada Mısır, Yunanistan, Güney ya da Kuzey Kıbrıs veya Bulgaristan limanına uğruyor.",
           "On the way it calls at a port in Egypt, Greece, southern or northern Cyprus, or Bulgaria.",
           "تتوقف في الطريق في ميناء بمصر أو اليونان أو جنوب قبرص أو شمالها أو بلغاريا.")
         + (L(f" En sık: {ara}.", f" Most often: {ara}.", f" الأكثر تكراراً: {ara}.") if ara else "")),
        ("karanlik", L("AIS kapatılarak ya da gizlenerek", "With AIS off or concealed", "مع إطفاء AIS أو إخفائه"), karanlik,
         L(f"Yolda konum sinyalini kapatıyor, sinyali {B} açıklarında kesiliyor, konumu GPS karıştırmasının sahte noktasında "
           "görünüyor ya da limana girmeden kıyı açığında bekliyor.",
           f"It switches off its position signal on the way, its signal stops off {B}, its position appears at the false "
           "point produced by GPS jamming, or it waits offshore without entering port.",
           f"تُطفئ إشارة موقعها في الطريق، أو تنقطع إشارتها قبالة {B}، أو يظهر موقعها في النقطة الزائفة الناتجة عن "
           "التشويش على GPS، أو تنتظر قبالة الساحل دون دخول الميناء.")),
    ]
    sefer_s = L("sefer", "voyages", "رحلة")
    nasil = (f'<section class="nasil" aria-labelledby="n-baslik"><h2 id="n-baslik">'
             f'{L("Gemiler nasıl gidiyor?", "How do the ships go?", "كيف تصل السفن؟")}</h2><div class="yollar">'
             + "".join(f'<div class="yol-tur" style="--c:var(--c-{k})">{YON_SVG[k]}<h3>{E(ad)}</h3>'
                       f'<p class="adet">{n_(n)} {sefer_s}</p><p>{E(acik)}</p></div>' for k, ad, n, acik in yollar)
             + '</div></section>')
    dunya = _dunya(o, E, dil, L, n_, A, B, d)
    # 5) gemiler
    rows = []
    for g in d["en_cok"][:8]:
        kim = vg.join(filter(None, [bayrak(g["bayrak"], g["mmsi"]) if tr else ulke_adi(g["bayrak"], dil),
                                      f'IMO {g["imo"]}' if g["imo"] else None]))
        rows.append(f'<tr><td><b dir="ltr">{E(g["ad"])}</b><span class="not">{E(kim)}</span></td><td class="sayi">{n_(g["n"])}</td>'
                    f'<td><bdi>{E(_lim(g["hat"][0], dil))}</bdi> – <bdi>{E(_lim(g["hat"][1], dil))}</bdi></td>'
                    f'<td class="tarih">{E(_ay(g["son"][:7], dil))}</td></tr>')
    gemiler = (f'<section class="gemiler-ozet" aria-labelledby="s-baslik"><h2 id="s-baslik">'
               f'{L("En çok sefer yapan gemiler", "Ships with the most voyages", "السفن الأكثر رحلات")}</h2>'
               '<p class="giris-kisa">'
               + L(f'Beyandan sonra {E(A)} limanından {E(B)} limanına en çok sefer yapan gemiler. Her gemi kendi adıyla, IMO '
                   'numarasıyla ve tarihleriyle listede.',
                   f'Ships with the most voyages from {E(A)} to {E(B)} since the declaration. Every ship is listed by name, '
                   'IMO number and dates.',
                   f'السفن الأكثر رحلات من {E(A)} إلى {E(B)} منذ الإعلان. كل سفينة مدرجة باسمها ورقم IMO والتواريخ.')
               + f'</p><div class="tablo"><table><thead><tr><th scope="col">{L("Gemi", "Ship", "السفينة")}</th>'
               f'<th scope="col" class="sayi">{L("Sefer", "Voyages", "الرحلات")}</th>'
               f'<th scope="col">{L("En sık hat", "Most frequent route", "الخط الأكثر تكراراً")}</th>'
               f'<th scope="col">{L("Son sefer", "Last voyage", "آخر رحلة")}</th></tr></thead><tbody>'
               + "".join(rows) + '</tbody></table></div><p class="eylemler"><a class="eylem" href="raporlar/index.html">'
               + L(f'Bütün gemiler ({n_(d["gemi_sonra"])})', f'All ships ({n_(d["gemi_sonra"])}, Turkish)',
                   f'كل السفن ({n_(d["gemi_sonra"])}، بالتركية)')
               + f'</a><a class="eylem" href="tankerler/index.html">{L("Tanker dosyaları", "Tanker files (Turkish)", "ملفات الناقلات (بالتركية)")}</a>'
               '</p></section>')
    # 6) kaynak ve sınırlar
    kaynak = L(
        ['Gemiler konumlarını, adlarını ve kimlik numaralarını AIS ile kendileri yayınlar; büyük gemiler için bu zorunludur.',
         'Liman ziyaretleri ve sinyal kesintileri, Global Fishing Watch’ın bu sinyallerden ürettiği açık kayıtlardan alınır.',
         'Bu sitenin kendi kaydettiği sinyaller her gün mühürlenir (SHA-256 ve OpenTimestamps); sonradan değiştirilemez.',
         'Bütün seferler gemi adı, IMO numarası ve saatiyle indirilebilir; herkes kontrol edebilir.'],
        ['Ships broadcast their own position, name and identity numbers by AIS; this is mandatory for large ships.',
         'Port visits and signal gaps come from the open records Global Fishing Watch produces from these signals.',
         'The signals this site records itself are sealed every day (SHA-256 and OpenTimestamps) and cannot be altered later.',
         'Every voyage can be downloaded with ship name, IMO number and time; anyone can check it.'],
        ['تبث السفن بنفسها موقعها واسمها وأرقام هويتها عبر نظام AIS، وهذا إلزامي للسفن الكبيرة.',
         'تُؤخذ زيارات الموانئ وانقطاعات الإشارة من السجلات المفتوحة التي تنتجها Global Fishing Watch من هذه الإشارات.',
         'تُختم الإشارات التي يسجلها هذا الموقع بنفسه كل يوم (SHA-256 وOpenTimestamps) ولا يمكن تعديلها لاحقاً.',
         'يمكن تنزيل كل رحلة مع اسم السفينة ورقم IMO والوقت؛ ويمكن لأي شخص التحقق منها.'])
    sinir = L(
        ['Geminin hareketini gösterir; yükün ne olduğunu, sahibini ve satıcısını göstermez.',
         f'Ticaret Bakanlığı’na göre Filistin’e giden ürünler {B} limanlarından geçiyor; bir kısım sefer bunu taşıyor olabilir.',
         'Bazı gemiler birçok ülkeye uğrayan düzenli hat gemileridir; üçüncü ülkelerin yükünü de taşırlar.',
         'Sinyalini tamamen kapatan gemiler kayıtta eksik kalır; gerçek sayı bundan büyük olabilir.'],
        ['It shows the ship’s movement; it does not show what the cargo is, who owns it or who sold it.',
         f'According to the Ministry of Trade, goods for Palestine pass through ports in {B}; some voyages may carry them.',
         'Some ships are liner vessels calling at many countries; they also carry cargo of third countries.',
         'Ships that switch their signal off entirely are missing from the record; the real number may be higher.'],
        ['تُظهر حركة السفينة؛ ولا تُظهر ماهية الحمولة ولا مالكها ولا بائعها.',
         f'بحسب وزارة التجارة تمر البضائع المتجهة إلى فلسطين عبر موانئ {B}؛ وقد تحملها بعض الرحلات.',
         'بعض السفن سفن خطوط منتظمة تتوقف في دول كثيرة وتحمل أيضاً بضائع دول ثالثة.',
         'السفن التي تُطفئ إشارتها كلياً تغيب عن السجل؛ وقد يكون العدد الحقيقي أكبر.'])
    guven = (f'<section class="guven" aria-labelledby="v-baslik"><h2 id="v-baslik">'
             f'{L("Bu kayıtlar nereden geliyor?", "Where do these records come from?", "من أين تأتي هذه السجلات؟")}</h2>'
             f'<div class="iki"><div><h3>{L("Kaynak", "Source", "المصدر")}</h3><ul>'
             + "".join(f"<li>{E(x)}</li>" for x in kaynak)
             + f'</ul></div><div><h3>{L("Neyi göstermez", "What it does not show", "ما لا تُظهره")}</h3><ul>'
             + "".join(f"<li>{E(x)}</li>" for x in sinir) + '</ul></div></div>'
             f'<p class="eylemler"><a class="eylem" href="yontem.html">{L("Yöntem", "Method (Turkish)", "المنهجية (بالتركية)")}</a>'
             f'<a class="eylem" href="kanit.html">{L("Kanıt zinciri", "Evidence chain (Turkish)", "سلسلة الإثبات (بالتركية)")}</a>'
             f'<a class="eylem" href="{rapor}#indir">{L("Raporu ve kanıt paketini indir", "Download the report and evidence package", "تنزيل التقرير وحزمة الأدلة")}</a>'
             '</p></section>')
    yonlendir = ('<script>(function(){var h=location.hash;if(/(^#|&)(sec|y|hat|q|k|p|t|a)=/.test(h))'
                 'location.replace("harita.html"+h)})();</script>') if tr else ""
    kaydir = ('<script>document.querySelectorAll(".grafik-kaydir").forEach(function(k){k.scrollLeft=k.scrollWidth})</script>')
    return f'{yonlendir}<main class="ozet" id="icerik">{iddia}{grafik}{karsi}{nasil}{dunya}{gemiler}{guven}</main>{kaydir}'


def _dunya(o, E, dil, L, n_, A, B, d) -> str:
    """Dünyadan İsrail'e: her varıştan önceki son uğrağın ülkesine göre; Türkiye vurgulu."""
    w = o.get("dunya") or {}
    sira = w.get("sira") or []
    if not sira or not w.get("toplam"):
        return ""
    tr_ = w.get("tr")
    ilk15 = sira[:12]
    if tr_ and all(x["iso3"] != "TUR" for x in ilk15):
        ilk15 = ilk15 + [tr_]
    enb = max(x["n"] for x in ilk15) or 1
    satirlar = "".join(
        f'<li class="{"vurgu" if x["iso3"] == "TUR" else ""}"><span class="u">{E(ulke_adi(x["iso3"], dil) or ISO3_AD.get(x["iso3"], x["iso3"]))}</span>'
        f'<span class="cubuk" aria-hidden="true"><i style="width:{100 * x["n"] / enb:.1f}%"></i></span>'
        f'<span class="s">{n_(x["n"])}</span><span class="p">{n_(x["pay"])}%</span></li>' for x in ilk15)
    bas = _gun(w.get("beyan"), dil)
    giris = L(
        f'{E(bas)} tarihinden bu yana dünyanın her yerinden {E(B)} limanlarına <b>{n_(w["toplam"])} gemi varışı</b> kaydedildi '
        f'({n_(w["gemi"])} gemi, {n_(w["ulke"])} ülkeden). Aşağıda her varış, geminin {E(B)} öncesi uğradığı son limanın '
        'ülkesine göre sayıldı.',
        f'Since {E(bas)}, <b>{n_(w["toplam"])} ship arrivals</b> at ports in {E(B)} have been recorded from all over the world '
        f'({n_(w["gemi"])} ships, from {n_(w["ulke"])} countries). Each arrival below is counted under the country of the last '
        f'port the ship called at before {E(B)}.',
        f'منذ <bdi>{E(bas)}</bdi> سُجّل <b>{n_(w["toplam"])} وصول سفينة</b> إلى موانئ {E(B)} من كل أنحاء العالم '
        f'({n_(w["gemi"])} سفينة من {n_(w["ulke"])} دولة). يُحتسب كل وصول أدناه للدولة التي يقع فيها آخر ميناء '
        f'توقفت فيه السفينة قبل {E(B)}.')
    trc = ""
    if tr_:
        trc = L(f' Son uğrağı {E(A)} olan varışlar <b>{n_(tr_["n"])}</b> (%{n_(tr_["pay"])}); {E(A)} bu sıralamada '
                f'<b>{tr_["sira"]}.</b> sırada.',
                f' Arrivals whose last call was in {E(A)}: <b>{n_(tr_["n"])}</b> ({n_(tr_["pay"])}%); {E(A)} ranks '
                f'<b>{tr_["sira"]}</b> in this list.',
                f' الوصولات التي كان آخر توقف لها في {E(A)}: <b>{n_(tr_["n"])}</b> ({n_(tr_["pay"])}%)؛ وتحتل {E(A)} '
                f'المرتبة <b>{tr_["sira"]}</b> في هذه القائمة.')
    notu = L(
        f'Son uğrak, geminin {E(B)} limanına gelmeden önce uğradığı son limandır. {E(A)} limanından çıkıp Mısır ya da Yunanistan '
        f'limanına uğrayan bir gemi burada o ülkeye yazılır; bu yüzden yukarıdaki {E(A)} → {E(B)} sefer sayısı '
        f'({n_(d["sonra"])}) bu satırdan büyüktür. Kaynak: Global Fishing Watch liman ziyaretleri.',
        f'The last call is the last port the ship visited before arriving at a port in {E(B)}. A ship that leaves {E(A)} and '
        f'calls at a port in Egypt or Greece is counted here under that country, which is why the {E(A)} → {E(B)} voyage '
        f'count above ({n_(d["sonra"])}) is larger than this row. Source: Global Fishing Watch port visits.',
        f'آخر توقف هو آخر ميناء زارته السفينة قبل وصولها إلى ميناء في {E(B)}. السفينة التي تغادر {E(A)} وتتوقف في ميناء '
        f'بمصر أو اليونان تُحتسب هنا لتلك الدولة؛ ولهذا فإن عدد رحلات {E(A)} ← {E(B)} أعلاه ({n_(d["sonra"])}) أكبر من '
        'هذا السطر. المصدر: زيارات الموانئ لدى Global Fishing Watch.')
    return (f'<section class="dunya-ozet" aria-labelledby="w-baslik"><h2 id="w-baslik">'
            f'{L(f"Dünyadan {E(B)} limanlarına", f"From the world to {E(B)}", f"من العالم إلى موانئ {E(B)}")}</h2>'
            f'<p class="giris-kisa">{giris}{trc}</p>'
            f'<div class="dunya-bas" aria-hidden="true"><span>{L("Son uğrağın ülkesi", "Country of last call", "دولة آخر توقف")}</span>'
            f'<span></span><span>{L("Varış", "Arrivals", "الوصولات")}</span><span>{L("Pay", "Share", "الحصة")}</span></div>'
            f'<ol class="dunya-liste">{satirlar}</ol><p class="not">{notu}</p>'
            f'<p class="eylemler"><a class="eylem" href="raporlar/dunya.html">'
            f'{L("Bütün ülkeler ve gemiler", "All countries and ships (Turkish)", "كل الدول والسفن (بالتركية)")}</a>'
            f'<a class="eylem" href="raporlar/dunya-seferler.csv">{L("Bütün varışlar (CSV)", "All arrivals (CSV)", "كل الوصولات (CSV)")}</a>'
            '</p></section>')


def ulke(c: str) -> str:
    return ulke_adi(c)
