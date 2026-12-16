"""Interaktive Bausteine der Guides (Aaron, 16.12.2026: jeder Guide bekommt ein eigenes Konzept, das zu seinem Thema passt).

Aufruf im Text: „:::art Titel | weitere Angaben“, dann Zeilen mit | getrennt, Ende „:::“. Welche Spalten eine Art braucht,
steht in der jeweiligen Funktion. Ohne Skript bleibt jeder Baustein als Liste oder Tabelle lesbar; vorlage/spiele.js macht
ihn bedienbar (Handy: Daumen und Wischen, Laptop: Maus und Tastatur), vorlage/stil.css gibt beiden eine eigene Form.
Bilder: „datei.jpg@35% 50%“ setzt den Ausschnitt, „=Wort“ macht statt eines Fotos eine Farbfläche."""
import html
import math
import re
from datetime import date, datetime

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


# ---- Gemeinsame Bedienung: Plus und Minus, Knopfreihe. Schieberegler gibt es nicht mehr (Aaron, 16.12.2026) ----
def _zaehler(weniger, mehr, daten=""):
    return (f'<div class="s-zaehler" hidden{daten}><button type="button" aria-label="{_a(weniger)}">−</button><output class="s-wert" aria-live="polite"></output>'
            f'<button type="button" aria-label="{_a(mehr)}">+</button></div>')


def _knoepfe(namen, an=0, name="", klasse=""):
    return (f'<div class="s-knoepfe{" " + klasse if klasse else ""}" role="group"{f" aria-label={chr(34)}{_a(name)}{chr(34)}" if name else ""} hidden>' +
            "".join(f'<button type="button" aria-pressed="{str(i == an).lower()}">{_t(x)}</button>' for i, x in enumerate(namen)) + "</div>")


# ---- Tarif: Knöpfe, daraus ein Preis ----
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
    schalter = "".join(_knoepfe(g, 0, "", "t-schalter") for g in gruppen if len(g) > 1)
    tab = "".join(f'<tr data-k="{_a("+".join(x.strip() for x in z[0].split("+")))}"><td>{_t(z[0].replace(" + ", ", "))}</td>{"".join(f'<td data-k="{_a(s)}">{_t(p)}</td>' for s, p in zip(stufen, z[1:]))}</tr>' for z in block[1:])
    return _huelle("tarif", kopf[0], f'<div class="t-werk" hidden><div class="t-hand">{_knoepfe(stufen, min(1, len(stufen) - 1), kopf[0], "t-stufen")}{schalter}</div><div class="t-preis" aria-live="polite"><b></b><span></span></div></div>'
                   f'<div class="tabelle breit s-ohne"><table><thead><tr><th></th>{"".join(f"<th>{_t(s)}</th>" for s in stufen)}</tr></thead><tbody>{tab}</tbody></table></div>', hinweis=kopf[1] if len(kopf) > 1 else "")


# ---- Dauer: Parkplätze ordnen sich nach Preis ----
def dauer(kopf, block):
    """Titel | Hinweis; erste Zeile: (leer) | Dauer | Dauer …; danach: Platz | Preis, - (geht nicht) oder ? (kein Preis bekannt) … | Satz"""
    stufen = block[0][1:]
    n = len(stufen)
    li = "".join(f'<li data-p="{_a(";".join("" if p == "-" else p if p == "?" else _z(p) for p in z[1:n + 1]))}"><h3>{_t(z[0])}</h3><p>{_t(z[n + 1])}</p><b>{", ".join(f"{_t(s)} {_t(p)} Euro" for s, p in zip(stufen, z[1:n + 1]) if p not in "-?")}</b></li>' for z in block[1:])
    return _huelle("dauer", kopf[0], f'<div class="d-werk">{_knoepfe(stufen, 1, kopf[0])}<ol>{li}</ol></div>', hinweis=kopf[1] if len(kopf) > 1 else "")


# ---- Offen: Kalender (Tag), zwölf Monate oder Altersstufen antippen und sehen, was geht ----
MON = "Januar Februar März April Mai Juni Juli August September Oktober November Dezember".split()
TAGE = ["Mo", "Di", "Mi", "Do", "Fr", "Sa", "So"]
FEIERTAGE = {"2027-01-01", "2027-03-26", "2027-03-28", "2027-03-29", "2027-05-01", "2027-05-06", "2027-05-16", "2027-05-17", "2027-05-27", "2027-10-03", "2027-12-25", "2027-12-26"}  # Hessen


def offen(kopf, block):
    """Titel | von | bis | Start | Einheit (Tag, Monat, Jahre); Zeilen: Name | von..bis, von..bis | Satz. Daten als 2027-04-01.
    Beim Tag grenzt „2027-04-01..2027-05-31 Di-So F“ auf Wochentage ein, F nimmt Feiertage dazu."""
    tit, von, bis, start, art = _sp(kopf, 5)
    art = art or "Tag"

    def zahl(x):
        return date.fromisoformat(x).toordinal() if "-" in x else int(x)

    def tage(r):
        """Zeitraum in zusammenhängende Stücke zerlegen, wenn nur bestimmte Wochentage gelten"""
        teile = r.split()
        p, q = (zahl(t) for t in (teile[0].split("..") * 2)[:2])
        if len(teile) == 1:
            return [[p, q]]
        wt = set()
        for t in teile[1:]:
            if t != "F":
                d1, _, d2 = t.partition("-")
                wt |= set(range(TAGE.index(d1), TAGE.index(d2 or d1) + 1))
        st = []
        for d in range(p, q + 1):
            if date.fromordinal(d).weekday() in wt or ("F" in teile and date.fromordinal(d).isoformat() in FEIERTAGE):
                if st and st[-1][1] == d - 1:
                    st[-1][1] = d
                else:
                    st.append([d, d])
        return st

    def name(x):
        if art == "Tag":
            d = date.fromordinal(x)
            return f"{d.day}. {MON[d.month - 1]}"
        return MON[x - 1]
    a, b = zahl(von), zahl(bis)
    li, grenzen = "", set()
    for z in block:
        roh = [[zahl(t) for t in (r.split()[0].split("..") * 2)[:2]] for r in z[1].split(",")]
        ber = [s for r in z[1].split(",") for s in tage(r.strip())]
        grenzen |= {p for p, _ in roh}
        for i in range(len(roh) - 1, 0, -1):  # nahtlose Zeiträume zusammenziehen
            if roh[i][0] == roh[i - 1][1] + 1:
                roh[i - 1][1] = roh.pop(i)[1]
        immer = roh[0][0] <= a and roh[-1][1] >= b and len(roh) == 1
        if art == "Jahre":
            wann = "" if immer else f"ab {roh[0][0]} Jahren"
        elif immer:
            wann = "jeden Tag" if art == "Tag" and len(ber) == 1 else "" if art == "Tag" else "das ganze Jahr"
        else:
            if art == "Monat" and len(roh) == 2 and roh[0][0] == 1 and roh[1][1] == 12:  # über den Jahreswechsel
                roh = [[roh[1][0], roh[0][1]]]
            wann = " und ".join(f"{name(p)} bis {name(q)}" if p != q else name(p) for p, q in roh)
        tage_n = sum(q - p + 1 for p, q in ber)
        li += (f'<li class="s-zeile" data-b="{";".join(f"{p},{q}" for p, q in ber)}"{" data-m" if tage_n < (b - a + 1) / 2 else ""}><h3>{_t(z[0])}</h3>'
               f'{f"<small>{wann}</small>" if wann else ""}<p>{_t(_sp(z, 3)[2])}</p></li>')
    if art == "Tag":
        hand = (f'<div class="o-kal" hidden data-a="{a}" data-z="{b}" data-s="{zahl(start)}"><div class="o-monat"><button type="button" aria-label="Voriger Monat">←</button><b aria-live="polite"></b>'
                '<button type="button" aria-label="Nächster Monat">→</button></div><div class="o-tage"></div></div>')
    elif art == "Monat":
        hand = _knoepfe(MON, int(start) - 1, tit, "o-zwoelf")
    else:
        g = sorted(grenzen)
        namen = [(f"ab {p} Jahren" if i == len(g) - 1 else f"{p} bis {g[i + 1] - 1}" if g[i + 1] - 1 > p else f"{p}") + ("" if i == len(g) - 1 else " Jahre") for i, p in enumerate(g)]
        namen = ["unter " + str(g[1]) + " Jahren" if i == 0 and g[0] == 0 else n for i, n in enumerate(namen)]
        hand = f'<div data-g="{";".join(map(str, g))}">{_knoepfe(namen, max(i for i, p in enumerate(g) if p <= int(start)), tit)}</div>'
    return _huelle("offen", tit, f'<div class="o-werk">{hand}<div class="o-was"><p class="o-tag" aria-live="polite" hidden></p><ul>{li}</ul></div></div>', art.lower(), daten=f' data-art="{art}"')


# ---- Woche: Tag und Uhrzeit, was ist offen ----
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
        li += (f'<li class="s-zeile" data-w="{"|".join(";".join(f"{p:g},{q:g}" for p, q in t) for t in plan)}" data-n="{z[2]}"><h3>{_t(z[0])}</h3><b class="s-rechts">{_t(z[2])} Plätze</b><p>{_t(_sp(z, 4)[3])}</p></li>')
    return _huelle("woche", kopf[0], f'<div class="o-werk"><div class="w-hand">{_knoepfe(TAGE, 0, "Wochentag", "w-tage")}{_zaehler("Eine Stunde früher", "Eine Stunde später", f" data-s={chr(34)}{kopf[1] if len(kopf) > 1 else 10}{chr(34)}")}</div>'
                   f'<div class="o-was"><p class="o-tag" aria-live="polite" hidden></p><ul>{li}</ul></div></div>')


# ---- Kacheln: offen liegende Bilder oder Farbflächen, am Handy zum Wischen ----
def kacheln(kopf, block):
    """Titel | Hinweis; Zeilen: Zeile darüber | Bild oder =Wort | Titel | Satz | Link"""
    li = ""
    for i, z in enumerate(block):
        ueber, bild, titel, satz, link = _sp(z, 5)
        li += (f'<li>{_grund(bild, i, "(max-width:899px) 80vw, 30vw")}<div class="k-txt">{f"<p class=k-ueber>{_t(ueber)}</p>" if ueber else ""}<h3>{_t(titel)}</h3><p>{_t(satz)}</p>{_link(link)}</div></li>')
    return _huelle("kacheln", kopf[0], f'<ul tabindex="0">{li}</ul>', hinweis=_sp(kopf, 2)[1])


# ---- Wasser: was heute frei liegt und wie viel Wasser bei den anderen noch fehlt ----
ZAHLWORT = "kein ein zwei drei vier fünf sechs sieben acht neun zehn elf zwölf".split()


def wasser(kopf, block):
    """Titel; Zeilen: Höhe | Name | Satz. Sichtbar ist ein Ort, sobald der Pegel darunter liegt."""
    def m(x):
        return f"{x:.2f}".replace(".", ",")
    d = B.pegel.lesen()
    orte = sorted(((float(_z(z[0])), z[1], _sp(z, 3)[2]) for z in block), key=lambda o: -o[0])
    if not d:
        li = "".join(f'<li class="s-zeile"><h3>{_t(n)}</h3><b class="s-rechts">unter {m(h)} m</b><p>{_t(s)}</p></li>' for h, n, s in orte)
        return _huelle("wasser", kopf[0], f'<div class="e-werk"><ul>{li}</ul></div>', hinweis="So tief muss das Wasser stehen, damit du die Orte siehst.")
    p = d["wert"]
    frei = [o for o in orte if o[0] > p]
    unten = len(orte) - len(frei)
    li = "".join(f'<li class="s-zeile{"" if h > p else " weg"}"><h3>{_t(n)}</h3><b class="s-rechts{" frei" if h > p else ""}">{"frei" if h > p else f"noch {m(p - h)} m"}</b><p>{_t(s)}</p></li>' for h, n, s in orte)
    z = datetime.fromisoformat(d["zeit"])
    k = len(frei)
    satz = ("Alle Orte liegen unter Wasser." if not k else "Alle Orte liegen frei." if not unten else
            f'{ZAHLWORT[k].capitalize()} {"Ort liegt" if k == 1 else "Orte liegen"} frei, {"einer ist" if unten == 1 else ZAHLWORT[unten] + " sind"} unter Wasser.')
    return _huelle("wasser", kopf[0], f'<div class="e-werk"><div class="e-heute"><p>Wasserstand heute</p><b>{m(p)} Meter</b><p>{satz}</p><small>Gemessen am {z.day}. {MON[z.month - 1]} um {z:%H.%M} Uhr</small></div><ul>{li}</ul></div>')


# ---- Stufen: Farben oder Schwierigkeitsgrade als Liste mit Balken ----
def stufen(kopf, block):
    """Titel | Hinweis | Einheit; Zeilen: Name | Farbe | von | bis | Satz"""
    mx = max(float(_z(z[3])) for z in block)
    li = "".join(f'<li><div class="q-balken" style="--c:{z[1]};--v:{float(_z(z[2])) / mx * 100:.0f}%;--b:{(float(_z(z[3])) - float(_z(z[2]))) / mx * 100:.0f}%" aria-hidden="true"><i></i></div><h3>{_t(z[0])}</h3><b class="s-rechts">{_t(z[2])} bis {_t(z[3])} {_t(_sp(kopf, 3)[2])}</b><p>{_t(z[4])}</p></li>' for z in block)
    return _huelle("stufen", kopf[0], f"<ol>{li}</ol>", hinweis=_sp(kopf, 2)[1])


# ---- Gruppe: Personen zählen, Führungen und Kosten sehen ----
def gruppe(kopf, block):
    """Titel | Hinweis; Zeilen: Name | Formel-Schlüssel | Satz (Schlüssel: fuehrung, eigene, ticket)"""
    li = "".join(f'<li data-f="{z[1]}"><h3>{_t(z[0])}</h3><b></b><p>{_t(z[2])}</p></li>' for z in block)
    return _huelle("gruppe", kopf[0], f'<div class="u-werk"><div class="u-hand">{_zaehler("Eine Person weniger", "Eine Person mehr")}{_knoepfe(["10", "15", "24", "30", "45", "60"], 2, "Personen in deiner Gruppe")}<div class="u-koepfe" aria-hidden="true"></div></div><ul aria-live="polite">{li}</ul></div>', hinweis=_sp(kopf, 2)[1])


# ---- Weg: Stationen mit kleinem Foto, dazwischen die Gehzeit ----
def weg(kopf, block):
    """Titel | Hinweis; Zeilen: Uhrzeit oder leer | Name | Satz | Bild oder leer | Zeit bis zur nächsten Station | Link"""
    li = ""
    for i, z in enumerate(block):
        zeit, name, satz, bild, danach, link = _sp(z, 6)
        foto = B.guide_foto(bild, "../", "(max-width:899px) 30vw, 33vw") if bild else f"<b>{i + 1}</b>"
        li += (f'<li><div class="i-foto">{foto}</div><div class="i-txt">{f"<time>{_t(zeit)}</time>" if zeit else ""}<h3>{_t(name)}</h3><p>{_t(satz)}</p>{_link(link)}</div>'
               f'{f"<small>{_t(danach)}</small>" if danach else ""}</li>')
    return _huelle("weg", kopf[0], f'<ol style="--n:{len(block) if len(block) < 6 else 3}">{li}</ol>', hinweis=_sp(kopf, 2)[1])


# ---- Umkreis: Fahrzeit antippen, Ziele mit Foto nach Entfernung ----
def umkreis(kopf, block):
    """Titel | Grenze, Grenze … | Start; Zeilen: [Name](/link/) | Minuten | Eckdaten | Bild oder =Wort"""
    gr = [int(x) for x in kopf[1].split(",")]
    li = "".join(f'<li data-m="{z[1]}"><div class="y-foto">{B.guide_foto(z[3], "../", "(max-width:899px) 30vw, 30vw") if z[3][0] != "=" else f"<b>{_t(z[3][1:])}</b>"}</div><div class="y-txt"><h3>{_t(z[0])}</h3><p>{_t(z[2])}</p></div><b class="y-min">{z[1]}<small>Min.</small></b></li>'
                 for z in sorted(block, key=lambda z: int(z[1])))
    return _huelle("umkreis", kopf[0], f'<div class="y-werk" data-g="{";".join(map(str, gr))}">{_knoepfe([f"Bis {g} Min." for g in gr] + ["Alle"], gr.index(int(kopf[2])), kopf[0])}<p class="y-zahl" aria-live="polite" hidden></p><ul>{li}</ul></div>')


# ---- Uhr: Ankunft wählen, das Nächste groß, darunter der Rest des Tages ----
def uhr(kopf, block):
    """Titel | von | bis | Start; Zeilen: 11.30, 14.00 | Name | Satz"""
    def std(t):
        h, _, m = t.partition(".")
        return int(h) + int(m or 0) / 60
    alle = sorted((std(t.strip()), t.strip().removesuffix(".00"), z[1], z[2]) for z in block for t in z[0].split(","))
    li, vor = "", ""
    for u, t, n, s in alle:
        li += f'<li class="s-zeile{" gleich" if n == vor else ""}" data-u="{u:g}"><h3>{_t(n)}</h3><b class="s-rechts">{t} Uhr</b><p>{_t(s)}</p></li>'
        vor = n
    bis = min(float(kopf[2]), int(alle[-1][0] * 2) / 2)
    return _huelle("uhr", kopf[0], f'<div class="z-werk"><div class="z-hand">{_zaehler("Eine halbe Stunde früher", "Eine halbe Stunde später", f" data-a={chr(34)}{kopf[1]}{chr(34)} data-z={chr(34)}{bis:g}{chr(34)} data-s={chr(34)}{kopf[3]}{chr(34)}")}'
                   f'<div class="z-naechst" aria-live="polite" hidden></div></div><ol>{li}</ol></div>')


ARTEN = {f.__name__: f for f in (finder, preis, tarif, dauer, offen, woche, ring, kacheln, panorama, plan, sterne, wasser, stufen, linie, ampel,
                                 gruppe, test, pfad, lampe, gang, weg, umkreis, uhr)}
