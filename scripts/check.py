"""Qualitätsprüfung vor jeder Veröffentlichung.

Prüft data/entries.json auf Pflichtfelder, gültige Werte und Datumsangaben
und testet, ob alle Quellen-Links erreichbar sind.
Aufruf:  python scripts/check.py            (alles)
         python scripts/check.py --offline  (ohne Linkprüfung)
Exit-Code 1, wenn ein Fehler gefunden wurde.
"""
from __future__ import annotations

import json
import os
import sys
from concurrent.futures import ThreadPoolExecutor
from datetime import date, datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PFLICHT = ["id", "titel", "kurztitel", "fundstelle", "art", "ebene", "status", "relevanz",
           "kurz", "warum", "isms", "quellen", "geprueft", "geprueft_am"]
EBENEN = {"Unternehmen", "Produkt", "Kunden & Markt"}
RELEVANZ = {"hoch", "mittel", "niedrig"}
HEADERS = {"User-Agent": "Mozilla/5.0 (compatible; regulatory-radar-linkcheck/1.0)"}
# Portale, die aus GitHub-Rechenzentren (USA) nicht antworten – dort nur Hinweis statt Fehler.
# Festgestellt am 12.12.2026: alle Links ConnectTimeout auf GitHub, lokal erreichbar.
SPERRT_RECHENZENTREN = {"gesetze-im-internet.de"}


def datum(s: str) -> date | None:
    try:
        return datetime.strptime(s, "%Y-%m-%d").date()
    except (TypeError, ValueError):
        return None


def pruefe_daten(entries: list[dict]) -> list[str]:
    fehler, ids = [], set()
    for x in entries:
        eid = x.get("id", "?")
        for f in PFLICHT:
            if x.get(f) in (None, "", []):
                fehler.append(f"{eid}: Pflichtfeld »{f}« fehlt oder ist leer")
        if eid in ids:
            fehler.append(f"{eid}: id doppelt")
        ids.add(eid)
        if x.get("ebene") not in EBENEN:
            fehler.append(f"{eid}: ungültige Ebene »{x.get('ebene')}«")
        if x.get("relevanz") not in RELEVANZ:
            fehler.append(f"{eid}: ungültige Relevanz »{x.get('relevanz')}«")
        g = datum(x.get("geprueft_am"))
        if not g:
            fehler.append(f"{eid}: Prüfdatum fehlt oder ist kein Datum")
        elif g > date.today():
            fehler.append(f"{eid}: Prüfdatum liegt in der Zukunft")
        elif (date.today() - g).days > 90:
            print(f"  ! {eid}: Prüfung älter als 90 Tage – neu prüfen")
            if "--offline" in sys.argv:  # in GitHub Actions als Warnung sichtbar
                print(f"::warning::{eid}: Prüfung älter als 90 Tage")
        for t in x.get("termine", []):
            if not datum(t.get("datum")) or not t.get("was"):
                fehler.append(f"{eid}: Termin unvollständig {t}")
        qs = x.get("quellen", [])
        if qs and not any(q.get("typ") == "primär" for q in qs):
            fehler.append(f"{eid}: keine Primärquelle")
        for q in qs:
            if not str(q.get("url", "")).startswith("https://"):
                fehler.append(f"{eid}: Quelle ohne https-Link »{q.get('titel')}«")
    return fehler


def pruefe_link(url: str) -> tuple[str, str | None]:
    import time
    import requests
    for versuch in (1, 2):  # ein zweiter Versuch bei Zeitüberschreitung oder Verbindungsabbruch
        try:
            r = requests.get(url, headers=HEADERS, timeout=30, allow_redirects=True, stream=True)
            r.close()
            if r.status_code in (401, 403, 429):
                return url, f"WARN HTTP {r.status_code} – Seite sperrt automatische Abrufe, im Browser prüfen"
            if r.status_code >= 400:
                return url, f"HTTP {r.status_code}"
            return url, None
        except requests.RequestException as ex:
            if versuch == 2:
                host = url.split("/")[2].lower()
                if (os.environ.get("GITHUB_ACTIONS") == "true"
                        and isinstance(ex, (requests.ConnectTimeout, requests.ConnectionError))
                        and any(host == d or host.endswith("." + d) for d in SPERRT_RECHENZENTREN)):
                    return url, (f"WARN {type(ex).__name__} – Portal sperrt Verbindungen aus Rechenzentren "
                                 "außerhalb Deutschlands; lokal prüfen")
                return url, type(ex).__name__
            time.sleep(5)


def speichere_linkstatus(ergebnisse: list[tuple[str, str | None]]) -> None:
    """Ergebnis der automatischen Linkprüfung für die Quellen-Seite festhalten.

    aktiv  = automatischer Abruf funktioniert
    gesperrt = Quelle sperrt automatische Abrufe/Rechenzentren (Inhalt manuell geprüft)
    fehler = Link nicht erreichbar oder tot → aussortieren bzw. Ersatz suchen
    """
    try:
        from zoneinfo import ZoneInfo
        jetzt = datetime.now(ZoneInfo("Europe/Berlin")).strftime("%d.%m.%Y %H:%M Uhr")
    except Exception:
        jetzt = datetime.utcnow().strftime("%d.%m.%Y %H:%M UTC")
    links = {}
    for url, befund in ergebnisse:
        if not befund:
            links[url] = {"status": "aktiv"}
        elif befund.startswith("WARN"):
            links[url] = {"status": "gesperrt", "detail": befund[5:]}
        else:
            links[url] = {"status": "fehler", "detail": befund}
    ort = "GitHub Actions (Rechenzentrum USA)" if os.environ.get("GITHUB_ACTIONS") == "true" else "lokal"
    out = {"geprueft": jetzt, "ort": ort, "links": links}
    (ROOT / "data" / "linkstatus.json").write_text(
        json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8", newline="\n")
    print(f"Linkstatus gespeichert ({ort}): data/linkstatus.json")


def main() -> int:
    entries = json.loads((ROOT / "data" / "entries.json").read_text(encoding="utf-8-sig"))
    fehler = pruefe_daten(entries)
    print(f"Datenprüfung: {len(entries)} Einträge, {len(fehler)} Fehler")
    if "--offline" not in sys.argv:
        urls = sorted({q["url"] for x in entries for q in x.get("quellen", [])})
        with ThreadPoolExecutor(max_workers=8) as pool:
            ergebnisse = list(pool.map(pruefe_link, urls))
        kaputt = [(u, f) for u, f in ergebnisse if f and not f.startswith("WARN")]
        warn = [(u, f[5:]) for u, f in ergebnisse if f and f.startswith("WARN")]
        print(f"Linkprüfung: {len(urls)} Links, {len(kaputt)} nicht erreichbar, {len(warn)} Hinweise")
        fehler += [f"Link {f}: {u}" for u, f in kaputt]
        for u, f in warn:
            print(f"  ! {f}: {u}")
        if os.environ.get("GITHUB_ACTIONS") == "true" or "--save" in sys.argv:
            speichere_linkstatus(ergebnisse)
    for f in fehler:
        print("  ✗", f)
    if not fehler:
        print("  ✓ alles in Ordnung")
    if os.environ.get("GITHUB_ACTIONS") == "true":
        # Als Anmerkungen ausgeben: auf der Seite des Laufs auch ohne Anmeldung sichtbar
        for f in fehler:
            print(f"::error::{f}")
        if "--offline" not in sys.argv:
            for u, f in warn:
                print(f"::warning::{f}: {u}")
    return 1 if fehler else 0


if __name__ == "__main__":
    sys.exit(main())
