"""Génère un jeu de données fictif (style export SNCF, contrôle de gestion carburant)."""
import sys
import numpy as np
import pandas as pd
from openpyxl import load_workbook
from openpyxl.styles import Font, PatternFill, Alignment
from openpyxl.utils import get_column_letter

OUT = sys.argv[1]
OUT_REF = sys.argv[2]
rng = np.random.default_rng(2026)

# ---------------- Référentiel des sites ----------------
sites = pd.DataFrame([
    ["S01", "Technicentre Lille-Hellemmes", "Hauts-de-France", "CC-NOR-101", "Responsable A"],
    ["S02", "Technicentre Rouen-Sotteville", "Normandie", "CC-NOR-102", "Responsable B"],
    ["S03", "Établissement Infra Lyon", "Auvergne-Rhône-Alpes", "CC-SUD-201", "Responsable C"],
    ["S04", "Technicentre Marseille-Blancarde", "Provence-Alpes-Côte d'Azur", "CC-SUD-202", "Responsable D"],
    ["S05", "Technicentre Nantes-Blottereau", "Pays de la Loire", "CC-OUE-301", "Responsable E"],
    ["S06", "Établissement Infra Toulouse", "Occitanie", "CC-OUE-302", "Responsable F"],
], columns=["Code_site", "Libelle_site", "Region", "Centre_cout", "Responsable"])

# ---------------- Référentiel des engins ----------------
types = {
    # type: (carburant, capacité réservoir L, plein moyen L, écart-type, conso théorique L/100km ou L/h, unité, nb pleins/mois)
    "Locomotive diesel":      ("Gazole non routier", 5000, 2600, 600, 280, "L/100 km", 6),
    "Autorail diesel":        ("Gazole non routier", 1200, 650, 150, 95, "L/100 km", 8),
    "Engin de maintenance":   ("Gazole non routier", 600, 260, 70, 22, "L/h", 5),
    "Véhicule routier":       ("Gazole routier", 80, 52, 10, 8.5, "L/100 km", 7),
}
prefix = {"Locomotive diesel": "BB", "Autorail diesel": "X", "Engin de maintenance": "EM", "Véhicule routier": "VR"}
nb_par_site = {"Locomotive diesel": 2, "Autorail diesel": 2, "Engin de maintenance": 2, "Véhicule routier": 3}
eng_rows, k = [], 1
for _, s in sites.iterrows():
    for t, n in nb_par_site.items():
        for _ in range(n):
            carb, cap, *_rest = types[t]
            conso, unite = types[t][4], types[t][5]
            eng_rows.append([f"{prefix[t]}-{1000 + k}", t, s.Code_site, carb, cap,
                             round(conso * rng.uniform(0.9, 1.1), 1), unite])
            k += 1
engins = pd.DataFrame(eng_rows, columns=["Matricule", "Type_engin", "Site_affectation", "Carburant",
                                         "Capacite_reservoir_L", "Conso_theorique", "Unite_conso"])

# ---------------- Prix mensuels (€/L HT) ----------------
mois = pd.period_range("2026-01", "2026-10", freq="M")
prix_gnr = 1.12 + 0.05 * np.sin(np.arange(len(mois)) / 2) + rng.normal(0, 0.01, len(mois))
prix_gr = prix_gnr + 0.34
prix = {"Gazole non routier": dict(zip(mois, prix_gnr)), "Gazole routier": dict(zip(mois, prix_gr))}
fournisseurs = {"Gazole non routier": ["TotalEnergies Rail", "Fournisseur GNR Ouest", "Fournisseur GNR Sud"],
                "Gazole routier": ["Carte carburant - Réseau A", "Carte carburant - Réseau B"]}

# Saisonnalité (hiver un peu plus fort, août plus faible) + dérive volontaire de certains sites
saison = {1: 1.08, 2: 1.06, 3: 1.02, 4: 1.0, 5: 0.98, 6: 0.97, 7: 0.92, 8: 0.85, 9: 1.0, 10: 1.03}
derive_site = {"S03": {9: 1.12, 10: 1.22}, "S05": {6: 0.9, 7: 0.9}}   # S03 dépasse fortement le budget en octobre

# ---------------- Transactions ----------------
ENGIN_SURCONSO = engins[(engins.Site_affectation == "S03") & (engins.Type_engin == "Locomotive diesel")].Matricule.iloc[0]
rows, num = [], 1
for m in mois:
    jours = pd.date_range(m.start_time, m.end_time.normalize(), freq="D")
    for _, e in engins.iterrows():
        carb, cap, plein, sd, conso, unite, nbp = types[e.Type_engin]
        # facteur = multiplicateur de consommation du mois (saisonnalité × dérive éventuelle du site), ex. 1,08 = +8 %
        facteur = saison[m.month] * derive_site.get(e.Site_affectation, {}).get(m.month, 1.0)
        n = max(1, rng.poisson(nbp * facteur))
        for _ in range(n):
            d = rng.choice(jours)
            q = float(np.clip(rng.normal(plein * facteur ** 0.5, sd), plein * 0.25, cap * 0.98))
            pu = prix[carb][m] * rng.uniform(0.985, 1.015)
            if e.Unite_conso == "L/h":
                activite = round(q / e.Conso_theorique * rng.uniform(0.9, 1.15), 1)
            else:
                activite = round(q / e.Conso_theorique * 100 * rng.uniform(0.9, 1.15), 0)
            surconso = e.Matricule == ENGIN_SURCONSO and m.month in (9, 10)
            if surconso:
                activite = round(activite / 1.45, 0)
            rows.append({
                "N_transaction": f"TR-2026-{num:06d}",
                "Date": pd.Timestamp(d),
                "Code_site": e.Site_affectation,
                "Matricule": e.Matricule,
                "Type_engin": e.Type_engin,
                "Carburant": carb,
                "Fournisseur": rng.choice(fournisseurs[carb]),
                "Quantite_L": round(q, 1),
                "Prix_unitaire_HT": round(pu, 4),
                "Montant_HT": round(q * pu, 2),
                "Activite": activite,
                "Unite_activite": "heures" if e.Unite_conso == "L/h" else "km",
                "_surconso": surconso,
            })
            num += 1
conso = pd.DataFrame(rows).sort_values("Date").reset_index(drop=True)

# Budget : construit à partir des volumes "normaux" (hors dérive) avec un léger biais de prévision
conso_ref = conso.copy()
conso_ref["Mois"] = conso_ref["Date"].dt.to_period("M")
base = conso_ref.groupby(["Mois", "Code_site", "Carburant"])["Quantite_L"].sum().reset_index()
bud_rows = []
for _, r in base.iterrows():
    dv = derive_site.get(r.Code_site, {}).get(r.Mois.month, 1.0)
    vol = r.Quantite_L / dv * rng.uniform(0.95, 1.06)
    pb = 1.10 if r.Carburant == "Gazole non routier" else 1.44        # prix budgété fixé en début d'année
    vol = round(vol, -1)
    bud_rows.append([str(r.Mois), r.Code_site, sites.set_index("Code_site").loc[r.Code_site, "Centre_cout"],
                     r.Carburant, vol, pb, round(vol * pb, 2)])
budget = pd.DataFrame(bud_rows, columns=["Mois", "Code_site", "Centre_cout", "Carburant",
                                         "Budget_volume_L", "Prix_budget_HT", "Budget_montant_HT"])

# ---------------- Injection d'anomalies (comme dans un vrai export) ----------------
anom = []
def pick(n, exclude=set()):
    idx = [i for i in rng.choice(conso.index, n * 3, replace=False) if i not in exclude][:n]
    exclude.update(idx)
    return idx
used = set(conso.index[conso["_surconso"]])
for t in conso.loc[conso["_surconso"], "N_transaction"]:
    anom.append((t, "Surconsommation anormale d'un engin (fuite / usage anormal ?)"))
conso = conso.drop(columns="_surconso")
for i in pick(12, used):
    conso.loc[i, "Quantite_L"] = np.nan; anom.append((conso.loc[i, "N_transaction"], "Quantité manquante"))
for i in pick(8, used):
    conso.loc[i, "Quantite_L"] = -conso.loc[i, "Quantite_L"]; anom.append((conso.loc[i, "N_transaction"], "Quantité négative"))
for i in pick(6, used):
    conso.loc[i, "Prix_unitaire_HT"] = round(conso.loc[i, "Prix_unitaire_HT"] * 10, 4)
    conso.loc[i, "Montant_HT"] = round(conso.loc[i, "Quantite_L"] * conso.loc[i, "Prix_unitaire_HT"], 2)
    anom.append((conso.loc[i, "N_transaction"], "Prix unitaire aberrant (erreur de virgule)"))
for i in pick(10, used):
    conso.loc[i, "Montant_HT"] = round(conso.loc[i, "Montant_HT"] * rng.choice([0.5, 1.5, 2.0]), 2)
    anom.append((conso.loc[i, "N_transaction"], "Montant incohérent avec quantité × prix"))
for i in pick(5, used):
    conso.loc[i, "Code_site"] = rng.choice(["S99", "S7", "s01 "]); anom.append((conso.loc[i, "N_transaction"], "Code site inconnu / mal saisi"))
for i in pick(5, used):
    conso.loc[i, "Matricule"] = "INCONNU-" + str(rng.integers(100, 999)); anom.append((conso.loc[i, "N_transaction"], "Matricule engin inconnu"))
for i in pick(6, used):
    conso.loc[i, "Carburant"] = "Gazole routier" if conso.loc[i, "Carburant"] == "Gazole non routier" else "Gazole non routier"
    anom.append((conso.loc[i, "N_transaction"], "Carburant incohérent avec l'engin"))
for i in pick(6, used):
    m = engins.set_index("Matricule").loc[conso.loc[i, "Matricule"], "Capacite_reservoir_L"]
    conso.loc[i, "Quantite_L"] = round(m * rng.uniform(1.5, 3), 1)
    conso.loc[i, "Montant_HT"] = round(conso.loc[i, "Quantite_L"] * conso.loc[i, "Prix_unitaire_HT"], 2)
    anom.append((conso.loc[i, "N_transaction"], "Quantité supérieure à la capacité du réservoir"))
for i in pick(4, used):
    conso.loc[i, "Date"] = pd.Timestamp("2025-12-28") + pd.Timedelta(days=int(rng.integers(0, 3)))
    anom.append((conso.loc[i, "N_transaction"], "Date hors période"))
# Doublons exacts (même transaction exportée deux fois)
dup_idx = pick(15, used)
dups = conso.loc[dup_idx].copy()
for t in dups["N_transaction"]:
    anom.append((t, "Doublon (ligne exportée deux fois)"))
conso = pd.concat([conso, dups]).sort_values(["Date", "N_transaction"]).reset_index(drop=True)

conso["Date"] = conso["Date"].dt.date
ref = pd.DataFrame(anom, columns=["N_transaction", "Anomalie_injectee"])

# ---------------- Écriture ----------------
lisez = pd.DataFrame({"Élément": [
    "Nature des données", "Période", "Périmètre", "Feuille Consommations", "Feuille Budget",
    "Feuille Ref_Sites", "Feuille Ref_Engins", "Qualité", "Prix"],
    "Description": [
    "Données 100 % FICTIVES générées pour le projet de cours (aucune donnée réelle SNCF).",
    "Janvier 2026 à octobre 2026 (10 mois clôturés).",
    f"{len(sites)} sites, {len(engins)} engins, {len(conso)} lignes de transactions carburant.",
    "Export brut des pleins de carburant (1 ligne = 1 plein). Contient volontairement des erreurs, comme un export réel.",
    "Budget mensuel par site et par carburant (volume et montant, prix budgété fixé en début d'année).",
    "Référentiel des sites : code, libellé, région, centre de coût.",
    "Référentiel du parc : matricule, type, site d'affectation, carburant attendu, capacité du réservoir, consommation théorique.",
    "Environ 2 % des lignes comportent une anomalie : doublons, valeurs manquantes, quantités négatives, prix aberrants, codes inconnus…",
    "Gazole non routier ≈ 1,10–1,20 €/L HT ; gazole routier ≈ 1,45–1,55 €/L HT (ordres de grandeur fictifs).",
]})
with pd.ExcelWriter(OUT, engine="openpyxl") as w:
    lisez.to_excel(w, sheet_name="Lisez-moi", index=False)
    conso.to_excel(w, sheet_name="Consommations", index=False)
    budget.to_excel(w, sheet_name="Budget", index=False)
    sites.to_excel(w, sheet_name="Ref_Sites", index=False)
    engins.to_excel(w, sheet_name="Ref_Engins", index=False)
ref.to_excel(OUT_REF, index=False, sheet_name="Anomalies_injectees")

# Mise en forme légère
wb = load_workbook(OUT)
head = PatternFill("solid", fgColor="1F3864")
for ws in wb.worksheets:
    for c in ws[1]:
        c.font = Font(bold=True, color="FFFFFF"); c.fill = head
        c.alignment = Alignment(vertical="center", wrap_text=True)
    for col in ws.columns:
        width = max(len(str(c.value)) if c.value is not None else 0 for c in col[:200])
        ws.column_dimensions[get_column_letter(col[0].column)].width = min(max(12, width + 2), 90)
    ws.freeze_panes = "A2"
    if ws.title != "Lisez-moi":
        ws.auto_filter.ref = ws.dimensions
for row in wb["Consommations"].iter_rows(min_row=2):
    row[1].number_format = "DD/MM/YYYY"
wb["Lisez-moi"].column_dimensions["B"].width = 110
wb.save(OUT)
print(len(conso), "lignes,", len(ref), "anomalies injectées")
