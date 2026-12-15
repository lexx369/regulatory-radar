"""Baut die statische Seite aus data/entries.json und data/feed.json nach docs/.

Nur Einträge mit "geprueft": true werden veröffentlicht. Ungeprüfte Einträge
werden beim Bauen gemeldet und übersprungen.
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
    "autor": "Alexej S.",  # erscheint im Footer – bewusst abgekürzt
    "profil": "https://github.com/lexx369",
}

RELEVANZ_TEXT = {"hoch": "Relevanz hoch", "mittel": "Relevanz mittel", "niedrig": "Relevanz niedrig"}
EBENEN = ["Unternehmen", "Produkt", "Kunden & Markt"]
NAV = [("index.html", "Überblick"), ("alle.html", "Alle Anforderungen"),
       ("eingang.html", "Eingang"), ("methodik.html", "Methodik"), ("quellen.html", "Quellen")]

# Herausgeber nach Domain – für die Quellenübersicht
HERAUSGEBER = [
    ("eur-lex.europa.eu", "Europäische Union – Amtsblatt (EUR-Lex)"),
    ("europa.eu", "Europäische Kommission"),
    ("gesetze-im-internet.de", "Bundesrecht (gesetze-im-internet.de)"),
    ("bundesregierung.de", "Bundesregierung"),
    ("bundesnetzagentur.de", "Bundesnetzagentur"),
    ("bsi.bund.de", "Bundesamt für Sicherheit in der Informationstechnik (BSI)"),
    ("iso.org", "Normungsgremien (ISO, IEC, CEN-CENELEC, VDE)"),
    ("iec.ch", "Normungsgremien (ISO, IEC, CEN-CENELEC, VDE)"),
    ("cencenelec.eu", "Normungsgremien (ISO, IEC, CEN-CENELEC, VDE)"),
    ("vde.com", "Normungsgremien (ISO, IEC, CEN-CENELEC, VDE)"),
    ("heise.de", "Fachpresse, Kammern und Kanzleien"),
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
<title>{e(title)} · {e(SITE['name'])}</title>
<meta name="description" content="Kuratierte Übersicht gesetzlicher, regulatorischer und normativer Anforderungen für Hersteller von Smart-Metering- und Steuertechnik – mit Quelle und Prüfdatum.">
<link rel="stylesheet" href="assets/style.css"></head>
<body>
<header class="top"><div class="wrap"><a class="brand" href="index.html">{e(SITE['name'])} <span>· {e(SITE['claim'])}</span></a>
<nav class="nav">{nav}</nav></div></header>
<main class="wrap">{body}</main>
<footer class="wrap">Privates, nicht kommerzielles Projekt von <a href="{e(SITE['profil'])}">{e(SITE['autor'])}</a> · Stand {e(stand)} ·
Keine Rechtsberatung – maßgeblich ist immer der verlinkte Originaltext. Jeder Eintrag nennt seine Primärquelle und das Datum der letzten Prüfung.</footer>
{TAGE_JS}
</body></html>"""


def card(x: dict) -> str:
    termine = "".join(
        f"<li><span>{fmt(t['datum'])}</span><span>{e(t['was'])}</span></li>" for t in sorted(x.get("termine", []), key=lambda t: t["datum"])
    )
    quellen = " · ".join(f'<a href="{e(q["url"])}">{e(q["titel"])}</a>' for q in x["quellen"])
    controls = ", ".join(x.get("iso27001", []))
    return f"""<article class="card" id="{e(x['id'])}">
<div class="meta"><span class="pill {e(x['relevanz'])}">{RELEVANZ_TEXT[x['relevanz']]}</span>
<span class="pill">{e(x['ebene'])}</span><span class="pill">{e(x['status'])}</span><span class="pill">{e(x['art'])}</span></div>
<h3>{e(x['titel'])}</h3><div class="sub">{e(x['fundstelle'])}</div>
<p>{e(x['kurz'])}</p>
<div class="box why"><b>Warum relevant</b>{e(x['warum'])}</div>
{f'<ul class="dates">{termine}</ul>' if termine else ''}
<div class="box"><b>Was das ISMS tun sollte</b>{e(x['isms'])}{f' <br><small>ISO/IEC 27001: {e(controls)}</small>' if controls else ''}</div>
{f'<div class="box open"><b>Noch offen – beobachten</b>{e(x["offen"])}</div>' if x.get("offen") else ''}
<div class="src">Quelle: {quellen}<br>Geprüft am {fmt(x['geprueft_am'])}</div>
</article>"""


def tage_text(delta: int) -> str:
    if delta < 0:
        return "vorbei"
    return "heute" if delta == 0 else ("morgen" if delta == 1 else f"in {delta} Tagen")


# Die Seite wird nur einmal täglich gebaut (und GitHub startet geplante Läufe oft
# Stunden zu spät). Damit »in X Tagen« trotzdem immer stimmt, rechnet der Browser
# die Abstände beim Laden anhand des heutigen Datums neu. Ohne JavaScript bleibt
# der Wert vom letzten Bau stehen.
TAGE_JS = """<script>
(function(){
  var n=new Date(), h=Date.UTC(n.getFullYear(),n.getMonth(),n.getDate());
  function tage(s){var p=s.split('-');return Math.round((Date.UTC(+p[0],p[1]-1,+p[2])-h)/864e5);}
  function txt(t){return t<0?'vorbei':t===0?'heute':t===1?'morgen':'in '+t+' Tagen';}
  document.querySelectorAll('[data-datum]').forEach(function(el){
    var t=tage(el.getAttribute('data-datum')); el.textContent=txt(t);
    if(el.parentNode&&el.parentNode.classList) el.parentNode.classList.toggle('past',t<0);
  });
  document.querySelectorAll('[data-naechste]').forEach(function(el){
    var k=el.getAttribute('data-naechste').split(' ').filter(function(s){return s&&tage(s)>=0;});
    el.textContent=k.length?txt(tage(k[0])):'–';
  });
})();
</script>"""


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
        when = tage_text(delta)
        out.append(
            f'<div class="tl{" past" if delta < 0 else ""}"><div class="d">{td.strftime("%d.%m.%Y")}</div>'
            f'<div class="w">{e(t["was"])}<small><a href="alle.html#{e(x["id"])}">{e(x["kurztitel"])}</a></small></div>'
            f'<div class="in" data-datum="{td.isoformat()}">{when}</div></div>'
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
    naechste = tage_text((upcoming[0] - today).days) if upcoming else "–"
    alle_termine = " ".join(sorted({u.isoformat() for u in upcoming}))

    index = f"""
<section class="hero"><h1>Welche Regeln kommen auf Hersteller von Smart-Metering-Technik zu?</h1>
<p>Gesetze, Regulierung und Normen für Smart-Meter-Gateways, Steuerboxen und die Unternehmens-IT dahinter – einfach erklärt, mit Frist, Primärquelle und dem, was ein ISMS daraus machen sollte.</p>
<div class="stand">Stand {stand_txt} · jeder Eintrag einzeln gegen die Originalquelle geprüft</div></section>
<div class="stats">
<div class="stat"><b>{len(entries)}</b><small>Anforderungen beobachtet</small></div>
<div class="stat"><b>{len(hoch)}</b><small>mit hoher Relevanz</small></div>
<div class="stat"><b data-naechste="{alle_termine}">{naechste}</b><small>bis zur nächsten Frist</small></div>
<div class="stat"><b>{sum(1 for i in feed.get('items', []) if i.get('stufe') == 'Kern')}</b><small>Meldungen zu Kernthemen im <a href="eingang.html">Eingang</a></small></div></div>
<h2 class="sec">Fristen auf einen Blick</h2><p class="sec">Was in den nächsten zwei Jahren wirksam wird.</p>
{timeline(entries, today)}
<h2 class="sec">Hohe Relevanz</h2><p class="sec">Wirkt direkt auf Produkt oder Unternehmen – <a href="methodik.html">wie die Relevanz bewertet wird</a>.</p>
<div class="grid">{''.join(card(x) for x in hoch)}</div>"""

    alle_body = '<section class="hero"><h1>Alle Anforderungen</h1><p>Nach Ebene sortiert: was für das Unternehmen gilt, was für die Produkte – und was Kunden aus ihren eigenen Pflichten weitergeben.</p></section>'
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
    status = " · ".join(e(s) for s in feed.get("quellen", []))
    eingang = f"""<section class="hero"><h1>Eingang</h1>
<p>Automatisch gesammelte Meldungen der letzten 60 Tage aus offiziellen Newsfeeds, gefiltert nach Stichworten. <b>Ungeprüft</b> – erst nach Bewertung gegen die Primärquelle wird daraus ein Eintrag.</p>
<div class="stand">Zuletzt abgerufen: {e(feed.get('aktualisiert') or '–')}</div></section>
<h2 class="sec">Kernthemen</h2><p class="sec">Smart Metering, Messstellenbetrieb, § 14a, CRA, NIS2, KRITIS, IT-Sicherheitskatalog, TR-03109.</p>
{tabelle(kern)}
<h2 class="sec">Umfeld</h2><p class="sec">Energierecht, Zertifizierung, Datenschutz und weitere Digitalregulierung – zur Beobachtung.</p>
{tabelle(umfeld)}
<p class="sec" style="margin-top:18px">Abgerufene Feeds (Treffer): {status}</p>"""

    methodik = (DATA / "methodik.html").read_text(encoding="utf-8") if (DATA / "methodik.html").exists() else "<p>folgt</p>"

    # Quellenübersicht: jede URL einmal, mit den Einträgen, die sie belegen
    linkstatus = load("linkstatus.json", {"links": {}})

    def badge(url: str, manuell: str | None = None) -> str:
        st = linkstatus.get("links", {}).get(url, {}).get("status")
        if st == "aktiv":
            return '<span class="st ok">Schnittstelle aktiv</span>'
        if st == "gesperrt":
            zusatz = f"<small>manuell geprüft am {fmt(manuell)}</small>" if manuell else ""
            return f'<span class="st off">Schnittstelle nicht verfügbar</span>{zusatz}'
        if st == "fehler":
            return '<span class="st off">Link nicht erreichbar – prüfen</span>'
        return '<span class="st na">noch nicht geprüft</span>'

    by_url: dict[str, dict] = {}
    for x in entries:
        for q in x["quellen"]:
            s = by_url.setdefault(q["url"], {**q, "belegt": []})
            s["belegt"].append(x)
    groups: dict[str, list] = {}
    for s in by_url.values():
        groups.setdefault(herausgeber(s["url"]), []).append(s)
    order = [n for _, n in HERAUSGEBER] + ["Fachpresse, Kammern und Kanzleien"]
    n_prim = sum(1 for s in by_url.values() if s["typ"] == "primär")
    quellen_body = f"""<section class="hero"><h1>Quellen</h1>
<p>Woher jede Aussage auf dieser Seite stammt. {len(by_url)} Quellen, davon {n_prim} Primärquellen – Gesetze, Amtsblatt, Behörden und Normungsgremien. Fachpresse dient nur zur Einordnung. Weiter unten: die <a href="#feeds">automatisch beobachteten Newsfeeds</a>.</p>
<p class="legend"><span class="st ok">Schnittstelle aktiv</span> der tägliche Job erreicht die Quelle automatisch &nbsp;·&nbsp; <span class="st off">Schnittstelle nicht verfügbar</span> die Quelle sperrt automatische Abrufe – der Inhalt wurde manuell geprüft.</p>
<div class="stand">Letzte automatische Linkprüfung: {e(linkstatus.get("geprueft", "–"))} ({e(linkstatus.get("ort", "–"))})</div></section>"""
    seen = set()
    for g in order:
        if g in seen or g not in groups:
            continue
        seen.add(g)

        def belegt(s: dict) -> str:
            return ", ".join('<a href="alle.html#%s">%s</a>' % (e(x["id"]), e(x["kurztitel"])) for x in s["belegt"])

        rows = "".join(
            f'<tr><td><a href="{e(s["url"])}">{e(s["titel"])}</a></td>'
            f'<td>{"Primärquelle" if s["typ"] == "primär" else "Einordnung"}</td>'
            f"<td>{belegt(s)}</td>"
            f"<td>{badge(s['url'], max(x['geprueft_am'] for x in s['belegt']))}</td></tr>"
            for s in sorted(groups[g], key=lambda s: s["titel"])
        )
        quellen_body += f'<h2 class="sec">{e(g)}</h2><table><thead><tr><th>Quelle</th><th>Art</th><th>Belegt</th><th>Automatischer Abruf</th></tr></thead><tbody>{rows}</tbody></table>'

    # Zweiter Teil: automatisch beobachtete Newsfeeds (aus data/feed.json)
    def feed_status(f: dict) -> str:
        if f.get("ok"):
            return f'<span class="st ok">Schnittstelle aktiv</span><small>{f.get("treffer", 0)} Meldungen</small>'
        return '<span class="st off">Schnittstelle nicht verfügbar</span><small>bisherige Meldungen behalten</small>'

    feed_rows = "".join(
        f'<tr><td><a href="{e(f["url"])}">{e(f["name"])}</a></td><td>{e(herausgeber(f["url"]))}</td>'
        f'<td>{e(f["filter"])}</td>'
        f'<td>{feed_status(f)}</td></tr>'
        for f in feed.get("feeds", [])
    ) or '<tr><td colspan="4">Noch kein Abruf.</td></tr>'
    quellen_body += f"""<h2 class="sec" id="feeds">Automatisch beobachtete Newsfeeds</h2>
<p class="sec">Diese Feeds werden jeden Morgen um 06:15 Uhr abgerufen und nach Stichworten gefiltert. Treffer der letzten {e(feed.get('tage', 60))} Tage erscheinen ungeprüft im <a href="eingang.html">Eingang</a> – sie belegen keine Aussage, sondern sind Hinweise, die erst gegen die Primärquelle geprüft werden. Letzter Abruf: {e(feed.get('aktualisiert') or '–')}.</p>
<table><thead><tr><th>Feed</th><th>Herausgeber</th><th>Filter</th><th>Automatischer Abruf</th></tr></thead><tbody>{feed_rows}</tbody></table>"""

    OUT.mkdir(exist_ok=True)
    for fn, title, body in [
        ("index.html", "Überblick", index),
        ("alle.html", "Alle Anforderungen", alle_body),
        ("eingang.html", "Eingang", eingang),
        ("methodik.html", "Methodik", methodik),
        ("quellen.html", "Quellen", quellen_body),
    ]:
        (OUT / fn).write_text(page(title, fn, body, stand_txt), encoding="utf-8", newline="\n")
    print(f"gebaut: {len(entries)} Einträge veröffentlicht, {len(items)} Meldungen im Eingang")
    if skipped:
        print(f"übersprungen (noch nicht geprüft): {', '.join(skipped)}")


if __name__ == "__main__":
    main()
