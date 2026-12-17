import pytest

from marktpreis import stats


def test_quantil_interpoliert_linear():
    w = [10, 20, 30, 40, 50]
    assert stats.quantil(w, 0.5) == 30
    assert stats.quantil(w, 0.25) == 20
    assert stats.quantil([10, 20], 0.5) == 15


def test_perzentilrang_midrank():
    w = [100, 200, 300, 400]
    assert stats.perzentilrang(w, 50) == 0
    assert stats.perzentilrang(w, 500) == 100
    assert stats.perzentilrang(w, 250) == 50
    assert stats.perzentilrang(w, 200) == 37.5  # 1 günstiger + halb gleich


def test_ausreisser_log_skala():
    preise = [400, 420, 430, 440, 450, 460, 470, 480, 15, 2000]
    rein, raus = stats.ausreisser_entfernen(preise)
    assert raus == [15, 2000]
    assert 400 in rein and 480 in rein


def test_ausreisser_bei_wenig_daten_nicht_entfernt():
    rein, raus = stats.ausreisser_entfernen([10, 500, 510])
    assert raus == [] and rein == [10, 500, 510]


@pytest.mark.parametrize("preis,label", [
    (5, "deutlich unter Markt"), (25, "unter Markt"), (50, "marktüblich"),
    (80, "über Markt"), (200, "deutlich über Markt"),
])
def test_einschaetzung(preis, label):
    z = stats.zusammenfassen(list(range(1, 101)))
    assert stats.einschaetzung(preis, z)[0] == label
