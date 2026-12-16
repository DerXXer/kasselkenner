"""Interaktive Bausteine der Guides (Aaron, 16.12.2026: jeder Guide bekommt ein eigenes Konzept, das zu seinem Thema passt).

Aufruf im Text: „:::art Titel | weitere Angaben“, dann Zeilen mit | getrennt, Ende „:::“. Welche Spalten eine Art braucht,
steht in der jeweiligen Funktion. Ohne Skript bleibt jeder Baustein als Liste oder Tabelle lesbar; vorlage/spiele.js macht
ihn bedienbar (Handy: Daumen und Wischen, Laptop: Maus und Tastatur), vorlage/stil.css gibt beiden eine eigene Form.
Bilder: „datei.jpg@35% 50%“ setzt den Ausschnitt, „=Wort“ macht statt eines Fotos eine Farbfläche."""
import html
import math
import re

B = None  # bauen.py, beim Laden dort gesetzt

FARBEN = ["wein", "gelb", "orange", "blau", "wald"]


def _t(x):
    return B.inline(x)


def _a(x):
    return html.escape(re.sub(r"\[([^\]]+)\]\([^)]+\)", r"\1", x).replace("**", ""), quote=True)


def _z(x):
    return x.strip().replace(".", "").replace(",", ".")


def _link(x):
    return f'<p class="ziel">{_t(x)}</p>' if x else ""


def _sp(zeile, n):
    return (zeile + [""] * n)[:n]


def _huelle(art, titel, inhalt, klasse="", hinweis="", daten=""):
    k = B.anker(titel)
    return (f'<section class="g-voll g-spiel s-{art}{" " + klasse if klasse else ""}" aria-labelledby="{k}"{daten}><div class="s-kopf"><h2 id="{k}">{_t(titel)}</h2>'
            f'{f"<p class=s-hinweis>{_t(hinweis)}</p>" if hinweis else ""}</div>{inhalt}</section>').replace("\n", " ")


def _grund(bild, nr=0, sizes="(max-width:899px) 100vw, 50vw"):
    """Foto oder Farbfläche mit großem Wort."""
    if bild.startswith("="):
        wort = bild[1:].strip()
        return f'<div class="s-flaeche {FARBEN[nr % 5]}"><b style="--g:{max(len(wort), 2)};--l:{B.laengstes(wort)}">{_t(wort)}</b></div>'
    return f'<div class="s-bild">{B.guide_foto(bild, "../", sizes)}</div>'


def _regler(name, von, bis, wert, schritt=1):
    return (f'<input class="s-regler" type="range" min="{von}" max="{bis}" step="{schritt}" value="{wert}" aria-label="{_a(name)}">')


# ---- Vergleich: zwei Fotos, dazwischen eine Kante zum Ziehen ----
def vergleich(kopf, block):
    """Titel | Wort links | Wort rechts; eine Zeile: Bild links | Bild rechts | Satz"""
    a, b, satz = _sp(block[0], 3)
    links, rechts = kopf[1], kopf[2]
    g = "(max-width:899px) 150vw, 100vw"
    return _huelle("vergleich", kopf[0],
                   f'<div class="v-buehne"><figure class="v-a">{B.guide_foto(a, "../", g)}<figcaption>{_t(links)}</figcaption></figure>'
                   f'<figure class="v-b">{B.guide_foto(b, "../", g)}<figcaption>{_t(rechts)}</figcaption></figure>'
                   f'<span class="v-griff" aria-hidden="true"></span>{_regler(f"Zwischen {links} und {rechts} wechseln", 0, 100, 50)}</div><p class="s-satz">{_t(satz)}</p>')


# ---- Quiz: Karten, nach rechts = stimmt, nach links = stimmt nicht ----
def quiz(kopf, block):
    """Titel; Zeilen: Behauptung | ja oder nein | Auflösung"""
    karten = "".join(f'<li class="{FARBEN[i % 5]}" data-r="{"1" if z[1].lower().startswith("ja") else "0"}"><p class="q-frage">{_t(z[0])}</p>'
                     f'<div class="q-loesung"><b>{"Stimmt" if z[1].lower().startswith("ja") else "Stimmt nicht"}</b><p>{_t(z[2])}</p></div></li>' for i, z in enumerate(block))
    return _huelle("quiz", kopf[0], f'<div class="q-tisch"><ol>{karten}</ol><div class="q-ende" hidden><b></b><p></p><button type="button">Noch einmal</button></div></div>'
                   '<div class="q-knoepfe" hidden><button type="button" data-w="0">Stimmt nicht</button><button type="button" data-w="1">Stimmt</button></div>'
                   '<p class="q-stand" aria-live="polite"></p>')


# ---- Finder: Kacheln mit Filtern; „sammeln Wort“ als dritte Angabe lässt Werke abhaken ----
def finder(kopf, block):
    """Titel | Filter, Filter | sammeln Gesehen; Zeilen: [Name](/link/) | Bild oder =Wort | Filter, Filter | Eckdaten | Satz"""
    filter_ = [f.strip() for f in kopf[1].split(",")]
    merk = kopf[2].removeprefix("sammeln ").strip() if len(kopf) > 2 else ""
    karten = ""
    for i, z in enumerate(block):
        name, bild, tags, eck, satz = _sp(z, 5)
        stumm = re.sub(r"\[([^\]]+)\]\([^)]+\)", r"\1", name)
        knopf = f'<label class="f-haken"><input type="checkbox" value="{B.anker(stumm)}"><span>{_t(merk)}</span></label>' if merk else ""
        karten += (f'<li data-f="{_a(",".join(t.strip() for t in tags.split(",")))}">{_grund(bild, i, "(max-width:899px) 40vw, 30vw") if bild else ""}'
                   f'<div class="f-txt"><h3>{_t(name)}</h3><p class="f-eck">{_t(eck)}</p>{f"<p>{_t(satz)}</p>" if satz else ""}{knopf}</div></li>')
    chips = "".join(f'<button type="button" aria-pressed="false">{_t(f)}</button>' for f in filter_)
    return _huelle("finder", kopf[0], f'<div class="f-leiste" hidden><div>{chips}</div><p class="f-zahl" aria-live="polite"></p></div><ul class="f-liste">{karten}</ul>',
                   "sammeln" if merk else ("ohne-bild" if not any(z[1:2] and z[1] for z in block) else ""), daten=f' data-n="{len(block)}"')


# ---- Preis: Personen zählen, günstigste Karten finden ----
def preis(kopf, block):
    """Titel | Hinweis; Zeilen: Wer | Preis | Startzahl, Pakete: =Familienkarte | 31 | Wer:2, Wer:99"""
    leute = [z for z in block if not z[0].startswith("=")]
    namen = [z[0] for z in leute]
    pakete = [[z[0][1:].strip(), z[1], {namen.index(p.split(":")[0].strip()): int(p.split(":")[1]) for p in z[2].split(",")}] for z in block if z[0].startswith("=")]
    zeilen = "".join(f'<li data-p="{_z(z[1])}"><span>{_t(z[0])}<small>{_t(z[1] + " Euro") if z[1] != "0" else "frei"}</small></span><div class="p-zahl" data-n="{_sp(z, 3)[2] or 0}">'
                     f'<button type="button" aria-label="{_a(z[0])} weniger" hidden>−</button><output aria-label="{_a(z[0])}" hidden></output><button type="button" aria-label="{_a(z[0])} mehr" hidden>+</button></div></li>' for z in leute)
    pk = "".join(f'<li data-p="{_z(p[1])}" data-d="{_a(",".join(f"{k}:{v}" for k, v in p[2].items()))}">{_t(p[0])}<small>{_t(p[1])} Euro</small></li>' for p in pakete)
    return _huelle("preis", kopf[0], f'<div class="p-kasse"><ul class="p-leute">{zeilen}</ul><div class="p-bon"><ul class="p-pakete">{pk}</ul><p class="p-summe" aria-live="polite" hidden></p><p class="p-weg" hidden></p></div></div>',
                   hinweis=kopf[1] if len(kopf) > 1 else "")


# ---- Tarif: Schalter und Regler, daraus ein Preis ----
def tarif(kopf, block):
    """Titel | Hinweis; erste Zeile: (leer) | Stufe | Stufe …; danach: „Wahl A + Wahl B“ | Preis | Preis …"""
    stufen = block[0][1:]
    gruppen = []
    for z in block[1:]:
        for i, w in enumerate(x.strip() for x in z[0].split("+")):
            if len(gruppen) <= i:
                gruppen.append([])
            if w not in gruppen[i]:
                gruppen[i].append(w)
    schalter = "".join(f'<div class="t-schalter" role="group">{"".join(f"<button type=button aria-pressed={chr(34)}{str(j == 0).lower()}{chr(34)}>{_t(w)}</button>" for j, w in enumerate(g))}</div>' for g in gruppen if len(g) > 1)
    tab = "".join(f'<tr data-k="{_a("+".join(x.strip() for x in z[0].split("+")))}"><td>{_t(z[0].replace(" + ", ", "))}</td>{"".join(f"<td>{_t(p)}</td>" for p in z[1:])}</tr>' for z in block[1:])
    return _huelle("tarif", kopf[0], f'<div class="t-werk" hidden><div class="t-preis" aria-live="polite"><b></b><span></span></div><div class="t-hand">{schalter}<div class="t-zug">{_regler(kopf[0], 0, len(stufen) - 1, min(1, len(stufen) - 1))}'
                   f'<div class="s-stufen{" viele" if len(stufen) > 4 else ""}" aria-hidden="true">{"".join(f"<i>{_t(s)}</i>" for s in stufen)}</div></div></div></div>'
                   f'<div class="tabelle breit s-ohne"><table><thead><tr><th></th>{"".join(f"<th>{_t(s)}</th>" for s in stufen)}</tr></thead><tbody>{tab}</tbody></table></div>', hinweis=kopf[1] if len(kopf) > 1 else "")


# ---- Dauer: Parkplätze ordnen sich nach Preis ----
def dauer(kopf, block):
    """Titel | Hinweis; erste Zeile: (leer) | Dauer | Dauer …; danach: Platz | Preis, - (geht nicht) oder ? (kein Preis bekannt) … | Satz"""
    stufen = block[0][1:]
    n = len(stufen)
    li = "".join(f'<li data-p="{_a(";".join("" if p == "-" else p if p == "?" else _z(p) for p in z[1:n + 1]))}"><div class="d-balken"><i></i></div><h3>{_t(z[0])}</h3><p>{_t(z[n + 1])}</p><b>{", ".join(f"{_t(s)} {_t(p)} Euro" for s, p in zip(stufen, z[1:n + 1]) if p not in "-?")}</b></li>' for z in block[1:])
    return _huelle("dauer", kopf[0], f'<div class="d-werk"><div class="s-steuer" hidden><output class="s-wert">{_t(stufen[0])}</output>{_regler(kopf[0], 0, n - 1, 1)}</div><ol data-s="{_a(";".join(stufen))}">{li}</ol></div>', hinweis=kopf[1] if len(kopf) > 1 else "")


# ---- Offen: Datum, Monat oder Alter verschieben und sehen, was geht ----
def offen(kopf, block):
    """Titel | von | bis | Start | Einheit (Tag, Monat, Jahre); Zeilen: Name | von..bis, von..bis | Satz. Daten als 2027-04-01."""
    tit, von, bis, start, art = _sp(kopf, 5)
    art = art or "Tag"

    def zahl(x):
        if "-" in x:
            from datetime import date
            return date.fromisoformat(x).toordinal()
        return float(x)
    a, b = zahl(von), zahl(bis)
    spanne = (b - a) if art != "Monat" else (b - a + 1)
    li = ""
    for z in block:
        ber = [[zahl(t) for t in (r.strip().split("..") * 2)[:2]] for r in z[1].split(",")]
        balken = ""
        for p, q in ber:
            q2 = q + (1 if art == "Monat" else 0)
            l_, r_ = max(0, (p - a) / spanne), min(1, (q2 - a) / spanne)
            balken += f'<i style="left:{l_ * 100:.2f}%;width:{max(0.9, (r_ - l_) * 100):.2f}%"></i>'
        li += (f'<li data-b="{";".join(f"{p:g},{q:g}" for p, q in ber)}"><h3>{_t(z[0])}</h3><div class="o-bahn" aria-hidden="true">{balken}</div><p>{_t(_sp(z, 3)[2])}</p></li>')
    return _huelle("offen", tit, f'<div class="o-werk"><div class="s-steuer" hidden><output class="s-wert"></output>{_regler(tit, f"{a:g}", f"{b:g}", f"{zahl(start):g}")}<p class="o-zahl" aria-live="polite"></p></div><ul>{li}</ul></div>',
                   "je-" + art.lower() if art == "Monat" else art.lower(), daten=f' data-art="{art}"')


# ---- Woche: Tag und Uhrzeit, was ist offen ----
TAGE = ["Mo", "Di", "Mi", "Do", "Fr", "Sa", "So"]


def woche(kopf, block):
    """Titel | Startstunde; Zeilen: Name | Mo-Do 6-24, Fr-Sa 6-25 oder immer | Zahl | Satz. Stunden über 24 laufen in den nächsten Tag."""
    li = ""
    for z in block:
        plan = [[] for _ in TAGE]
        for teil in z[1].split(","):
            if teil.strip() == "immer":
                plan = [[(0, 24)] for _ in TAGE]
                break
            tage, zeit = teil.split()
            d1, _, d2 = tage.partition("-")
            s1, s2 = (float(x.replace(":15", ".25").replace(":30", ".5")) for x in zeit.split("-"))
            for d in range(TAGE.index(d1), TAGE.index(d2 or d1) + 1):
                plan[d].append((s1, min(s2, 24)))
                if s2 > 24:
                    plan[(d + 1) % 7].append((0, s2 - 24))
        li += (f'<li data-w="{"|".join(";".join(f"{p:g},{q:g}" for p, q in t) for t in plan)}" data-n="{z[2]}"><h3>{_t(z[0])}</h3><b class="w-n">{_t(z[2])} Plätze</b><p>{_t(_sp(z, 4)[3])}</p></li>')
    return _huelle("woche", kopf[0], '<div class="o-werk"><div class="s-steuer" hidden><output class="s-wert"></output><div class="w-tage" role="group" aria-label="Wochentag">' +
                   "".join(f'<button type="button" aria-pressed="false">{t}</button>' for t in TAGE) + f'</div>{_regler("Uhrzeit", 0, 23.5, kopf[1] if len(kopf) > 1 else 10, 0.5)}<p class="o-zahl" aria-live="polite"></p></div><ul>{li}</ul></div>')


# ---- Ring: Etappen rund um die Stadt, links beginnt der Westen ----
def ring(kopf, block):
    """Titel | Wort in der Mitte; Zeilen: Von | Nach | km | Gehzeit | Hin | Zurück | Satz"""
    km = [float(_z(z[2])) for z in block]
    ges, w, boegen, li = sum(km), math.pi, "", ""
    for i, (z, k) in enumerate(zip(block, km)):
        anteil = k / ges * 2 * math.pi
        a, b = w + .02, w + anteil - .02
        m = (a + b) / 2
        p = [f"{50 + 41 * math.cos(x):.2f} {50 + 41 * math.sin(x):.2f}" for x in (a, b)]
        boegen += (f'<g data-i="{i}"><path d="M{p[0]}A41 41 0 0 1 {p[1]}"/><path class="r-hit" d="M{p[0]}A41 41 0 0 1 {p[1]}"/>'
                   f'<text x="{50 + 31.5 * math.cos(m):.2f}" y="{50 + 31.5 * math.sin(m):.2f}">{i + 1}</text></g>')
        w += anteil
        li += (f'<li><p class="r-nr">Etappe {i + 1}</p><h3>{_t(z[0])} <span>nach {_t(z[1])}</span></h3><p class="r-eck"><b>{_t(z[2])} km</b> <b>{_t(z[3])}</b></p>'
               f'<dl><div><dt>Hin</dt><dd>{_t(z[4])}</dd></div><div><dt>Zurück</dt><dd>{_t(z[5])}</dd></div></dl>{f"<p>{_t(z[6])}</p>" if _sp(z, 7)[6] else ""}</li>')
    return _huelle("ring", kopf[0], f'<div class="r-werk"><div class="r-rad" hidden><svg viewBox="0 0 100 100" aria-hidden="true">{boegen}</svg><div class="r-mitte"><b></b><span></span></div></div>'
                   f'<div class="r-tafel"><ol>{li}</ol><div class="s-weiter" hidden><button type="button" aria-label="Vorige Etappe">←</button><button type="button" aria-label="Nächste Etappe">→</button></div></div></div>')


# ---- Karten zum Aufdecken: Türchen, Buchstaben oder Rätsel ----
def karten(kopf, block):
    """Titel | Art (tuer, buchstabe, raetsel); Zeilen: Vorderseite | Bild oder =Wort | Titel | Satz | Link"""
    li = ""
    for i, z in enumerate(block):
        vorn, bild, titel, satz, link = _sp(z, 5)
        li += (f'<li><button type="button" class="k-vorn {FARBEN[i % 5]}" aria-expanded="false" hidden><b style="--l:{B.laengstes(vorn)};--g:{len(vorn)}">{_t(vorn)}</b></button>'
               f'<div class="k-hinten">{_grund(bild, i + 1, "(max-width:899px) 100vw, 40vw")}<div class="k-txt"><h3 style="--l:{B.laengstes(titel)}">{_t(titel)}</h3><p>{_t(satz)}</p>{_link(link)}</div></div></li>')
    return _huelle("karten", kopf[0], f"<ul>{li}</ul>", kopf[1] if len(kopf) > 1 else "raetsel", kopf[2] if len(kopf) > 2 else "")


# ---- Panorama: großes Foto zum Ziehen, mit Punkten ----
def panorama(kopf, block):
    """Titel | Bild; Zeilen: x | y | Name | Satz | Link (x und y in Prozent)"""
    punkte = "".join(f'<li style="--x:{z[0]}%;--y:{z[1]}%"><button type="button" aria-expanded="false" hidden><span class="nur-lesen">{_t(z[2])}</span></button><div class="n-txt"><h3>{_t(z[2])}</h3><p>{_t(z[3])}</p>{_link(_sp(z, 5)[4])}</div></li>' for z in block)
    datei = kopf[1].partition("@")[0]
    b, h = B.BILDMASSE.get(datei, (1200, 800))
    return _huelle("panorama", kopf[0], f'<div class="n-fenster" tabindex="0" style="--v:{b / h:.3f}"><div class="n-bild">{B.guide_foto(kopf[1], "../", "(max-width:899px) 260vw, 100vw")}<ul>{punkte}</ul></div></div><div class="n-tafel" aria-live="polite" hidden></div>',
                   hinweis=kopf[2] if len(kopf) > 2 else "")


# ---- Plan: Tage nebeneinander (Laptop), zum Wischen (Handy) ----
def plan(kopf, block):
    """Titel; „= Tag | Bild“ beginnt einen Tag, danach Zeilen: Zeit | Ort | Satz"""
    tage = []
    for z in block:
        if z[0].startswith("="):
            tage.append((z[0][1:].strip(), _sp(z, 2)[1], []))
        else:
            tage[-1][2].append(_sp(z, 3))
    reiter = "".join(f'<button type="button" aria-pressed="{str(i == 0).lower()}">{_t(t[0])}</button>' for i, t in enumerate(tage))
    spalten = "".join(f'<li>{_grund(t[1], i, "(max-width:899px) 100vw, 33vw") if t[1] else ""}<h3>{_t(t[0])}</h3><ol>' +
                      "".join(f'<li><time>{_t(a)}</time><div><strong>{_t(b)}</strong><p>{_t(c)}</p></div></li>' for a, b, c in t[2]) + "</ol></li>" for i, t in enumerate(tage))
    return _huelle("plan", kopf[0], f'<div class="l-reiter" hidden>{reiter}</div><ul class="l-tage" style="--n:{len(tage)}">{spalten}</ul>')


# ---- Sternenhimmel: Licht aus, Himmel drehen ----
def sterne(kopf, block):
    """Titel | Hinweis; Zeilen: Titel | Satz"""
    li = "".join(f"<li><h3>{_t(z[0])}</h3><p>{_t(z[1])}</p></li>" for z in block)
    return _huelle("sterne", kopf[0], f'<div class="h-kuppel"><canvas aria-hidden="true"></canvas><button type="button" class="h-licht" aria-pressed="false" hidden>Licht aus</button><p class="h-tipp" hidden>{_t(kopf[1])}</p></div><ul class="h-daten">{li}</ul>')


# ---- Höhe: Wasserstand, Klettern, Thermometer; Zeilen von oben nach unten ----
def hoehe(kopf, block):
    """Titel | Art (wasser, klettern, warm, gross) | Einheit | Start oder pegel | Hinweis; Zeilen: Wert | Name | Satz. Wasser: sichtbar, sobald der Stand darunter liegt."""
    tit, art, einheit, start, hinweis = _sp(kopf, 5)
    if start == "pegel":
        d = B.pegel.lesen()
        start = f"{d['wert']:g}" if d else "235"
    werte = [float(_z(z[0])) for z in block]
    hi, lo = max(werte), min(werte)
    li = "".join(f'<li data-v="{w:g}"><b>{_t(z[0])}<small> {_t(einheit)}</small></b><h3>{_t(z[1])}</h3><p>{_t(z[2])}</p></li>' for z, w in zip(block, werte))
    schritt = .01 if art == "wasser" else (1 if hi - lo > 8 else .1)
    if art == "wasser":
        lo -= 2
        schritt = .1
    return _huelle("hoehe", tit, f'<div class="e-werk"><div class="e-skala"><div class="e-fuell" aria-hidden="true"></div><ol>{li}</ol></div><div class="s-steuer" hidden><output class="s-wert"></output>{_regler(tit, f"{lo:g}", f"{hi:g}", start.replace(",", "."), schritt)}<div class="e-satz" aria-live="polite"></div></div></div>',
                   art, hinweis, f' data-e="{_a(einheit)}"')


# ---- Linie: Ziel antippen, Weg zeichnet sich ----
def linie(kopf, block):
    """Titel | Hinweis | Art (ruhig); „= Ziel | Dauer | Satz“ beginnt einen Weg, danach: Linie oder Fuß | Text | Dauer"""
    wege = []
    for z in block:
        if z[0].startswith("="):
            wege.append((z[0][1:].strip(), *_sp(z, 3)[1:], []))
        else:
            wege[-1][3].append(_sp(z, 3))

    def stueck(s):
        art = s[0]
        k = "zufuss" if art == "Fuß" else "halt" if not art else "bahn l" + re.sub(r"\W", "", art.split()[-1].lower())
        return f'<li class="{k}"><i>{_t(art) if art not in ("", "Fuß") else ""}</i><div><strong>{_t(s[1])}</strong>{f"<small>{_t(s[2])}</small>" if s[2] else ""}</div></li>'
    knoepfe = "".join(f'<button type="button" aria-pressed="{str(i == 0).lower()}">{_t(w[0])}</button>' for i, w in enumerate(wege))
    tafeln = "".join(f'<li><h3>{_t(w[0])}</h3>{f"<p class=m-zeit>{_t(w[1])}</p>" if w[1] else ""}<ol>{"".join(stueck(s) for s in w[3])}</ol>{f"<p class=m-satz>{_t(w[2])}</p>" if w[2] else ""}</li>' for w in wege)
    return _huelle("linie", kopf[0], f'<div class="m-werk"><div class="m-wahl" hidden>{knoepfe}</div><ul class="m-wege" aria-live="polite">{tafeln}</ul></div>', _sp(kopf, 3)[2], _sp(kopf, 3)[1])


# ---- Ampel: darf ich, darf ich nicht ----
def ampel(kopf, block):
    """Titel; Zeilen: Wo | ja, aber oder nein | Antwortwort | Satz | Link"""
    art = {"ja": "ja", "aber": "aber", "nein": "nein"}
    knoepfe = "".join(f'<button type="button" aria-pressed="{str(i == 0).lower()}">{_t(z[0])}</button>' for i, z in enumerate(block))
    li = "".join(f'<li class="{art[z[1]]}"><p class="a-wo">{_t(z[0])}</p><h3 style="--g:{len(z[2])}">{_t(z[2])}</h3><p>{_t(_sp(z, 5)[3])}</p>{_link(_sp(z, 5)[4])}</li>' for z in block)
    return _huelle("ampel", kopf[0], f'<div class="a-werk"><ul aria-live="polite">{li}</ul><div class="a-wahl" hidden>{knoepfe}</div></div>')


# ---- Gruppe: Personen schieben, Führungen und Kosten sehen ----
def gruppe(kopf, block):
    """Titel | Hinweis; Zeilen: Name | Formel-Schlüssel | Satz (Schlüssel: fuehrung, eigene, ticket)"""
    li = "".join(f'<li data-f="{z[1]}"><h3>{_t(z[0])}</h3><b></b><p>{_t(z[2])}</p></li>' for z in block)
    return _huelle("gruppe", kopf[0], f'<div class="u-werk"><div class="s-steuer" hidden><output class="s-wert"></output><div class="u-koepfe" aria-hidden="true"></div>{_regler("Personen in deiner Gruppe", 2, 60, 24)}</div><ul aria-live="polite">{li}</ul></div>', hinweis=_sp(kopf, 2)[1])


# ---- Test: wenige Fragen, ein Vorschlag ----
def test(kopf, block):
    """Titel; „? Frage | Antwort=A+B | Antwort=C“, „! A | Bild oder =Wort | Titel | Satz | Link“"""
    fragen = [z for z in block if z[0].startswith("?")]
    erg = [z for z in block if z[0].startswith("!")]
    f_ = "".join(f'<fieldset{"" if i == 0 else " hidden"}><legend>{_t(z[0][1:].strip())}</legend>' + "".join(
        f'<button type="button" data-k="{_a(a.split("=")[1])}">{_t(a.split("=")[0].strip())}</button>' for a in z[1:]) + "</fieldset>" for i, z in enumerate(fragen))
    e_ = "".join(f'<li data-k="{_a(z[0][1:].strip())}">{_grund(z[1], i)}<div class="x-txt"><h3 style="--l:{B.laengstes(z[2])}">{_t(z[2])}</h3><p>{_t(z[3])}</p>{_link(_sp(z, 5)[4])}</div></li>' for i, z in enumerate(erg))
    return _huelle("test", kopf[0], f'<div class="x-werk"><div class="x-fragen" hidden><p class="x-schritt" aria-live="polite"></p>{f_}</div><ul class="x-erg">{e_}</ul><button type="button" class="x-neu" hidden>Noch einmal von vorn</button></div>')


# ---- Pfad: ein Weg, der sich beim Scrollen zeichnet ----
def pfad(kopf, block):
    """Titel | Art (weg, rodel); Zeilen: Name | Satz | Bild oder leer | Weg bis zur nächsten Station"""
    li = "".join(f'<li{" class=mit-bild" if _sp(z, 4)[2] else ""}><i class="b-punkt" aria-hidden="true"></i><div class="b-txt">{f"<div class=s-bild>{B.guide_foto(z[2], chr(46) * 2 + chr(47), "(max-width:899px) 80vw, 40vw")}</div>" if _sp(z, 4)[2] else ""}'
                 f'<h3>{_t(z[0])}</h3><p>{_t(z[1])}</p></div>{f"<small>{_t(z[3])}</small>" if _sp(z, 4)[3] else ""}</li>' for z in block)
    return _huelle("pfad", kopf[0], f'<div class="b-werk"><svg class="b-linie" aria-hidden="true"><path class="b-alt"/><path class="b-neu"/><circle r="11"/></svg><ol>{li}</ol></div>', _sp(kopf, 2)[1], _sp(kopf, 3)[2])


# ---- Lampe: dunkles Foto, Taschenlampe folgt Finger oder Maus ----
def lampe(kopf, block):
    """Titel | Bild | Hinweis; Zeilen: Satz"""
    return _huelle("lampe", kopf[0], f'<div class="c-raum">{B.guide_foto(kopf[1], "../", "(max-width:899px) 150vw, 100vw")}<div class="c-dunkel" aria-hidden="true"></div><button type="button" aria-pressed="false" hidden>Licht an</button></div>'
                   f'<div class="c-txt">{"".join(f"<p>{_t(z[0])}</p>" for z in block)}</div>', hinweis=_sp(kopf, 3)[2])


# ---- Gang: Schritt für Schritt über die Brücke, ein Zähler läuft beim Scrollen ----
def gang(kopf, block):
    """Titel | Bild | Ziel | Einheit; Zeilen: Wert | Satz"""
    li = "".join(f'<li data-v="{_z(z[0])}"><b>{_t(z[0])} {_t(kopf[3])}</b><p>{_t(z[1])}</p></li>' for z in block)
    return _huelle("gang", kopf[0], f'<div class="j-lauf"><div class="j-buehne">{B.guide_foto(kopf[1], "../", "(max-width:899px) 170vw, 120vw")}<p class="j-zahl" aria-hidden="true" hidden><b>0</b> {_t(kopf[3])}</p></div><ol>{li}</ol></div>', daten=f' data-z="{_z(kopf[2])}"')


# ---- Profil: der Hang, ein Punkt läuft hinunter ----
def profil(kopf, block):
    """Titel | Hinweis; Zeilen: Stelle in Prozent | Name | Bild oder =Wort | Satz | Link"""
    def y(x):
        return 10 + 78 * (x / 100) ** .8 + 2.2 * math.sin(x / 8)
    kurve = " ".join(f"{x},{y(x):.1f}" for x in range(0, 101, 2))
    punkte = "".join(f'<circle cx="{z[0]}" cy="{y(float(z[0])):.1f}" r="1.1"/>' for z in block)
    li = "".join(f'<li data-x="{z[0]}" data-y="{y(float(z[0])):.1f}">{_grund(z[2], i, "(max-width:899px) 120vw, 60vw")}<div class="i-txt"><h3 style="--l:{B.laengstes(z[1])}">{_t(z[1])}</h3><p>{_t(z[3])}</p>{_link(_sp(z, 5)[4])}</div></li>' for i, z in enumerate(block))
    return _huelle("profil", kopf[0], f'<div class="i-werk"><ol>{li}</ol><div class="i-hang" hidden><svg viewBox="0 0 100 100" preserveAspectRatio="none" aria-hidden="true"><polygon points="0,100 {kurve} 100,100"/></svg><i class="i-ich" aria-hidden="true"></i>{_regler(kopf[0], 0, len(block) - 1, 0, 1)}</div></div>', hinweis=_sp(kopf, 2)[1])


# ---- Umkreis: wie weit fährst du heute ----
def umkreis(kopf, block):
    """Titel | Mitte | Start | Einheit | Filter, Filter; Zeilen: [Name](/link/) | Minuten | Richtung in Grad | Filter | Eckdaten | Bild"""
    tit, mitte, start, einheit, filt = _sp(kopf, 5)
    mx = max(float(z[1]) for z in block)
    skala = 43 / mx
    ringe = "".join(f'<circle class="y-kreis" cx="50" cy="50" r="{m * skala:.1f}"/><text x="50" y="{50 - m * skala + 3.2:.1f}">{m}</text>' for m in range(20, int(mx) + 1, 20))
    pt, li = "", ""
    for i, z in enumerate(block):
        w, r = math.radians(float(z[2])), float(z[1]) * skala
        pt += f'<g data-i="{i}"><circle class="y-hit" cx="{50 + r * math.sin(w):.1f}" cy="{50 - r * math.cos(w):.1f}" r="5"/><circle class="y-ort" cx="{50 + r * math.sin(w):.1f}" cy="{50 - r * math.cos(w):.1f}" r="2"/></g>'
        li += (f'<li data-m="{z[1]}" data-f="{_a(",".join(t.strip() for t in z[3].split(",")))}">{_grund(z[5], i, "(max-width:899px) 76vw, 30vw") if _sp(z, 6)[5] else ""}<div class="y-txt"><h3>{_t(z[0])}</h3><p class="f-eck">{_t(z[1])} {_t(einheit)}</p><p>{_t(z[4])}</p></div></li>')
    chips = "".join(f'<button type="button" aria-pressed="false">{_t(f.strip())}</button>' for f in filt.split(",") if f.strip())
    return _huelle("umkreis", tit, f'<div class="y-werk"><div class="y-hand" hidden><svg viewBox="0 0 100 100" aria-hidden="true"><circle class="y-weit" cx="50" cy="50" r="0"/>{ringe}{pt}<circle class="y-mitte" cx="50" cy="50" r="2.4"/></svg>'
                   f'<div class="s-steuer"><output class="s-wert"></output>{_regler(tit, min(int(float(z[1])) for z in block), int(mx), start, 5)}<div class="y-filter">{chips}</div><p class="o-zahl" aria-live="polite"></p></div></div><ul>{li}</ul></div>', daten=f' data-e="{_a(einheit)}" data-s="{skala:.4f}"')


# ---- Uhr: Ankunft wählen, was du noch schaffst ----
def uhr(kopf, block):
    """Titel | von | bis | Start; Zeilen: 11.30, 14.00 | Name | Satz"""
    alle = sorted((float(t.strip().split(".")[0]) + float(t.strip().split(".")[1]) / 60, t.strip(), z[1], z[2]) for z in block for t in z[0].split(","))
    li = "".join(f'<li data-u="{u:g}"><time>{t}</time><div><h3>{_t(n)}</h3><p>{_t(s)}</p></div></li>' for u, t, n, s in alle)
    return _huelle("uhr", kopf[0], f'<div class="z-werk"><div class="s-steuer" hidden><svg class="z-blatt" viewBox="0 0 100 100" aria-hidden="true"><circle cx="50" cy="50" r="47"/>{"".join(f"<path d={chr(34)}M50 7v6{chr(34)} transform={chr(34)}rotate({g * 30} 50 50){chr(34)}/>" for g in range(12))}<path class="z-std" d="M50 50V27"/><path class="z-min" d="M50 50V14"/></svg>'
                   f'<output class="s-wert"></output>{_regler("Ankunft", kopf[1], kopf[2], kopf[3], .5)}<p class="o-zahl" aria-live="polite"></p></div><ol>{li}</ol></div>')


# ---- Regler: wie die Auswahl, nur geschoben statt getippt ----
def regler(kopf, block):
    """Titel; Zeilen: Stufe | Bild oder =Wort | Titel | Satz | Link"""
    li = "".join(f'<li>{_grund(z[1], i, "(max-width:899px) 120vw, 100vw")}<div class="g-rt"><p class="fall">{_t(z[0])}</p><h3 style="--l:{B.laengstes(z[2])}">{_t(z[2])}</h3><p>{_t(z[3])}</p>{_link(_sp(z, 5)[4])}</div></li>' for i, z in enumerate(block))
    return _huelle("regler", kopf[0], f'<div class="rg-werk"><ul aria-live="polite">{li}</ul><div class="rg-hand" hidden>{_regler(kopf[0], 0, len(block) - 1, 0)}<div class="s-stufen{" viele" if len(block) > 4 else ""}" aria-hidden="true">{"".join(f"<i>{_t(z[0])}</i>" for z in block)}</div></div></div>')


ARTEN = {f.__name__: f for f in (vergleich, quiz, finder, preis, tarif, dauer, offen, woche, ring, karten, panorama, plan, sterne, hoehe, linie, ampel,
                                 gruppe, test, pfad, lampe, gang, profil, umkreis, uhr, regler)}
