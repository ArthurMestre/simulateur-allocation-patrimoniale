import numpy as np
import pandas as pd
import pytest

from simulateur import (ACTIFS, FRAIS_UC, RENDEMENTS_FUTURS, Client, allocation, backtest,
                        charger_rendements, indicateurs, projeter, synthese_projection)


def client(**k):
    base = dict(nom="Test", age=40, horizon=15, tolerance=3, capital=60000,
                versement_mensuel=300, depenses_mensuelles=2000)
    return Client(**{**base, **k})


@pytest.mark.parametrize("age", [20, 45, 70, 95])
@pytest.mark.parametrize("horizon", [1, 3, 6, 25])
@pytest.mark.parametrize("tolerance", [1, 3, 5])
def test_poids_valides(age, horizon, tolerance):
    p = allocation(client(age=age, horizon=horizon, tolerance=tolerance))
    assert p.sum() == pytest.approx(1)
    assert (p >= 0).all()


def test_horizon_court_tout_en_fonds_euros():
    assert allocation(client(horizon=2, tolerance=5))["Fonds euros"] == pytest.approx(1)


def test_plus_de_tolerance_plus_d_actions():
    parts = [allocation(client(age=25, tolerance=t))["Actions"] for t in range(1, 6)]
    assert parts == sorted(parts) and parts[0] < parts[-1]


def test_epargne_de_precaution():
    assert client().capital_investi == 54000
    assert client(capital=4000).capital_investi == 0


def test_entrees_invalides():
    for mauvais in (dict(tolerance=6), dict(horizon=0), dict(capital=-1)):
        with pytest.raises(ValueError):
            client(**mauvais)


def test_indicateurs_calcules_a_la_main():
    v = pd.Series([110, 88, 99] + [99] * 9)
    i = indicateurs(v)
    assert i["rendement_annuel"] == pytest.approx(-0.01)
    assert i["perte_max"] == pytest.approx(-0.20)


def test_backtest_100_pourcent_fonds_euros():
    r = charger_rendements()
    v = backtest(pd.Series([0, 0, 0, 1.0], index=ACTIFS), r)
    assert v.iloc[-1] == pytest.approx(100 * (1 + r["Fonds euros"]).prod())


def test_backtest_actions_retire_les_frais():
    r = charger_rendements()
    v = backtest(pd.Series([1.0, 0, 0, 0], index=ACTIFS), r)
    assert v.iloc[-1] == pytest.approx(100 * (1 + r["Actions"] - FRAIS_UC / 12).prod())


def test_projection_sans_risque_egale_la_formule():
    """Avec des rendements constants, on doit retrouver la formule des intérêts composés."""
    r = pd.DataFrame(0.01, index=range(24), columns=ACTIFS)
    c = client(horizon=10)
    v = projeter(c, pd.Series([0, 0, 0, 1.0], index=ACTIFS), r, n=3)
    i = (1 + RENDEMENTS_FUTURS["Fonds euros"]) ** (1 / 12) - 1
    attendu = 54000 * (1 + i) ** 120 + 300 * ((1 + i) ** 120 - 1) / i
    assert v[:, -1] == pytest.approx(np.full(3, attendu))


def test_projection_moyenne_conforme_aux_hypotheses():
    r = charger_rendements()
    c = client(horizon=1, versement_mensuel=0)
    v = projeter(c, pd.Series([1.0, 0, 0, 0], index=ACTIFS), r, n=50000)
    assert v[:, -1].mean() / 54000 - 1 == pytest.approx(0.06 - FRAIS_UC, abs=0.005)


def test_projection_reproductible_et_ordonnee():
    r, c = charger_rendements(), client()
    a, b = (projeter(c, allocation(c), r, n=500) for _ in range(2))
    assert (a == b).all()
    s = synthese_projection(c, a)
    assert s["defavorable"] < s["median"] < s["favorable"]
    assert s["verse"] == 54000 + 300 * 180
