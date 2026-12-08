"""Génère produit/simulateur-solaire-2026.xlsx (toutes les cellules de calcul sont des formules)."""
from pathlib import Path

from openpyxl import Workbook
from openpyxl.formatting.rule import CellIsRule
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.worksheet.datavalidation import DataValidation

OUT = Path(__file__).resolve().parent.parent / "produit" / "simulateur-solaire-2026.xlsx"

ORANGE = "E8760A"
INPUT = PatternFill("solid", fgColor="FFF4D6")
HEAD = PatternFill("solid", fgColor=ORANGE)
RESULT = PatternFill("solid", fgColor="E7F5EA")
GREY = PatternFill("solid", fgColor="F2F2F2")
WHITE_B = Font(bold=True, color="FFFFFF")
B = Font(bold=True)
TITLE = Font(bold=True, size=16, color=ORANGE)
thin = Side(style="thin", color="CCCCCC")
BOX = Border(left=thin, right=thin, top=thin, bottom=thin)
EUR = '#,##0 "€"'
EUR2 = '#,##0.000 "€"'
PCT = "0%"
KWH = '#,##0 "kWh"'

wb = Workbook()


def title(ws, text, sub=None):
    ws["A1"] = text
    ws["A1"].font = TITLE
    if sub:
        ws["A2"] = sub
        ws["A2"].font = Font(italic=True, color="666666")


def label_rows(ws, start, rows, col_l="A", col_v="B", col_n="C"):
    """rows: list of (label, value, fmt, kind, note) ; kind in input/result/calc."""
    r = start
    for lab, val, fmt, kind, note in rows:
        ws[f"{col_l}{r}"] = lab
        c = ws[f"{col_v}{r}"]
        c.value = val
        if fmt:
            c.number_format = fmt
        c.border = BOX
        if kind == "input":
            c.fill = INPUT
        elif kind == "result":
            c.fill = RESULT
            c.font = B
        if note:
            ws[f"{col_n}{r}"] = note
            ws[f"{col_n}{r}"].font = Font(italic=True, color="777777")
        r += 1
    return r


# ---------------------------------------------------------------- Données
data = wb.active
data.title = "Données"
title(data, "Données de référence", "Ordres de grandeur France. Pour un chiffre exact : PVGIS (re.jrc.ec.europa.eu/pvg_tools)")
regions = [
    ("Hauts-de-France", 950), ("Bretagne / Normandie", 1000), ("Île-de-France", 1050),
    ("Grand Est", 1050), ("Centre / Pays de la Loire", 1100), ("Bourgogne-Franche-Comté", 1150),
    ("Auvergne-Rhône-Alpes", 1150), ("Nouvelle-Aquitaine", 1200), ("Occitanie", 1300),
    ("PACA", 1400), ("Corse", 1400),
]
data["A4"], data["B4"] = "Région", "kWh/kWc/an (sud, 30°)"
for c in ("A4", "B4"):
    data[c].fill, data[c].font = HEAD, WHITE_B
for i, (n, v) in enumerate(regions, start=5):
    data[f"A{i}"], data[f"B{i}"] = n, v
REG_RANGE = f"$A$5:$B${4 + len(regions)}"
REG_LIST = f"Données!$A$5:$A${4 + len(regions)}"

orients = [("Sud", 1.0), ("Sud-Est / Sud-Ouest", 0.95), ("Est / Ouest", 0.85), ("Nord", 0.6)]
data["D4"], data["E4"] = "Orientation", "Coefficient"
for c in ("D4", "E4"):
    data[c].fill, data[c].font = HEAD, WHITE_B
for i, (n, v) in enumerate(orients, start=5):
    data[f"D{i}"], data[f"E{i}"] = n, v
ORI_RANGE = f"$D$5:$E${4 + len(orients)}"
ORI_LIST = f"Données!$D$5:$D${4 + len(orients)}"

# Taux d'autoconsommation estimé selon ratio production / consommation annuelle
ratios = [(0, 0.95), (0.15, 0.9), (0.3, 0.75), (0.5, 0.6), (0.75, 0.45), (1.0, 0.35), (1.5, 0.25), (2.0, 0.2)]
data["G4"], data["H4"] = "Ratio prod/conso ≥", "Autoconso. de base"
for c in ("G4", "H4"):
    data[c].fill, data[c].font = HEAD, WHITE_B
for i, (r_, t) in enumerate(ratios, start=5):
    data[f"G{i}"], data[f"H{i}"] = r_, t
    data[f"H{i}"].number_format = PCT
RAT_RANGE = f"$G$5:$H${4 + len(ratios)}"
for col, w in zip("ABCDEFGH", (28, 22, 4, 22, 12, 4, 20, 20)):
    data.column_dimensions[col].width = w

# ---------------------------------------------------------------- Simulateur
sim = wb.create_sheet("Simulateur", 0)
title(sim, "Simulateur de rentabilité solaire 2026",
      "Remplis les cases jaunes. Les cases vertes sont les résultats. Chiffres par défaut au 08/12/2026, à vérifier.")
sim["A4"] = "1. Ta maison"
sim["A4"].font = B
rows = [
    ("Région", "Île-de-France", None, "input", "Liste déroulante"),
    ("Orientation du toit / balcon", "Sud", None, "input", "Liste déroulante"),
    ("Production réelle PVGIS (kWh/kWc/an), si connue", None, "0", "input", "Laisse vide pour utiliser la région"),
    ("Consommation annuelle (kWh)", 4500, KWH, "input", "Sur ta facture ou ton espace Enedis"),
    ("Quelqu'un à la maison en journée ?", "Non", None, "input", "Oui / Non : +10 points d'autoconsommation"),
    ("Routeur solaire / ballon piloté ?", "Non", None, "input", "Oui / Non : +15 points d'autoconsommation"),
]
label_rows(sim, 5, rows)  # B5..B10
sim["A12"] = "2. L'installation"
sim["A12"].font = B
rows = [
    ("Puissance (kWc)  ex. 0,8 pour un kit", 3, "0.0", "input", None),
    ("Coût total TTC (€)", 7500, EUR, "input", "Devis, pose et démarches comprises"),
    ("Taux d'autoconsommation forcé (optionnel)", None, PCT, "input", "Laisse vide pour l'estimation automatique"),
    ("Remplacement onduleur : coût (€)", 1000, EUR, "input", "Mets 0 pour des micro-onduleurs garantis 25 ans"),
    ("Remplacement onduleur : année", 12, "0", "input", None),
]
label_rows(sim, 13, rows)  # B13..B17
sim["A19"] = "3. Hypothèses"
sim["A19"].font = B
rows = [
    ("Prix du kWh acheté TTC (€)", 0.2001, EUR2, "input", "Tarif Bleu Base 6 kVA, août 2026"),
    ("Hausse annuelle du prix de l'électricité", 0.03, PCT, "input", "Hypothèse : 2 à 4 %"),
    ("Tarif de rachat du surplus (€/kWh)", 0.011, EUR2, "input", "EDF OA depuis juin 2026 (0 pour un kit sans injection)"),
    ("Indexation annuelle du rachat", 0.02, PCT, "input", None),
    ("Perte de rendement des panneaux par an", 0.005, "0.0%", "input", "Typique : 0,4 à 0,6 %"),
    ("Durée de l'analyse (années)", 25, "0", "input", "Max 30"),
]
label_rows(sim, 20, rows)  # B20..B25

sim["A27"] = "4. Résultats"
sim["A27"].font = B
rows = [
    ("Productible retenu (kWh/kWc/an)",
     f'=IF(B7>0,B7,VLOOKUP(B5,Données!{REG_RANGE},2,FALSE))*VLOOKUP(B6,Données!{ORI_RANGE},2,FALSE)', "#,##0", "calc", None),
    ("Production année 1", "=B13*B28", KWH, "calc", None),
    ("Ratio production / consommation", "=IF(B8>0,B29/B8,0)", "0.00", "calc", None),
    ("Taux d'autoconsommation estimé",
     f'=MIN(0.98,VLOOKUP(B30,Données!{RAT_RANGE},2,TRUE)+IF(B9="Oui",0.1,0)+IF(B10="Oui",0.15,0))', PCT, "calc",
     "Estimation prudente, vérifie avec ta courbe Enedis"),
    ("Taux d'autoconsommation utilisé", "=IF(ISNUMBER(B15),B15,B31)", PCT, "result", None),
    ("Gain année 1", "=B29*B32*B20+B29*(1-B32)*B22", EUR, "result", None),
    ("Gain total sur la durée", "=SUMPRODUCT((Tableau!$A$3:$A$32<=B25)*Tableau!$F$3:$F$32)", EUR, "result", None),
    ("Bénéfice net (gains − coûts)", "=B34-B14-IF(B17<=B25,B16,0)", EUR, "result", None),
    ("Année de retour sur investissement",
     '=IFERROR(INDEX(Tableau!$A$3:$A$32,MATCH(TRUE,INDEX(Tableau!$H$3:$H$32>=0,0),0)),"Jamais")', "0", "result", None),
    ("Rendement annuel moyen (bénéfice / coût / durée)", "=IF(B14>0,B35/B14/B25,0)", "0.0%", "result",
     "À comparer avec un livret A (~1,5 à 3 %)"),
    ("Prix par Wc (€/Wc)", "=IF(B13>0,B14/(B13*1000),0)", "0.00", "result", "Alerte si > 3 €/Wc"),
    ("Verdict",
     '=IF(B35<=0,"❌ Pas rentable sur la durée",IF(B36<=8,"✅ Très bon investissement",IF(B36<=13,"👍 Rentable",IF(B36<=18,"⚠️ Rentabilité faible","❌ Peu intéressant"))))',
     None, "result", None),
]
label_rows(sim, 28, rows)  # B28..B39
sim["B39"].font = Font(bold=True, size=13)

dv_reg = DataValidation(type="list", formula1=REG_LIST, allow_blank=False)
dv_ori = DataValidation(type="list", formula1=ORI_LIST, allow_blank=False)
dv_yn = DataValidation(type="list", formula1='"Oui,Non"', allow_blank=False)
for dv in (dv_reg, dv_ori, dv_yn):
    sim.add_data_validation(dv)
dv_reg.add("B5")
dv_ori.add("B6")
dv_yn.add("B9")
dv_yn.add("B10")
sim.conditional_formatting.add("B38", CellIsRule(operator="greaterThan", formula=["3"], fill=PatternFill("solid", fgColor="F8D7DA")))
sim.column_dimensions["A"].width = 48
sim.column_dimensions["B"].width = 26
sim.column_dimensions["C"].width = 55
sim.freeze_panes = "A4"

# ---------------------------------------------------------------- Tableau annuel
tab = wb.create_sheet("Tableau", 1)
tab["A1"] = "Projection année par année (calculée automatiquement)"
tab["A1"].font = TITLE
hdr = ["Année", "Production (kWh)", "Prix kWh (€)", "Économie autoconso (€)", "Vente surplus (€)",
       "Gain de l'année (€)", "Dépense (€)", "Trésorerie cumulée (€)"]
for i, h in enumerate(hdr, start=1):
    c = tab.cell(row=2, column=i, value=h)
    c.fill, c.font = HEAD, WHITE_B
    c.alignment = Alignment(wrap_text=True, vertical="center")
for n in range(1, 31):
    r = n + 2
    S = "Simulateur!"
    tab[f"A{r}"] = n
    tab[f"B{r}"] = f"=IF(A{r}<={S}$B$25,{S}$B$29*(1-{S}$B$24)^(A{r}-1),0)"
    tab[f"C{r}"] = f"={S}$B$20*(1+{S}$B$21)^(A{r}-1)"
    tab[f"D{r}"] = f"=B{r}*{S}$B$32*C{r}"
    tab[f"E{r}"] = f"=B{r}*(1-{S}$B$32)*{S}$B$22*(1+{S}$B$23)^(MIN(A{r},20)-1)*(A{r}<=20)"
    tab[f"F{r}"] = f"=D{r}+E{r}"
    tab[f"G{r}"] = f"=IF(A{r}={S}$B$17,{S}$B$16,0)"
    prev = f"-{S}$B$14" if n == 1 else f"H{r-1}"
    tab[f"H{r}"] = f"=IF(A{r}<={S}$B$25,{prev}+F{r}-G{r},H{r-1})" if n > 1 else f"={prev}+F{r}-G{r}"
    for col, fmt in zip("BCDEFGH", (KWH, EUR2, EUR, EUR, EUR, EUR, EUR)):
        tab[f"{col}{r}"].number_format = fmt
    if n % 2 == 0:
        for col in "ABCDEFGH":
            tab[f"{col}{r}"].fill = GREY
tab.conditional_formatting.add("H3:H32", CellIsRule(operator="greaterThanOrEqual", formula=["0"], font=Font(color="1E7B34", bold=True)))
tab.conditional_formatting.add("H3:H32", CellIsRule(operator="lessThan", formula=["0"], font=Font(color="B00020")))
for col, w in zip("ABCDEFGH", (8, 16, 12, 18, 16, 16, 12, 20)):
    tab.column_dimensions[col].width = w
tab.row_dimensions[2].height = 32
tab.freeze_panes = "A3"

# ---------------------------------------------------------------- Batterie
bat = wb.create_sheet("Batterie", 2)
title(bat, "Une batterie, est-ce rentable ?", "Calcul du gain supplémentaire apporté par une batterie (TVA 20 %)")
rows = [
    ("Capacité utile (kWh)", 5, "0.0", "input", None),
    ("Coût TTC installé (€)", 4000, EUR, "input", "~500 à 900 €/kWh en 2026"),
    ("Jours par an où elle se remplit vraiment", 200, "0", "input", "Moins en hiver : 150 à 250"),
    ("Rendement charge/décharge", 0.9, PCT, "input", None),
    ("Durée de vie (années)", 12, "0", "input", None),
    ("kWh récupérés par an", "=B4*B6*B7", KWH, "calc", "Plafonné par ton surplus ci-dessous"),
    ("Surplus disponible (Simulateur)", "=Simulateur!B29*(1-Simulateur!B32)", KWH, "calc", None),
    ("kWh réellement utiles", "=MIN(B9,B10)", KWH, "calc", None),
    ("Gain par an (€)", "=B11*(Simulateur!B20-Simulateur!B22)", EUR, "result", "Chaque kWh stocké vaut : prix achat − prix rachat"),
    ("Gain sur la durée de vie (hausse incluse)",
     "=IF(Simulateur!B21=0,B12*B8,B12*((1+Simulateur!B21)^B8-1)/Simulateur!B21)", EUR, "result", None),
    ("Bilan net", "=B13-B5", EUR, "result", None),
    ("Verdict", '=IF(B14>0,"✅ Rentable dans ces hypothèses","❌ Pas rentable : mieux vaut un routeur solaire")', None, "result", None),
]
label_rows(bat, 4, rows)
bat.column_dimensions["A"].width = 42
bat.column_dimensions["B"].width = 22
bat.column_dimensions["C"].width = 50

# ---------------------------------------------------------------- Comparer devis
dev = wb.create_sheet("Comparer devis", 3)
title(dev, "Comparer jusqu'à 3 devis", "Remplis une colonne par devis. Les alertes s'affichent automatiquement.")
crit = [
    ("Nom de l'entreprise", "text"), ("Puissance (kWc)", "0.0"), ("Prix TTC (€)", EUR),
    ("Prix par Wc (€/Wc)", "calc"), ("Marque / modèle panneaux", "text"), ("Garantie produit panneaux (ans)", "0"),
    ("Garantie performance 25 ans (%)", PCT), ("Onduleur (marque, type)", "text"), ("Garantie onduleur (ans)", "0"),
    ("TVA appliquée", PCT), ("Démarches incluses (Oui/Non)", "text"), ("Attestation décennale fournie (Oui/Non)", "text"),
    ("RGE vérifié sur france-renov.gouv.fr (Oui/Non)", "text"), ("Production annuelle annoncée (kWh)", KWH),
    ("Taux d'autoconso. annoncé", PCT), ("Acompte demandé (%)", PCT), ("Démarchage à domicile ? (Oui/Non)", "text"),
    ("Alertes", "alert"),
]
for i, h in enumerate(["Critère", "Devis 1", "Devis 2", "Devis 3"], start=1):
    c = dev.cell(row=4, column=i, value=h)
    c.fill, c.font = HEAD, WHITE_B
for idx, (lab, fmt) in enumerate(crit, start=5):
    dev[f"A{idx}"] = lab
    for col in "BCD":
        c = dev[f"{col}{idx}"]
        c.border = BOX
        if fmt == "calc":
            c.value = f"=IF(AND({col}6>0,{col}7>0),{col}7/({col}6*1000),\"\")"
            c.number_format = "0.00"
            c.fill = RESULT
        elif fmt == "alert":
            c.value = (
                f'=TRIM(IF(AND(ISNUMBER({col}8),{col}8>3),"Prix élevé. ","")'
                f'&IF({col}17="Non","RGE non vérifié ! ","")'
                f'&IF({col}16="Non","Pas de décennale ! ","")'
                f'&IF(AND(ISNUMBER({col}20),{col}20>0.3),"Acompte > 30 %. ","")'
                f'&IF({col}21="Oui","Démarchage : prudence, 14 j de rétractation. ","")'
                f'&IF(AND(ISNUMBER({col}10),{col}10<12),"Garantie panneaux courte. ",""))'
            )
            c.fill = RESULT
            c.alignment = Alignment(wrap_text=True, vertical="top")
        else:
            c.fill = INPUT
            if fmt != "text":
                c.number_format = fmt
dev.row_dimensions[5 + len(crit) - 1].height = 75
dev.column_dimensions["A"].width = 46
for col in "BCD":
    dev.column_dimensions[col].width = 28
dev.conditional_formatting.add("B8:D8", CellIsRule(operator="greaterThan", formula=["3"], fill=PatternFill("solid", fgColor="F8D7DA")))

# ---------------------------------------------------------------- Mode d'emploi
howto = wb.create_sheet("Mode d'emploi", 0)
title(howto, "Mode d'emploi (5 minutes)")
lines = [
    "1. Onglet « Simulateur » : remplis les cases JAUNES (région, orientation, consommation, puissance, prix du devis).",
    "2. Les cases VERTES te donnent le gain, l'année de retour sur investissement et un verdict.",
    "3. Teste plusieurs tailles : 0,8 kWc (kit), 3 kWc, 6 kWc. En 2026, la plus petite est souvent la plus rentable.",
    "4. Onglet « Tableau » : le détail année par année (usure des panneaux, hausse du prix, remplacement de l'onduleur).",
    "5. Onglet « Batterie » : vérifie si une batterie vaut le coup AVANT d'en acheter une.",
    "6. Onglet « Comparer devis » : saisis jusqu'à 3 devis, les alertes apparaissent automatiquement.",
    "",
    "Astuce : pour un résultat précis, mets ta vraie production PVGIS (re.jrc.ec.europa.eu/pvg_tools) dans le Simulateur.",
    "Astuce : si tu connais ton vrai taux d'autoconsommation (courbe Enedis), saisis-le dans « Taux forcé ».",
    "",
    "Chiffres par défaut au 08/12/2026 (rachat EDF OA ~1,1 c€/kWh, Tarif Bleu ~0,20 €/kWh). Vérifie-les avant de décider.",
    "Ce fichier est une aide à la décision, pas un conseil financier personnalisé.",
]
for i, t in enumerate(lines, start=3):
    howto[f"A{i}"] = t
howto.column_dimensions["A"].width = 120

wb.move_sheet("Données", offset=len(wb.sheetnames))
wb.active = 1
OUT.parent.mkdir(parents=True, exist_ok=True)
wb.save(OUT)
print(OUT)
