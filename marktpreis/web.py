"""Mini-Weboberfläche: marktpreis-web  →  http://<PC-IP>:8000 im Handy-Browser öffnen.

Nur Python-Standardbibliothek. Läuft im eigenen WLAN; nicht ins Internet stellen.
"""

from __future__ import annotations

import argparse
import json
import socket
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Dict, List, Optional, Tuple
from urllib.parse import parse_qs, urlparse

from . import cli, source

CACHE_SEKUNDEN = 600
SEITE = Path(__file__).with_name("web.html")
_cache: Dict[Tuple, Tuple[float, List[dict]]] = {}


def _anzeigen(q: str, ort: Optional[str], radius: Optional[int], datei: Optional[str]) -> List[dict]:
    if datei:
        return source.aus_datei(datei)
    key = (q.lower().strip(), ort, radius)
    hit = _cache.get(key)
    if hit and time.time() - hit[0] < CACHE_SEKUNDEN:
        return hit[1]
    daten = source.suchen(q, ort=ort, radius_km=radius)
    _cache[key] = (time.time(), daten)
    return daten


def pruefen(params: Dict[str, str], datei: Optional[str] = None) -> dict:
    q = (params.get("q") or "").strip()
    if not q:
        raise ValueError("Bitte einen Suchbegriff eingeben.")
    argv = [q]
    if params.get("preis"):
        argv += ["--preis", params["preis"].replace(",", ".")]
    if params.get("ohne"):
        argv += ["--ohne", params["ohne"]]
    if params.get("privat") == "1":
        argv.append("--nur-privat")
    args = cli.parser().parse_args(argv)
    ort = params.get("ort") or None
    radius = int(params["radius"]) if params.get("radius") else None
    e = cli.auswerten(args, _anzeigen(q, ort, radius, datei))
    e["vergleich"] = [{k: a.get(k) for k in ("title", "price", "price_type", "url", "city", "zip_code", "poster_type")}
                      for a in e["vergleich"]]
    return e


def _handler(datei: Optional[str]):
    seite = SEITE.read_bytes()

    class Handler(BaseHTTPRequestHandler):
        def _senden(self, status: int, body: bytes, typ: str) -> None:
            self.send_response(status)
            self.send_header("Content-Type", typ)
            self.send_header("Content-Length", str(len(body)))
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            self.wfile.write(body)

        def do_GET(self):  # noqa: N802
            url = urlparse(self.path)
            if url.path == "/":
                return self._senden(200, seite, "text/html; charset=utf-8")
            if url.path == "/api/pruefen":
                params = {k: v[0] for k, v in parse_qs(url.query).items()}
                try:
                    body, status = pruefen(params, datei), 200
                except (ValueError, SystemExit) as ex:
                    body, status = {"fehler": str(ex)}, 400
                except Exception as ex:  # Netzwerk/API-Fehler verständlich zurückgeben
                    body, status = {"fehler": f"Suche fehlgeschlagen: {ex}"}, 502
                return self._senden(status, json.dumps(body, ensure_ascii=False).encode(), "application/json")
            self._senden(404, b"nicht gefunden", "text/plain")

        def log_message(self, fmt, *a):
            print(f"{self.address_string()} {fmt % a}")

    return Handler


def _lokale_ip() -> str:
    try:
        with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
            s.connect(("10.255.255.255", 1))
            return s.getsockname()[0]
    except OSError:
        return "127.0.0.1"


def main(argv: Optional[List[str]] = None) -> int:
    p = argparse.ArgumentParser(prog="marktpreis-web", description="Mini-Weboberfläche für den Marktpreis-Checker")
    p.add_argument("--host", default="0.0.0.0", help="0.0.0.0 = im WLAN erreichbar (Standard), 127.0.0.1 = nur dieser PC")
    p.add_argument("--port", type=int, default=8000)
    p.add_argument("--aus-datei", metavar="DATEI", help="Gespeicherte JSON statt Live-Suche (zum Ausprobieren)")
    a = p.parse_args(argv)
    server = ThreadingHTTPServer((a.host, a.port), _handler(a.aus_datei))
    print(f"Marktpreis-Checker läuft. Am Handy (gleiches WLAN) öffnen: http://{_lokale_ip()}:{a.port}")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
