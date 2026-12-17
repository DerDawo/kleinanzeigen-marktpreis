"""Vercel: liefert die Weboberfläche aus."""
from http.server import BaseHTTPRequestHandler

from marktpreis.web import SEITE


class handler(BaseHTTPRequestHandler):
    def do_GET(self):  # noqa: N802
        body = SEITE.read_bytes()
        self.send_response(200)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)
