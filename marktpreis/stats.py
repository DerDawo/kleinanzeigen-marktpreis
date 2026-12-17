"""Statistik: Quantile, Perzentilrang, Ausreißerfilter, Einschätzung."""

from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Iterable, List, Sequence, Tuple

QUANTILE = (0.10, 0.25, 0.50, 0.75, 0.90)


def quantil(werte: Sequence[float], q: float) -> float:
    """Quantil mit linearer Interpolation (wie numpy/Excel QUANTIL.INKL)."""
    if not werte:
        raise ValueError("keine Werte")
    s = sorted(werte)
    if len(s) == 1:
        return float(s[0])
    pos = q * (len(s) - 1)
    lo = math.floor(pos)
    hi = math.ceil(pos)
    return s[lo] + (s[hi] - s[lo]) * (pos - lo)


def perzentilrang(werte: Sequence[float], preis: float) -> float:
    """Anteil der Angebote (in %), die günstiger sind als `preis`.

    Gleich teure Angebote zählen zur Hälfte (Mid-Rank), damit ein Preis genau
    auf dem Median auch 50 % ergibt.
    """
    if not werte:
        raise ValueError("keine Werte")
    unter = sum(1 for w in werte if w < preis)
    gleich = sum(1 for w in werte if w == preis)
    return 100.0 * (unter + 0.5 * gleich) / len(werte)


def ausreisser_entfernen(
    preise: Iterable[float], k: float = 1.5, min_anzahl: int = 8
) -> Tuple[List[float], List[float]]:
    """Tukey-Zäune auf logarithmierten Preisen.

    Auf der Log-Skala, weil Preise multiplikativ streuen: Zubehör für 15 € bei
    einem Median von 500 € ist ein Ausreißer, ein Angebot für 700 € eher nicht.
    Unter `min_anzahl` Werten wird nichts entfernt (zu wenig Daten).
    Gibt (behalten, entfernt) zurück.
    """
    preise = [p for p in preise if p > 0]
    if len(preise) < min_anzahl:
        return sorted(preise), []
    logs = [math.log(p) for p in preise]
    q1, q3 = quantil(logs, 0.25), quantil(logs, 0.75)
    iqr = q3 - q1
    lo, hi = q1 - k * iqr, q3 + k * iqr
    behalten = sorted(p for p, l in zip(preise, logs) if lo <= l <= hi)
    entfernt = sorted(p for p, l in zip(preise, logs) if not lo <= l <= hi)
    return behalten, entfernt


@dataclass
class Zusammenfassung:
    anzahl: int
    minimum: float
    maximum: float
    mittelwert: float
    p10: float
    p25: float
    median: float
    p75: float
    p90: float

    def to_dict(self) -> dict:
        return {k: round(v, 2) if isinstance(v, float) else v for k, v in self.__dict__.items()}


def zusammenfassen(preise: Sequence[float]) -> Zusammenfassung:
    if not preise:
        raise ValueError("keine Preise zum Auswerten")
    p10, p25, p50, p75, p90 = (quantil(preise, q) for q in QUANTILE)
    return Zusammenfassung(
        anzahl=len(preise),
        minimum=float(min(preise)),
        maximum=float(max(preise)),
        mittelwert=sum(preise) / len(preise),
        p10=p10, p25=p25, median=p50, p75=p75, p90=p90,
    )


def einschaetzung(preis: float, z: Zusammenfassung) -> Tuple[str, str]:
    """Kurzlabel + Erklärung, wo `preis` relativ zum Markt liegt."""
    if preis < z.p10:
        return ("deutlich unter Markt",
                "günstiger als 90 % der Angebote – Schnäppchen oder Haken (Zustand, Fake?) prüfen")
    if preis < z.p25:
        return ("unter Markt", "im günstigsten Viertel der Angebote")
    if preis <= z.p75:
        seite = "leicht unter" if preis < z.median else ("am" if preis == z.median else "leicht über")
        return ("marktüblich", f"in der mittleren Hälfte der Angebote, {seite} Median")
    if preis <= z.p90:
        return ("über Markt", "im teuersten Viertel der Angebote")
    return ("deutlich über Markt", "teurer als 90 % der Angebote")
