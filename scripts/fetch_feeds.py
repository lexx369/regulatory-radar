"""Holt Meldungen aus offiziellen Newsfeeds und filtert sie nach Stichworten.

Ergebnis: data/feed.json – Grundlage der Seite »Eingang«. Alles hier ist ungeprüft;
erst nach Bewertung wird daraus ein Eintrag in data/entries.json.
Aufruf:  python scripts/fetch_feeds.py
"""
from __future__ import annotations

import html
import json
import re
import time
import xml.etree.ElementTree as ET
from datetime import datetime, timedelta, timezone
from email.utils import parsedate_to_datetime
from pathlib import Path

import requests

ROOT = Path(__file__).resolve().parent.parent
HEADERS = {"User-Agent": "Mozilla/5.0 (compatible; regulatory-radar/1.0)"}
TAGE = 60          # wie weit zurück
MAX_ITEMS = 80

# (Name, URL, nur Kernthemen übernehmen?)
FEEDS = [
    ("BSI – Presse", "https://www.bsi.bund.de/SiteGlobals/Functions/RSSFeed/RSSNewsfeed/RSSNewsfeed_Presse_Veranstaltungen.xml?nn=520150", False),
    ("BSI – Produktzertifizierung", "https://www.bsi.bund.de/SiteGlobals/Functions/RSSFeed/RSSNewsfeed/RSSNewsfeed_Produktzertifizierung.xml?nn=520150", False),
    ("BNetzA – Pressemitteilungen", "https://www.bundesnetzagentur.de/SiteGlobals/Functions/RSSFeed/DE/RSSNewsfeed/RSSNewsfeed_Pressemitteilungen.xml?nn=693926", False),
    ("EU-Kommission – Digitalstrategie", "https://digital-strategy.ec.europa.eu/en/rss.xml", False),
    ("heise Security", "https://www.heise.de/security/rss/news-atom.xml", True),
]

# Kernthemen: wirken direkt auf Hersteller von Smart-Metering- und Steuertechnik
KERN = {
    "Smart Meter": r"smart[\s-]?meter|smgw|intelligente[ns]? messsystem",
    "Messstellenbetrieb": r"messstellenbetr|\bmsbg\b|messwesen",
    "§ 14a / Steuerung": r"14a|steuerbare[nr]? verbrauch|netzorientierte steuerung",
    "CRA": r"cyber[\s-]?resilience|\bcra\b",
    "NIS2": r"\bnis[\s-]?2\b|nis2umsucg",
    "KRITIS": r"\bkritis\b|kritis-dachgesetz|kritische[nr]? infrastruktur|critical (entities|infrastructure)",
    "IT-Sicherheitskatalog": r"it-sicherheitskatalog|\b5c enwg",
    "TR-03109": r"tr-?03109|gateway-administrat",
}
# Umfeld: Energie- und Sicherheitsregulierung allgemein
UMFELD = {
    "Data Act": r"data act",
    "Funkanlagen": r"radio equipment|funkanlagen",
    "Zertifizierung": r"eucc|cybersecurity act|common criteria|zertifizier",
    "Energierecht": r"enwg|energiewirtschaftsgesetz|netzbetreiber|grid|energy|energie",
    "Datenschutz": r"dsgvo|gdpr|datenschutz",
    "ENISA": r"enisa",
}


def text(el) -> str:
    raw = "".join(el.itertext()) if el is not None else ""
    return html.unescape(re.sub(r"<[^>]+>", " ", raw)).strip()


def parse_date(s: str) -> datetime | None:
    if not s:
        return None
    s = s.strip()
    try:
        d = parsedate_to_datetime(s)
    except (TypeError, ValueError):
        try:
            d = datetime.fromisoformat(s.replace("Z", "+00:00"))
        except ValueError:
            return None
    return d if d.tzinfo else d.replace(tzinfo=timezone.utc)


def items_from(xml: bytes):
    root = ET.fromstring(xml)
    ns = {"a": "http://www.w3.org/2005/Atom"}
    for it in root.iter("item"):  # RSS 2.0
        yield (text(it.find("title")), text(it.find("link")),
               parse_date(text(it.find("pubDate")) or text(it.find("{http://purl.org/dc/elements/1.1/}date"))),
               text(it.find("description")))
    for it in root.iter("{http://www.w3.org/2005/Atom}entry"):  # Atom
        link = it.find("a:link[@rel='alternate']", ns) or it.find("a:link", ns)
        yield (text(it.find("a:title", ns)), link.get("href", "") if link is not None else "",
               parse_date(text(it.find("a:published", ns)) or text(it.find("a:updated", ns))),
               text(it.find("a:summary", ns)))


def treffer(s: str, muster: dict) -> list[str]:
    return [name for name, rx in muster.items() if re.search(rx, s, re.I)]


def main() -> None:
    grenze = datetime.now(timezone.utc) - timedelta(days=TAGE)
    gesammelt, status = {}, []
    alt_pfad = ROOT / "data" / "feed.json"
    alt = json.loads(alt_pfad.read_text(encoding="utf-8-sig")).get("items", []) if alt_pfad.exists() else []
    feeds_meta = []
    for name, url, nur_kern in FEEDS:
        meta = {"name": name, "url": url, "filter": "nur Kernthemen" if nur_kern else "Kernthemen + Umfeld"}
        feeds_meta.append(meta)
        try:
            for versuch in (1, 2):  # ein zweiter Versuch bei kurzen Aussetzern
                try:
                    r = requests.get(url, headers=HEADERS, timeout=30)
                    r.raise_for_status()
                    break
                except requests.RequestException:
                    if versuch == 2:
                        raise
                    time.sleep(5)
            n = 0
            for titel, link, datum, beschr in items_from(r.content):
                if not link.startswith(("https://", "http://")) or not titel:
                    continue
                if datum and datum < grenze:
                    continue
                inhalt = f"{titel} {beschr}"
                kern, umfeld = treffer(inhalt, KERN), treffer(inhalt, UMFELD)
                if not kern and (nur_kern or not umfeld):
                    continue
                gesammelt.setdefault(link, {
                    "datum": (datum or datetime.now(timezone.utc)).date().isoformat(),
                    "titel": titel[:220], "url": link, "quelle": name,
                    "stufe": "Kern" if kern else "Umfeld", "treffer": kern or umfeld,
                })
                n += 1
            status.append(f"{name}: {n}")
            meta.update(ok=True, treffer=n)
        except (requests.RequestException, ET.ParseError) as ex:
            status.append(f"{name}: FEHLER {type(ex).__name__}")
            # Feed nicht erreichbar: bisherige Meldungen dieses Feeds behalten (sofern noch im Zeitraum)
            behalten = [i for i in alt if i.get("quelle") == name and i.get("datum", "") >= grenze.date().isoformat()]
            for i in behalten:
                gesammelt.setdefault(i["url"], i)
            meta.update(ok=False, treffer=len(behalten), fehler=type(ex).__name__, behalten=True)
    items = sorted(gesammelt.values(), key=lambda i: (i["stufe"] != "Kern", i["datum"]), reverse=False)
    items = sorted(items, key=lambda i: i["datum"], reverse=True)[:MAX_ITEMS]
    try:  # Zeit immer in deutscher Ortszeit ausweisen (GitHub Actions läuft in UTC)
        from zoneinfo import ZoneInfo
        jetzt = datetime.now(ZoneInfo("Europe/Berlin")).strftime("%d.%m.%Y %H:%M Uhr")
    except Exception:
        jetzt = datetime.now(timezone.utc).strftime("%d.%m.%Y %H:%M UTC")
    out = {"aktualisiert": jetzt, "tage": TAGE, "quellen": status, "feeds": feeds_meta, "items": items}
    (ROOT / "data" / "feed.json").write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8", newline="\n")
    print("\n".join(status))
    print(f"{len(items)} Meldungen, davon {sum(i['stufe'] == 'Kern' for i in items)} Kernthemen")


if __name__ == "__main__":
    main()
