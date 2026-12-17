"""Kommandozeile: marktpreis "iPhone 13 128GB" --preis 450"""

from __future__ import annotations

import argparse
import json
import sys
from typing import List, Optional

from . import filters, source, stats


def _eur(x: float) -> str:
    return f"{x:,.0f} €".replace(",", ".")


def _histogramm(preise: List[float], markierung: Optional[float], bins: int = 10, breite: int = 30) -> List[str]:
    lo, hi = min(preise), max(preise)
    if hi == lo:
        return [f"  {_eur(lo):>9}  {'█' * breite} {len(preise)}"]
    schritt = (hi - lo) / bins
    zaehler = [0] * bins
    for p in preise:
        zaehler[min(int((p - lo) / schritt), bins - 1)] += 1
    m = max(zaehler)
    zeilen = []
    for i, c in enumerate(zaehler):
        a, b = lo + i * schritt, lo + (i + 1) * schritt
        balken = "█" * round(breite * c / m) if c else ""
        hier = markierung is not None and (a <= markierung < b or (i == bins - 1 and markierung == b))
        zeilen.append(f"  {_eur(a):>9} – {_eur(b):>9}  {balken:<{breite}} {c:>3}{'  ◄ dein Preis' if hier else ''}")
    if markierung is not None and not lo <= markierung <= hi:
        zeilen.append(f"  (dein Preis {_eur(markierung)} liegt außerhalb aller Angebote)")
    return zeilen


def parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(
        prog="marktpreis",
        description="Schätzt den Marktpreis eines Artikels auf kleinanzeigen.de "
                    "und zeigt, wo ein Preis im Markt liegt.",
    )
    p.add_argument("suchbegriff", nargs="?", help='z. B. "iPhone 13 128GB" (bei --anzeige optional)')
    p.add_argument("--preis", "-p", type=float, help="Preis, der eingeordnet werden soll")
    p.add_argument("--anzeige", "-a", metavar="ID|URL",
                   help="Konkrete Anzeige einordnen (Preis und ggf. Suchbegriff werden daraus übernommen)")
    p.add_argument("--ort", help="Ort oder PLZ (Standard: ganz Deutschland)")
    p.add_argument("--radius", type=int, metavar="KM", help="Umkreis in km um --ort")
    p.add_argument("--kategorie", help='Kategorie-Name oder -ID, z. B. "Handy & Telefon"')
    p.add_argument("--seiten", type=int, default=4, help="Ergebnisseiten à 50 Anzeigen (Standard: 4)")
    p.add_argument("--min-preis", type=int, help="Serverseitiger Mindestpreis (hilft gegen Zubehör)")
    p.add_argument("--max-preis", type=int)
    p.add_argument("--ohne", "-x", action="append", default=[], metavar="BEGRIFF",
                   help='Zusätzlich ausschließen (Titel), mehrfach oder kommagetrennt, z. B. -x pro,max')
    p.add_argument("--keine-standardfilter", action="store_true",
                   help="Standard-Ausschlüsse (defekt, Suche, Tausch, Zubehör …) abschalten")
    p.add_argument("--alle-titel", action="store_true",
                   help="Nicht verlangen, dass alle Suchwörter im Titel stehen")
    p.add_argument("--ausreisser-behalten", action="store_true", help="Statistischen Ausreißerfilter abschalten")
    p.add_argument("--nur-privat", action="store_true", help="Gewerbliche Anbieter ignorieren")
    p.add_argument("--treffer", type=int, default=0, metavar="N", help="N Vergleichsanzeigen auflisten")
    p.add_argument("--speichern", metavar="DATEI", help="Rohdaten der Suche als JSON speichern")
    p.add_argument("--aus-datei", metavar="DATEI", help="Gespeicherte JSON statt Live-Suche verwenden")
    p.add_argument("--json", action="store_true", help="Ergebnis als JSON ausgeben")
    return p


def auswerten(args, anzeigen: List[dict], ziel: Optional[dict] = None) -> dict:
    ohne = [t for s in args.ohne for t in s.split(",")]
    behalten, gruende = filters.filtern(
        anzeigen,
        suchbegriff=args.suchbegriff,
        ausschluss=ohne,
        standardfilter=not args.keine_standardfilter,
        titel_muss_passen=not args.alle_titel,
        nur_privat=args.nur_privat,
        ignoriere_ids=[ziel["id"]] if ziel else [],
    )
    preise = [float(a["price"]) for a in behalten]
    if args.ausreisser_behalten:
        rein, raus = sorted(preise), []
    else:
        rein, raus = stats.ausreisser_entfernen(preise)
    if raus:
        gruende["Preis-Ausreißer"] += len(raus)
    raus_set = list(raus)
    vergleich = []
    for a in sorted(behalten, key=lambda a: a["price"]):
        if float(a["price"]) in raus_set:
            raus_set.remove(float(a["price"]))
            continue
        vergleich.append(a)

    ergebnis = {
        "suchbegriff": args.suchbegriff,
        "gefunden": len(anzeigen),
        "ausgewertet": len(rein),
        "aussortiert": dict(gruende),
        "anteil_vb": round(100 * sum(filters.ist_vb(a) for a in vergleich) / len(vergleich), 1) if vergleich else None,
        "statistik": None,
        "preis": args.preis,
        "perzentil": None,
        "einschaetzung": None,
        "abweichung_median_prozent": None,
        "anzeige": ziel,
        "vergleich": vergleich,
    }
    if not rein:
        return ergebnis
    z = stats.zusammenfassen(rein)
    ergebnis["statistik"] = z.to_dict()
    if args.preis is not None:
        ergebnis["perzentil"] = round(stats.perzentilrang(rein, args.preis), 1)
        label, text = stats.einschaetzung(args.preis, z)
        ergebnis["einschaetzung"] = {"label": label, "text": text}
        ergebnis["abweichung_median_prozent"] = round(100 * (args.preis / z.median - 1), 1)
    return ergebnis


def ausgeben(e: dict, treffer: int = 0) -> str:
    out = []
    if e["anzeige"]:
        a = e["anzeige"]
        out.append(f"Anzeige: {a['title']} – {_eur(a['price']) if a.get('price') else 'ohne Preis'}")
        if a.get("url"):
            out.append(f"         {a['url']}")
    gr = ", ".join(f"{n} {g}" for g, n in sorted(e["aussortiert"].items(), key=lambda x: -x[1]))
    out.append(f'Suche "{e["suchbegriff"]}": {e["gefunden"]} Anzeigen gefunden, {e["ausgewertet"]} ausgewertet'
               + (f" (aussortiert: {gr})" if gr else ""))
    z = e["statistik"]
    if not z:
        out.append("Zu wenige passende Anzeigen für eine Einschätzung. Suchbegriff lockern oder --alle-titel probieren.")
        return "\n".join(out)
    if z["anzahl"] < 10:
        out.append(f"Achtung: nur {z['anzahl']} Vergleichsangebote, die Werte sind entsprechend unsicher.")
    out.append("")
    out.append(f"Marktpreis (Median): {_eur(z['median'])}")
    out.append(f"  Übliche Spanne (25–75 %): {_eur(z['p25'])} – {_eur(z['p75'])}")
    out.append(f"  Weite Spanne   (10–90 %): {_eur(z['p10'])} – {_eur(z['p90'])}")
    out.append(f"  Min / Max: {_eur(z['minimum'])} / {_eur(z['maximum'])}   Mittelwert: {_eur(z['mittelwert'])}")
    if e["anteil_vb"] is not None:
        out.append(f"  {e['anteil_vb']:.0f} % der Angebote sind VB – tatsächliche Verkaufspreise liegen meist etwas darunter.")
    if e["preis"] is not None:
        out.append("")
        abw = e["abweichung_median_prozent"]
        out.append(f"Dein Preis {_eur(e['preis'])}: Perzentil {e['perzentil']:.0f} "
                   f"→ {e['perzentil']:.0f} % der Angebote sind günstiger ({abw:+.0f} % zum Median)")
        out.append(f"Einschätzung: {e['einschaetzung']['label'].upper()} – {e['einschaetzung']['text']}")
    out.append("")
    out.extend(_histogramm([a["price"] for a in e["vergleich"]], e["preis"]))
    if treffer:
        out.append("")
        v = e["vergleich"]
        idx = sorted(range(len(v)), key=lambda i: abs(v[i]["price"] - (e["preis"] or z["median"])))[:treffer]
        out.append(f"Vergleichsanzeigen (nächste am {'Preis' if e['preis'] is not None else 'Median'}):")
        for i in sorted(idx, key=lambda i: v[i]["price"]):
            a = v[i]
            vb = " VB" if filters.ist_vb(a) else ""
            out.append(f"  {_eur(a['price']):>9}{vb:<3}  {a['title'][:60]:<60}  {a.get('url') or ''}")
    return "\n".join(out)


def main(argv: Optional[List[str]] = None) -> int:
    args = parser().parse_args(argv)
    ziel = None
    if args.anzeige:
        ziel = source.anzeige_laden(args.anzeige)
        if args.preis is None:
            args.preis = ziel.get("price")
        if not args.suchbegriff:
            args.suchbegriff = ziel["title"]
            print(f'Hinweis: Suche mit dem Anzeigentitel "{ziel["title"]}". '
                  "Ein kürzerer eigener Suchbegriff liefert oft mehr Vergleiche.", file=sys.stderr)
    if not args.suchbegriff:
        parser().error("Suchbegriff oder --anzeige angeben")

    if args.aus_datei:
        anzeigen = source.aus_datei(args.aus_datei)
    else:
        anzeigen = source.suchen(args.suchbegriff, ort=args.ort, radius_km=args.radius, seiten=args.seiten,
                                 kategorie=args.kategorie, min_preis=args.min_preis, max_preis=args.max_preis)
    if args.speichern:
        source.in_datei(args.speichern, args.suchbegriff, anzeigen)

    e = auswerten(args, anzeigen, ziel)
    if args.json:
        print(json.dumps(e, ensure_ascii=False, indent=2))
    else:
        print(ausgeben(e, args.treffer))
    return 0 if e["statistik"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
