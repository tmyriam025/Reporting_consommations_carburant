# Automatisation du reporting mensuel des consommations de carburant

[![Ouvrir dans Colab](https://colab.research.google.com/assets/colab-badge.svg)](https://colab.research.google.com/github/tmyriam025/Reporting_consommations_carburant/blob/main/Reporting_consommations_carburant.ipynb)

Projet de groupe du cours **IA & Automatisation**, en spécialisation contrôle de gestion.
Équipe : Myriam TOURE, Kabeya KOUAME, Nouha FILALI, Cédric GNAGA, Fatoumata CANTE.
Contexte : alternance en contrôle de gestion à la SNCF, sur le suivi des consommations de carburant.

> ⚠️ Toutes les données de ce dépôt sont **fictives**. Elles ont été générées pour le projet et ne contiennent aucune donnée réelle de la SNCF.

> 📘 **Nouveau sur le projet ?** Commencez par [docs/Comprendre_le_projet.pdf](docs/Comprendre_le_projet.pdf) : il explique en mots simples à quoi sert chaque fichier, comment lancer le notebook et ce que fait le programme, avec une FAQ. Pour aller plus loin : [docs/Guide_detaille.pdf](docs/Guide_detaille.pdf).

---

## 1. Contexte et problématique

Chaque mois, le contrôleur de gestion prépare un reporting de suivi des consommations de carburant. Il collecte les exports, contrôle les données, les met en forme et compare le réel au budget. Ce travail revient tous les mois : il prend du temps et peut introduire des erreurs de saisie ou de manipulation.

**Question de projet (X / Y / Z)**

> L'automatisation de la préparation du reporting mensuel des consommations **(X)** peut-elle réduire le temps de production et les erreurs **(Y)** par rapport au processus actuellement utilisé **(Z)** ?

## 2. Démarche

Le notebook automatise les 4 étapes du processus observé, puis ajoute une étape d'évaluation.

| Étape | Ce que fait le notebook |
|---|---|
| 1. Collecte | Lecture de l'export Excel : pleins de carburant, budget, référentiels des sites et des engins |
| 2. Contrôle | 10 contrôles qualité automatiques (doublons, valeurs manquantes ou négatives, codes inconnus, prix aberrants, montants incohérents…) et un journal des anomalies |
| 3. Préparation | Corrections automatiques quand elles sont sûres ; les lignes douteuses sont exclues et listées pour vérification |
| 4. Reporting | Indicateurs du mois, écarts budget / réel par site et par carburant (avec effet volume et effet prix), cumul annuel, 5 graphiques, commentaire automatique, export Excel mis en forme |
| 5. Évaluation | Mesure du temps d'exécution, taux de détection des erreurs, précision, rappel et F1-score |

**Machine Learning.** En complément des règles, un modèle **Isolation Forest** (scikit-learn, apprentissage non supervisé) repère les pleins atypiques. Par exemple, il signale un engin qui consomme beaucoup plus que sa consommation théorique pour la distance parcourue.

## 3. Données

Fichier `data/donnees_consommations_carburant_2026.xlsx` (janvier à octobre 2026) :

| Feuille | Contenu |
|---|---|
| Consommations | Export brut : 3 540 pleins (1 ligne = 1 plein) avec date, site, engin, carburant, quantité, prix, montant, activité (km ou heures) |
| Budget | Budget mensuel par site et par carburant, en volume et en montant |
| Ref_Sites | Référentiel des 6 sites et de leurs centres de coût |
| Ref_Engins | Référentiel des 54 engins : type, carburant attendu, capacité du réservoir, consommation théorique |

Comme dans un vrai export, environ 2 % des lignes contiennent volontairement des erreurs. Le fichier `data/reference_anomalies_injectees.xlsx` sert de **grille de correction** : il liste les 87 erreurs cachées dans les données, ce qui permet de mesurer le taux de détection du programme. Le script `data/generer_donnees_fictives.py` permet de régénérer exactement les mêmes données.

## 4. Lancer le notebook

1. Cliquez sur le bouton **Ouvrir dans Colab** en haut de cette page, ou importez `Reporting_consommations_carburant.ipynb` dans [Google Colab](https://colab.research.google.com/) (*Fichier > Importer un notebook*).
2. Téléchargez sur votre ordinateur les fichiers du dossier `data/`.
3. Dans Colab, cliquez sur *Exécution > Tout exécuter*.
4. Quand le bouton **Choisir des fichiers** apparaît, sélectionnez `donnees_consommations_carburant_2026.xlsx`. Le programme attend tant qu'aucun fichier n'est choisi. À la fin, un second bouton demande `reference_anomalies_injectees.xlsx`.
5. Le reporting `Reporting_consommations_AAAA-MM.xlsx` se télécharge automatiquement.

Pour analyser un autre mois, modifiez `MOIS_REPORTING` dans la première cellule de code. Aucune installation n'est nécessaire : pandas, matplotlib, scikit-learn et openpyxl sont déjà disponibles sur Colab.

## 5. Résultats clés (données fictives, octobre 2026)

- **Temps** : le reporting complet est produit en **8 à 11 secondes environ**. Le gain de temps sera calculé dès que le temps du processus actuel aura été mesuré auprès de l'équipe.
- **Qualité des données** : 85 anomalies détectées ; 15 doublons supprimés et 44 lignes exclues pour vérification.
- **Détection des erreurs** : 84 des 87 erreurs cachées sont retrouvées (97 %).

| Détecteur | Rappel | Précision | F1 |
|---|---|---|---|
| 10 contrôles (règles) | 100 % | 100 % | 1,00 |
| Isolation Forest | 70 % | 20 % | 0,31 |

- **Analyse de gestion** : le site de Lyon dépasse son budget de **+20,5 %** (+9 978 €). L'écart vient du volume consommé, et le modèle signale une locomotive de ce site en surconsommation.

## 6. Limites et pistes d'amélioration

**Limites**
- Les données sont fictives : les résultats doivent être confirmés sur un export réel, autorisé et anonymisé.
- Les seuils (tolérance de 1 €, prix ×0,5 ou ×2, alerte à ±5 %) sont des choix à valider avec l'équipe.
- Les règles ne détectent que les erreurs prévues. Le modèle produit des fausses alertes et n'explique pas ses choix.
- Le gain de temps n'a de sens qu'avec le temps réel mesuré du processus actuel.

**Pistes**
- Connecter le notebook directement à l'export du système source.
- Faire rédiger le commentaire de gestion par une IA générative.
- Ajouter une prévision des consommations pour les révisions budgétaires.
- Diffuser le reporting dans un tableau de bord (Power BI, Looker Studio).

## 7. Contenu du dépôt

```
├── README.md                                  ← cette page
├── Reporting_consommations_carburant.ipynb    ← le notebook (Google Colab)
├── data/
│   ├── donnees_consommations_carburant_2026.xlsx
│   ├── reference_anomalies_injectees.xlsx
│   └── generer_donnees_fictives.py
├── resultats/
│   ├── Reporting_consommations_2026-10.xlsx   ← reporting produit par le notebook
│   └── graphiques/                            ← les 5 graphiques en PNG
└── docs/
    ├── Comprendre_le_projet.pdf               ← guide simple pour le groupe (à lire en premier)
    ├── Guide_detaille.pdf                     ← explication détaillée de la démarche et du modèle
    └── Presentation_projet.pptx               ← présentation du sujet
```

## 8. Outils

Python · Google Colab · pandas · NumPy · matplotlib · scikit-learn (Isolation Forest) · openpyxl.
Un assistant IA (Claude) a aidé à concevoir le code et la documentation. L'équipe a relu, exécuté et validé chaque étape.

## Équipe

- Myriam TOURE
- Kabeya KOUAME
- Nouha FILALI
- Cédric GNAGA
- Fatoumata CANTE
