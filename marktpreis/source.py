"""Datenquelle: kleinanzeigen.de über das inoffizielle `kleinanzeigen-api`-Paket
(https://github.com/monkrel/kleinanzeigen-api), oder eine gespeicherte JSON-Datei."""

from __future__ import annotations

import json
import re
from pathlib import Path
from typing import List, Optional

FELDER = ("id", "title", "description", "price", "price_type", "url", "city",
          "zip_code", "posted", "poster_type", "category_id")

_ID_AUS_URL = re.compile(r"/(\d{6,})-\d+-\d+/?(?:[?#].*)?$")


def anzeigen_id(id_oder_url: str) -> str:
    """'3012345678' oder 'https://www.kleinanzeigen.de/s-anzeige/titel/3012345678-173-3331' -> '3012345678'."""
    s = id_oder_url.strip()
    if s.isdigit():
        return s
    m = _ID_AUS_URL.search(s)
    if not m:
        raise ValueError(f"Keine Anzeigen-ID erkannt in: {id_oder_url}")
    return m.group(1)


def _als_dict(listing) -> dict:
    d = listing.to_dict() if hasattr(listing, "to_dict") else dict(listing)
    return {k: d.get(k) for k in FELDER}


def _client(rate_limit: Optional[float] = None):
    try:
        from kleinanzeigen_api import KleinanzeigenAPI
    except ImportError as e:  # pragma: no cover
        raise SystemExit(
            "Das Paket 'kleinanzeigen-api' fehlt. Installieren mit:\n"
            "  pip install kleinanzeigen-api"
        ) from e
    return KleinanzeigenAPI(rate_limit=rate_limit) if rate_limit else KleinanzeigenAPI()


def suchen(
    suchbegriff: str,
    ort: Optional[str] = None,
    radius_km: Optional[int] = None,
    seiten: int = 4,
    kategorie: Optional[str] = None,
    min_preis: Optional[int] = None,
    max_preis: Optional[int] = None,
) -> List[dict]:
    """Sucht Angebote (keine Gesuche). Jede Seite = 1 Request à bis zu 50 Anzeigen."""
    api = _client()
    kwargs = dict(q=suchbegriff, pages=seiten, size=50, ad_type="OFFERED")
    if kategorie:
        kwargs["category"] = int(kategorie) if str(kategorie).isdigit() else kategorie
    if radius_km and ort:
        kwargs["distance_km"] = radius_km
    if min_preis is not None:
        kwargs["min_price"] = min_preis
    if max_preis is not None:
        kwargs["max_price"] = max_preis
    return [_als_dict(l) for l in api.search(ort, **kwargs)]


def anzeige_laden(id_oder_url: str) -> dict:
    return _als_dict(_client().get_ad(anzeigen_id(id_oder_url)))


def aus_datei(pfad: str) -> List[dict]:
    daten = json.loads(Path(pfad).read_text(encoding="utf-8"))
    if isinstance(daten, dict):  # Format von --speichern
        daten = daten.get("anzeigen", [])
    return [{k: a.get(k) for k in FELDER} for a in daten]


def in_datei(pfad: str, suchbegriff: str, anzeigen: List[dict]) -> None:
    Path(pfad).parent.mkdir(parents=True, exist_ok=True)
    Path(pfad).write_text(
        json.dumps({"suchbegriff": suchbegriff, "anzeigen": anzeigen}, ensure_ascii=False, indent=1),
        encoding="utf-8",
    )
