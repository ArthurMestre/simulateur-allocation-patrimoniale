"""Lance une simulation complète. Exemple : python main.py --age 30 --tolerance 4"""
import argparse
from pathlib import Path

from rapport import creer_rapport, euros, pct
from simulateur import (Client, allocation, backtest, charger_rendements, indicateurs,
                        projeter, synthese_projection)


def main():
    p = argparse.ArgumentParser(description="Simulateur d'allocation patrimoniale")
    p.add_argument("--nom", default="Client fictif")
    p.add_argument("--age", type=int, default=40)
    p.add_argument("--horizon", type=int, default=15, help="en années")
    p.add_argument("--tolerance", type=int, default=3, help="de 1 (prudent) à 5 (dynamique)")
    p.add_argument("--capital", type=float, default=60000)
    p.add_argument("--versement-mensuel", type=float, default=300)
    p.add_argument("--depenses-mensuelles", type=float, default=2000)
    p.add_argument("--sortie", default="synthese_client.pdf")
    a = vars(p.parse_args())
    sortie = Path(a.pop("sortie"))

    client = Client(**a)
    if client.capital_investi == 0 and client.versement_mensuel == 0:
        print(f"Rien à investir : l'épargne doit d'abord couvrir la précaution ({euros(3 * client.depenses_mensuelles)}).")
        return
    rendements = charger_rendements()
    poids = allocation(client)
    historique = backtest(poids, rendements, capital=10000)
    ind = indicateurs(historique, capital=10000)
    projection = projeter(client, poids, rendements)
    syn = synthese_projection(client, projection)
    creer_rapport(client, poids, historique, ind, projection, syn, sortie)

    print("Allocation :", ", ".join(f"{k} {pct(v, 0)}" for k, v in poids.items()))
    print("Historique :", ", ".join(f"{k} {pct(v)}" for k, v in ind.items()))
    print("Projection :", ", ".join(f"{k} {pct(v) if k == 'proba_perte' else euros(v)}" for k, v in syn.items()))
    print("Synthèse enregistrée :", sortie)


if __name__ == "__main__":
    main()
