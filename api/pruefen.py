"""Vercel: /api/pruefen?q=...&preis=... -> JSON (gleiche Logik wie marktpreis-web)."""
import json
from http.server import BaseHTTPRequestHandler
from urllib.parse import parse_qs, urlparse

from marktpreis.web import pruefen


class handler(BaseHTTPRequestHandler):
    def do_GET(self):  # noqa: N802
        params = {k: v[0] for k, v in parse_qs(urlparse(self.path).query).items()}
        try:
            data, status = pruefen(params), 200
        except (ValueError, SystemExit) as ex:
            data, status = {"fehler": str(ex)}, 400
        except Exception as ex:
            data, status = {"fehler": f"Suche fehlgeschlagen: {ex}"}, 502
        body = json.dumps(data, ensure_ascii=False).encode()
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "s-maxage=600")
        self.end_headers()
        self.wfile.write(body)
