"""Cœur du simulateur : profil client -> allocation -> test historique -> projection."""
from dataclasses import dataclass
from pathlib import Path

import numpy as np
import pandas as pd

ACTIFS = ["Actions", "Obligations", "Immobilier", "Fonds euros"]

# Hypothèses de rendement annuel moyen pour la projection. Volontairement plus
# prudentes que l'historique 2010-2026 (12 %/an sur les actions).
RENDEMENTS_FUTURS = {"Actions": 0.06, "Obligations": 0.025, "Immobilier": 0.04, "Fonds euros": 0.025}

# Frais annuels du contrat, prélevés sur les unités de compte.
# Le taux des fonds euros est déjà publié net de frais de gestion.
FRAIS_UC = 0.008


@dataclass
class Client:
    nom: str
    age: int
    horizon: int              # en années
    tolerance: int            # de 1 (très prudent) à 5 (très dynamique)
    capital: float            # épargne totale disponible
    versement_mensuel: float
    depenses_mensuelles: float

    def __post_init__(self):
        if not 1 <= self.tolerance <= 5:
            raise ValueError("La tolérance au risque va de 1 à 5.")
        if self.horizon < 1:
            raise ValueError("L'horizon est d'au moins 1 an.")
        if min(self.capital, self.versement_mensuel, self.depenses_mensuelles) < 0:
            raise ValueError("Les montants ne peuvent pas être négatifs.")

    @property
    def epargne_precaution(self):
        """3 mois de dépenses à garder sur un livret, avant tout investissement."""
        return min(self.capital, 3 * self.depenses_mensuelles)

    @property
    def capital_investi(self):
        return self.capital - self.epargne_precaution


def part_actions(client):
    """La part d'actions est le plus petit de trois plafonds : goût du risque, horizon, âge."""
    plafond_tolerance = {1: 0.10, 2: 0.25, 3: 0.45, 4: 0.65, 5: 0.80}[client.tolerance]
    if client.horizon < 3:
        plafond_horizon = 0.0
    elif client.horizon < 5:
        plafond_horizon = 0.20
    elif client.horizon < 8:
        plafond_horizon = 0.50
    else:
        plafond_horizon = 0.80
    plafond_age = max(0.0, (110 - client.age) / 100)
    return min(plafond_tolerance, plafond_horizon, plafond_age)


def allocation(client):
    """Répartition cible : l'immobilier suit les actions, le reste va au prudent."""
    actions = round(part_actions(client), 2)
    immobilier = round(min(0.15, 0.25 * actions), 2)
    reste = 1 - actions - immobilier
    # Sous 3 ans, on évite aussi les obligations : elles ont perdu 18 % en 2022.
    obligations = 0.0 if client.horizon < 3 else round(0.35 * reste, 2)
    return pd.Series([actions, obligations, immobilier, reste - obligations], index=ACTIFS)


def charger_rendements():
    chemin = Path(__file__).parent / "donnees" / "rendements_mensuels.csv"
    return pd.read_csv(chemin, index_col="date", parse_dates=True)[ACTIFS]


def frais_mensuels():
    return pd.Series([0.0 if a == "Fonds euros" else FRAIS_UC / 12 for a in ACTIFS], index=ACTIFS)


def backtest(poids, rendements, capital=100.0):
    """Valeur du portefeuille mois par mois, rééquilibré chaque début d'année."""
    nets = rendements - frais_mensuels()
    poches = poids * capital
    valeurs = []
    for date, r in nets.iterrows():
        if date.month == 1:
            poches = poids * poches.sum()
        poches = poches * (1 + r)
        valeurs.append(poches.sum())
    return pd.Series(valeurs, index=rendements.index)


def indicateurs(valeurs, capital=100.0):
    """Mesures de rendement et de risque d'une courbe de valeur mensuelle."""
    serie = np.concatenate([[capital], valeurs.to_numpy()])
    mensuels = serie[1:] / serie[:-1] - 1
    annees = len(mensuels) / 12
    return {
        "rendement_annuel": (serie[-1] / serie[0]) ** (1 / annees) - 1,
        "volatilite": mensuels.std(ddof=1) * np.sqrt(12),
        "perte_max": (serie / np.maximum.accumulate(serie) - 1).min(),
        "var_95": -np.quantile(mensuels, 0.05),
    }


def projeter(client, poids, rendements, n=5000, bloc=12, graine=42):
    """Monte-Carlo : rejoue au hasard des blocs de 12 mois d'histoire.

    Tirer des blocs entiers, pour tous les actifs à la fois, conserve les
    corrélations et les crises. On remplace ensuite la moyenne historique par
    nos hypothèses prudentes. Renvoie un tableau (n scénarios, mois + 1).
    """
    futurs = pd.Series(RENDEMENTS_FUTURS)[ACTIFS]
    cible = (1 + futurs) ** (1 / 12) - 1
    ajustes = rendements - rendements.mean() + cible - frais_mensuels()
    portefeuille = (ajustes @ poids).to_numpy()

    mois = client.horizon * 12
    hasard = np.random.default_rng(graine)
    debuts = hasard.integers(0, len(portefeuille), size=(n, -(-mois // bloc)))
    # Le modulo fait boucler la fin de l'historique sur le début.
    indices = (debuts[:, :, None] + np.arange(bloc)) % len(portefeuille)
    tirages = portefeuille[indices.reshape(n, -1)[:, :mois]]

    valeurs = np.empty((n, mois + 1))
    valeurs[:, 0] = client.capital_investi
    for m in range(mois):
        valeurs[:, m + 1] = valeurs[:, m] * (1 + tirages[:, m]) + client.versement_mensuel
    return valeurs


def synthese_projection(client, valeurs):
    final = valeurs[:, -1]
    verse = client.capital_investi + client.versement_mensuel * client.horizon * 12
    return {
        "verse": verse,
        "defavorable": np.quantile(final, 0.05),
        "median": np.median(final),
        "favorable": np.quantile(final, 0.95),
        "proba_perte": (final < verse).mean(),
    }
