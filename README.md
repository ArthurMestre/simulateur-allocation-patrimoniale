# Simulateur d'allocation patrimoniale

À partir d'un profil client (âge, horizon, tolérance au risque, épargne), le programme propose une répartition entre actions, obligations, immobilier et fonds euros, la teste sur 2010-2026, projette 5 000 scénarios et produit une synthèse PDF d'une page.

Projet étudiant à but pédagogique. Ce n'est pas un conseil en investissement.

![Exemple de synthèse pour un client fictif](apercu.png)

## Lancer

```bash
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
.venv/bin/streamlit run app.py
```

La page s'ouvre dans le navigateur : on règle le profil avec des curseurs et les résultats se mettent à jour en direct.

Sans interface, la synthèse PDF se génère en ligne de commande, et les tests se lancent avec pytest :

```bash
.venv/bin/python main.py --age 40 --horizon 15 --tolerance 3 --capital 60000 --versement-mensuel 300
.venv/bin/python -m pytest
```

`telecharger.py` met à jour les données ; elles sont déjà incluses.

## Méthode

1. **Épargne de précaution** : 3 mois de dépenses restent hors du placement.
2. **Allocation** : la part d'actions est le plus petit de trois plafonds (tolérance, horizon, âge). L'immobilier vaut un quart des actions, 15 % au maximum. Le reste va aux obligations (35 %) et au fonds euros (65 %). Sous 3 ans, tout va au fonds euros.
3. **Test historique** : portefeuille rééquilibré chaque mois de janvier, frais déduits. Rendement annualisé, volatilité, perte maximale, VaR historique à 95 % sur un mois.
4. **Projection** : Monte-Carlo par tirage de blocs de 12 mois, ce qui conserve les corrélations entre actifs et les périodes de crise. Le portefeuille est supposé rééquilibré chaque mois.

## Hypothèses

| Actif | Données historiques | Rendement futur supposé |
|---|---|---|
| Actions | Amundi MSCI World (CW8) | 6 % |
| Obligations | iShares Euro Govt Bond (EUNH) | 2,5 % |
| Immobilier | iShares European Property Yield (IPRP) | 4 % |
| Fonds euros | Taux moyens annuels du marché | 2,5 % |

Les rendements futurs sont des choix personnels, volontairement sous l'historique des actions (environ 12 % par an sur 2010-2026). Frais de 0,8 % par an, hors fonds euros.

Sources : Yahoo Finance (cours ajustés des dividendes), [toutsurmesfinances.com](https://www.toutsurmesfinances.com/placements/assurance-vie-historique-des-taux-de-rendements-des-fonds-en-euros-depuis-2000.html) (fonds euros). Le taux 2026 n'étant pas publié, celui de 2025 est repris.

## Limites

- Ni fiscalité, ni inflation, ni frais d'entrée.
- L'immobilier coté est plus volatil que les SCPI ou l'immobilier physique.
- L'historique commence en 2010, après la crise de 2008 : le risque est probablement sous-estimé.
- Les seuils d'allocation sont des règles simples, pas le résultat d'une optimisation.
