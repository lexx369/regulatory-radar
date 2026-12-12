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

## Hinweise

Privates, nicht kommerzielles Projekt. Keine Rechtsberatung – maßgeblich ist immer der verlinkte Originaltext. Normen von ISO und IEC sind kostenpflichtig; hier stehen nur Ausgabestand, Bedeutung und Control-Nummern, keine Normtexte.
