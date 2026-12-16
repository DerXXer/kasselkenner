#!/usr/bin/env python3
"""Baut kasselkenner.de jede Nacht neu, damit Titelbild, Tagesplan, Vorschläge und Termine zur Jahreszeit passen (Aaron, 16.12.2026).

    python3 werkzeuge/taeglich.py            # bauen, prüfen, bei Änderungen veröffentlichen
    python3 werkzeuge/taeglich.py --probe    # nur bauen und sagen, was sich ändern würde
    KK_TAG=2027-01-02 … --probe              # Probe für einen anderen Tag

Arbeitet in einer eigenen Kopie des veröffentlichten Stands (origin/main), nie mit angefangener Arbeit aus dem Projektordner.
Ändert keine Texte. Ist der Neubau auffällig, wird nichts veröffentlicht und der Lauf endet mit Fehler.
"""
import os, re, shutil, subprocess, sys, tempfile, time, urllib.request
from pathlib import Path

WURZEL = Path(__file__).resolve().parent.parent
PROBE = "--probe" in sys.argv


def git(*a, wo=WURZEL, pflicht=True):
    r = subprocess.run(["git", *a], cwd=wo, capture_output=True, text=True)
    if pflicht and r.returncode:
        sys.exit(f"Abbruch: git {a[0]}: {r.stderr.strip()[:300]}")
    return r.stdout.strip()


def maengel(docs):
    """Was darf nie online gehen: fehlende Seiten, leere Startseite, Bilder, die es nicht gibt."""
    h = (docs / "index.html").read_text()
    m = []
    if h.count('class="wahl-feld"') != 6 or h.count('class="idee') < 18:
        m.append("„Worauf hast du Lust?“ ist unvollständig")
    if 'class="tagesplan"' not in h or 'class="heute' not in h:
        m.append("Tagesplan oder Tafel fehlt")
    m += [f"Bild fehlt: {b}" for b in sorted(set(re.findall(r'bilder/[\w.-]+', h))) if not (docs / b).exists()]
    return m


def main():
    git("fetch", "-q", "origin", "main")
    ordner = Path(tempfile.mkdtemp(prefix="kk-taeglich-"))
    kopie = ordner / "seite"
    git("worktree", "add", "-q", "--detach", str(kopie), "origin/main")
    try:
        vorher = len(list((kopie / "docs").rglob("index.html")))
        for b in (kopie / "docs" / "bilder").iterdir():   # sonst rechnet der Generator alle Bilder neu
            b.touch()
        if (kopie / "werkzeuge" / "pegel.py").exists():
            p = subprocess.run([sys.executable, "werkzeuge/pegel.py"], cwd=kopie, capture_output=True, text=True)   # ohne Pegel trotzdem bauen
            print((p.stdout + p.stderr).strip()[-200:])
        tag = os.environ.get("KK_TAG")
        if tag and not PROBE:
            sys.exit("KK_TAG geht nur mit --probe")
        start = ("import datetime,runpy,sys;R=datetime.date;T=R.fromisoformat(%r)\n"
                 "class D(R):\n @classmethod\n def today(c): return c(T.year,T.month,T.day)\n"
                 "datetime.date=D;sys.path.insert(0,'werkzeuge');sys.argv=['bauen.py'];runpy.run_path('werkzeuge/bauen.py',run_name='__main__')" % tag)
        r = subprocess.run([sys.executable, "-c", start] if tag else [sys.executable, "werkzeuge/bauen.py"], cwd=kopie, capture_output=True, text=True)
        if r.returncode:
            sys.exit("Abbruch: Neubau gescheitert: " + r.stderr.strip()[-400:])
        m = maengel(kopie / "docs")
        if len(list((kopie / "docs").rglob("index.html"))) < vorher:
            m.append("es wären weniger Seiten als vorher")
        if m:
            sys.exit("Abbruch, nichts veröffentlicht: " + "; ".join(m[:5]))
        git("add", "-A", "docs", *(["daten"] if (kopie / "daten").exists() else []), wo=kopie)   # daten/ gibt es erst, wenn der Pegel online ist
        neu = git("diff", "--cached", "--name-only", wo=kopie).splitlines()
        if not set(neu) - {"docs/llms.txt", "daten/pegel-edersee.json"}:   # dort steht nur das Baudatum, dafür keine Veröffentlichung
            git("push", "--dry-run", "-q", "origin", "HEAD:main", wo=kopie)   # Zugang jede Nacht prüfen, nicht erst, wenn es darauf ankommt
            print("Nichts zu tun: die Seite passt schon zum heutigen Tag. Zugang zum Veröffentlichen geprüft."); return
        print(f"{len(neu)} Dateien geändert: {', '.join(neu[:6])}")
        if PROBE:
            print(git("diff", "--cached", "--stat", wo=kopie).splitlines()[-1]); return
        git("commit", "-qm", "Täglicher Neubau: Startseite passt zum Tag", wo=kopie)
        git("push", "-q", "origin", "HEAD:main", wo=kopie)
        soll = (kopie / "docs" / "index.html").read_text()
        for _ in range(20):
            time.sleep(15)
            try:
                ist = urllib.request.urlopen(urllib.request.Request(f"https://kasselkenner.de/?t={time.time()}", headers={"User-Agent": "Mozilla/5.0"}), timeout=20).read().decode()
            except OSError:
                continue
            if ist.strip() == soll.strip():
                print("Veröffentlicht und live geprüft."); break
        else:
            sys.exit("Veröffentlicht, aber nach 5 Minuten noch nicht live: GitHub Pages ansehen.")
    finally:
        git("worktree", "remove", "--force", str(kopie), pflicht=False)
        shutil.rmtree(ordner, ignore_errors=True)
    if git("branch", "--show-current") == "main":   # Projektordner nachziehen, wenn nichts dagegen spricht
        git("pull", "-q", "--ff-only", pflicht=False)


if __name__ == "__main__":
    main()
