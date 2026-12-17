import json
from pathlib import Path

from marktpreis import cli

BEISPIEL = str(Path(__file__).parent.parent / "beispiele" / "iphone13_synthetisch.json")


def test_cli_json(capsys):
    rc = cli.main(["iPhone 13 128GB", "--preis", "450", "--aus-datei", BEISPIEL, "-x", "pro", "--json"])
    assert rc == 0
    e = json.loads(capsys.readouterr().out)
    assert 380 < e["statistik"]["median"] < 480
    assert e["einschaetzung"]["label"] == "marktüblich"
    titel = " ".join(v["title"] for v in e["vergleich"]).lower()
    for wort in ("defekt", "suche", "hülle", "panzerglas", "pro", "versiegelt"):
        assert wort not in titel


def test_cli_text(capsys):
    assert cli.main(["iPhone 13 128GB", "-p", "250", "--aus-datei", BEISPIEL, "--treffer", "3"]) == 0
    out = capsys.readouterr().out
    assert "DEUTLICH UNTER MARKT" in out and "Marktpreis (Median)" in out


def test_cli_keine_treffer(capsys):
    assert cli.main(["Waschmaschine", "--aus-datei", BEISPIEL]) == 1
