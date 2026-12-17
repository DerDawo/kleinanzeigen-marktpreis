from marktpreis import filters
from marktpreis.source import anzeigen_id


def a(titel, preis=100, typ="SPECIFIED_AMOUNT", id_="1", poster="PRIVATE"):
    return dict(id=id_, title=titel, price=preis, price_type=typ, poster_type=poster)


def test_standardfilter_titel():
    anzeigen = [a("iPhone 13 defekt", id_="1"), a("Suche iPhone 13", id_="2"),
                a("Verkaufe iPhone 13", id_="3"), a("Hülle für iPhone 13", id_="4"),
                a("iPhone 13 mit Hülle", id_="5")]
    rein, gruende = filters.filtern(anzeigen, "iPhone 13")
    assert [x["id"] for x in rein] == ["3", "5"]
    assert gruende["Stichwort im Titel"] == 3


def test_relevanz_ignoriert_leerzeichen():
    assert filters.ist_relevant("Apple iPhone 13 (128 GB)", filters.suchwoerter("iphone 13 128GB"))
    assert not filters.ist_relevant("iPhone 12 128GB", filters.suchwoerter("iPhone 13"))


def test_ohne_preis_verschenken_duplikat_gewerblich():
    anzeigen = [a("x", None, id_="1"), a("x", None, "FREE", id_="2"), a("x", 100, id_="3"),
                a("x", 100, id_="4"), a("x", 90, id_="5", poster="COMMERCIAL")]
    rein, g = filters.filtern(anzeigen, "x", nur_privat=True)
    assert [x["id"] for x in rein] == ["3"]
    assert g == {"ohne Preis": 1, "zu verschenken": 1, "Duplikat": 1, "gewerblich": 1}


def test_eigene_ausschluesse_und_ignorierte_id():
    rein, _ = filters.filtern([a("iPhone 13 Pro", id_="1"), a("iPhone 13", id_="2"), a("iPhone 13pro", 90, id_="4"), a("iPhone 13 ", 99, id_="3")],
                              "iPhone 13", ausschluss=["pro"], ignoriere_ids=["3"])
    assert [x["id"] for x in rein] == ["2"]


def test_anzeigen_id():
    assert anzeigen_id("3012345678") == "3012345678"
    assert anzeigen_id("https://www.kleinanzeigen.de/s-anzeige/iphone-13/3012345678-173-3331") == "3012345678"
    assert anzeigen_id("https://www.kleinanzeigen.de/s-anzeige/iphone-13/3012345678-173-3331?utm=x") == "3012345678"
