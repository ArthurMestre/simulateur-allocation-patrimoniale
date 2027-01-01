"""Synthèse client d'une page, en PDF."""
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.ticker import FuncFormatter

COULEURS = {"Actions": "#1f4e79", "Obligations": "#5b9bd5", "Immobilier": "#c98a2b", "Fonds euros": "#7f8c8d"}


def euros(x):
    return f"{x:,.0f} €".replace(",", " ")


def pct(x, d=1):
    return f"{100 * x:.{d}f} %".replace(".", ",")


def creer_rapport(client, poids, historique, ind, projection, syn, chemin):
    plt.rcParams.update({"font.size": 9, "axes.spines.top": False, "axes.spines.right": False})
    fig = plt.figure(figsize=(8.27, 11.69))
    fig.text(0.08, 0.95, "Simulation d'allocation patrimoniale", fontsize=18, weight="bold", color="#1f4e79")
    fig.text(0.08, 0.93, f"{client.nom} · {client.age} ans · horizon {client.horizon} ans · "
             f"tolérance au risque {client.tolerance}/5", fontsize=10)
    fig.text(0.08, 0.893, f"Épargne totale : {euros(client.capital)}, dont {euros(client.epargne_precaution)} à garder "
             f"en épargne de précaution (3 mois de dépenses).\nCapital investi : {euros(client.capital_investi)}, "
             f"puis {euros(client.versement_mensuel)} par mois.", fontsize=9.5, linespacing=1.5)

    ax = fig.add_axes([0.20, 0.72, 0.70, 0.12])
    ax.set_title("1. Allocation proposée", loc="left", weight="bold", x=-0.17)
    p = poids[::-1]
    ax.barh(p.index, p, color=[COULEURS[a] for a in p.index])
    for i, v in enumerate(p):
        ax.text(v + 0.01, i, pct(v, 0), va="center")
    ax.set_xlim(0, max(p) * 1.15)
    ax.xaxis.set_visible(False)
    ax.spines["bottom"].set_visible(False)

    fmt = FuncFormatter(lambda x, _: euros(x))
    ax = fig.add_axes([0.16, 0.45, 0.76, 0.19])
    ax.set_title(f"2. Dans le passé : 10 000 € placés de {historique.index[0].year} à {historique.index[-1].year}",
                 loc="left", weight="bold", x=-0.105)
    ax.plot(historique.index, historique, color="#1f4e79")
    ax.yaxis.set_major_formatter(fmt)
    ax.grid(axis="y", alpha=0.3)
    fig.text(0.08, 0.405, f"Rendement annuel : {pct(ind['rendement_annuel'])}   ·   Volatilité : {pct(ind['volatilite'])}"
             f"   ·   Perte maximale : {pct(ind['perte_max'])}   ·   VaR 95 % sur 1 mois : {pct(ind['var_95'])}", fontsize=9)

    ax = fig.add_axes([0.16, 0.175, 0.76, 0.18])
    ax.set_title(f"3. Projection : {len(projection)} scénarios simulés".replace("5000", "5 000"),
                 loc="left", weight="bold", x=-0.105)
    t = np.arange(projection.shape[1]) / 12
    bas, med, haut = np.quantile(projection, [0.05, 0.5, 0.95], axis=0)
    ax.fill_between(t, bas, haut, color="#5b9bd5", alpha=0.3, label="90 % des scénarios")
    ax.plot(t, med, color="#1f4e79", label="Scénario médian")
    ax.plot(t, client.capital_investi + client.versement_mensuel * 12 * t, "--", color="#7f8c8d", label="Sommes versées")
    ax.set_xlabel("Années")
    ax.set_ylim(bottom=0)
    ax.yaxis.set_major_formatter(fmt)
    ax.legend(frameon=False, loc="upper left")
    ax.grid(axis="y", alpha=0.3)
    fig.text(0.08, 0.095, f"Versé : {euros(syn['verse'])}   ·   Défavorable (5 %) : {euros(syn['defavorable'])}   ·   "
             f"Médian : {euros(syn['median'])}   ·   Favorable (95 %) : {euros(syn['favorable'])}\n"
             f"Probabilité de finir sous les sommes versées : {pct(syn['proba_perte'])}", fontsize=9, linespacing=1.6)
    fig.text(0.08, 0.03, "Projet étudiant, à but pédagogique : ceci n'est pas un conseil en investissement.\n"
             "Les performances passées ne préjugent pas des performances futures. Hypothèses détaillées dans le README.\n"
             "Montants en euros courants, avant impôts, après 0,8 % de frais annuels hors fonds euros.", fontsize=7, color="#555")
    fig.savefig(chemin)
    plt.close(fig)
