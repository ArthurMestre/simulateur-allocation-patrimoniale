"""Étape 1 : récupérer les prix historiques et calculer les rendements mensuels."""
from pathlib import Path

import pandas as pd
import requests

DOSSIER = Path(__file__).parent / "donnees"
ETF = {
    "Actions": "CW8.PA",       # Amundi MSCI World, en euros
    "Obligations": "EUNH.DE",  # iShares emprunts d'État zone euro
    "Immobilier": "IPRP.AS",   # iShares immobilier coté européen
}


def telecharger(ticker):
    """Cours quotidiens ajustés des dividendes, source Yahoo Finance."""
    url = f"https://query1.finance.yahoo.com/v8/finance/chart/{ticker}"
    params = {"period1": 1230768000, "period2": 1798761600, "interval": "1d"}
    rep = requests.get(url, params=params, headers={"User-Agent": "Mozilla/5.0"}, timeout=30)
    rep.raise_for_status()
    res = rep.json()["chart"]["result"][0]
    dates = pd.to_datetime(res["timestamp"], unit="s").normalize()
    return pd.Series(res["indicators"]["adjclose"][0]["adjclose"], index=dates).dropna()


def main():
    prix = pd.DataFrame({nom: telecharger(t).resample("ME").last() for nom, t in ETF.items()})
    rendements = prix.pct_change().loc["2010-01":"2026-12"]

    # Le fonds euros verse un taux annuel : on le répartit sur 12 mois.
    taux = pd.read_csv(DOSSIER / "fonds_euros.csv", index_col="annee")["taux"] / 100
    rendements["Fonds euros"] = [(1 + taux[a]) ** (1 / 12) - 1 for a in rendements.index.year]

    if rendements.isna().any().any():
        raise ValueError("Données manquantes : vérifier les tickers.")
    rendements.to_csv(DOSSIER / "rendements_mensuels.csv", float_format="%.6f", index_label="date")
    print(f"{len(rendements)} mois enregistrés, de {rendements.index[0]:%m/%Y} à {rendements.index[-1]:%m/%Y}")


if __name__ == "__main__":
    main()
