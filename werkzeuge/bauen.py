#!/usr/bin/env python3
"""Baut kasselkenner.de aus inhalt/*.md nach docs/ (GitHub Pages).

Nur Standardbibliothek, damit der Nachtlauf ohne Installationen läuft.
Seitenformat: Kopf zwischen '---'-Zeilen (schluessel: wert), danach ein
kleines Markdown: # bis ###, Absätze, - Listen, 1. Listen, | Tabellen |,
**fett**, [Text](Link), > Hinweis. Ein Abschnitt '## Häufige Fragen' mit
'### Frage' + Antwort wird zusätzlich als FAQPage ausgegeben.
"""
import base64, html, json, re, shutil, subprocess, sys
import functools
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import pegel  # Wasserstand Edersee (16.12.2026)
import spiele  # interaktive Bausteine der Guides (16.12.2026)
import kalender  # Kalender zum Abonnieren (Linkplan 17.11.2026)

WURZEL = Path(__file__).resolve().parent.parent
INHALT, AUS, BILDER = WURZEL / "inhalt", WURZEL / "docs", WURZEL / "bilder"
DOMAIN = "https://kasselkenner.de"
NAME = "Kasselkenner"
UNTERZEILE = "Bergpark, Wasserspiele und documenta – von Gastgebern aus Bad Wilhelmshöhe"
AUTOR_ID = DOMAIN + "/ueber-uns/#aaron"
AUTOR = {"@type": "Person", "@id": AUTOR_ID, "name": "Aaron Schiele", "url": DOMAIN + "/ueber-uns/",
         "jobTitle": "Gastgeber in Kassel-Bad Wilhelmshöhe", "image": DOMAIN + "/aaron.jpg",
         "worksFor": {"@type": "Organization", "name": "Wohnen am Bergpark", "url": "https://wohnenambergpark.de/"}}
INDEXNOW = "408dcd67b168f09d160b92ca4366c418"
# Besucherzähler Cloudflare Web Analytics (ohne Cookies), Entscheidung „Kasselkenner Besucherzähler Cloudflare“.
# Aktiv nur, wenn vorlage/zaehler.txt den Schlüssel (oder den ganzen Schnipsel aus dem Cloudflare-Dashboard) enthält.
# Dann kommt das Skript auf jede Seite, und in inhalt/*.md gelten Zeilen mit „?zaehler:“; ohne Schlüssel die mit „?ohne-zaehler:“.
_z = re.search(r"[0-9a-f]{32}", (WURZEL / "vorlage" / "zaehler.txt").read_text()) if (WURZEL / "vorlage" / "zaehler.txt").exists() else None
ZAEHLER = _z.group(0) if _z else None
ZAEHLER_JS = (f"<script defer src=\"https://static.cloudflareinsights.com/beacon.min.js\" "
              f"data-cf-beacon='{{\"token\": \"{ZAEHLER}\"}}'></script>") if ZAEHLER else ""


def zaehler_zeilen(rumpf):
    """Zeilen mit ?zaehler: / ?ohne-zaehler: je nach Schalter behalten (ohne Kennung) oder streichen."""
    aus = []
    for z in rumpf.splitlines():
        for kenn, an in (("?zaehler:", True), ("?ohne-zaehler:", False)):
            if z.startswith(kenn):
                z = z[len(kenn):].lstrip() if bool(ZAEHLER) == an else None
                break
        if z is not None:
            aus.append(z)
    return "\n".join(aus) + ("\n" if rumpf.endswith("\n") else "")
# Orte für strukturierte Daten (Entität + Wikipedia), je Seite
ORTE = {
    "herkules-kassel": ("Herkules (Kassel)", "https://de.wikipedia.org/wiki/Herkules_(Kassel)"),
    "loewenburg-kassel": ("Löwenburg", "https://de.wikipedia.org/wiki/L%C3%B6wenburg_(Kassel)"),
    "schloss-wilhelmshoehe": ("Schloss Wilhelmshöhe", "https://de.wikipedia.org/wiki/Schloss_Wilhelmsh%C3%B6he"),
    "bergpark-wilhelmshoehe": ("Bergpark Wilhelmshöhe", "https://de.wikipedia.org/wiki/Bergpark_Wilhelmsh%C3%B6he"),
    "wasserspiele-kassel": ("Bergpark Wilhelmshöhe", "https://de.wikipedia.org/wiki/Bergpark_Wilhelmsh%C3%B6he"),
    "beleuchtete-wasserspiele": ("Bergpark Wilhelmshöhe", "https://de.wikipedia.org/wiki/Bergpark_Wilhelmsh%C3%B6he"),
    "parken-bergpark-wilhelmshoehe": ("Bergpark Wilhelmshöhe", "https://de.wikipedia.org/wiki/Bergpark_Wilhelmsh%C3%B6he"),
    "grimmwelt-kassel": ("Grimmwelt Kassel", "https://de.wikipedia.org/wiki/Grimmwelt_Kassel"),
    "orangerie-karlsaue": ("Orangerie (Kassel)", "https://de.wikipedia.org/wiki/Orangerie_(Kassel)"),
}
# Veranstaltungen: Seite -> (Name, Beginn, Ende, Ort, frei?, Wikipedia)
EVENTS = {
    "documenta-2027": ("documenta 16", "2027-06-12", "2027-09-19", "Kassel, Welcome Center Friedrichsplatz", False,
                       "https://de.wikipedia.org/wiki/Documenta_16"),
    "weihnachtsmarkt-kassel": ("Märchenweihnachtsmarkt Kassel 2026", "2026-11-23", "2026-12-30", "Königsplatz und Friedrichsplatz, Kassel", True, None),
    "zissel-kassel": ("Zissel 2027", "2027-07-30", "2027-08-02", "Auedamm und Karlswiese, Kassel", True, "https://de.wikipedia.org/wiki/Zissel"),
}
# Tagesticket Erwachsene, nur mit Beleg im Faktenspeicher (documenta: Tagesticket 29 Euro)
EVENT_PREIS = {"documenta-2027": "29"}
EVENT_PREIS_URL = {"documenta-2027": "https://documentasixteen.com/de/besuch/tickets"}
# Veranstalter aus dem Faktenspeicher (DO-083, KS-595, KS-229); Google meldete sie am 04.11.2026 als fehlend
VERANSTALTER = {"documenta-2027": ("documenta und Museum Fridericianum gGmbH", "https://www.documenta.de/"),
                "weihnachtsmarkt-kassel": ("Kassel Marketing GmbH", "https://www.weihnachtsmarkt-kassel.de/"),
                "zissel-kassel": ("Zissel in Kassel e.V.", "https://www.zissel.de/")}
BUCHEN = "https://wohnenambergpark.de/de/alle-ferienwohnungen"
NAV = [("wasserspiele-kassel", "Wasserspiele"), ("bergpark-wilhelmshoehe", "Bergpark"),
       ("documenta-2027", "documenta 2027"), ("parken-bergpark-wilhelmshoehe", "Parken am Bergpark"),
       ("uebernachten-kassel", "Übernachten")]
THEMEN = ["herkules-kassel", "loewenburg-kassel", "schloss-wilhelmshoehe", "beleuchtete-wasserspiele",
          "kassel-sehenswuerdigkeiten", "kassel-mit-kindern", "kassel-bei-regen", "weihnachtsmarkt-kassel",
          "grimmwelt-kassel", "orangerie-karlsaue", "kassel-wochenende", "kassel-geheimtipps", "zissel-kassel", "documenta-uebernachten",
          "winterzauber-kassel", "kurhessen-therme", "habichtswald-wandern", "kliniken-angehoerige",
          "mit-bus-und-bahn-zum-bergpark", "parken-bahnhof-wilhelmshoehe", "steinhoefer-wasserfall", "kletterwald-kassel",
          "kassel-altstadt", "ahle-wurscht", "kassel-mit-hund"]
START_DIAS = [("wasserspiele-kassel", "Bergpark · Saison 1. Mai bis 3. Oktober", "Wann laufen die Wasserspiele?", "Termine und Ablauf"),
              ("documenta-2027", "documenta 16 · Sommer 2027", "Was du zur documenta wissen musst", "Zum documenta-Ratgeber"),
              ("weihnachtsmarkt-kassel", "Innenstadt · Märchenweihnachtsmarkt", "Weihnachtsmarkt in Kassel", "Zeiten, Orte, Anreise"),
              ("bergpark-wilhelmshoehe", "UNESCO-Welterbe", "Der Bergpark Wilhelmshöhe", "Den Bergpark entdecken")]
EIGEN_BILD = "blick-vom-herkules.jpg"
# Startseite „Was hast du vor?“: (Titel, Satz, Hauptseite, weitere Seiten)
VORHABEN = [
    ("Bergpark & Wasserspiele", "Herkules, Kaskaden, Löwenburg: Kassels großer Park am Berg.", "bergpark-wilhelmshoehe",
     ["wasserspiele-kassel", "herkules-kassel", "loewenburg-kassel", "schloss-wilhelmshoehe", "parken-bergpark-wilhelmshoehe"]),
    ("documenta 2027", "Hundert Tage Kunst mitten in der Stadt.", "documenta-2027", ["documenta-uebernachten"]),
    ("Mit Kindern & bei Regen", "Märchen, Museen und Ideen, wenn das Wetter nicht mitspielt.", "kassel-mit-kindern",
     ["kassel-bei-regen", "grimmwelt-kassel", "orangerie-karlsaue"]),
    ("Übernachten & Wochenende", "Welcher Stadtteil passt zu dir, und wie du zwei Tage füllst.", "uebernachten-kassel",
     ["kassel-wochenende", "kassel-sehenswuerdigkeiten", "kassel-geheimtipps"]),
]
# Handy-Menü: eigene Gruppen, kleiner als „Weitere Themen“ (Aaron, 17.11.2026); Seiten, die noch nicht online sind, fallen weg
MENUE_GRUPPEN = [
    ("Bergpark & Wasserspiele", ["herkules-kassel", "loewenburg-kassel", "schloss-wilhelmshoehe", "beleuchtete-wasserspiele",
                                 "steinhoefer-wasserfall", "aussichtspunkte-kassel"]),
    ("Feste & Jahreszeiten", ["weihnachtsmarkt-kassel", "winterzauber-kassel", "kassel-im-winter", "kassel-im-fruehling",
                              "zissel-kassel", "termine-kassel-2027"]),
    ("Mit Kindern & bei Regen", ["kassel-mit-kindern", "kassel-bei-regen", "grimmwelt-kassel", "orangerie-karlsaue",
                                 "planetarium-kassel", "kletterwald-kassel"]),
    ("Stadt & Stadtteile", ["kassel-sehenswuerdigkeiten", "kassel-altstadt", "kassel-geheimtipps", "bad-wilhelmshoehe",
                            "kurhessen-therme"]),
    ("Wandern & Natur", ["habichtswald-wandern", "kassel-steig-bus-tram", "kassel-mit-hund"]),
    ("Tagesausflüge ab Kassel", ["ausflugsziele-nordhessen", "schloss-wilhelmsthal", "doernberg", "tierpark-sababurg", "hoher-meissner",
                                 "edersee-atlantis"]),
    ("Anreise & Parken", ["parken-kassel-innenstadt", "mit-bus-und-bahn-zum-bergpark", "parken-bahnhof-wilhelmshoehe"]),
    ("Übernachten & Wochenende", ["documenta-uebernachten", "kassel-wochenende", "kliniken-angehoerige"]),
]
# Weiter weg: online und in der Übersicht „Ausflugsziele“, aber nicht auf der Startseite und im Menü – Kassel bleibt die Hauptsache
NUR_UEBERSICHT = {"wildpark-edersee", "wildpark-knuell", "skywalk-willingen", "sommerrodelbahn-willingen", "diemelsee", "twistesee", "schloss-arolsen"}
# „Gerade aktuell“: (von MMTT, bis MMTT, Jahr oder None, Seite, Dachzeile, Satz) – erster Treffer zum Bautag gilt
AKTUELL = [
    ("0721", "0805", None, "zissel-kassel", "Gerade aktuell", "Sommerfest an der Fulda: Boote, Musik und lange Abende am Wasser."),
    ("0611", "0920", 2027, "documenta-2027", "Gerade aktuell", "Die documenta läuft: Kunst an vielen Orten der Stadt."),
    ("1001", "1223", None, "weihnachtsmarkt-kassel", "Bald ist es so weit", "Bald leuchtet die Innenstadt: Märchen, Lichter und Glühwein."),
    ("1224", "0331", None, "kassel-bei-regen", "Winter in Kassel", "Wenn es draußen grau ist: Museen, warmes Wasser und Märchen drinnen."),
    ("0401", "1003", None, "wasserspiele-kassel", "Die Saison läuft", "Mittwochs, sonntags und feiertags rauscht das Wasser den Herkules hinab."),
]
# Empfehlungskarte: Klebeabstand so wählen, dass die ganze Karte im Fenster bleibt
# Messen und Setzen je Durchgang gebündelt, nur einmal je Bild (requestAnimationFrame), 16.11.2026
FORTSCHRITT_JS = """<script>(function(){var b=document.querySelector('.lesefortschritt span');if(!b)return;var w=0,q=document.getElementById('haeufige-fragen')||document.querySelector('.quellen');function f(){w=0;var m=document.documentElement.scrollHeight-innerHeight,h=m;if(q){h=Math.min(m,q.getBoundingClientRect().top+scrollY-innerHeight*0.5)}b.style.transform='scaleX('+(h>0?Math.min(1,Math.max(0,scrollY/h)):0).toFixed(4)+')'}function g(){if(!w){w=1;requestAnimationFrame(f)}}addEventListener('scroll',g,{passive:true});addEventListener('resize',g);g()})();</script>"""
EIGEN_JS = """<script>(function(){var e=document.querySelector('.seite .eigen');if(!e)return;var k=document.querySelector('.kopf'),b=e.querySelector('.polaroid'),w=0;function u(){var r=e.getBoundingClientRect(),q=b?b.getBoundingClientRect():r;return (k?k.offsetHeight:68)+12+Math.max(0,r.top-q.top)}function p(){return innerHeight-e.offsetHeight-16}function f(){w=0;if(getComputedStyle(e).position!=='sticky'&&!e.style.position)return;e.classList.remove('knapp');e.style.position='';e.style.top='';var o=u(),t=p();if(t<o){e.classList.add('knapp');o=u();t=p()}if(t<o){e.style.position='static';return}e.style.top=Math.max(o,Math.min(140,t))+'px'}function g(){if(!w){w=1;requestAnimationFrame(f)}}addEventListener('resize',g);addEventListener('load',g);if(document.fonts)document.fonts.ready.then(g);g()})();</script>"""
# Handy-Menü (17.11.2026): öffnet mit Bewegung, Seite dahinter wird unbedienbar (inert), Escape, Linktipp,
# Zurück-Taste (bfcache) und Wechsel auf breite Fenster schließen. Ohne Skript bleibt details/summary bedienbar.
MENUE_JS = """<script>(function(){var d=document.querySelector('.menue');if(!d)return;var s=d.querySelector('summary'),t=d.querySelector('.menue-tafel'),k=document.querySelector('.kopf'),r=matchMedia('(prefers-reduced-motion:reduce)'),z=0;d.classList.add('lebt');function sperren(an){[].forEach.call(document.body.children,function(e){if(e!==k&&e.tagName!=='SCRIPT')e.inert=an})}function auf(){clearTimeout(z);d.style.setProperty('--menue-oben',Math.max(0,Math.round(k.getBoundingClientRect().bottom))+'px');d.open=true;sperren(true);void t.offsetWidth;d.classList.add('auf')}function zu(sofort){if(!d.open)return;clearTimeout(z);d.classList.remove('auf');sperren(false);if(sofort||r.matches){d.open=false;return}z=setTimeout(function(){d.open=false},180)}s.addEventListener('click',function(e){e.preventDefault();if(d.open&&d.classList.contains('auf'))zu();else auf()});d.addEventListener('toggle',function(){if(d.open&&!d.classList.contains('auf')&&!z){sperren(true);d.classList.add('auf')}if(!d.open){z=0;d.classList.remove('auf');sperren(false)}});document.addEventListener('keydown',function(e){if(e.key==='Escape'&&d.open){zu();s.focus()}});t.addEventListener('click',function(e){if(e.target.closest('a'))zu(true)});addEventListener('pageshow',function(e){if(e.persisted)zu(true)});var b=matchMedia('(max-width:760px)');if(b.addEventListener)b.addEventListener('change',function(e){if(!e.matches)zu(true)})})();</script>"""
# Linienplan: Wasser „fließt“ beim Scrollen die Strecke hinab, erreichte Stationen leuchten orange.
# Erst alle Maße lesen, dann alle Klassen und Werte schreiben (kein Wechsel von Lesen und Schreiben)
STRECKE_JS = """<script>(function(){var s=[].slice.call(document.querySelectorAll('.strecke'));if(!s.length)return;s.forEach(function(o){o.classList.add('lebt')});var w=0;function f(){w=0;var m=innerHeight*0.6,a=s.map(function(o){var r=o.getBoundingClientRect();return [o,Math.max(0,Math.min(1,(m-r.top)/r.height)),[].map.call(o.children,function(l){var q=l.getBoundingClientRect();return q.top+q.height/2<m})]});a.forEach(function(x){x[0].style.setProperty('--f',x[1].toFixed(3));[].forEach.call(x[0].children,function(l,i){l.classList.toggle('an',x[2][i])})})}function g(){if(!w){w=1;requestAnimationFrame(f)}}addEventListener('scroll',g,{passive:true});addEventListener('resize',g);g()})();</script>"""
# Google „bevorzugte Quelle“ (Aaron, 16.11.2026): nur noch auf Über uns (Linkplan 17.11.2026: Fußzeile ohne)
BEVORZUGT = ('<a href="https://www.google.com/preferences/source?q=kasselkenner.de" rel="noopener">'
             'Kasselkenner bei Google als bevorzugte Quelle wählen</a>')
FUSS = [("ueber-uns", "Über uns"), ("bildnachweise", "Bildnachweise"),
        ("impressum", "Impressum"), ("datenschutz", "Datenschutz")]


def kopf_lesen(text):
    if not text.startswith("---"):
        return {}, text
    _, kopf, rumpf = text.split("---", 2)
    meta = {}
    for zeile in kopf.strip().splitlines():
        if ":" in zeile:
            k, v = zeile.split(":", 1)
            meta[k.strip()] = v.strip()
    return meta, rumpf.lstrip("\n")


def inline(t):
    t = html.escape(t, quote=False)
    t = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", t)

    def link(m):
        text, ziel = m.group(1), m.group(2)
        extern = ziel.startswith("http") and not ziel.startswith(DOMAIN)
        attr = ' rel="noopener"' if extern else ""
        return f'<a href="{html.escape(ziel)}"{attr}>{text}</a>'
    # Ziel darf eine Klammerebene enthalten (Wikipedia „Herkules_(Kassel)“), sonst endet der Link zu früh (04.11.2026)
    return re.sub(r"\[([^\]]+)\]\(((?:[^()\s]|\([^()\s]*\))+)\)", link, t)


def anker(t):
    t = t.lower().translate(str.maketrans({"ä": "ae", "ö": "oe", "ü": "ue", "ß": "ss"}))
    return re.sub(r"[^a-z0-9]+", "-", t).strip("-")


MONATE = ["Januar", "Februar", "März", "April", "Mai", "Juni", "Juli", "August", "September", "Oktober", "November", "Dezember"]


def monatskalender(reihen):
    """Tabelle „| Monat | Wasserspieltage JJJJ |“ als Monatskalender (Aaron, 17.11.2026: die Liste mit Punkten wirkt unruhig).
    Mittwoch und Sonntag weinrot, Termine an anderen Wochentagen (Feiertage) orange. Die Tagesliste bleibt als Text für
    Vorleseprogramme und Suchmaschinen erhalten."""
    import calendar
    jahr = int(re.search(r"\d{4}", reihen[0][1]).group(0))
    karten, sonder = [], False
    for r in reihen[1:]:
        if r[0] not in MONATE:
            continue
        mon = MONATE.index(r[0]) + 1
        tage = {int(t) for t in re.findall(r"\d+", r[1])}
        felder = ['<i class="leer"></i>'] * date(jahr, mon, 1).weekday()
        for t in range(1, calendar.monthrange(jahr, mon)[1] + 1):
            if t in tage:
                art = "an" if date(jahr, mon, t).weekday() in (2, 6) else "fest"
                sonder = sonder or art == "fest"
                felder.append(f'<i class="{art}">{t}</i>')
            else:
                felder.append(f"<i>{t}</i>")
        kopf = "".join(f"<b>{w}</b>" for w in "MDMDFSS")
        anzahl = f'{len(tage)} {"Tag" if len(tage) == 1 else "Tage"}'
        karten.append(f'<figure class="monat"><figcaption>{r[0]}<span>{anzahl}</span></figcaption>'
                      f'<div class="tage" aria-hidden="true">{kopf}{"".join(felder)}</div>'
                      f'<p class="nur-lesen">{r[0]} {jahr}: {html.escape(r[1])}</p></figure>')
    legende = ('<p class="legende"><span><i></i>Mittwoch und Sonntag</span>'
               + ('<span><i class="fest"></i>Feiertag</span>' if sonder else "") + "</p>")
    return f'<div class="kalender-monate" role="group" aria-label="{html.escape(reihen[0][1])}">{"".join(karten)}</div>{legende}'


# Guides als Erlebnis (Entwurf 16.12.2026): Handy zuerst. Bausteine „:::momente“ (Wischgeschichte, am Laptop Fotopaneele)
# und „:::abend“ (Uhrzeiten vor stehendem Nachtfoto). Bildangabe „datei.jpg@35% 50%“ setzt den Ausschnitt,
# „=17 Uhr“ statt eines Bildes macht eine Plakatkachel. „:::reise“ (Jahr | Bild oder =Farbe | Text) wechselt das Bild beim Scrollen,
# „:::wahl Frage“ (Knopf | Bild oder =Wort | Titel | Satz | Link) zeigt die Antwort, die angetippt wird.
BLOCK_BILD = re.compile(r"^(?:(?:[^|\n:]{1,24}\|\s*)?([\w.-]+\.jpg)(?:@[^|]*)?\s*\||:::abend [^|]+\|\s*([\w.-]+\.jpg))", re.M)
GROSS = set()  # Bilder, die randlos stehen und auch in 1800 Pixeln gebraucht werden


def block_bilder(rumpf):
    neu = {b for x in re.findall(rf"(?ms)^:::(?:{'|'.join(spiele.ARTEN)}) .*?^:::$", rumpf) for b in re.findall(r"(?m)\|\s*([\w.-]+\.jpg)|^([\w.-]+\.jpg)", x) for b in b if b}
    return {a or b for a, b in BLOCK_BILD.findall(rumpf)} | neu


def guide_foto(bild, tiefe, sizes, attr=' loading="lazy" decoding="async"'):
    datei, _, lage = bild.partition("@")
    s, (b, h) = Path(datei).stem, BILDMASSE.get(datei, (1200, 800))
    stil = f' style="object-position:{lage.strip()}"' if lage else ""
    return (f'<img src="{tiefe}bilder/{s}.webp" srcset="{tiefe}bilder/{s}-600.webp 600w, {tiefe}bilder/{s}.webp 1200w{breit(datei, tiefe)}" '
            f'sizes="{sizes}" alt="{html.escape(BILDNACHWEIS.get(datei, {}).get("alt", ""))}" width="{b}" height="{h}"{stil}{attr}>')


def laengstes(text):
    return max(len(w) for w in re.split(r"[\s-]+", re.sub("<.*?>", "", html.unescape(text))) if w)


# „EIGEN“ als Link einer Momente-Kachel oder dritte Spalte einer Abendstufe: gekennzeichneter Weg zur Wohnung, nur wo er
# wirklich zum Moment passt (Aaron, 16.12.2026). Auf solchen Seiten entfällt der Einzeiler im Text.
EIGEN_ZIEL = '<p class="ziel eigen-ziel">@@EIGEN@@</p>'


def momente_block(kopf, block):
    farben, kacheln = ["wein", "gelb", "orange"], []
    plakate = 0
    for nr, zelle in enumerate(block):
        bild, titel, satz, link = (zelle + ["", "", ""])[:4]
        if bild.startswith("="):
            wort = bild[1:].strip()
            art, grund = f"plakat {farben[plakate % 3]}", f'<p class="wort{" kurz" if len(wort) < 13 else ""}" style="--l:{laengstes(wort)};--g:{len(wort)}">{inline(wort)}</p>'
            plakate += 1
        else:
            art, grund = "bild", guide_foto(bild, "../", "(max-width:899px) 120vw, 66vw")
        kacheln.append(f'<li class="{art}{" an" if nr == 0 else ""}">{grund}<div class="txt"><h3 style="--l:{laengstes(titel)}">{inline(titel)}</h3><p>{inline(satz)}</p>{EIGEN_ZIEL if link == "EIGEN" else f"<p class=ziel>{inline(link)}</p>" if link else ""}</div></li>')
    return (f'<section class="g-voll g-momente" aria-labelledby="{anker(kopf[0])}"><div class="g-mkopf"><h2 id="{anker(kopf[0])}" style="--l:{laengstes(kopf[0])}">{inline(kopf[0])}</h2>'
            f'</div>'
            f'<div class="g-segmente" aria-hidden="true">{"<i></i>" * len(block)}</div><ul tabindex="0">{"".join(kacheln)}</ul></section>')


def abend_block(kopf, block):
    # eine lange Uhrzeit (14.30 Uhr) bestimmt die Größe für alle, sonst wirken die Zeilen zufällig groß (Aaron, 16.12.2026)
    lang = max([len(z[0]) for z in block if z[0][:1].isdigit() and len(z[0]) > 7], default=0)
    stufen = "".join(f"<li><time{"" if z[0][:1].isdigit() and not lang else f" style={chr(34)}--g:{max(lang, len(z[0]))}{chr(34)}"}>{inline(z[0])}</time><p>{inline(z[1])}</p>{EIGEN_ZIEL if z[2:] == ["EIGEN"] else ""}</li>" for z in block)
    return (f'<section class="g-voll g-abend" aria-labelledby="{anker(kopf[0])}"><div class="g-himmel">{guide_foto(kopf[1], "../", "(max-width:899px) 160vw, 100vw")}</div>'
            f'<div class="g-stufen"><h2 id="{anker(kopf[0])}" style="--l:{laengstes(kopf[0])}">{inline(kopf[0])}</h2><ol>{stufen}</ol></div></section>')


def reise_block(kopf, block):
    """Am Handy ist jedes Jahr ein Blatt, das einrastet und vom nächsten überdeckt wird; der Text gehört fest zum Blatt
    (Aaron, 16.12.2026: nie Text über Text). Am Laptop steht das Bild links fest, rechts laufen die Jahre."""
    def szene(x, sizes):
        if x[1].startswith("="):
            farbe, _, wort = x[1][1:].partition(" ")
            return f'<div class="farbe {farbe}"><b style="--l:{laengstes(wort)}">{inline(wort)}</b></div>'
        return f"<div>{guide_foto(x[1], '../', sizes)}</div>"
    bilder = "".join(szene(x, "60vw") for x in block)
    stufen = "".join(f'<li{"" if x[1].startswith("=") else " class=foto"}><div class="g-blatt" aria-hidden="true">{szene(x, "160vw")}</div><strong>{inline(x[0])}</strong><p>{inline(x[2])}</p></li>' for x in block)
    return (f'<section class="g-voll g-reise" aria-labelledby="{anker(kopf[0])}"><h2 id="{anker(kopf[0])}">{inline(kopf[0])}</h2>'
            f'<div class="g-weg"><div class="g-buehne">{bilder}</div><ol>{stufen}</ol></div></section>')


def wahl_block(kopf, block):
    farben, knoepfe, tafeln, plakate = ["gelb", "orange", "wein"], "", "", 0
    for nr, zelle in enumerate(block):
        name, bild, titel, satz, link = (zelle + ["", ""])[:5]
        if bild.startswith("="):
            wort = bild[1:].strip()
            art, grund = f"plakat {farben[plakate % 3]}", f'<p class="wort" style="--g:{len(wort)}">{inline(wort)}</p>'
            plakate += 1
        else:
            art, grund = "bild" + (" oben" if titel.startswith("^") else ""), guide_foto(bild, "../", "(max-width:899px) 120vw, 60vw")
            titel = titel.lstrip("^ ")  # „^ Titel“: Text steht oben, wenn das Motiv unten liegt
        knoepfe += f'<button type="button" aria-pressed="{"true" if nr == 0 else "false"}">{inline(name)}</button>'
        tafeln += (f'<li class="{art}">{grund}<div class="txt"><p class="fall">{inline(name)}</p><h3 style="--l:{laengstes(titel)}">{inline(titel)}</h3><p>{inline(satz)}</p>'
                   f'{f"<p class=ziel>{inline(link)}</p>" if link else ""}</div></li>')
    return (f'<section class="g-voll g-wahl" aria-labelledby="{anker(kopf[0])}"><h2 id="{anker(kopf[0])}">{inline(kopf[0])}</h2>'
            f'<div class="g-knoepfe">{knoepfe}</div><ul aria-live="polite">{tafeln}</ul></section>')


spiele.B = sys.modules[__name__]
BLOECKE = {"momente": momente_block, "abend": abend_block, "reise": reise_block, "wahl": wahl_block, **spiele.ARTEN}
SPRUNG = [("Zeiten", r"\bwann\b|öffnungszeit|geöffnet|uhrzeit|termin"), ("Preise", r"preis|koste|eintritt|ticket"),
          ("Anreise", r"komme? ich|kommst du|anreise|\bbus\b|\btram\b|hinkomm"), ("Parken", r"\bpark(e|en|platz|plätze|haus|häuser|st)\b")]


def sprungleiste(meta, rest, fakten):
    """Leiste mit den Dingen, die am Handy schnell gebraucht werden; Ziele aus den Überschriften oder aus „sprung“ im Kopf."""
    if meta.get("sprung"):
        ziele = blick_lesen(meta["sprung"])
    else:
        ueber = [(a, html.unescape(re.sub("<.*?>", "", x))) for a, x in re.findall(r'<h[23] id="(.*?)">(.*?)</h[23]>', rest)]
        ziele, weg = [], set()
        for name, muster in SPRUNG:
            z = next((a for a, x in ueber if a not in weg and re.search(muster, x.lower())), None)
            if z:
                weg.add(z)
                ziele.append((name, "#" + z))
        if 'id="haeufige-fragen"' in rest:
            ziele.append(("Fragen", "#haeufige-fragen"))
        if fakten:
            ziele.insert(0, ("Überblick", "#blick"))
    if len(ziele) < 2:
        return ""
    return ('<nav class="g-sprung" aria-label="Auf dieser Seite"><div>' +
            "".join(f'<a href="{html.escape(z)}">{html.escape(n)}</a>' for n, z in ziele) + "</div></nav>")


def klappen(rumpf):
    """Ab zwei Zwischenfragen wird ein Abschnitt am Handy zur Liste zum Aufklappen (am Laptop öffnet guides.js alles)."""
    if len(re.findall(r"(?m)^<h3 ", rumpf)) < 2:
        return rumpf
    frei = re.findall(r'(?m)^<aside class="eigen-zeile".*</aside>$', rumpf)
    erst, *teile = re.split(r"(?m)^(?=<h3 )", rumpf)
    aus = [erst]
    for x in teile:
        zeile = next((f for f in frei if f in x), "")  # Einzeiler steht offen hinter der Frage, zu der er gehört
        h3, _, text = x.replace(zeile, "").partition("</h3>") if zeile else x.partition("</h3>")
        aus.append(f'<details class="g-klapp{" erst" if len(aus) == 1 else ""}"{" open" if len(aus) == 1 else ""}><summary>{h3}</h3></summary><div>{text}</div></details>{zeile}')
    return "\n".join(aus)


def guide_teile(rest):
    """Zerlegt den Text an den Zwischenüberschriften in Abschnitte: links Überschrift und Foto, rechts der Text."""
    aus = []
    for nr, stueck in enumerate(re.split(r'(?m)^(<section class="g-voll.*</section>)$', rest)):
        if nr % 2:
            aus.append(stueck)
            continue
        for teil in re.split(r"(?m)^(?=<h2 )", stueck):
            if not teil.strip():
                continue
            h2 = re.match(r'<h2 id="(.*?)">.*?</h2>', teil)
            lauf, ende = teil[h2.end():] if h2 else teil, ""
            bild = re.search(r'<figure class="g-foto">.*?</figure>', lauf)
            if bild:
                lauf = lauf.replace(bild.group(0), "", 1)
            k = re.search(r'<[a-z]+ class="kalender-abo"', lauf)
            if k:
                lauf, ende = lauf[:k.start()], lauf[k.start():]
            if h2 and h2.group(1) == "haeufige-fragen":
                fragen = re.findall(r'(?m)^<details class="faq">.*</details>$', lauf)
                if len(fragen) > 6:
                    lauf = "\n".join(fragen[:5]) + (f'<details class="g-mehr"><summary>Noch {len(fragen) - 5} Fragen</summary>' +
                                                    "\n".join(fragen[5:]) + "</details>")
            else:
                lauf = klappen(lauf)
            kopf = f'<div class="g-kopf">{h2.group(0) if h2 else ""}{bild.group(0) if bild else ""}</div>' if h2 or bild else ""
            aus.append(f'<section class="g-teil{" mit-bild" if bild else ""}">{kopf}<div class="g-lauf">{lauf}{ende}</div></section>')
    return "\n".join(aus)


def ab_kassel(meta):
    """„Von Kassel aus“ auf den Ausflugsseiten: Zeit, Abfahrt, was dazu passt und wann sich der Weg nicht lohnt (Feld abkassel)."""
    zeilen = blick_lesen(meta.get("abkassel"))
    if not zeilen:
        return ""
    return ('<section class="g-teil g-ab"><div class="g-kopf"><h2 id="von-kassel-aus">Von Kassel aus</h2></div><div class="g-lauf"><dl>' +
            "".join(f"<div><dt>{html.escape(k)}</dt><dd>{inline(v)}</dd></div>" for k, v in zeilen) + "</dl></div></section>")


def guide_seite(meta, h1_text, lede, rest, alle, tiefe, stand):
    slug, bild = meta["slug"], meta.get("bild")
    quellen = re.search(r'<details class="quellen".*?</details>', rest, re.S)
    if quellen:
        rest = rest.replace(quellen.group(0), "")
    werbung = meta.get("eigenwerbung", "ja") == "ja"
    if "@@EIGEN@@" in rest:
        href, rel = eigen_link(slug, tiefe, "kachel")
        rest = rest.replace("@@EIGEN@@", f'<span class="etikett">In eigener Sache, Wohnen am Bergpark</span><a href="{href}"{rel}>{wohnung_knopf(slug)}</a>')
    elif werbung and slug not in OHNE_ZEILE:
        rest = zeile_einfuegen(rest, slug, tiefe)
    vorn, _, hinten = h1_text.partition(": ")
    h1 = f'<h1 style="--l:{laengstes(vorn)}"><span class="g1">{vorn}{"<span class=nur-lesen>:</span>" if hinten else ""}</span>' + \
        (f' <span class="g2">{hinten[0].upper() + hinten[1:]}</span>' if hinten else "") + "</h1>"
    blick = blick_lesen(meta.get("blick"))
    jetzt = next((o for o, _, s, _ in HEUTE if s == slug and o not in ("natur", "landes", "gewaechs")), None)
    marken = (f'<p data-jetzt="{jetzt}" hidden></p>' if jetzt else "") + \
        (f'<p class="jetzt" data-noch="{EVENTS[slug][1]}" hidden></p>' if slug in EVENTS else "")
    lage = f'@{meta["bildlage"]}' if meta.get("bildlage") else ""
    doppel = ""
    if meta.get("vergleich"):  # zweites Foto im Titel, die Kante dazwischen lässt sich ziehen
        zweit, wort_a, wort_b = [x.strip() for x in meta["vergleich"].split("|")]
        doppel = (f'<div class="t2">{guide_foto(zweit, tiefe, "(max-width:899px) 150vw, 100vw", ' loading="lazy" decoding="async" fetchpriority="low"')}</div><span class="t2-griff" aria-hidden="true"></span>'
                  f'<div class="t2-wahl" hidden><button type="button" aria-pressed="true">{html.escape(wort_a)}</button><button type="button" aria-pressed="false">{html.escape(wort_b)}</button></div>')
    held = f"""<section class="g-titel{ton(slug)}{'' if bild else ' ohne-bild'}{' doppel' if doppel else ''}">{guide_foto(bild + lage, tiefe, '(max-width:899px) 150vw, 100vw', ' fetchpriority="high"') if bild else ''}{doppel}
<div class="g-text"><div class="krumen"><a href="{tiefe}">Start</a> / {html.escape(meta.get("kurz", ""))}</div>{h1}{f'<div class="marken">{marken}</div>' if marken else ""}</div>
</section>"""
    if len(blick) != 4:
        print(f"HINWEIS {slug}: „blick“ hat {len(blick)} Angaben, es sollen vier sein (eine Zeile am Laptop)")
    fakten = (f'<section class="g-fakten{ton(slug)} n{len(blick)}" id="blick" aria-label="Auf einen Blick"><dl>' +
              "".join(f"<div><dt>{html.escape(k)}</dt>{blick_wert(v)}</div>" for k, v in blick) + "</dl></section>") if blick else ""
    autor = (f'<div class="autor"><img class="kreis" src="{tiefe}aaron-160.webp" alt="" width="36" height="36"><div><a href="{tiefe}ueber-uns/"><strong>Aaron Schiele</strong></a>, '
             f'geprüft am <time datetime="{stand}">{date.fromisoformat(stand).strftime("%d.%m.%Y")}</time></div></div>')
    kacheln = ""
    for s in [x.strip() for x in meta.get("weiter", "").split(",")]:
        m = alle.get(s)
        if m and m.get("bild"):
            kacheln += (f'<li><a href="{tiefe}{s}/">{guide_foto(m["bild"], tiefe, "(max-width:899px) 110vw, 50vw")}'
                        f'<b style="--l:{laengstes(m.get("kurz") or m["titel"])}">{html.escape(m.get("kurz") or m["titel"].split(":")[0])}</b></a></li>')
    weiter = f'<section class="g-weiter"><h2>Weiterlesen</h2><ul>{kacheln}</ul></section>' if kacheln else ""
    teile, kasten = guide_teile(rest), guide_werbung(slug, tiefe) if werbung else ""
    fragen = re.search(r'(?m)^<section class="g-teil[^"]*"><div class="g-kopf"><h2 id="haeufige-fragen"', teile)
    stelle = fragen.start() if fragen else len(teile)  # vor den Fragen, danach sind viele schon weg (Aaron, 16.12.2026)
    teile = f"{teile[:stelle]}\n{kasten}\n{teile[stelle:]}"
    return f"""{held}
{sprungleiste(meta, rest, fakten)}
<main id="inhalt">
{fakten}
<section class="g-start"><div class="g-einstieg">{f'<p class="lede">{lede}</p>' if lede else ''}{autor}</div></section>
{ab_kassel(meta)}
{teile}
{weiter}
{f'<div class="g-quellen">{quellen.group(0)}</div>' if quellen else ''}
</main>"""


# Farbe von Faktenfeld und Kasten nach dem Thema, sonst Weinrot (Aaron, 16.12.2026)
TON = {s: f" {f}" for f, seiten_ in {
    "nacht": "kassel-im-winter weihnachtsmarkt-kassel winterzauber-kassel planetarium-kassel beleuchtete-wasserspiele wasserspiele-kassel "
             "steinhoefer-wasserfall kurhessen-therme zissel-kassel kassel-bei-regen edersee-atlantis diemelsee twistesee schloss-arolsen",
    "wald": "bergpark-wilhelmshoehe herkules-kassel habichtswald-wandern kassel-im-fruehling kassel-mit-hund kassel-steig-bus-tram "
            "kletterwald-kassel tierpark-sababurg aussichtspunkte-kassel orangerie-karlsaue bad-wilhelmshoehe parken-bergpark-wilhelmshoehe "
            "ausflugsziele-nordhessen doernberg hoher-meissner skywalk-willingen sommerrodelbahn-willingen wildpark-edersee wildpark-knuell"}.items() for s in seiten_.split()}


def ton(slug):
    return TON.get(slug, "")


def guide_werbung(slug, tiefe):
    _, titel, satz, tipp, _, _, seite_, bild, unterschrift = empfehlung(slug)
    href, rel = eigen_link(slug, tiefe, "kasten")
    foto = KASTEN_FOTO.get(slug, bild)
    if foto in KASTEN_GESPERRT:
        raise SystemExit(f"{slug}: {foto} ist für die Anzeige gesperrt")
    return (f'<aside class="g-eigen{ton(slug)}" aria-label="In eigener Sache">{guide_foto(foto, tiefe, "(max-width:899px) 110vw, 60vw")}<div class="k"><p class="etikett">In eigener Sache, Wohnen am Bergpark</p>'
            f'<h2>{titel}</h2><p>{satz}</p><p>{tipp}</p><a class="knopf" href="{href}"{rel}>{"Wohnung ansehen" if seite_ else "Wohnungen ansehen"}</a></div></aside>')


def markdown(rumpf):
    """Gibt (html, faq-liste, inhaltsverzeichnis) zurück."""
    aus, faq, toc = [], [], []
    zeilen = rumpf.splitlines()
    i, in_faq = 0, False
    while i < len(zeilen):
        z = zeilen[i]
        if not z.strip():
            i += 1
            continue
        if z.strip() == "?pegel":  # Wasserstand Edersee, täglich neu
            aus.append(pegel.kasten(pegel.lesen()))
            i += 1
            continue
        m = re.match(r"(#{1,3}) (.+)", z)
        if m:
            ebene, text = len(m.group(1)), m.group(2).strip()
            if ebene == 2:
                in_faq = text.lower().startswith("häufige fragen")
                toc.append((anker(text), text))
            if ebene == 3 and in_faq:
                antwort = []
                i += 1
                while i < len(zeilen) and not zeilen[i].startswith("#"):
                    if zeilen[i].strip():
                        antwort.append(zeilen[i].strip())
                    i += 1
                a = " ".join(antwort)
                faq.append((text, re.sub(r"\[([^\]]+)\]\([^)]+\)", r"\1", a).replace("**", "")))
                aus.append(f'<details class="faq"><summary>{inline(text)}</summary><p>{inline(a)}</p></details>')
                continue
            if ebene == 1:
                aus.append(f"<h1>{inline(text)}</h1>")
            else:
                aus.append(f'<h{ebene} id="{anker(text)}">{inline(text)}</h{ebene}>')
            i += 1
            continue
        m = re.match(rf":::({"|".join(BLOECKE)}) (.+)", z)
        if m:
            block = []
            i += 1
            while i < len(zeilen) and zeilen[i].strip() != ":::":
                if zeilen[i].strip():
                    block.append([c.strip() for c in zeilen[i].split("|")])
                i += 1
            i += 1
            kopfzeile = [c.strip() for c in m.group(2).split("|")]
            toc.append((anker(kopfzeile[0]), kopfzeile[0]))
            aus.append(BLOECKE[m.group(1)](kopfzeile, block))
            continue
        if z.startswith("|"):
            reihen = []
            while i < len(zeilen) and zeilen[i].startswith("|"):
                if not re.match(r"^\|[\s:|-]+\|$", zeilen[i]):
                    reihen.append([c.strip() for c in zeilen[i].strip("|").split("|")])
                i += 1
            if reihen[0][0].lower() == "uhrzeit" and len(reihen[0]) == 2:
                punkte = "".join(f'<li><time>{inline(r[0].replace(" Uhr", ""))}</time><i class="p"></i><span>{inline(r[1])}</span></li>' for r in reihen[1:])
                aus.append(f'<ol class="strecke" aria-label="Ablauf mit Uhrzeiten">{punkte}</ol>')
                continue
            if reihen[0][0].lower() == "monat" and reihen[0][1].lower().startswith("wasserspieltage"):
                aus.append(monatskalender(reihen))
                continue
            if reihen[0][0].lower() == "ruine":
                reihen = pegel.spalte(reihen, pegel.lesen())
            kopf = "".join(f"<th>{inline(c)}</th>" for c in reihen[0])
            namen = [html.escape(re.sub(r"[*_`]", "", c).strip()) for c in reihen[0]]
            etappen = reihen[0][0].lower() == "etappe"
            koerper = "".join((f'<tr id="etappe-{r[0]}">' if etappen and r[0].isdigit() else "<tr>") + "".join(f'<td data-k="{namen[i] if i < len(namen) else ""}">{zelle(inline(c))}</td>' for i, c in enumerate(r)) + "</tr>" for r in reihen[1:])
            aus.append(f'<div class="tabelle{" breit" if len(reihen[0]) >= 3 else ""}"><table><thead><tr>{kopf}</tr></thead><tbody>{koerper}</tbody></table></div>')
            continue
        if re.match(r"(- |\d+\. )", z):
            geordnet = bool(re.match(r"\d+\. ", z))
            punkte = []
            while i < len(zeilen) and re.match(r"(- |\d+\. )", zeilen[i]):
                punkte.append(re.sub(r"^(- |\d+\. )", "", zeilen[i]))
                i += 1
            tag = "ol" if geordnet else "ul"
            aus.append(f"<{tag}>" + "".join(f"<li>{inline(p)}</li>" for p in punkte) + f"</{tag}>")
            continue
        m = re.match(r"!\[([^\]]*)\]\(([^)\s]+)\)\s*$", z)
        if m:  # Foto zum Abschnitt: am Handy randlos, am Laptop neben dem Text
            unterschrift, datei = m.group(1), m.group(2)
            aus.append(f'<figure class="g-foto">{guide_foto(datei, "../", "(max-width:899px) 110vw, 480px")}<figcaption>{html.escape(unterschrift)}</figcaption></figure>')
            i += 1
            continue
        if z.startswith("> "):
            teile = []
            while i < len(zeilen) and zeilen[i].startswith(">"):
                teile.append(zeilen[i][1:].strip())
                i += 1
            aus.append(f'<aside class="hinweis zettel blau"><b class="marke">Gut zu wissen</b><p>{inline(" ".join(teile))}</p></aside>')
            continue
        absatz = []
        while i < len(zeilen) and zeilen[i].strip() and not re.match(r"(#|\||- |\d+\. |> |!\[)", zeilen[i]):
            absatz.append(zeilen[i].strip())
            i += 1
        aus.append(f"<p>{inline(' '.join(absatz))}</p>")
    return "\n".join(aus), faq, toc


# Empfehlung in eigener Sache, je Thema passend (Fakten: Wissensspeicher Wohnen am Bergpark; Wortlaut Aaron, 16.11.2026)
WOHNUNG = {  # Kurzname (für /zu/-Zählseiten) -> (Wohnungsseite oder "" = Übersicht, Foto, Bildunterschrift)
    "loewenburg": ("lowenburg-2-schlafzimmer-fur-zwei-paare", "wohnung-loewenburg.jpg", "Wohnung Löwenburg"),
    "herkules": ("herkules-whirlpool-im-garten-100-m2-6-gaste", "wohnung-herkules.jpg", "Wohnung Herkules"),
    "romantisch": ("romantische-wohnung-dachbalkon-mit-herkulesblick", "wohnung-romantisch.jpg", "Romantische Wohnung"),
}
# Hauptperson ist immer der Gast, nie „unsere Wohnung“ oder „wir vermieten“ (Aaron, 16.12.2026); wer wirbt, steht im Etikett
EMPFEHLUNG = {  # Titel, Satz, Tipp, Wohnung (Kurzname oder "" = Übersicht), Zeile (Einzeiler im Text)
    "wasser": ("Vom Finale zu Fuß nach Hause",
               "Die Große Fontäne ist gesprungen, und du gehst einfach heim. 14 Minuten sind es vom Schloss bis in die Wohnung Löwenburg, alles flach. Dein Auto stand den ganzen Tag kostenlos an der Straße.",
               "Für bis zu 4 Personen, mit zwei Schlafzimmern und eigener Küche.", "loewenburg",
               "Nach dem letzten Wasser gehst du vom Schloss in 14 Minuten nach Hause."),
    "berg": ("Der Bergpark als dein Vorgarten",
             "Du frühstückst in Ruhe und stehst 14 Minuten später vor dem Schloss, nach 18 Minuten an der Löwenburg. Mittags legst du zu Hause die Füße hoch und gehst abends noch einmal los.",
             "Die Wohnung Löwenburg hat zwei Schlafzimmer und eine eigene Küche, für bis zu 4 Personen.", "loewenburg",
             "Morgens Kaffee in der eigenen Küche, 14 Minuten später stehst du vor dem Schloss."),
    "parken": ("Dein Auto hat frei",
               "Du stellst es kostenlos an der Straße ab und gehst zu Fuß in den Bergpark. In die Innenstadt bringt dich die Linie 4.",
               "Die Wohnung Herkules hat einen Garten mit Whirlpool, für bis zu 6 Personen.", "herkules",
               "Dein Auto steht kostenlos an der Straße, und in den Bergpark gehst du zu Fuß."),
    "bahn": ("Vom ICE direkt in deine Wohnung",
             "Am Bahnhof Wilhelmshöhe steigst du in die Linie 4, an der Haltestelle Brabanter Straße wieder aus, und schon bist du da. Der Check-in ist kontaktlos, auch ein später Zug bringt dich nicht ins Schwitzen.",
             "Die Wohnung Herkules hat einen Garten mit Whirlpool, für bis zu 6 Personen.", "herkules",
             "Vom ICE in die Linie 4, an der Brabanter Straße aussteigen, und du bist schon fast in deiner Wohnung."),
    "kunst": ("Kunst am Tag, Ruhe am Abend",
              "Am Friedrichsplatz steigst du in die Linie 4 und fährst zurück ins Grüne. Beim Abendessen in der eigenen Küche habt ihr Zeit, über alles zu reden, was ihr gesehen habt.",
              "Die Wohnung Löwenburg hat zwei Schlafzimmer, für bis zu 4 Personen.", "loewenburg",  # statt romantisch, derzeit gesperrt (Aaron, 15.12.2026)
              "Den Kopf voller Kunst, die Füße müde? Die Linie 4 bringt dich vom Friedrichsplatz zurück ins Grüne."),
    "familie": ("Platz für euch alle",
                "Morgens frühstückt ihr im Schlafanzug, danach geht es in den Bergpark. Abends schlafen die Kinder im eigenen Zimmer, und ihr sitzt noch zusammen.",
                "Die Wohnung Löwenburg hat zwei Schlafzimmer und eine eigene Küche, für bis zu 4 Personen.", "loewenburg",
                "Die Kinder schlafen nebenan, und ihr habt noch einen Abend für euch."),
    "winter": ("Draußen kalt, drinnen gemütlich",
               "Ihr kommt mit kalten Nasen zurück, kocht zusammen und bleibt sitzen, so lange ihr wollt. Danach geht es noch einmal raus in den Garten, in den warmen Whirlpool. Aus der Innenstadt bringt euch die Linie 4 nach Hause.",
               "Die Wohnung Herkules ist für bis zu 6 Personen und hat eine eigene Küche.", "herkules",
               "Kalte Finger? Im Garten der Wohnung Herkules steigst du in den warmen Whirlpool."),
    "hund": ("Mit deinem Hund am Bergpark",
             "Morgens dreht ihr die erste Runde im Park, abends rollt er sich neben dir zusammen. Haustiere sind auf Anfrage willkommen, gegen Aufpreis.",
             "Frag vor der Buchung kurz nach, dann bekommt ihr die passende Wohnung.", "",
             "Morgens Leine dran und ab in den Park. Dein Hund darf auf Anfrage mit in die Wohnung, gegen Aufpreis."),
    "klinik": ("Nah dran, wenn du gebraucht wirst",
               "Du wohnst im selben Stadtteil wie die Kliniken am Bergpark, kochst in der eigenen Küche und parkst kostenlos an der Straße. Der Check-in ist kontaktlos.",
               "Wenn es länger dauert, kannst du auch länger bleiben.", "",
               "Du wohnst im selben Stadtteil wie die Kliniken und kochst in der eigenen Küche."),
    "ausflug": ("Tagsüber raus, abends zurück am Bergpark",
                "Nach der Heimfahrt stellst du das Auto kostenlos an der Straße ab und kochst in deiner eigenen Küche. Am nächsten Morgen lässt du es stehen und gehst in den Bergpark.",
                "Vom Apartment für zwei bis zur Wohnung mit Garten für sechs.", "",
                "Tagsüber raus ins Grüne, abends in deine Wohnung am Bergpark."),
    "start": ("Dein Zuhause am Bergpark",
              "Tagsüber bist du in Kassel unterwegs, abends im Grünen. Ob zu zweit im Apartment oder zu sechst mit Garten, du hast eine Wohnung ganz für dich.",
              "Dein Auto parkst du kostenlos an der Straße, die Linie 4 hält ganz in der Nähe.", "",
              "Tagsüber Stadt, abends Grün, und eine Wohnung ganz für dich."),
}
# Foto und Unterschrift, wenn die Empfehlung auf die Übersicht zeigt (wie bisher)
UEBERSICHT_FOTO = {"hund": ("wohnung-herkules.jpg", "Wohnung Herkules"), "klinik": ("wohnung-schlossteich.jpg", "Wohnung Schlossteich"),
                   "start": ("wohnung-schlossteich.jpg", "Wohnung Schlossteich"),
                   "startseite": ("wohnung-herkules-regal.jpg", "Wohnung Herkules")}  # statt Schlossteich (Aaron, 25.12.2026)
# Foto im Kasten der Guides, je Seite gewählt: passend zum Text und abwechselnd, verlinkte Seiten zeigen nie dasselbe (Aaron, 16.12.2026).
# Immer ein Wohnungsfoto, nie ein Bild aus dem Park (Aaron, 16.12.2026).
KASTEN_FOTO = {s: f + ".jpg" for f, seiten_ in {
    "wohnung-loewenburg": "documenta-kunstwerke-kassel schloss-arolsen doernberg",
    "wohnung-loewenburg-schlafzimmer-hell": "bergpark-wilhelmshoehe uebernachten-kassel tierpark-sababurg",
    "wohnung-loewenburg-bett": "kurhessen-therme grimmwelt-kassel loewenburg-kassel kassel-steig-bus-tram zissel-kassel",
    "wohnung-loewenburg-sessel": "aussichtspunkte-kassel wasserspiele-kassel documenta-uebernachten kletterwald-kassel hoher-meissner",
    "wohnung-loewenburg-abend": "herkules-kassel beleuchtete-wasserspiele planetarium-kassel orangerie-karlsaue edersee-atlantis",
    "wohnung-loewenburg-tisch-detail": "kassel-im-fruehling kassel-wochenende wildpark-knuell",
    "wohnung-loewenburg-esstisch": "documenta-2027 kassel-mit-kindern schloss-wilhelmshoehe ausflugsziele-nordhessen",
    "wohnung-loewenburg-sofa": "habichtswald-wandern kassel-bei-regen steinhoefer-wasserfall bad-wilhelmshoehe wildpark-edersee",
    "wohnung-herkules-garten": "parken-bergpark-wilhelmshoehe winterzauber-kassel kassel-mit-hund twistesee",
    "wohnung-herkules-regal": "mit-bus-und-bahn-zum-bergpark parken-kassel-innenstadt kassel-geheimtipps",
    "wohnung-herkules-wohnzimmer": "kassel-im-winter parken-bahnhof-wilhelmshoehe kassel-sehenswuerdigkeiten sommerrodelbahn-willingen",
    "wohnung-herkules": "weihnachtsmarkt-kassel documenta-gruppe diemelsee skywalk-willingen",
    "wohnung-schlossteich": "kliniken-angehoerige termine-kassel-2027 schloss-wilhelmsthal kassel-altstadt"}.items() for s in seiten_.split()}
# Wirken in der Anzeige schwach, nie wieder dort verwenden (Aaron, 16.12.2026)
KASTEN_GESPERRT = {f"wohnung-{x}.jpg" for x in ("herkules-kueche", "herkules-esstisch", "herkules-gartenblick", "herkules-terrasse", "loewenburg-kueche", "loewenburg-zimmer")}
EMPFEHLUNG["startseite"] = ("Dein Zuhause am Bergpark",  # Wortlaut der Startseite, dort gepflegt; die Guides nutzen „start“
                            "Zehn Ferienwohnungen in Bad Wilhelmshöhe, vom Apartment für zwei bis zur Wohnung mit Garten für sechs.",
                            "Kostenlos parken an der Straße, die Linie 4 ganz in der Nähe.", "", "")
EMPFEHLUNG_THEMA = {"index": "startseite"}
for _thema, _seiten in {
        "wasser": ["wasserspiele-kassel", "beleuchtete-wasserspiele", "steinhoefer-wasserfall"],
        "berg": ["herkules-kassel", "bergpark-wilhelmshoehe", "loewenburg-kassel", "schloss-wilhelmshoehe", "habichtswald-wandern",
                 "kurhessen-therme", "bad-wilhelmshoehe", "kassel-im-fruehling", "aussichtspunkte-kassel"],
        "parken": ["parken-bergpark-wilhelmshoehe", "parken-bahnhof-wilhelmshoehe", "parken-kassel-innenstadt"],
        "bahn": ["mit-bus-und-bahn-zum-bergpark"],
        "kunst": ["documenta-2027", "documenta-uebernachten"],
        "familie": ["kassel-mit-kindern", "kassel-bei-regen", "grimmwelt-kassel", "orangerie-karlsaue", "kletterwald-kassel",
                    "planetarium-kassel"],
        "winter": ["weihnachtsmarkt-kassel", "winterzauber-kassel", "kassel-im-winter"],
        "hund": ["kassel-mit-hund"],
        "klinik": ["kliniken-angehoerige"],
        "ausflug": ["ausflugsziele-nordhessen", "schloss-wilhelmsthal", "doernberg", "tierpark-sababurg", "hoher-meissner", *sorted(NUR_UEBERSICHT), "edersee-atlantis"],
        "start": ["fruehlingsfest-kassel"]}.items():
    EMPFEHLUNG_THEMA.update({s: _thema for s in _seiten})
# Einzeiler je Seite, mit Bezug zum Artikel (Aaron, 17.11.2026); sonst gilt die Zeile des Themas
ZEILE_SEITE = {
    "ausflugsziele-nordhessen": "Jeden Tag ein anderes Ziel und jeden Abend dasselbe Bett. Such dir deine Wohnung am Bergpark aus.",
    "schloss-wilhelmsthal": "Heute Wilhelmsthal, morgen Schloss Wilhelmshöhe. Schlaf dazwischen am Bergpark.",
    "doernberg": "Nach dem Sonnenuntergang an den Felsen fährst du nur eine halbe Stunde zurück, in deine Wohnung am Bergpark.",
    "hoher-meissner": "Nach 13 Kilometern kochst du in deiner eigenen Küche und legst die Füße hoch, ganz nah am Bergpark.",
    "edersee-atlantis": "Morgens zum Edersee, abends in die eigene Küche. Du schläfst nah am Bergpark und parkst kostenlos an der Straße.",
    "wildpark-edersee": "Erst die Wölfe, dann die Wipfel, dann die eigene Küche. Abends seid ihr zurück am Bergpark.",
    "wildpark-knuell": "Heute Bären und Wölfe, morgen Herkules. Dazwischen schlaft ihr in eurer Wohnung am Bergpark.",
    "skywalk-willingen": "Nach der Brücke wieder festen Boden unter den Füßen? Abends bist du zurück in deiner Wohnung am Bergpark.",
    "sommerrodelbahn-willingen": "Müde gerodelt? Abends kocht ihr in der eigenen Küche und schlaft nah am Bergpark.",
    "diemelsee": "Nasse Handtücher aufhängen, Nudeln kochen, Füße hoch. Abends bist du zurück in deiner Wohnung am Bergpark.",
    "twistesee": "Sand aus den Schuhen, Nudeln auf den Herd. Abends seid ihr zurück in eurer Wohnung am Bergpark.",
    "schloss-arolsen": "Heute das gelbe Schloss, morgen das Schloss im Bergpark. Dazwischen schläfst du in deiner eigenen Wohnung nah am Park.",
    "wasserspiele-kassel": "Die Fontäne ist gesprungen, und du spazierst einfach heim. Vom Schloss bis in die Wohnung Löwenburg sind es 14 Minuten.",
    "beleuchtete-wasserspiele": "Das Wasser ist still, der Park ist dunkel, und bis in dein Bett sind es vom Schloss nur 14 Minuten zu Fuß.",
    "steinhoefer-wasserfall": "Am Ende des Wasserwegs stehst du am Schloss. Bis auf dein Sofa sind es von dort noch 14 Minuten zu Fuß.",
    "herkules-kassel": "Nach all den Stufen darfst du die Füße hochlegen. Vom Schloss gehst du 14 Minuten bis in deine Ferienwohnung.",
    "bergpark-wilhelmshoehe": "Morgens Kaffee in der eigenen Küche, 14 Minuten später stehst du vor dem Schloss.",
    "loewenburg-kassel": "Wach in der einen Löwenburg auf und spazier zur anderen. Von der gleichnamigen Wohnung bist du in 18 Minuten an der Burg.",
    "schloss-wilhelmshoehe": "Erst die Gemälde, dann die Große Fontäne, dann 14 Minuten zu Fuß bis in deine eigene Wohnung.",
    "habichtswald-wandern": "Schuhe aus, Füße hoch. Vom Schloss gehst du nach der Tour noch 14 Minuten bis in deine Ferienwohnung.",
    "kurhessen-therme": "So müde, wie du nach der Sauna bist, willst du nicht mehr weit. Dein Bett steht im selben Stadtteil.",
    "bad-wilhelmshoehe": "Bleib über Nacht, dann drehst du morgens vor dem Frühstück schon eine Runde durch den Bergpark.",
    "kassel-im-fruehling": "Fenster auf, Frühling rein. Von deiner Ferienwohnung bist du zu Fuß in 14 Minuten am Schloss.",
    "parken-bahnhof-wilhelmshoehe": "Bleibst du ein paar Tage? An deiner Ferienwohnung in Bad Wilhelmshöhe parkst du kostenlos an der Straße.",
    "parken-kassel-innenstadt": "Lass das Auto stehen. An deiner Ferienwohnung in Bad Wilhelmshöhe parkst du kostenlos, und die Linie 4 bringt dich zum Friedrichsplatz.",
    "documenta-2027": "Den Kopf voller Kunst, die Füße müde? Die Linie 4 bringt dich vom Friedrichsplatz ins Grüne, in eine Wohnung ganz für dich.",
    "documenta-kunstwerke-kassel": "Alle Kunstwerke schaffst du kaum an einem Tag. Schlaf eine Nacht am Bergpark und lauf morgens ausgeruht weiter.",
    "tierpark-sababurg": "Nach einem Tag bei den Wisenten kocht ihr in der eigenen Küche und schlaft nah am Bergpark.",
    "documenta-uebernachten": "Tagsüber mittendrin, abends Ruhe. Mit der Linie 4 fährst du vom Friedrichsplatz ohne Umsteigen nach Hause an den Bergpark.",
    "documenta-gruppe": "Ihr wollt zusammenwohnen? Bis zu sechs von euch teilen sich eine Wohnung mit Garten, und die Linie 4 fährt zum Friedrichsplatz.",
    "kassel-mit-kindern": "Die Kinder schlafen nebenan, und ihr habt noch einen Abend für euch. Die Wohnung Löwenburg hat zwei Schlafzimmer.",
    "kassel-bei-regen": "Nasse Jacken aus, Nudeln auf den Herd. Mit eigener Küche wird auch ein Regentag gemütlich.",
    "grimmwelt-kassel": "Und abends lest ihr das Märchen zu Ende, in eurer eigenen Wohnung am Bergpark.",
    "orangerie-karlsaue": "Von einem Park in den nächsten. Nach der Karlsaue schläfst du nah am Bergpark, in einer Wohnung ganz für dich.",
    "kletterwald-kassel": "Müde Arme, großer Hunger? In der Wohnung Löwenburg kocht ihr selbst und fallt danach in eure Betten.",
    "planetarium-kassel": "Erst Sterne in der Kuppel, abends ein Blick in den Himmel über dem Bergpark und dann ab ins eigene Bett.",
    "weihnachtsmarkt-kassel": "Kalte Finger vom Bummeln? Im Garten der Wohnung Herkules steigst du in den warmen Whirlpool.",
    "winterzauber-kassel": "Erst Lichter an der Orangerie, dann Dampf im eigenen Garten. In der Wohnung Herkules ist der Whirlpool schon warm.",
    "kassel-im-winter": "Raus aus den Stiefeln, rein ins warme Wasser. Im Garten der Wohnung Herkules ist der Whirlpool das ganze Jahr beheizt.",
    "kassel-altstadt": "Genug Stadt für heute? Mit der Linie 4 fährst du zurück ins Grüne, in deine Wohnung am Bergpark.",
    "kassel-geheimtipps": "Für alle Orte auf dieser Liste reicht ein Tag kaum. Bleib ein paar Nächte am Bergpark und such morgens weiter.",
    "kassel-sehenswuerdigkeiten": "Wohnst du am Bergpark, liegt die größte Sehenswürdigkeit gleich um die Ecke. Zu den anderen fährst du mit der Linie 4.",
    "kassel-steig-bus-tram": "Zwölf Etappen und jeden Abend dasselbe Bett. Dein Gepäck bleibt in der Wohnung, du läufst nur mit dem Tagesrucksack.",
    "kassel-wochenende": "Freitagabend ankommen, das Auto kostenlos an der Straße lassen und am Samstag in der eigenen Küche frühstücken.",
    "termine-kassel-2027": "Dein Termin steht? Dann such dir gleich das Bett dazu, mit eigener Küche und kostenlosem Parken an der Straße.",
    "uebernachten-kassel": "Zu zweit im kleinen Apartment oder zu sechst mit Garten? Such dir aus, wie du am Bergpark wohnen willst.",
    "zissel-kassel": "Wenn es an der Fulda ruhiger wird, fährst du mit der Tram zurück an den Bergpark und schläfst dich aus.",
    "aussichtspunkte-kassel": "Steh früh auf und hab den Park fast für dich. Von der Wohnung Löwenburg bist du zu Fuß in 14 Minuten am Schloss.",
}
# Wo der Einzeiler steht, wenn die übliche Stelle nicht zum Thema passt: hinter dem ersten Absatz dieses Abschnitts (Aaron, 16.12.2026)
ZEILE_NACH = {"documenta-2027": "wie-voll-wird-es", "kassel-im-winter": "wo-waermst-du-dich-nach-einem-kalten-tag-auf"}
# Kein Einzeiler auf diesen Seiten
OHNE_ZEILE = {"impressum", "datenschutz", "bildnachweise", "ueber-uns", "404", "index",
              "kliniken-angehoerige"}  # Klinikseite: nur der Kasten am Ende (Linkplan 17.11.2026)


def empfehlung(slug):
    """(thema, titel, satz, tipp, zeile, kurzname, wohnungsseite, foto, unterschrift) zur Seite."""
    thema = EMPFEHLUNG_THEMA.get(slug, "start")
    titel, satz, tipp, kurz, zeile = EMPFEHLUNG[thema]
    if kurz:
        seite_, bild, unterschrift = WOHNUNG[kurz]
    else:
        seite_, (bild, unterschrift) = "", UEBERSICHT_FOTO.get(thema, UEBERSICHT_FOTO["start"])
    return thema, titel, satz, tipp, zeile, (kurz or "uebersicht"), seite_, bild, unterschrift


def wohnung_url(seite_, slug, ort):
    return (f"https://wohnenambergpark.de/de/{seite_}" if seite_ else BUCHEN) + \
        f"?utm_source=kasselkenner&utm_medium=referral&utm_campaign={slug}&utm_content={ort}"


# Zählseiten /zu/<wohnung>/<ort>/<seite>/: Cloudflare Web Analytics zählt nur Seitenaufrufe und schneidet die
# Abfrage (?…) ab, daher steckt alles im Pfad. Gesammelt beim Bauen, geschrieben in main().
ZAEHLSEITEN = {}


def eigen_link(slug, tiefe, ort):
    """Link für Kasten (ort=kasten) oder Einzeiler (ort=zeile): mit Zähler über /zu/…, sonst direkt."""
    _, _, _, _, _, kurz, seite_, _, _ = empfehlung(slug)
    ziel = wohnung_url(seite_, slug, ort)
    if not ZAEHLER:
        return ziel, ' rel="noopener"'
    von = "startseite" if slug == "index" else slug
    pfad = f"zu/{kurz}/{ort}/{von}/"
    ZAEHLSEITEN[pfad] = ziel
    return f"{tiefe}{pfad}", ' rel="nofollow"'


def zaehlseite(pfad, ziel):
    z = html.escape(ziel)
    return f"""<!doctype html>
<html lang="de">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<meta name="robots" content="noindex,nofollow">
<meta name="referrer" content="strict-origin-when-cross-origin">
<title>Weiter zu Wohnen am Bergpark</title>
<noscript><meta http-equiv="refresh" content="0;url={z}"></noscript>
<style>body{{font:18px/1.6 system-ui,sans-serif;margin:0;display:grid;place-items:center;min-height:100vh;color:#1D1A18}}a{{color:#5B1E2D;font-weight:700}}</style>
</head>
<body>
<p><a href="{z}" rel="noopener">Weiter zu Wohnen am Bergpark</a></p>
<script>(function(){{var z={json.dumps(ziel)},g=0;function w(){{if(g)return;g=1;location.replace(z)}}
/* Der Zähler sendet seinen Seitenaufruf kurz nach dem load-Ereignis (per sendBeacon); danach weiter, spätestens nach 600 ms */
addEventListener('load',function(){{setTimeout(w,120)}});setTimeout(w,600)}})();</script>
{ZAEHLER_JS}
</body>
</html>
"""


def wohnung_knopf(slug):
    """„Wohnung Löwenburg ansehen“ statt nur „Wohnung ansehen“: Der Leser weiß vor dem Klick, wo er landet."""
    name = {"loewenburg": "Löwenburg", "herkules": "Herkules"}.get(empfehlung(slug)[5])
    return f"Wohnung {name} ansehen" if name else "Wohnung ansehen" if empfehlung(slug)[6] else "Wohnungen ansehen"


def eigen_zeile(slug, tiefe):
    """Schmaler Streifen „In eigener Sache“ früh im Text (Aaron, 16.11.2026)."""
    _, _, _, _, zeile, kurz, seite_, _, _ = empfehlung(slug)
    zeile = ZEILE_SEITE.get(slug, zeile)
    href, rel = eigen_link(slug, tiefe, "zeile")
    knopf = wohnung_knopf(slug)
    return (f'<aside class="eigen-zeile" aria-label="In eigener Sache"><span class="etikett">In eigener Sache, Wohnen am Bergpark</span>'
            f'<p>{html.escape(zeile)}</p><a class="pille" href="{href}"{rel}>{knopf}</a></aside>')


def zeile_einfuegen(rest, slug, tiefe):
    """Einzeiler nach dem ersten Absatz hinter der zweiten Zwischenüberschrift; sonst nach etwa einem Drittel.
    Nur zwischen Blöcken der obersten Ebene, nie in Tabellen, FAQ oder Quellen."""
    bloecke = rest.split("\n")
    if slug not in ZEILE_NACH:  # direkt nach dem Bedienelement: dort ist der Leser gerade beim Thema (16.12.2026)
        spiel = next((i for i, b in enumerate(bloecke) if b.startswith('<section class="g-voll') and b.endswith("</section>")), None)
        if spiel is not None:
            bloecke.insert(spiel + 1, f'<section class="g-voll g-zeile">{eigen_zeile(slug, tiefe)}</section>')
            return "\n".join(bloecke)
    def ok(i):  # Einfügen hinter Block i? Nicht hinter einem Satz mit Doppelpunkt, der Tabelle oder Liste einleitet (Prüfung 20.11.2026)
        return bloecke[i].startswith(("<p>", "<ul>", "<ol>")) and not bloecke[i].rstrip().endswith(":</p>")
    h2 = [i for i, b in enumerate(bloecke) if b.startswith("<h2 ")]
    stelle = None
    if slug in ZEILE_NACH:
        ab = next((i for i in range(len(bloecke)) if f'id="{ZEILE_NACH[slug]}"' in bloecke[i]), None)
        stelle = next((i for i in range(ab + 1, len(bloecke)) if ok(i)), None) if ab is not None else None
    if stelle is None and len(h2) >= 2 and 'id="haeufige-fragen"' not in bloecke[h2[1]]:
        ende = h2[2] if len(h2) > 2 else len(bloecke)
        stelle = next((i for i in range(h2[1] + 1, ende) if ok(i)), None)
    if stelle is None:
        grenze = next((i for i, b in enumerate(bloecke) if 'id="haeufige-fragen"' in b or 'class="quellen"' in b), len(bloecke))
        kandidaten = [i for i in range(grenze) if ok(i)]
        if not kandidaten:
            return rest
        drittel = grenze // 3
        stelle = min(kandidaten, key=lambda i: (i < drittel, abs(i - drittel)))
    bloecke.insert(stelle + 1, eigen_zeile(slug, tiefe))
    return "\n".join(bloecke)


def eigenwerbung(slug, tiefe, quer=False):
    _, titel, satz, tipp, _, _, seite_, bild, unterschrift = empfehlung(slug)
    href, rel = eigen_link(slug, tiefe, "kasten")
    knopf = wohnung_knopf(slug)
    return f"""<aside class="eigen{' quer' if quer else ''}" aria-label="In eigener Sache">
<figure class="polaroid"><img src="{tiefe}bilder/{Path(bild).stem}-600.webp" alt="{html.escape(BILDNACHWEIS.get(bild, {}).get("alt", ""))}" width="1000" height="667" decoding="async"><figcaption>{unterschrift}</figcaption></figure>
<div class="k"><p class="dach">In eigener Sache</p>
<h3>{titel}</h3>
<p>{satz}</p>
<p class="tipp">{tipp}</p>
<a class="knopf" href="{href}"{rel}>{knopf}</a></div>
</aside>"""


def karten(slugs, alle, tiefe):
    aus = []
    for s in slugs:
        m = alle.get(s)
        if not m or not m.get("bild"):
            continue
        n = BILDNACHWEIS.get(m["bild"], {})
        aus.append(f'<a class="karte" href="{tiefe}{s}/"><figure class="polaroid"><img src="{tiefe}bilder/{Path(m["bild"]).stem}-600.webp" '
                   f'alt="{html.escape(n.get("alt", ""))}" width="1200" height="900" loading="lazy"><figcaption>{html.escape(m.get("kurz", ""))}</figcaption></figure>'
                   f'<h3>{html.escape(m["titel"].split(":")[0])}</h3><p>{html.escape(m.get("beschreibung", ""))}</p><span class="mehr">Weiterlesen</span></a>')
    return f'<div class="karten">{"".join(aus)}</div>' if aus else ""


def blick_lesen(text):
    paare = []
    for teil in (text or "").split("|"):
        if "=" in teil:
            k, v = teil.split("=", 1)
            paare.append((k.strip(), v.strip()))
    return paare


def zelle(h):
    """Link und Text in einer Zelle gehören am Handy in eine Spalte, sonst zerfällt die Zelle."""
    return f"<span>{h}</span>" if "<" in h and not re.fullmatch(r"<(a|strong)\b[^<]*</\1>", h) else h


def blick_wert(v):
    """„12 Euro ~ Kinder 7,50 Euro“: das Wichtige groß, der Rest klein darunter (Aaron, 17.12.2026)."""
    gross, _, klein = v.partition(" ~ ")
    return f"<dd>{inline(gross)}" + (f"<small>{inline(klein)}</small>" if klein else "") + "</dd>"


def menue_tafel(slug, tiefe, alle):
    """Handy-Menü: „Planen“ oben, darunter die Themen nach den Vorhaben-Gruppen der Startseite, Rest unter „Weitere Themen“.
    Jede Seite steht genau einmal im Menü (17.11.2026)."""
    def zeile(s, text):
        aktuell = ' aria-current="page"' if s == slug else ""
        return f'<li><a href="{tiefe}{s}/"{aktuell}>{text}</a></li>'

    def gruppe(nr, titel, liste, eintraege):
        return (f'<div class="menue-gruppe"><p class="menue-titel" id="menue-g{nr}">{html.escape(titel)}</p>'
                f'<ul class="{liste}" aria-labelledby="menue-g{nr}">{"".join(eintraege)}</ul></div>')

    teile = [gruppe(0, "Planen", "menue-haupt", [zeile(s, t) for s, t in NAV if s in alle])]
    gesehen = {s for s, _ in NAV}
    for nr, (titel, liste) in enumerate(MENUE_GRUPPEN, 1):
        seiten = [s for s in liste if s in alle and s not in gesehen]
        gesehen.update(seiten)
        if seiten:
            teile.append(gruppe(nr, titel, "menue-liste", [zeile(s, html.escape(alle[s].get("kurz", s))) for s in seiten]))
    rest = [s for s in THEMEN if s in alle and s not in gesehen]
    if rest:
        teile.append(gruppe(len(MENUE_GRUPPEN) + 1, "Weitere Themen", "menue-liste", [zeile(s, html.escape(alle[s].get("kurz", s))) for s in rest]))
    return "".join(teile)


def kopf_und_fuss(slug, tiefe, alle):
    nav ="".join(f'<a href="{tiefe}{s}/"{" aria-current=\"page\"" if s == slug else ""}>{t}</a>' for s, t in NAV if s in alle)
    themen = "".join(f'<a href="{tiefe}{s}/"{" aria-current=\"page\"" if s == slug else ""}>{html.escape(alle[s].get("kurz", s))}</a>'
                     for s in THEMEN if s in alle)
    kopf = f"""<a class="sprung" href="#inhalt">Zum Inhalt</a>
<header class="kopf"><div class="breite">
<a class="wortmarke" href="{tiefe or './'}" aria-label="{NAME} – Startseite"><b>KASSEL</b><i>kenner.</i></a>
<nav class="haupt" aria-label="Hauptnavigation">{nav}</nav>
<details class="menue"><summary><span class="striche" aria-hidden="true"><i></i><i></i><i></i></span><span class="zu">Menü</span><span class="auf">Schließen</span></summary>
<nav class="menue-tafel" aria-label="Menü">{menue_tafel(slug, tiefe, alle)}</nav></details>
</div><div class="lesefortschritt" aria-hidden="true"><span></span></div></header>
<nav class="themen" aria-label="Themen"><div class="breite">{themen}</div></nav>"""
    fuss_links = " · ".join(f'<a href="{tiefe}{s}/">{t}</a>' for s, t in FUSS)
    fuss = f"""<footer class="fuss"><div class="breite">
<div class="wortmarke"><b>KASSEL</b><i>kenner.</i></div>
<p>Bergpark, Wasserspiele und documenta: Tipps für deinen Besuch in Kassel. Angaben ohne Gewähr; Termine und Preise ändern sich, im Zweifel gilt die Seite des Veranstalters.</p>
<p class="fuss-links">{fuss_links}</p>
</div></footer>"""
    return kopf, fuss


def titelbild_tag(bild, tiefe, attr=""):
    n = BILDNACHWEIS.get(bild, {})
    s = Path(bild).stem
    return (f'<img src="{tiefe}bilder/{s}.webp" srcset="{tiefe}bilder/{s}-600.webp 600w, {tiefe}bilder/{s}.webp 1200w{breit(bild) if not tiefe else ""}" sizes="100vw" '
            f'alt="{html.escape(n.get("alt", ""))}" width="1200" height="675"{attr}>')


def bild_objekt(bild):
    n = BILDNACHWEIS.get(bild, {})
    b, h = BILDMASSE.get(bild, (1200, 675))
    o = {"@type": "ImageObject", "url": f"{DOMAIN}/bilder/{bild}", "width": b, "height": h}
    if n.get("lizenz", "").startswith("eigen"):
        o.update({"creator": {"@type": "Organization", "name": "Wohnen am Bergpark"}, "creditText": "Wohnen am Bergpark, eigenes Foto",
                  "copyrightNotice": "Wohnen am Bergpark"})
    elif n.get("urheber"):
        o.update({"creator": {"@type": "Person", "name": n["urheber"]}, "creditText": f'{n["urheber"]}, {n.get("lizenz", "")}'.strip(", "),
                  "copyrightNotice": f'{n["urheber"]} / Wikimedia Commons', "acquireLicensePage": DOMAIN + "/bildnachweise/"})
        if n.get("lizenz_url", "").startswith("http"):
            o["license"] = n["lizenz_url"]
    return o



def quellen_block(rumpf):
    """Trennt „## Quellen“ ab und baut daraus einen kompakten Kasten: je Herausgeber eine Zeile,
    das Abrufdatum nur einmal (Aaron, 09.10.2026: Quellen kompakter und schöner)."""
    m = re.search(r"\n## Quellen\n(.*?)(?=\n## |\Z)", rumpf, re.S)
    if not m:
        return rumpf, ""
    gruppen, daten = {}, set()
    for z in re.finditer(r"^- \[([^\]]+)\]\(((?:[^()\s]|\([^()\s]*\))+)\)(?:,\s*abgerufen\s*([\d.]+))?", m.group(1), re.M):
        name, url, datum = z.groups()
        wer, _, was = name.partition(", ")
        gruppen.setdefault(wer, []).append((was or wer, url))
        if datum:
            daten.add(datum)
    if not gruppen:
        return rumpf, ""
    stand = f'<span class="q-stand">abgerufen am {max(daten, key=lambda d: d.split(".")[::-1])}</span>' if daten else ""
    zeilen = "".join(f'<li><b>{html.escape(w)}</b> ' + " · ".join(f'<a href="{html.escape(u)}" rel="noopener">{html.escape(x)}</a>' for x, u in l) + "</li>"
                     for w, l in gruppen.items())
    kasten = f'<details class="quellen" id="quellen"><summary>Quellen {stand}</summary><ul>{zeilen}</ul></details>'
    return rumpf[:m.start()] + rumpf[m.end():], kasten

def seite(meta, inhalt_html, faq, toc, alle):
    slug = meta["slug"]
    url = DOMAIN + ("/" if slug == "index" else f"/{slug}/")
    tiefe = "" if slug == "index" else ("/" if slug == "404" else "../")
    stand = meta.get("stand", date.today().isoformat())
    bild = meta.get("bild")
    art_seite = meta.get("art", "artikel")
    schema = [{"@context": "https://schema.org", "@type": "Organization", "@id": DOMAIN + "/#org",
               "name": NAME, "url": DOMAIN + "/", "logo": DOMAIN + "/icon-512.png", "email": "kontakt@kasselkenner.de",
               "description": "Ratgeber für Besucher in Kassel: Bergpark, Wasserspiele, documenta und Ausflüge, mit Quellen und Prüfdatum.",
               "areaServed": {"@type": "City", "name": "Kassel"}, "founder": {"@id": AUTOR_ID},
               "parentOrganization": {"@type": "Organization", "name": "Wohnen am Bergpark UG (haftungsbeschränkt)",
                                      "url": "https://wohnenambergpark.de/"}}]
    if slug == "index":
        schema.append({"@context": "https://schema.org", "@type": "WebSite", "name": NAME, "url": DOMAIN + "/",
                       "inLanguage": "de", "publisher": {"@id": DOMAIN + "/#org"}})
    elif art_seite == "artikel":
        art = {"@context": "https://schema.org", "@type": "Article", "headline": meta["titel"],
               "description": meta.get("beschreibung", ""), "inLanguage": "de", "url": url,
               "datePublished": meta.get("veroeffentlicht", stand), "dateModified": stand,
               "author": AUTOR, "publisher": {"@id": DOMAIN + "/#org"}}
        if bild:
            art["image"] = bild_objekt(bild)
        if slug in ORTE:
            name, wiki = ORTE[slug]
            art["about"] = {"@type": "TouristAttraction", "name": name, "sameAs": wiki,
                            "address": {"@type": "PostalAddress", "addressLocality": "Kassel", "addressRegion": "Hessen", "addressCountry": "DE"}}
        schema.append(art)
        if slug in EVENTS:
            name, von, bis, ort, frei, wiki = EVENTS[slug]
            ev = {"@context": "https://schema.org", "@type": "Event", "name": name, "startDate": von, "endDate": bis,
                  "eventStatus": "https://schema.org/EventScheduled", "eventAttendanceMode": "https://schema.org/OfflineEventAttendanceMode",
                  "location": {"@type": "Place", "name": ort, "address": {"@type": "PostalAddress", "addressLocality": "Kassel", "addressCountry": "DE"}},
                  "isAccessibleForFree": frei, "url": url, "description": meta.get("beschreibung", "")}
            if wiki:
                ev["sameAs"] = wiki
            if slug in EVENT_PREIS:
                ev["offers"] = {"@type": "Offer", "price": EVENT_PREIS[slug], "priceCurrency": "EUR",
                                "url": EVENT_PREIS_URL[slug]}
            if slug in VERANSTALTER:
                ev["organizer"] = {"@type": "Organization", "name": VERANSTALTER[slug][0], "url": VERANSTALTER[slug][1]}
            if bild:
                ev["image"] = f"{DOMAIN}/bilder/{bild}"
            schema.append(ev)
        schema.append({"@context": "https://schema.org", "@type": "BreadcrumbList", "itemListElement": [
            {"@type": "ListItem", "position": 1, "name": NAME, "item": DOMAIN + "/"},
            {"@type": "ListItem", "position": 2, "name": meta.get("kurz", meta["titel"]), "item": url}]})
    if slug == "ueber-uns":
        person = dict(AUTOR, **{"@context": "https://schema.org"})
        schema.append({"@context": "https://schema.org", "@type": "AboutPage", "url": url, "name": meta["titel"],
                       "mainEntity": {"@id": DOMAIN + "/#org"}, "author": {"@id": AUTOR_ID}})
        schema.append(person)
    if art_seite != "artikel" and slug not in ("index", "404"):
        schema.append({"@context": "https://schema.org", "@type": "BreadcrumbList", "itemListElement": [
            {"@type": "ListItem", "position": 1, "name": NAME, "item": DOMAIN + "/"},
            {"@type": "ListItem", "position": 2, "name": meta.get("kurz", meta["titel"].split(" | ")[0]), "item": url}]})
    if faq:
        schema.append({"@context": "https://schema.org", "@type": "FAQPage", "mainEntity": [
            {"@type": "Question", "name": f, "acceptedAnswer": {"@type": "Answer", "text": a}} for f, a in faq]})
    kopf, fuss = kopf_und_fuss(slug, tiefe, alle)

    # H1 und ersten Absatz herauslösen
    h1 = re.search(r"<h1>(.*?)</h1>", inhalt_html, re.S)
    h1_text = h1.group(1) if h1 else html.escape(meta["titel"])
    rest = inhalt_html[h1.end():] if h1 else inhalt_html
    if slug == "ueber-uns":
        rest = rest.replace('<h2 id="wer-hier-schreibt">Wer hier schreibt</h2>',
                            '<h2 id="wer-hier-schreibt">Wer hier schreibt</h2><figure class="polaroid portraet"><img src="../aaron-400.webp" '
                            'alt="Aaron Schiele, Gastgeber von Wohnen am Bergpark" width="480" height="360" loading="lazy"><figcaption>Aaron</figcaption></figure>', 1)
    erster = re.match(r"\s*<p>(.*?)</p>", rest, re.S)
    lede = erster.group(1) if erster else ""
    if erster:
        rest = rest[erster.end():]

    if slug == "ueber-uns":
        rest += f'\n<p class="bevorzugt-text">Dir helfen unsere Seiten? Dann kannst du {BEVORZUGT}.</p>'
    if slug == "index":
        koerper = startseite(meta, h1_text, lede, rest, alle)
    elif art_seite != "artikel":
        koerper = f"""<section class="held ohne-bild schlicht"><div class="text"><div class="breite"><h1 class="gross" style="font-size:clamp(38px,6vw,64px)">{h1_text}</h1></div></div></section>
<main id="inhalt" class="breite" style="max-width:820px;padding-top:36px">{'<p>' + lede + '</p>' if lede else ''}{rest}</main>"""
    else:
        koerper = guide_seite(meta, h1_text, lede, rest, alle, tiefe, stand)
    ld = "\n".join(f'<script type="application/ld+json">{json.dumps(s, ensure_ascii=False)}</script>' for s in schema)
    teil_bild = bild or EIGEN_BILD
    b, h_ = BILDMASSE.get(teil_bild, (1200, 675))
    og_bild = (f'<meta property="og:image" content="{DOMAIN}/bilder/{teil_bild}">\n<meta property="og:image:width" content="{b}">\n'
               f'<meta property="og:image:height" content="{h_}">\n<meta property="og:image:alt" content="{html.escape(BILDNACHWEIS.get(teil_bild, {}).get("alt", ""))}">\n'
               f'<meta name="twitter:card" content="summary_large_image">')
    return f"""<!doctype html>
<html lang="de">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>{html.escape(meta["titel"])}</title>
<meta name="description" content="{html.escape(meta.get("beschreibung", ""))}">
{'' if slug == "404" else f'<link rel="canonical" href="{url}">'}
{'<meta name="robots" content="noindex">' if meta.get("robots") == "noindex" or slug == "404" else ""}
<meta property="og:type" content="{'article' if art_seite == 'artikel' else 'website'}">
<meta property="og:title" content="{html.escape(meta["titel"])}">
<meta property="og:description" content="{html.escape(meta.get("beschreibung", ""))}">
<meta property="og:url" content="{url}">
<meta property="og:locale" content="de_DE">
<meta property="og:site_name" content="{NAME}">
{og_bild}
<meta name="theme-color" content="#5B1E2D">
<link rel="icon" href="{tiefe}logo.svg" type="image/svg+xml">
<link rel="icon" href="{tiefe}favicon-48.png" type="image/png" sizes="48x48">
<link rel="apple-touch-icon" href="{tiefe}apple-touch-icon.png">
<link rel="preload" href="{tiefe}schriften/Archivo-normal-600_900.woff2" as="font" type="font/woff2" crossorigin>
<link rel="preload" href="{tiefe}schriften/InstrumentSans-normal-400.woff2" as="font" type="font/woff2" crossorigin>
<link rel="stylesheet" href="{tiefe}stil.css?v={STIL_VERSION}">
{ld}
</head>
<body{' class="guide"' if art_seite == "artikel" and slug != "index" else ""}>
{kopf}
{koerper}
{fuss}
</body>
</html>
"""


# Startseite „Heute in Kassel“ (Entwurf 16.12.2026): Orte mit Zeitregel in vorlage/heute.js; saison = nur zeigen, wenn es bald läuft
HEUTE = [("markt", "Weihnachtsmarkt", "weihnachtsmarkt-kassel", True), ("wasser", "Wasserspiele", "wasserspiele-kassel", True),
         ("therme", "Kurhessen-Therme", "kurhessen-therme", False), ("schloss", "Schloss Wilhelmshöhe", "schloss-wilhelmshoehe", False),
         ("grimm", "Grimmwelt", "grimmwelt-kassel", False), ("herkules", "Herkules, Aussichtsplattform", "herkules-kassel", True),
         ("burg", "Löwenburg", "loewenburg-kassel", False), ("planetarium", "Planetarium", "planetarium-kassel", False),
         ("natur", "Naturkundemuseum", "kassel-bei-regen", False), ("landes", "Hessisches Landesmuseum", "kassel-bei-regen", False),
         ("gewaechs", "Großes Gewächshaus", "kassel-im-winter", True)]
HEUTE_FEST = {"markt": "11 bis 20 Uhr", "wasser": "ab 14.30 Uhr", "therme": "täglich 9 bis 22 Uhr", "schloss": "Di bis So 10 bis 17 Uhr",
              "grimm": "Di bis So 10 bis 18 Uhr", "herkules": "Di bis So 10 bis 17 Uhr", "burg": "im Winter Fr bis So", "planetarium": "Do bis So 10 bis 17 Uhr",
              "natur": "Di bis So ab 10 Uhr", "landes": "Di bis So 10 bis 17 Uhr", "gewaechs": "Di bis So 10 bis 17 Uhr"}
# Titelbild je Jahreszeit: (von MMTT, bis MMTT, Bild), erster Treffer zum Bautag
START_BILD = [("1120", "1230", "maerchen-karussell-detail.jpg"), ("1231", "0331", "karlsaue-winter-schnee.jpg"),
              ("0401", "1003", "wasserspiele-kaskaden.jpg"), ("1004", "1119", "blick-vom-herkules.jpg")]
DEMNAECHST = [("2026-11-23", "2026-12-30", "23. Nov. bis 30. Dez.", "Weihnachtsmarkt", "weihnachtsmarkt-kassel"),
              ("2027-02-27", "2027-03-07", "27. Feb. bis 7. März", "Frühjahrs-Ausstellung", "termine-kassel-2027"),
              ("2027-05-01", "2027-10-03", "1. Mai bis 3. Okt.", "Wasserspiele im Bergpark", "wasserspiele-kassel"),
              ("2027-05-14", "2027-05-15", "14. und 15. Mai", "Beleuchtete Wasserspiele", "beleuchtete-wasserspiele"),
              ("2027-06-12", "2027-09-19", "12. Juni bis 19. Sept.", "documenta 16", "documenta-2027"),
              ("2027-06-18", "2027-07-17", "18. Juni bis 17. Juli", "Kulturzelt an der Fulda", "termine-kassel-2027"),
              ("2027-07-30", "2027-08-02", "30. Juli bis 2. Aug.", "Zissel", "zissel-kassel"),
              ("2027-09-24", "2027-09-26", "24. bis 26. Sept.", "Kassel Marathon", "termine-kassel-2027"),
              ("2027-11-04", "2027-11-13", "ab 4. Nov.", "Winterzauber", "winterzauber-kassel"),
              ("2027-11-22", "2027-12-30", "ab 22. Nov.", "Weihnachtsmarkt", "weihnachtsmarkt-kassel")]
TERMIN_BILD = {"Weihnachtsmarkt": "weihnachtsmarkt-karussell.jpg", "Frühjahrs-Ausstellung": "siebenbergen-vorfruehling.jpg", "Kulturzelt an der Fulda": "drahtbruecke-nacht.jpg", "Kassel Marathon": "auestadion-marathon.jpg", "Wasserspiele im Bergpark": "grosse-fontaene.jpg", "Beleuchtete Wasserspiele": "wasserspiele-beleuchtet.jpg",
               "documenta 16": "himmelsstuermer.jpg", "Zissel": "fulda-spitzhacke.jpg", "Winterzauber": "orangerie-nacht.jpg"}
GRUPPEN_BILD = {"Bergpark & Wasserspiele": "kaskaden-morgenlicht.jpg", "Feste & Jahreszeiten": "orangerie-nacht.jpg", "Mit Kindern & bei Regen": "haensel-und-gretel.jpg",
                "Stadt & Stadtteile": "vorderer-westen-goethestern.jpg", "Wandern & Natur": "hohes-gras-baumkronen.jpg", "Tagesausflüge ab Kassel": "tierpark-sababurg-wisent.jpg",
                "Anreise & Parken": "tram-wilhelmshoehe-park.jpg", "Übernachten & Wochenende": "wohnung-herkules.jpg", "Weitere Themen": "tierpark-sababurg-burgblick.jpg"}
# „Worauf hast du Lust?“: je Knopf vier Erlebnisse (Titel, Satz, Seite, Ort oder None, Bild, von, bis); das erste wird groß, gezeigt werden die ersten vier der Jahreszeit
J = ("0101", "1231")
WAHL = [
    ("Zu zweit", [
        ("Über der Stadt stehen", "Vom Herkules bis in die Innenstadt schauen.", "herkules-kassel", None, "herkules-abendrot.jpg", *J),
        ("Zwischen Lichtern bummeln", "Riesenrad, Glühwein, Lagerfeuer.", "weihnachtsmarkt-kassel", "markt", "riesenrad-daemmerung.jpg", "1120", "1230"),
        ("Am Wasser entlang schlendern", "Durch die Karlsaue, gleich neben der Innenstadt.", "orangerie-karlsaue", None, "karlsaue-abend.jpg", *J),
        ("Rembrandt treffen", "Alte Meister im Schloss.", "schloss-wilhelmshoehe", "schloss", "schloss-wilhelmshoehe-nacht.jpg", *J),
        ("Unter Palmen stehen", "Mitten im Winter, im Gewächshaus.", "kassel-im-winter", "gewaechs", "gewaechshaus-kamelien.jpg", "1101", "0331"),
        ("Einen Tempel finden", "Den Merkurtempel im Bergpark.", "bergpark-wilhelmshoehe", None, "merkurtempel.jpg", "0401", "1031")]),
    ("Mit Kindern", [
        ("Eine Ritterburg erobern", "Türme, Zinnen und ein Burghof, mitten im Wald.", "loewenburg-kassel", "burg", "loewenburg-sternenhimmel.jpg", "1101", "0331"),
        ("Eine Ritterburg erobern", "Türme, Zinnen und ein Burghof, mitten im Wald.", "loewenburg-kassel", "burg", "loewenburg-abendsonne.jpg", "0401", "1031"),
        ("Dem Wasser folgen", "Vom Herkules bergab, alle laufen mit.", "wasserspiele-kassel", "wasser", "kaskaden-besucher.jpg", "0420", "1003"),
        ("Lichter und Lagerfeuer", "Riesenrad und Märchenwald auf dem Weihnachtsmarkt.", "weihnachtsmarkt-kassel", "markt", "weihnachtsmarkt-lichtermeer.jpg", "1120", "1230"),
        ("Unter Sternen sitzen", "Bis zu 7.000 im Planetarium.", "planetarium-kassel", "planetarium", "orangerie-winter-laser.jpg", *J),
        ("In Märchen stöbern", "Anfassen und ausprobieren.", "grimmwelt-kassel", "grimm", "rotkaeppchen.jpg", *J),
        ("Alles für Familien", "Ziele, Preise und Zeiten.", "kassel-mit-kindern", None, "himmelsstuermer.jpg", *J)]),
    ("Bei Regen", [
        ("Unter Sternen sitzen", "In der Orangerie geht das Licht aus, und über dir stehen bis zu 7.000 Sterne.", "planetarium-kassel", "planetarium", "orangerie-nacht.jpg", *J),
        ("In warmes Wasser sinken", "31 Grad, drinnen und draußen.", "kurhessen-therme", "therme", "kurhessen-therme-aussen.jpg", *J),
        ("Rembrandt treffen", "Alte Meister im Schloss.", "schloss-wilhelmshoehe", "schloss", "gemaeldegalerie.jpg", *J),
        ("In Märchen stöbern", "Anfassen und ausprobieren.", "grimmwelt-kassel", "grimm", "haensel-und-gretel.jpg", *J)]),
    ("Raus ins Grüne", [
        ("Den Kopf frei laufen", "Alte Bäume, stille Wege, Welterbe: der Bergpark Wilhelmshöhe.", "bergpark-wilhelmshoehe", None, "sichelbachbecken-wintersonne.jpg", "1101", "0331"),
        ("Den Kopf frei laufen", "Alte Bäume, stille Wege, Welterbe: der Bergpark Wilhelmshöhe.", "bergpark-wilhelmshoehe", None, "kaskaden-morgenlicht.jpg", "0401", "1031"),
        ("Dem Wasser folgen", "Vom Herkules bergab, alle laufen mit.", "wasserspiele-kassel", "wasser", "fontaene-himmel.jpg", "0420", "1003"),
        ("Die ganze Stadt sehen", "Die schönsten Aussichten.", "aussichtspunkte-kassel", None, "herkules-achse-daemmerung.jpg", "1101", "0331"),
        ("Durch den Wald wandern", "Rundwege ab 2 Kilometern.", "habichtswald-wandern", None, "kassel-steig-markierung-herkules.jpg", *J),
        ("Durch die Karlsaue", "Ein weiter Park an der Fulda.", "orangerie-karlsaue", None, "karlsaue-winter-schnee.jpg", "1101", "0331"),
        ("Durch die Karlsaue", "Ein weiter Park an der Fulda.", "orangerie-karlsaue", None, "karlsaue-wasserachse.jpg", "0401", "1031"),
        ("Die ganze Stadt sehen", "Die schönsten Aussichten.", "aussichtspunkte-kassel", None, "blick-bergpark-stadtteile.jpg", "0401", "1031")]),
    ("Mit Hund", [
        ("Zusammen durch den Bergpark", "An der kurzen Leine darf er mit.", "bergpark-wilhelmshoehe", None, "herkules-abendhimmel-teich.jpg", *J),
        ("Wiesen und Wasser", "Die Karlsaue, an der kurzen Leine.", "orangerie-karlsaue", None, "karlsaue-spaziergang-hund.jpg", *J),
        ("Lange Runden im Wald", "2 bis 18 Kilometer.", "habichtswald-wandern", None, "hohes-gras-baumkronen.jpg", *J),
        ("Wo er mit darf", "In Bus und Tram fährt er kostenlos.", "kassel-mit-hund", None, "fulda-spitzhacke.jpg", *J)]),
    ("Ganzes Wochenende", [
        ("Zwei Tage, ein Plan", "Samstag die Innenstadt, Sonntag der Bergpark.", "kassel-wochenende", None, "laserscape-karlsaue.jpg", *J),
        ("Das Beste zuerst", "Was du gesehen haben solltest.", "kassel-sehenswuerdigkeiten", None, "loewenburg-abendsonne.jpg", "1101", "0331"),
        ("Das Beste zuerst", "Was du gesehen haben solltest.", "kassel-sehenswuerdigkeiten", None, "herkules-oktogon.jpg", "0401", "1031"),
        ("Das alte Kassel finden", "Türme, Gassen, Markthalle.", "kassel-altstadt", None, "martinskirche-kassel.jpg", *J),
        ("Gut schlafen", "Welcher Stadtteil zu dir passt.", "uebernachten-kassel", None, "wohnung-loewenburg.jpg", *J)]),
]
# Tagesplan: (Überschrift, Satz, [(Zeit, Titel, Satz, Seite, Bild, bis oder None)])
TAG_WINTER = ("Ein Wintertag in Kassel", "Geht dienstags bis sonntags. Über Weihnachten und den Jahreswechsel gelten andere Zeiten.",
              [("10 Uhr", "Raus in den Winterpark", "Eine Runde durch den Bergpark, dann zu Rembrandt ins Schloss.", "schloss-wilhelmshoehe", "sichelbachbecken-wintersonne.jpg", None),
               ("13 Uhr", "Kamelien im Gewächshaus", "Orchideen und Palmen im Warmen. Das Tagesticket vom Schloss gilt mit.", "kassel-im-winter", "gewaechshaus-kamelien.jpg", None),
               ("14.30 Uhr", "Ab ins warme Wasser", "Die Kurhessen-Therme liegt am Rand des Parks.", "kurhessen-therme", "kurhessen-therme-aussen.jpg", None),
               ("18 Uhr", "Lichter in der Innenstadt", "Auf dem Königsplatz seilt sich der Weihnachtsmann vom City Point ab.", "weihnachtsmarkt-kassel", "weihnachtsmarkt-kassel.jpg", "2026-12-23")])
TAG_WASSER = ("Ein Wasserspieltag im Bergpark", "Mittwochs, sonntags und feiertags vom 1. Mai bis 3. Oktober.",
              [("10 Uhr", "Schloss Wilhelmshöhe", "Alte Meister, bevor der Park voll wird.", "schloss-wilhelmshoehe", "schloss-wilhelmshoehe.jpg", None),
               ("14.30 Uhr", "Start am Herkules", "Das Wasser läuft los, du wanderst mit ihm bergab.", "wasserspiele-kassel", "wasserspiele-kaskaden.jpg", None),
               ("15.20 Uhr", "Teufelsbrücke", "Die dritte Station nach Kaskaden und Steinhöfer Wasserfall.", "wasserspiele-kassel", "teufelsbruecke.jpg", None),
               ("15.45 Uhr", "Große Fontäne", "Das Finale. Wer nah dran steht, wird nass.", "wasserspiele-kassel", "grosse-fontaene.jpg", None)])


def wasser_js():
    return json.dumps([f"2027-{m:02d}-{t:02d}" for m, tage in kalender.WASSERSPIELTAGE.items() for t in tage])


def zur_zeit(reihe, md):
    for r in reihe:
        if (r[0] <= md <= r[1]) if r[0] <= r[1] else (md >= r[0] or md <= r[1]):
            return r
    return reihe[0]


def gilt(von, bis, md):
    return von <= md <= bis if von <= bis else md >= von or md <= bis


def vorschau(datei):
    """Winzige Fassung des Fotos als Platzhalter, damit die Bühne beim Laden nicht schwarz ist."""
    r = subprocess.run(["cwebp", "-quiet", "-q", "30", "-resize", "24", "0", str(WURZEL / "bilder" / datei), "-o", "-"], capture_output=True)
    return "data:image/webp;base64," + base64.b64encode(r.stdout).decode() if r.returncode == 0 else ""


def knoepfe(alle, md):
    """„Worauf hast du Lust?“ mit Knöpfen: antippen, vier große Fotos mit passenden Erlebnissen."""
    def bild(i, gross):
        t, satz, s, ort, b, *_ = i
        st = Path(b).stem
        live = f'<span class="live" data-lust="{ort}" hidden></span>' if ort else ""
        return (f'<li class="idee m-{st}"><a href="{s}/"><img src="bilder/{st}.webp" srcset="bilder/{st}-600.webp 600w, bilder/{st}.webp 1200w{breit(b)}" '
                f'sizes="{("(max-width:760px) 100vw, 62vw", "(max-width:760px) 100vw, 50vw", "(max-width:760px) 50vw, 32vw")[min(gross, 2)]}" alt="{html.escape(BILDNACHWEIS.get(b, {}).get("alt", ""))}" '
                f'width="1200" height="800" loading="lazy" decoding="async" style="background-image:url({vorschau(b)})"><span class="txt">{live}<b>{html.escape(t)}</b><span class="dazu">{html.escape(satz)}</span></span></a></li>')
    k, f = [], []
    for n, (name, ideen) in enumerate(WAHL):
        da = [i for i in ideen if i[2] in alle and gilt(i[5], i[6], md)][:4]
        k.append(f'<button type="button" aria-pressed="{"true" if n == 0 else "false"}" aria-controls="wahl-{n}">{name}</button>')
        f.append(f'<div class="wahl-feld" id="wahl-{n}"><h3>{name}</h3><ul>{"".join(bild(i, j) for j, i in enumerate(da))}</ul></div>')
    return f'<section class="wahl"><div class="breite"><h2>Worauf hast du Lust?</h2><div class="wahl-knoepfe">{"".join(k)}</div></div>{"".join(f)}</section>'


def polaroid_link(s, alle, titel=None):
    m = alle[s]
    return f"""<li><a href="{s}/"><figure class="polaroid"><img src="bilder/{Path(m["bild"]).stem}-600.webp" alt="{html.escape(BILDNACHWEIS.get(m["bild"], {}).get("alt", ""))}" width="600" height="450" loading="lazy"><figcaption>{html.escape(titel or m.get("kurz", s))}</figcaption></figure></a></li>"""


@functools.lru_cache(None)
@functools.lru_cache(maxsize=None)
def breit(b, tiefe=""):
    """Zusätzliche 1800er Fassung für Fotos, die auf der Startseite groß stehen (nur wenn das Original das hergibt)."""
    if b not in {r[2] for r in START_BILD} | {i[4] for w in WAHL for i in w[1]} | {x[4] for g in (TAG_WINTER, TAG_WASSER) for x in g[2]} | set(TERMIN_BILD.values()) and not (tiefe and b in GROSS):  # mit Pfad davor: Guides
        return ""
    r = subprocess.run(["sips", "-g", "pixelWidth", str(BILDER / b)], capture_output=True, text=True).stdout
    return f", {tiefe}bilder/{Path(b).stem}-1800.webp 1800w" if int((re.findall(r"pixelWidth: (\d+)", r) or ["0"])[0]) >= 1700 else ""


def foto(b, sizes, alt=True):
    """Foto in zwei Größen; alt=False für reine Zierbilder neben gleichlautendem Text."""
    st = Path(b).stem
    return (f'<img src="bilder/{st}-600.webp" srcset="bilder/{st}-600.webp 600w, bilder/{st}.webp 1200w{breit(b)}" sizes="{sizes}" '
            f'alt="{html.escape(BILDNACHWEIS.get(b, {}).get("alt", "")) if alt else ""}" width="1200" height="800" loading="lazy" decoding="async">')


def eigen_gross():
    """Eigenwerbung auf der Startseite: großes Zimmerfoto, gekennzeichnet."""
    _, titel, satz, tipp, _, _, seite_, bild, unterschrift = empfehlung("index")
    href, rel = eigen_link("index", "", "kasten")
    return f"""<aside class="zuhause" aria-label="In eigener Sache"><figure>{foto(bild, "(max-width:760px) 100vw, 58vw")}<figcaption>{unterschrift}</figcaption></figure>
<div class="k"><p class="dach">In eigener Sache</p><h2>{titel}</h2><p>{satz}</p><p>{tipp}</p>
<a class="knopf" href="{href}"{rel}>{"Wohnung ansehen" if seite_ else "Wohnungen ansehen"}</a></div></aside>"""


def startseite(meta, h1_text, lede, rest, alle):
    heute = date.today()
    md = heute.strftime("%m%d")
    bild = zur_zeit(START_BILD, md)[2]
    zeilen = "".join(f'<li data-ort="{o}"{" data-saison" if sa else ""}><a href="{s}/"><span class="name">{html.escape(n).replace("kundemuseum", "kunde&shy;museum")}</span><span class="wann">{HEUTE_FEST[o]}</span></a></li>'
                     for o, n, s, sa in HEUTE if s in alle)
    tag_titel, tag_satz, stationen = TAG_WINTER if md >= "1101" or md <= "0331" else TAG_WASSER
    stationen_html = "".join(f"""<li class="t-{Path(b).stem}"{f' data-bis="{bis}"' if bis else ""}><a href="{s}/">{foto(b, "(max-width:760px) 100vw, 60vw")}<span class="txt"><span class="zeit">{z}</span><b>{html.escape(t)}</b><span class="dazu">{html.escape(satz)}</span></span></a></li>"""
                             for z, t, satz, s, b, bis in stationen if s in alle and (bis is None or bis >= heute.isoformat()))
    termine = [x for x in DEMNAECHST if x[4] in alle and x[1] >= heute.isoformat()]
    kommt = "".join(f'<li data-von="{von}" data-bis="{bis}"{f""" data-foto="{Path(TERMIN_BILD[t]).stem}" """ if t in TERMIN_BILD else ""}><a href="{s}/"><span class="datum">{html.escape(d)}</span><b>{html.escape(t)}</b><span class="noch"></span></a></li>'
                    for von, bis, d, t, s in termine)
    termin_fotos = "".join(foto(b, "(max-width:760px) 100vw, 42vw", alt=False).replace("<img ", f'<img data-foto="{Path(b).stem}"{" class=an" if i == 0 else ""} ')
                           for i, b in enumerate(dict.fromkeys(TERMIN_BILD[x[3]] for x in termine[:8] if x[3] in TERMIN_BILD)))
    artikel = [s for s, m in alle.items() if m.get("art", "artikel") == "artikel" and s != "index"]
    gruppen, drin = [], set()
    for t, l in MENUE_GRUPPEN:
        kopf = {"Bergpark & Wasserspiele": ["bergpark-wilhelmshoehe", "wasserspiele-kassel"], "Anreise & Parken": ["parken-bergpark-wilhelmshoehe"],
                "Übernachten & Wochenende": ["uebernachten-kassel"], "Feste & Jahreszeiten": ["documenta-2027", "documenta-kunstwerke-kassel", "documenta-gruppe"]}.get(t, [])
        gruppen.append((t, [s for s in kopf + l if s in artikel]))
        drin |= set(gruppen[-1][1])
    rest_s = [s for s in artikel if s not in drin | NUR_UEBERSICHT]
    if rest_s:
        gruppen.append(("Weitere Themen", rest_s))
    register = "".join(f'<details{" class=lang" if len(l) > 9 else ""}><summary>{foto(GRUPPEN_BILD.get(t, "blick-vom-herkules.jpg"), "(max-width:760px) 100vw, 25vw", alt=False)}<h3>{html.escape(t)}</h3></summary><ul>{"".join(f"<li><a href=\"{s}/\">{html.escape(alle[s].get("kurz", s))}</a></li>" for s in l)}</ul></details>' for t, l in gruppen if l)
    wasser = wasser_js()
    skript = (WURZEL / "vorlage" / "heute.js").read_text() + (WURZEL / "vorlage" / "lust.js").read_text()
    return f"""<main id="inhalt">
<section class="start-kopf">{titelbild_tag(bild, "", ' fetchpriority="high"')}
<div class="breite"><div class="start-titel"><h1>{h1_text}</h1><p>{lede}</p></div>
<div class="heute"><h2>Jetzt in Kassel</h2><p class="heute-tag">Übliche Öffnungszeiten</p><ul>{zeilen}</ul>
<button class="heute-mehr" type="button" aria-expanded="false">Alle Ziele anzeigen</button></div></div></section>
{knoepfe(alle, md)}
<section class="tagesplan"><div class="breite"><h2>{html.escape(tag_titel)}</h2><p>{html.escape(tag_satz)}</p></div><ol>{stationen_html}</ol></section>
<section class="demnaechst"><div class="breite"><div class="liste"><h2>Das kommt in Kassel</h2><ol>{kommt}</ol><p><a class="knopf" href="termine-kassel-2027/">Termine 2027 ansehen</a><span>Auch als Kalender fürs Handy.</span></p></div><div class="fotos">{termin_fotos}</div></div></section>
<section class="breite zuhause-platz">{eigen_gross()}</section>
<section class="breite register"><h2>Alle Ratgeber</h2><div>{register}</div></section>
</main>
<script>window.KK_WASSER={wasser};{skript}</script>"""


BILDNACHWEIS = {}
BILDMASSE = {}


def nachweise_lesen():
    datei = BILDER / "nachweise.md"
    if not datei.exists():
        return
    for z in datei.read_text().splitlines():
        if z.startswith("|") and not z.startswith("|---") and "Datei" not in z:
            c = [x.strip() for x in z.strip("|").split("|")]
            if len(c) >= 7:
                BILDNACHWEIS[c[0]] = {"motiv": c[1], "urheber": c[2], "lizenz": c[3],
                                      "lizenz_url": c[4], "seite": c[5], "alt": c[6]}


def bilder_kopieren(benutzt):
    """Je Bild eine WebP-Fassung (Seite) und eine kleine JPEG-Fassung (Vorschaubild für Teilen)."""
    ziel = AUS / "bilder"
    ziel.mkdir(parents=True, exist_ok=True)
    for name in benutzt:
        q = BILDER / name
        if not q.exists():
            print("FEHLT Bild:", name, file=sys.stderr)
            continue
        # WebP in zwei Breiten: 1200 für große Bildschirme, 600 für Handy und Polaroids (SEO-Prüfung 09.10.2026)
        # Zielgröße statt fester Qualität: 1200er höchstens ca. 110 KB, 600er ca. 40 KB
        for breite, endung, ziel_kb in ((1200, "", 110), (600, "-600", 40)) + (((1800, "-1800", 230),) if breit(name) or breit(name, "../") else ()):
            webp = ziel / (Path(name).stem + endung + ".webp")
            if not webp.exists() or webp.stat().st_mtime < q.stat().st_mtime:
                subprocess.run(["cwebp", "-quiet", "-size", str(ziel_kb * 1000), "-pass", "6", "-m", "6", "-resize", str(breite), "0",
                                str(q), "-o", str(webp)], capture_output=True)
        jpg = ziel / name
        if not jpg.exists() or jpg.stat().st_mtime < q.stat().st_mtime:
            subprocess.run(["sips", "-Z", "1200", "-s", "format", "jpeg", "-s", "formatOptions", "low", str(q),
                            "--out", str(jpg)], capture_output=True)
        if jpg.exists():
            r = subprocess.run(["sips", "-g", "pixelWidth", "-g", "pixelHeight", str(jpg)], capture_output=True, text=True).stdout
            w, h = re.findall(r"pixel(?:Width|Height): (\d+)", r)[:2] or ("1200", "675")
            BILDMASSE[name] = (int(w), int(h))


def md_url(url):
    """Klammern kodieren, sonst bricht der Markdown-Link (Wikimedia-Dateinamen)."""
    return url.replace("(", "%28").replace(")", "%29")


# Fassung des Stylesheets im Link, damit Browser nach einer Änderung nicht die alte Fassung zeigen (15.10.2026)
import hashlib
STIL_VERSION = hashlib.sha1(((WURZEL / "vorlage" / "schriften.css").read_text() + (WURZEL / "vorlage" / "stil.css").read_text()).encode()).hexdigest()[:8]


def main():
    nachweise_lesen()
    seiten = {}
    for f in sorted(INHALT.glob("*.md")):
        meta, rumpf = kopf_lesen(f.read_text())
        meta.setdefault("slug", f.stem)
        seiten[meta["slug"]] = (meta, rumpf)
    if AUS.exists():
        for p in AUS.iterdir():
            if p.name != "bilder":
                shutil.rmtree(p) if p.is_dir() else p.unlink()
    AUS.mkdir(exist_ok=True)
    if BILDNACHWEIS:
        zeilen = ["| Bild | Urheber | Lizenz | Quelle |", "|---|---|---|---|"]
        for datei, n in sorted(BILDNACHWEIS.items()):
            if n["lizenz"].startswith("eigen"):  # eigene Wohnungsfotos: kein Commons-Link (16.11.2026)
                zeilen.append(f"| {n['motiv']} | Wohnen am Bergpark | eigenes Foto | Wohnen am Bergpark, eigenes Foto |")
            else:
                zeilen.append(f"| {n['motiv']} | {n['urheber']} | [{n['lizenz']}]({md_url(n['lizenz_url'])}) | [Wikimedia Commons]({md_url(n['seite'])}) |")
        rumpf = ("# Bildnachweise\n\nDie Fotos auf Kasselkenner stehen unter freien Lizenzen. Danke an alle Fotografinnen und Fotografen. "
                 "Für die Seite haben wir die Fotos zugeschnitten, verkleinert und in ein anderes Dateiformat umgewandelt.\n\n"
                 + "\n".join(zeilen) + "\n")
        seiten["bildnachweise"] = ({"titel": "Bildnachweise | Kasselkenner", "beschreibung": "Urheber, Lizenzen und Quellen aller Fotos auf kasselkenner.de. Die Fotos sind zugeschnitten, verkleinert und umgewandelt.",
                                    "slug": "bildnachweise", "art": "rechtliches", "eigenwerbung": "nein", "sitemap": "nein"}, rumpf)
    alle = {s: m for s, (m, _) in seiten.items()}
    benutzt = {m["bild"] for m in alle.values() if m.get("bild")} | {EIGEN_BILD} | {r[2] for r in START_BILD} | {i[4] for w in WAHL for i in w[1]} | set(TERMIN_BILD.values()) | set(GRUPPEN_BILD.values()) | {st[4] for tg in (TAG_WINTER, TAG_WASSER) for st in tg[2]} | {w[1] for w in WOHNUNG.values()} | {u[0] for u in UEBERSICHT_FOTO.values()} | \
        {b for _, r in seiten.values() for b in re.findall(r"^!\[[^\]]*\]\(([^)\s]+)\)", r, re.M)}
    for m_, r_ in seiten.values():
        GROSS.update(block_bilder(r_))
        if m_.get("bild") and m_.get("art", "artikel") == "artikel":
            GROSS.add(m_["bild"])
    GROSS.update(KASTEN_FOTO.values())
    benutzt |= GROSS
    bilder_kopieren(benutzt)  # vorab, damit Bildmaße für og:image und JSON-LD bekannt sind
    for slug, (meta, rumpf) in seiten.items():
        rumpf = zaehler_zeilen(rumpf)
        rumpf, quellen = quellen_block(rumpf)
        h, faq, toc = markdown(rumpf)
        if slug in kalender.KASTEN:
            k = kalender.kasten(slug, "../")
            h = h.replace('<h2 id="haeufige-fragen"', k + '\n<h2 id="haeufige-fragen"', 1) if 'id="haeufige-fragen"' in h else h + "\n" + k
        if quellen:
            h += "\n" + quellen
            toc.append(("quellen", "Quellen"))
        if meta.get("bild"):
            benutzt.add(meta["bild"])
        ziel = AUS / "index.html" if slug == "index" else (AUS / "404.html" if slug == "404" else AUS / slug / "index.html")
        ziel.parent.mkdir(parents=True, exist_ok=True)
        # Verweis auf eine noch nicht freigegebene Seite wird zu Text statt zu einem toten Link (16.12.2026)
        h = re.sub(r'<a href="/([a-z0-9-]+)/">(.*?)</a>', lambda m: m.group(0) if m.group(1) in seiten else m.group(2), h)
        text = seite(meta, h, faq, toc, alle)
        if 'class="eigen"' in text:
            text = text.replace("</body>", EIGEN_JS + "\n</body>", 1)
        if 'class="lesefortschritt"' in text:
            text = text.replace("</body>", FORTSCHRITT_JS + "\n</body>", 1)
        if 'class="menue"' in text:
            text = text.replace("</body>", MENUE_JS + "\n</body>", 1)
        if "data-jetzt=" in text:
            text = text.replace("</body>", f"<script>window.KK_WASSER={wasser_js()};{(WURZEL / 'vorlage' / 'heute.js').read_text()}</script>\n</body>", 1)
        if "g-spiel" in text or "g-titel doppel" in text:
            for art, zeile in (("css", '<link rel="stylesheet" href="../spiele.css?v={}">\n</head>'), ("js", '<script src="../spiele.js?v={}" defer></script>\n</head>')):
                inhalt_ = (WURZEL / "vorlage" / f"spiele.{art}").read_text()
                (AUS / f"spiele.{art}").write_text(inhalt_)
                text = text.replace("</head>", zeile.format(hashlib.md5(inhalt_.encode()).hexdigest()[:8]), 1)
        if 'class="guide"' in text:
            text = text.replace("</body>", f"<script>{(WURZEL / 'vorlage' / 'guides.js').read_text()}</script>\n</body>", 1)
        if 'class="strecke"' in text:
            text = text.replace("</body>", STRECKE_JS + "\n</body>", 1)
        if ZAEHLER and slug != "404":
            text = text.replace("</body>", ZAEHLER_JS + "\n</body>", 1)
        ziel.write_text(text)
    shutil.rmtree(AUS / "404", ignore_errors=True)
    for pfad, ziel in ZAEHLSEITEN.items():  # Zählseiten für Klicks auf Kasten und Einzeiler
        (AUS / pfad).mkdir(parents=True, exist_ok=True)
        (AUS / pfad / "index.html").write_text(zaehlseite(pfad, ziel))
    for f in ("logo.svg", "favicon-48.png", "apple-touch-icon.png", "icon-512.png", "aaron-160.webp", "aaron-400.webp", "aaron.jpg"):
        shutil.copy(WURZEL / "vorlage" / f, AUS / f)
    png = (WURZEL / "vorlage" / "favicon-48.png").read_bytes()
    (AUS / "favicon.ico").write_bytes(b"\0\0\1\0\1\0" + bytes([48, 48, 0, 0, 1, 0, 32, 0]) + len(png).to_bytes(4, "little")
                                      + (22).to_bytes(4, "little") + png)
    (AUS / f"{INDEXNOW}.txt").write_text(INDEXNOW)
    (AUS / "stil.css").write_text((WURZEL / "vorlage" / "schriften.css").read_text() + (WURZEL / "vorlage" / "stil.css").read_text())
    shutil.copytree(WURZEL / "vorlage" / "schriften", AUS / "schriften", dirs_exist_ok=True)
    kalender.schreiben(AUS)
    heute = date.today().isoformat()
    karte = ['<?xml version="1.0" encoding="UTF-8"?>',
             '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">']
    for slug, (meta, _) in seiten.items():
        if meta.get("sitemap", "ja") == "nein" or meta.get("robots") == "noindex":
            continue
        loc = DOMAIN + ("/" if slug == "index" else f"/{slug}/")
        karte.append(f"<url><loc>{loc}</loc><lastmod>{meta.get('stand', heute)}</lastmod></url>")
    karte.append("</urlset>")
    (AUS / "sitemap.xml").write_text("\n".join(karte))
    # KI- und Suchcrawler ausdrücklich willkommen (GEO)
    bots = ["Googlebot", "Bingbot", "GPTBot", "OAI-SearchBot", "ChatGPT-User", "PerplexityBot", "ClaudeBot", "Claude-SearchBot", "Google-Extended", "Applebot"]
    (AUS / "robots.txt").write_text("".join(f"User-agent: {b}\n" for b in bots) + "Allow: /\nDisallow: /zu/\n\nUser-agent: *\nAllow: /\nDisallow: /zu/\n\n"
                                    f"Sitemap: {DOMAIN}/sitemap.xml\n")
    stand_max = max(m.get("stand", heute) for m in alle.values())
    llms = [f"# {NAME}", "", f"> {UNTERZEILE}. Praktische, geprüfte Antworten für Besucher in Kassel; "
            "jede Angabe mit Quelle und Prüfdatum. Betrieben von den Gastgebern von Wohnen am Bergpark (Kassel-Bad Wilhelmshöhe).", "",
            f"Stand: {stand_max}", "", "## Seiten", "", f"- [Startseite]({DOMAIN}/): Überblick über alle Ratgeber"]
    for slug, (meta, _) in seiten.items():
        if meta.get("art", "artikel") == "artikel":
            llms.append(f"- [{meta['titel']}]({DOMAIN}/{slug}/): {meta.get('beschreibung', '')}")
    llms += ["", "## Kernfakten (je Seite, mit Prüfdatum)", ""]
    for slug, (meta, _) in seiten.items():
        paare = blick_lesen(meta.get("blick"))
        if meta.get("art", "artikel") == "artikel" and paare:
            llms.append(f"- {meta.get('kurz', slug)} (geprüft {meta.get('stand', heute)}): " + "; ".join(f"{k}: {v.replace(' ~ ', ', ')}" for k, v in paare))
    llms += ["", "## Über", "", f"- [Über uns]({DOMAIN}/ueber-uns/): wer schreibt und wie geprüft wird (Autor: Aaron Schiele)",
             f"- [Impressum]({DOMAIN}/impressum/): Anbieter und Kontakt, kontakt@kasselkenner.de",
             # gegen Verwechslung mit Namensvettern, die KI-Antworten am 15.10.2026 vermischten
             "- [Betreiber: Wohnen am Bergpark UG](https://wohnenambergpark.de/): zehn Ferienwohnungen in Kassel (Lindenstraße 9 und Brabanter Straße 35 "
             "in Bad Wilhelmshöhe, eine Wohnung in Kirchditmold); einzige Website https://wohnenambergpark.de/. "
             "Ähnlich heißende Ferienwohnungen in Bad Wilhelmshöhe sind andere Betriebe."]
    (AUS / "llms.txt").write_text("\n".join(llms) + "\n")
    (AUS / "CNAME").write_text("kasselkenner.de")
    (AUS / ".nojekyll").write_text("")
    print(f"gebaut: {len(seiten)} Seiten, {len(benutzt)} Bilder → {AUS}")


if __name__ == "__main__":
    main()
