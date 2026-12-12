# Regulatory Radar · Energie & Smart Metering

Kuratierte Übersicht gesetzlicher, regulatorischer und normativer Anforderungen für Hersteller von Smart-Meter-Gateways und Steuertechnik – einfach erklärt, mit Frist, Primärquelle, Prüfdatum und dem, was ein ISMS nach ISO/IEC 27001 daraus machen sollte.

**Website:** https://lexx369.github.io/regulatory-radar/

## Inhalt

- **Überblick** – Fristen der nächsten zwei Jahre und alle Anforderungen mit hoher Relevanz
- **Alle Anforderungen** – nach Ebene: Unternehmen, Produkt, Kunden & Markt
- **Eingang** – automatisch gesammelte, noch ungeprüfte Meldungen aus offiziellen Newsfeeds (BSI, Bundesnetzagentur, EU-Kommission, Fachpresse), täglich aktualisiert
- **Methodik** – Ablauf, Relevanzkriterien und Qualitätsregeln
- **Quellen** – jede Quelle mit Herausgeber und den Einträgen, die sie belegt

## Ablauf

```
Beobachten → Eingang → gegen Primärquelle prüfen → Betroffenheit & Relevanz → Maßnahme im ISMS → Management-Review
```

| Datei | Zweck |
|---|---|
| `data/entries.json` | geprüfte Einträge – nur Einträge mit `"geprueft": true` werden veröffentlicht |
| `scripts/fetch_feeds.py` | holt Newsfeeds und filtert nach Kernthemen und Umfeld → `data/feed.json` |
| `scripts/check.py` | Qualitätsprüfung: Pflichtfelder, Datumsangaben, Primärquelle, Prüfalter ≤ 90 Tage, Erreichbarkeit aller Links |
| `scripts/build.py` | erzeugt die statische Seite in `docs/` |
| `.github/workflows/update.yml` | täglicher Lauf: Feeds holen → prüfen → bauen → veröffentlichen |

Lokal ausführen (Python 3.12, Paket `requests`):

```bash
python scripts/fetch_feeds.py
python scripts/check.py
python scripts/build.py
```

## Betrieb

**Neuer oder geänderter Eintrag:** Aussage gegen die Primärquelle prüfen → Block in `data/entries.json` ergänzen (Pflichtfelder siehe `scripts/check.py`, mindestens eine Quelle mit `"typ": "primär"`, Unklares ins Feld `offen`) → `check.py` und `build.py` ausführen → committen. Vor dem Push `git pull --rebase`, weil der tägliche Lauf eigene Commits erzeugt.

**Täglicher Lauf:** GitHub Actions holt um 05:15 UTC die Newsfeeds, prüft die Daten, baut die Seite und veröffentlicht nur bei Änderungen. Manuell startbar unter *Actions → Täglich aktualisieren → Run workflow*. Ist eine Prüfung älter als 90 Tage, erscheint eine Warnung im Lauf.

**Linkprüfung:** HTTP 403 bei einzelnen Seiten (z. B. iso.org) ist eine Sperre für automatische Abrufe, kein toter Link – solche Links werden als Hinweis ausgewiesen und im Browser bestätigt.

## Hinweise

Privates, nicht kommerzielles Projekt. Keine Rechtsberatung – maßgeblich ist immer der verlinkte Originaltext. Normen von ISO und IEC sind kostenpflichtig; hier stehen nur Ausgabestand, Bedeutung und Control-Nummern, keine Normtexte.
