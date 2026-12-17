"""Filter, die Anzeigen aussortieren, die keinen fairen Preisvergleich erlauben."""

from __future__ import annotations

import re
from collections import Counter
from typing import Iterable, List, Sequence, Tuple

# Werden nur im TITEL gesucht (Wortgrenzen). In Beschreibungen stehen oft
# Sätze wie "nicht defekt" oder "keine Kratzer", daher dort nicht.
STANDARD_AUSSCHLUSS = [
    # Zustand / kein normales Angebot
    "defekt", "kaputt", "bastler", "bastlerware", "für bastler", "ersatzteil",
    "ersatzteile", "ersatzteilspender", "teildefekt", "displayschaden",
    "wasserschaden", "gesperrt", "icloud gesperrt", "simlock",
    # Gesuche / Tausch
    "suche", "gesucht", "tausche", "tausch", "kaufe",
    # Zubehör statt Artikel
    "hülle für", "case für", "cover für", "panzerglas", "schutzfolie",
    "schutzglas", "ladekabel", "leerkarton", "nur karton", "originalkarton",
    "nur ovp", "attrappe", "dummy",
]

_NICHT_ALNUM = re.compile(r"[^0-9a-zäöüß]+")


def _kompakt(text: str) -> str:
    """'iPhone 13 (128 GB)' -> 'iphone13128gb' – macht '128GB' == '128 GB'."""
    return _NICHT_ALNUM.sub("", text.lower())


def _begriff_regex(begriffe: Sequence[str]) -> re.Pattern | None:
    begriffe = [b.strip().lower() for b in begriffe if b and b.strip()]
    if not begriffe:
        return None
    teile = [r"\b" + r"\s+".join(map(re.escape, b.split())) + r"\b" for b in begriffe]
    return re.compile("|".join(teile), re.IGNORECASE)


def suchwoerter(suchbegriff: str) -> List[str]:
    return [w for w in (_kompakt(t) for t in suchbegriff.split()) if w]


def ist_relevant(titel: str, woerter: Sequence[str]) -> bool:
    """Alle Wörter der Suche müssen im Titel vorkommen (Leerzeichen egal)."""
    k = _kompakt(titel)
    return all(w in k for w in woerter)


def filtern(
    anzeigen: Iterable[dict],
    suchbegriff: str = "",
    ausschluss: Sequence[str] = (),
    standardfilter: bool = True,
    titel_muss_passen: bool = True,
    nur_privat: bool = False,
    ignoriere_ids: Sequence[str] = (),
) -> Tuple[List[dict], Counter]:
    """Gibt (behaltene Anzeigen, Zähler der Aussortier-Gründe) zurück."""
    regex = _begriff_regex(STANDARD_AUSSCHLUSS if standardfilter else [])
    # Eigene Ausschlüsse ohne Wortgrenzen, damit "pro" auch "iPhone 13Pro" trifft
    eigene = [k for k in (_kompakt(b) for b in ausschluss) if k]
    woerter = suchwoerter(suchbegriff) if titel_muss_passen else []
    ignoriere = {str(i) for i in ignoriere_ids}

    behalten: List[dict] = []
    gruende: Counter = Counter()
    gesehen = set()
    for a in anzeigen:
        titel = a.get("title") or ""
        preis = a.get("price")
        typ = (a.get("price_type") or "").upper()
        if str(a.get("id")) in ignoriere:
            continue
        if typ in ("FREE", "GIVE_AWAY"):
            gruende["zu verschenken"] += 1
            continue
        if not preis or preis <= 1:
            gruende["ohne Preis"] += 1
            continue
        if nur_privat and (a.get("poster_type") or "").upper() == "COMMERCIAL":
            gruende["gewerblich"] += 1
            continue
        if regex and regex.search(titel):
            gruende["Stichwort im Titel"] += 1
            continue
        if eigene and any(k in _kompakt(titel) for k in eigene):
            gruende["eigener Ausschluss"] += 1
            continue
        if woerter and not ist_relevant(titel, woerter):
            gruende["Titel passt nicht"] += 1
            continue
        # Doppelt eingestellte Anzeigen (gleicher Titel + Preis) nur einmal zählen
        schluessel = (_kompakt(titel), round(float(preis)))
        if schluessel in gesehen:
            gruende["Duplikat"] += 1
            continue
        gesehen.add(schluessel)
        behalten.append(a)
    return behalten, gruende


def ist_vb(anzeige: dict) -> bool:
    """Verhandlungsbasis? (Die App-API nennt VB mit Betrag 'PLEASE_CONTACT'/'NEGOTIABLE'.)"""
    return (anzeige.get("price_type") or "").upper() in ("PLEASE_CONTACT", "NEGOTIABLE")
