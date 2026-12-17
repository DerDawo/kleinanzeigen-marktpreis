import json
import threading
import urllib.request
from http.server import ThreadingHTTPServer
from pathlib import Path

from marktpreis import web

BEISPIEL = str(Path(__file__).parent.parent / "beispiele" / "iphone13_synthetisch.json")


def test_server_liefert_seite_und_json():
    srv = ThreadingHTTPServer(("127.0.0.1", 0), web._handler(BEISPIEL))
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    base = f"http://127.0.0.1:{srv.server_address[1]}"
    try:
        assert b"Marktpreis-Checker" in urllib.request.urlopen(base + "/").read()
        e = json.loads(urllib.request.urlopen(base + "/api/pruefen?q=iPhone+13+128GB&preis=450&ohne=pro").read())
        assert e["einschaetzung"]["label"] == "marktüblich" and e["vergleich"]
        try:
            urllib.request.urlopen(base + "/api/pruefen?q=")
            raise AssertionError("400 erwartet")
        except urllib.error.HTTPError as err:
            assert err.code == 400
    finally:
        srv.shutdown()
