"""Trägt eine Zeile in „Was wir zuletzt korrigiert haben“ (inhalt/ueber-uns.md) ein; die neuesten zehn bleiben.

Aufruf: korrektur.py "<Seite, wie Besucher sie nennen>" "<was sich geändert hat>" [TT.MM.JJJJ]
Erlaubt ohne Einzelfreigabe (Aaron, 15.12.2026), aber nur diese Tabelle; der übrige Text der Seite gehört Aaron.
"""
import re
import sys
from datetime import date, datetime
from pathlib import Path

DATEI = Path(__file__).resolve().parent.parent / "inhalt" / "ueber-uns.md"
KOPF = "| Datum | Seite | Was sich geändert hat |\n|---|---|---|\n"
HOECHSTENS = 10


def eintragen(text, seite, was, tag):
    datetime.strptime(tag, "%d.%m.%Y")
    if not seite.strip() or not was.strip() or any(z in seite + was for z in "|\n<>"):
        raise ValueError("Seite und Änderung je ein Satzteil ohne | < > und Zeilenumbruch")
    if len(was) > 120:
        raise ValueError("Änderung höchstens 120 Zeichen")
    if text.count(KOPF) != 1:
        raise ValueError("Tabelle nicht gefunden")
    vorn, rest = text.split(KOPF)
    zeilen = re.match(r"(?:\|.*\n)*", rest)[0]
    liste, neu = zeilen.splitlines(), f"| {tag} | {seite.strip()} | {was.strip()} |"
    if neu in liste:
        return text
    liste = sorted([neu] + liste, key=lambda z: datetime.strptime(z.split("|")[1].strip(), "%d.%m.%Y"), reverse=True)
    vorn = re.sub(r"^stand: .*", f"stand: {date.today().isoformat()}", vorn, count=1, flags=re.M)
    return vorn + KOPF + "\n".join(liste[:HOECHSTENS]) + "\n" + rest[len(zeilen):]


if __name__ == "__main__":
    if len(sys.argv) not in (3, 4):
        sys.exit(__doc__)
    tag = sys.argv[3] if len(sys.argv) == 4 else date.today().strftime("%d.%m.%Y")
    try:
        DATEI.write_text(eintragen(DATEI.read_text(encoding="utf-8"), sys.argv[1], sys.argv[2], tag), encoding="utf-8")
    except ValueError as f:
        sys.exit(f"nicht eingetragen: {f}")
    print("eingetragen")
