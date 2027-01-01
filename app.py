"""Interface du simulateur. Lancement : streamlit run app.py"""
import tempfile
from pathlib import Path

import numpy as np
import pandas as pd
import streamlit as st

from rapport import creer_rapport, euros, pct
from simulateur import (Client, allocation, backtest, charger_rendements, indicateurs,
                        part_actions, projeter, synthese_projection)

st.set_page_config(page_title="Simulateur d'allocation patrimoniale", layout="wide", initial_sidebar_state="expanded")
st.title("Simulateur d'allocation patrimoniale")

with st.sidebar:
    st.header("Profil du client")
    age = st.slider("Âge", 18, 90, 40)
    horizon = st.slider("Horizon de placement (années)", 1, 40, 15)
    tolerance = st.slider("Tolérance au risque", 1, 5, 3, help="1 = très prudent, 5 = très dynamique")
    capital = st.number_input("Épargne totale (€)", 0, 10_000_000, 60_000, step=5_000)
    versement = st.number_input("Versement mensuel (€)", 0, 50_000, 300, step=50)
    depenses = st.number_input("Dépenses mensuelles (€)", 0, 50_000, 2_000, step=100)

client = Client("Client fictif", age, horizon, tolerance, capital, versement, depenses)
if client.capital_investi == 0 and client.versement_mensuel == 0:
    st.warning(f"Rien à investir : l'épargne doit d'abord couvrir 3 mois de dépenses ({euros(3 * depenses)}).")
    st.stop()

rendements = charger_rendements()
poids = allocation(client)
historique = backtest(poids, rendements, capital=10000)
ind = indicateurs(historique, capital=10000)
projection = projeter(client, poids, rendements)
syn = synthese_projection(client, projection)

st.write(f"**{euros(client.epargne_precaution)}** restent en épargne de précaution. "
         f"**{euros(client.capital_investi)}** sont investis, puis **{euros(versement)}** par mois.")

st.subheader("1. Allocation proposée")
for colonne, (actif, part) in zip(st.columns(4), poids.items()):
    colonne.metric(actif, pct(part, 0))
st.caption(f"La part d'actions est le plus bas de trois plafonds : tolérance, horizon et âge. Ici : {pct(part_actions(client), 0)}.")

st.subheader("2. Dans le passé : 10 000 € placés de 2010 à 2026")
for colonne, (nom, valeur) in zip(st.columns(4), [
        ("Rendement annuel", ind["rendement_annuel"]), ("Volatilité", ind["volatilite"]),
        ("Perte maximale", ind["perte_max"]), ("VaR 95 % sur 1 mois", ind["var_95"])]):
    colonne.metric(nom, pct(valeur))
st.line_chart(historique.rename("Valeur (€)"), color="#1f4e79", height=260)

st.subheader("3. Projection : 5 000 scénarios simulés")
for colonne, (nom, valeur) in zip(st.columns(4), [
        ("Sommes versées", euros(syn["verse"])), ("Défavorable (5 %)", euros(syn["defavorable"])),
        ("Médian", euros(syn["median"])), ("Favorable (95 %)", euros(syn["favorable"]))]):
    colonne.metric(nom, valeur)
annees = np.arange(projection.shape[1]) / 12
bas, median, haut = np.quantile(projection, [0.05, 0.5, 0.95], axis=0)
st.line_chart(pd.DataFrame({
    "Favorable": haut, "Médian": median, "Défavorable": bas,
    "Sommes versées": client.capital_investi + versement * 12 * annees,
}, index=pd.Index(annees, name="Années")), color=["#5b9bd5", "#1f4e79", "#c98a2b", "#7f8c8d"], height=300)
st.write(f"Probabilité de finir sous les sommes versées : **{pct(syn['proba_perte'])}**")

with tempfile.TemporaryDirectory() as dossier:
    chemin = Path(dossier) / "synthese.pdf"
    creer_rapport(client, poids, historique, ind, projection, syn, chemin)
    st.download_button("Télécharger la synthèse PDF", chemin.read_bytes(), "synthese_client.pdf", "application/pdf")

st.caption("Projet étudiant à but pédagogique, pas un conseil en investissement. Avant impôts et inflation, "
           "après 0,8 % de frais annuels hors fonds euros.")
