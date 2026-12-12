"""Baut die statische Seite aus data/entries.json und data/feed.json nach docs/.

Nur EintrÃ¤ge mit "geprueft": true werden verÃ¶ffentlicht. UngeprÃ¼fte EintrÃ¤ge
werden beim Bauen gemeldet und Ã¼bersprungen.
Aufruf:  python scripts/build.py
"""
from __future__ import annotations

import json
from datetime import date, datetime
from html import escape
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data"
OUT = ROOT / "docs"

SITE = {
    "name": "Regulatory Radar",
    "claim": "Energie & Smart Metering",
    "autor": "Alexej S.",  # erscheint im Footer â€“ bewusst abgekÃ¼rzt
    "profil": "https://github.com/lexx369",
}

RELEVANZ_TEXT = {"hoch": "Relevanz hoch", "mittel": "Relevanz mittel", "niedrig": "Relevanz niedrig"}
EBENEN = ["Unternehmen", "Produkt", "Kunden & Markt"]
NAV = [("index.html", "Ãœberblick"), ("alle.html", "Alle Anforderungen"),
       ("eingang.html", "Eingang"), ("methodik.html", "Methodik"), ("quellen.html", "Quellen")]

# Herausgeber nach Domain â€“ fÃ¼r die QuellenÃ¼bersicht
HERAUSGEBER = [
    ("eur-lex.europa.eu", "EuropÃ¤ische Union â€“ Amtsblatt (EUR-Lex)"),
    ("europa.eu", "EuropÃ¤ische Kommission"),
    ("gesetze-im-internet.de", "Bundesrecht (gesetze-im-internet.de)"),
    ("bundesregierung.de", "Bundesregierung"),
    ("bundesnetzagentur.de", "Bundesnetzagentur"),
    ("bsi.bund.de", "Bundesamt fÃ¼r Sicherheit in der Informationstechnik (BSI)"),
    ("iso.org", "Normungsgremien (ISO, IEC, CEN-CENELEC, VDE)"),
    ("iec.ch", "Normungsgremien (ISO, IEC, CEN-CENELEC, VDE)"),
    ("cencenelec.eu", "Normungsgremien (ISO, IEC, CEN-CENELEC, VDE)"),
    ("vde.com", "Normungsgremien (ISO, IEC, CEN-CENELEC, VDE)"),
]


def herausgeber(url: str) -> str:
    host = url.split("/")[2].lower()
    for dom, name in HERAUSGEBER:
        if host == dom or host.endswith("." + dom):
            return name
    return "Fachpresse, Kammern und Kanzleien"


def load(name: str, default):
    p = DATA / name
    return json.loads(p.read_text(encoding="utf-8-sig")) if p.exists() else default


def d(s: str) -> date:
    return datetime.strptime(s, "%Y-%m-%d").date()


def fmt(s: str) -> str:
    return d(s).strftime("%d.%m.%Y")


def e(s) -> str:
    return escape(str(s), quote=True)


def page(title: str, active: str, body: str, stand: str) -> str:
    nav = "".join(
        f'<a href="{href}"{" class=on" if href == active else ""}>{e(lbl)}</a>' for href, lbl in NAV
    )
    return f"""<!DOCTYPE html>
<html lang="de"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{e(title)} Â· {e(SITE['name'])}</title>
<meta name="description" content="Kuratierte Ãœbersicht gesetzlicher, regulatorischer und normativer Anforderungen fÃ¼r Hersteller von Smart-Metering- und Steuertechnik â€“ mit Quelle und PrÃ¼fdatum.">
<link rel="stylesheet" href="assets/style.css"></head>
<body>
<header class="top"><div class="wrap"><a class="brand" href="index.html">{e(SITE['name'])} <span>Â· {e(SITE['claim'])}</span></a>
<nav class="nav">{nav}</nav></div></header>
<main class="wrap">{body}</main>
<footer class="wrap">Privates, nicht kommerzielles Projekt von <a href="{e(SITE['profil'])}">{e(SITE['autor'])}</a> Â· Stand {e(stand)} Â·
Keine Rechtsberatung â€“ maÃŸgeblich ist immer der verlinkte Originaltext. Jeder Eintrag nennt seine PrimÃ¤rquelle und das Datum der letzten PrÃ¼fung.</footer>
</body></html>"""


def card(x: dict) -> str:
    termine = "".join(
        f"<li><span>{fmt(t['datum'])}</span><span>{e(t['was'])}</span></li>" for t in sorted(x.get("termine", []), key=lambda t: t["datum"])
    )
    quellen = " Â· ".join(f'<a href="{e(q["url"])}">{e(q["titel"])}</a>' for q in x["quellen"])
    controls = ", ".join(x.get("iso27001", []))
    return f"""<article class="card" id="{e(x['id'])}">
<div class="meta"><span class="pill {e(x['relevanz'])}">{RELEVANZ_TEXT[x['relevanz']]}</span>
<span class="pill">{e(x['ebene'])}</span><span class="pill">{e(x['status'])}</span><span class="pill">{e(x['art'])}</span></div>
<h3>{e(x['titel'])}</h3><div class="sub">{e(x['fundstelle'])}</div>
<p>{e(x['kurz'])}</p>
<div class="box"><b>Warum relevant</b>{e(x['warum'])}</div>
{f'<ul class="dates">{termine}</ul>' if termine else ''}
<div class="box"><b>Was das ISMS tun sollte</b>{e(x['isms'])}{f' <br><small>ISO/IEC 27001: {e(controls)}</small>' if controls else ''}</div>
{f'<div class="box open"><b>Noch offen â€“ beobachten</b>{e(x["offen"])}</div>' if x.get("offen") else ''}
<div class="src">Quelle: {quellen}<br>GeprÃ¼ft am {fmt(x['geprueft_am'])}</div>
</article>"""


def timeline(entries: list[dict], today: date) -> str:
    rows = []
    for x in entries:
        for t in x.get("termine", []):
            td = d(t["datum"])
            if (today - td).days <= 120 and (td - today).days <= 800:
                rows.append((td, t, x))
    rows.sort(key=lambda r: (r[0], r[2]["kurztitel"]))
    out = []
    for td, t, x in rows:
        delta = (td - today).days
        when = "vorbei" if delta < 0 else ("heute" if delta == 0 else f"in {delta} Tagen")
        out.append(
            f'<div class="tl{" past" if delta < 0 else ""}"><div class="d">{td.strftime("%d.%m.%Y")}</div>'
            f'<div class="w">{e(t["was"])}<small><a href="alle.html#{e(x["id"])}">{e(x["kurztitel"])}</a></small></div>'
            f'<div class="in">{when}</div></div>'
        )
    return '<div class="timeline">' + "".join(out) + "</div>"


def main() -> None:
    raw = load("entries.json", [])
    feed = load("feed.json", {"aktualisiert": None, "items": []})
    entries = [x for x in raw if x.get("geprueft")]
    skipped = [x["id"] for x in raw if not x.get("geprueft")]
    today = date.today()
    stand = max((x["geprueft_am"] for x in entries), default=today.isoformat())
    stand_txt = fmt(stand)

    hoch = [x for x in entries if x["relevanz"] == "hoch"]
    upcoming = sorted(
        d(t["datum"]) for x in entries for t in x.get("termine", []) if d(t["datum"]) >= today
    )
    naechste = f"in {(upcoming[0] - today).days} Tagen" if upcoming else "â€“"

    index = f"""
<section class="hero"><h1>Welche Regeln kommen auf Hersteller von Smart-Metering-Technik zu?</h1>
<p>Gesetze, Regulierung und Normen fÃ¼r Smart-Meter-Gateways, Steuerboxen und die Unternehmens-IT dahinter â€“ einfach erklÃ¤rt, mit Frist, PrimÃ¤rquelle und dem, was ein ISMS daraus machen sollte.</p>
<div class="stand">Stand {stand_txt} Â· jeder Eintrag einzeln gegen die Originalquelle geprÃ¼ft</div></section>
<div class="stats">
<div class="stat"><b>{len(entries)}</b><small>Anforderungen beobachtet</small></div>
<div class="stat"><b>{len(hoch)}</b><small>mit hoher Relevanz</small></div>
<div class="stat"><b>{naechste}</b><small>bis zur nÃ¤chsten Frist</small></div>
<div class="stat"><b>{sum(1 for i in feed.get('items', []) if i.get('stufe') == 'Kern')}</b><small>Meldungen zu Kernthemen im <a href="eingang.html">Eingang</a></small></div></div>
<h2 class="sec">Fristen auf einen Blick</h2><p class="sec">Was in den nÃ¤chsten zwei Jahren wirksam wird.</p>
{timeline(entries, today)}
<h2 class="sec">Hohe Relevanz</h2><p class="sec">Wirkt direkt auf Produkt oder Unternehmen â€“ <a href="methodik.html">wie die Relevanz bewertet wird</a>.</p>
<div class="grid">{''.join(card(x) for x in hoch)}</div>"""

    alle_body = '<section class="hero"><h1>Alle Anforderungen</h1><p>Nach Ebene sortiert: was fÃ¼r das Unternehmen gilt, was fÃ¼r die Produkte â€“ und was Kunden aus ihren eigenen Pflichten weitergeben.</p></section>'
    rang = {"hoch": 0, "mittel": 1, "niedrig": 2}
    for eb in EBENEN:
        xs = sorted((x for x in entries if x["ebene"] == eb), key=lambda x: (rang[x["relevanz"]], x["titel"]))
        if xs:
            alle_body += f'<h2 class="sec">{e(eb)}</h2><div class="grid">{"".join(card(x) for x in xs)}</div>'

    items = feed.get("items", [])

    def tabelle(xs: list[dict]) -> str:
        rows = "".join(
            f'<tr><td>{fmt(i["datum"])}</td><td><a href="{e(i["url"])}">{e(i["titel"])}</a></td><td>{e(i["quelle"])}</td><td>{e(", ".join(i.get("treffer", [])))}</td></tr>'
            for i in xs
        ) or '<tr><td colspan="4">Keine Meldungen im Zeitraum.</td></tr>'
        return f"<table><thead><tr><th>Datum</th><th>Meldung</th><th>Quelle</th><th>Stichworte</th></tr></thead><tbody>{rows}</tbody></table>"

    kern = [i for i in items if i.get("stufe") == "Kern"]
    umfeld = [i for i in items if i.get("stufe") != "Kern"]
    status = " Â· ".join(e(s) for s in feed.get("quellen", []))
    eingang = f"""<section class="hero"><h1>Eingang</h1>
<p>Automatisch gesammelte Meldungen der letzten 60 Tage aus offiziellen Newsfeeds, gefiltert nach Stichworten. <b>UngeprÃ¼ft</b> â€“ erst nach Bewertung gegen die PrimÃ¤rquelle wird daraus ein Eintrag.</p>
<div class="stand">Zuletzt abgerufen: {e(feed.get('aktualisiert') or 'â€“')}</div></section>
<h2 class="sec">Kernthemen</h2><p class="sec">Smart Metering, Messstellenbetrieb, Â§ 14a, CRA, NIS2, KRITIS, IT-Sicherheitskatalog, TR-03109.</p>
{tabelle(kern)}
<h2 class="sec">Umfeld</h2><p class="sec">Energierecht, Zertifizierung, Datenschutz und weitere Digitalregulierung â€“ zur Beobachtung.</p>
{tabelle(umfeld)}
<p class="sec" style="margin-top:18px">Abgerufene Feeds (Treffer): {status}</p>"""

    methodik = (DATA / "methodik.html").read_text(encoding="utf-8") if (DATA / "methodik.html").exists() else "<p>folgt</p>"

    # QuellenÃ¼bersicht: jede URL einmal, mit den EintrÃ¤gen, die sie belegen
    by_url: dict[str, dict] = {}
    for x in entries:
        for q in x["quellen"]:
            s = by_url.setdefault(q["url"], {**q, "belegt": []})
            s["belegt"].append(x)
    groups: dict[str, list] = {}
    for s in by_url.values():
        groups.setdefault(herausgeber(s["url"]), []).append(s)
    order = [n for _, n in HERAUSGEBER] + ["Fachpresse, Kammern und Kanzleien"]
    n_prim = sum(1 for s in by_url.values() if s["typ"] == "primÃ¤r")
    quellen_body = f"""<section class="hero"><h1>Quellen</h1>
<p>Woher jede Aussage auf dieser Seite stammt. {len(by_url)} Quellen, davon {n_prim} PrimÃ¤rquellen â€“ Gesetze, Amtsblatt, BehÃ¶rden und Normungsgremien. Fachpresse dient nur zur Einordnung.</p></section>"""
    seen = set()
    for g in order:
        if g in seen or g not in groups:
            continue
        seen.add(g)

        def belegt(s: dict) -> str:
            return ", ".join('<a href="alle.html#%s">%s</a>' % (e(x["id"]), e(x["kurztitel"])) for x in s["belegt"])

        rows = "".join(
            f'<tr><td><a href="{e(s["url"])}">{e(s["titel"])}</a></td>'
            f'<td>{"PrimÃ¤rquelle" if s["typ"] == "primÃ¤r" else "Einordnung"}</td>'
            f"<td>{belegt(s)}</td></tr>"
            for s in sorted(groups[g], key=lambda s: s["titel"])
        )
        quellen_body += f'<h2 class="sec">{e(g)}</h2><table><thead><tr><th>Quelle</th><th>Art</th><th>Belegt</th></tr></thead><tbody>{rows}</tbody></table>'

    OUT.mkdir(exist_ok=True)
    for fn, title, body in [
        ("index.html", "Ãœberblick", index),
        ("alle.html", "Alle Anforderungen", alle_body),
        ("eingang.html", "Eingang", eingang),
        ("methodik.html", "Methodik", methodik),
        ("quellen.html", "Quellen", quellen_body),
    ]:
        (OUT / fn).write_text(page(title, fn, body, stand_txt), encoding="utf-8", newline="\n")
    print(f"gebaut: {len(entries)} EintrÃ¤ge verÃ¶ffentlicht, {len(items)} Meldungen im Eingang")
    if skipped:
        print(f"Ã¼bersprungen (noch nicht geprÃ¼ft): {', '.join(skipped)}")


if __name__ == "__main__":
    main()
