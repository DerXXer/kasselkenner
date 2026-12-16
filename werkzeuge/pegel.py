#!/usr/bin/env python3
"""Wasserstand des Edersees (amtlicher Pegel Edertalsperre) für die Seite Edersee-Atlantis.

    python3 werkzeuge/pegel.py      # holt den Pegel nach daten/pegel-edersee.json

Quelle: PEGELONLINE der Wasserstraßen- und Schifffahrtsverwaltung, Lizenz DL-DE Zero 2.0 (frei, auch gewerblich), ungeprüfte Rohdaten.
Geholt wird auf dem Rechner beim täglichen Neubau, nicht im Browser der Besucher. Klappt der Abruf nicht, bleibt der letzte Stand
samt Datum stehen; älter als MAX_TAGE zeigt die Seite keine Aussage mehr, was gerade zu sehen ist.
"""
import html, json, re, sys, urllib.request
from datetime import date, datetime, timedelta
from pathlib import Path

DATEI = Path(__file__).resolve().parent.parent / "daten" / "pegel-edersee.json"
URL = "https://www.pegelonline.wsv.de/webservices/rest-api/v2/stations/EDERTALSPERRE/W/measurements.json?start=P31D"
VOLL = 244.97   # Vollstau, UM-100
MAX_TAGE = 4
MONATE = "Januar Februar März April Mai Juni Juli August September Oktober November Dezember".split()


def auswerten(reihe):
    """Letzter Wert und die Werte vor 7 und 30 Tagen; wirft ValueError bei unplausiblen Daten."""
    werte = [(datetime.fromisoformat(m["timestamp"]), float(m["value"])) for m in reihe]
    if not werte:
        raise ValueError("keine Messwerte")
    zeit, wert = werte[-1]
    if not 195 < wert < 247:
        raise ValueError(f"Pegel {wert} unplausibel")
    nah = [w for t, w in werte if zeit - t <= timedelta(hours=3)]
    if max(nah) - min(nah) > 1:
        raise ValueError("Pegel springt, vermutlich Messfehler")

    def vor(tage):
        ziel = zeit - timedelta(days=tage)
        t, w = min(werte, key=lambda x: abs(x[0] - ziel))
        return w if abs(t - ziel) < timedelta(days=1) else None
    return {"zeit": zeit.isoformat(), "wert": wert, "vor7": vor(7), "vor30": vor(30)}


def lesen(heute=None):
    """Gespeicherter Stand oder None, wenn er fehlt oder zu alt ist."""
    if not DATEI.exists():
        return None
    d = json.loads(DATEI.read_text())
    alter = ((heute or date.today()) - datetime.fromisoformat(d["zeit"]).date()).days
    return d if alter <= MAX_TAGE else None


def zahl(x):
    return f"{x:.1f}".replace(".", ",")


def kasten(d):
    if not d:
        return ('<aside class="hinweis zettel blau"><b class="marke">Wasserstand</b><p>Den Pegel von heute zeigt '
                '<a href="https://www.pegelonline.wsv.de/gast/stammdaten?pegelnr=42800310" rel="noopener">Pegelonline</a>.</p></aside>')
    t = datetime.fromisoformat(d["zeit"])
    satz = f"Der Edersee steht bei <strong>{zahl(d['wert'])} Metern</strong> über dem Meer, {zahl(max(0, VOLL - d['wert']))} Meter unter Vollstau."
    if d.get("vor7") is not None:
        x = d["wert"] - d["vor7"]
        satz += (" In der letzten Woche hat sich kaum etwas verändert." if abs(x) < 0.2 else
                 f" In der letzten Woche ist er um {zahl(abs(x))} Meter {'gestiegen' if x > 0 else 'gefallen'}.")
    return (f'<aside class="hinweis zettel blau"><b class="marke">Stand {t.day}. {MONATE[t.month - 1]} {t.year}, {t:%H.%M} Uhr</b>'
            f'<p>{satz}</p></aside>')


def spalte(reihen, d):
    """Tabelle „Ruine | Zu sehen unter …“ um die Spalte mit dem heutigen Stand ergänzen."""
    if not d:
        return reihen
    aus = [reihen[0] + ["Gerade"]]
    for r in reihen[1:]:
        m = re.search(r"(\d{3}(?:,\d+)?)", r[1])
        aus.append(r + [("**zu sehen**" if d["wert"] < float(m.group(1).replace(",", ".")) else "unter Wasser") if m else "–"])
    return aus


def main():
    try:
        roh = urllib.request.urlopen(urllib.request.Request(URL, headers={"User-Agent": "kasselkenner.de Wasserstand"}), timeout=30).read()
        d = auswerten(json.loads(roh))
    except (OSError, ValueError, KeyError) as e:
        print(f"Pegel nicht erneuert: {e}", file=sys.stderr)
        return 1
    DATEI.parent.mkdir(exist_ok=True)
    DATEI.write_text(json.dumps(d, indent=1) + "\n")
    print(f"Edersee {d['wert']} m, {d['zeit']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
