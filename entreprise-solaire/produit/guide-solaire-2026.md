---
title: "Panneaux solaires en 2026 : rentable ou pas ?"
subtitle: "Le guide indépendant pour décider, dimensionner et ne pas se faire arnaquer après la réforme de juin 2026"
---

# Avant de commencer

Ce guide a un seul objectif : t'aider à répondre à **une** question avec tes propres chiffres. *Est-ce que des panneaux solaires sont rentables chez moi, en 2026 ?*

Il est accompagné du **simulateur** (fichier `simulateur-solaire-2026.xlsx`). Lis d'abord les chapitres 1 à 3, puis remplis le simulateur. Ça prend environ 20 minutes.

> **Chiffres à jour au 8 décembre 2026.** Les tarifs et les aides changent souvent. Chaque chiffre important est accompagné de l'endroit où le vérifier. Ce guide est une information générale, pas un conseil financier personnalisé. Vérifie toujours les textes officiels avant de signer.

---

# 1. Ce qui a changé en 2026 (et pourquoi tout le monde est perdu)

Pendant des années, le calcul était simple. Tu produisais, tu consommais une partie de ton électricité, et EDF OA te rachetait le reste à un prix correct. Tu touchais en plus une **prime à l'autoconsommation** de plusieurs centaines d'euros.

**En juin 2026, ce modèle a changé :**

| | Avant juin 2026 | Depuis juin 2026 (nouvelles demandes) |
|---|---|---|
| Rachat du surplus (≤ 9 kWc) | ~4 c€/kWh | **~1,1 c€/kWh** (indexé ~2 %/an, contrat 20 ans) |
| Prime à l'autoconsommation | ~80 €/kWc (selon trimestre) | **Supprimée** |
| TVA (≤ 9 kWc, sur toiture, critères remplis) | 5,5 % depuis le 1er oct. 2025 | 5,5 % (conditions renforcées) |
| Prix du kWh acheté (Tarif Bleu, Base 6 kVA) | ~19,4 c€ | **~20,0 c€ TTC** (août 2026) |

**Ce que ça veut dire, en une phrase :** un kWh que tu **consommes toi-même** te fait économiser ~20 c€. Un kWh que tu **revends** ne te rapporte plus que ~1 c€. C'est **18 fois moins**.

**La conséquence :** en 2026, la rentabilité dépend presque entièrement de ton **taux d'autoconsommation**, c'est-à-dire la part de ta production que tu utilises toi-même. Une installation trop grande, qui revend beaucoup, n'est plus rentable. Une installation **bien dimensionnée** peut l'être.

*Où vérifier :* l'arrêté tarifaire sur legifrance.gouv.fr (recherche « arrêté 1er juin 2026 photovoltaïque »), les tarifs d'achat sur edf-oa.fr et les tarifs réglementés sur cre.fr.

---

# 2. Les 4 chiffres qui décident de tout

Tu n'as besoin que de quatre chiffres pour savoir si c'est rentable.

## 2.1 Ta production : combien de kWh par kWc ?

Un panneau de 1 kWc produit environ, par an, avec une orientation plein sud et une inclinaison de ~30° :

| Région | Production approx. (kWh/kWc/an) |
|---|---|
| Hauts-de-France | 950 |
| Bretagne, Normandie | 1 000 |
| Île-de-France, Grand Est | 1 050 |
| Centre, Pays de la Loire | 1 100 |
| Bourgogne, Auvergne-Rhône-Alpes | 1 150 |
| Nouvelle-Aquitaine | 1 200 |
| Occitanie | 1 300 |
| PACA, Corse | 1 400 |

Selon l'orientation, multiplie par : sud **1,00**, sud-est ou sud-ouest **0,95**, est ou ouest **0,85**, nord **0,60** (à éviter).

**Pour un chiffre exact chez toi**, utilise PVGIS, l'outil gratuit de la Commission européenne (re.jrc.ec.europa.eu/pvg_tools). Tu cliques sur ta maison, tu indiques la puissance, et il te donne la production mois par mois.

## 2.2 Ton taux d'autoconsommation

C'est le chiffre le plus important. Les ordres de grandeur :

- **Installation surdimensionnée, personne à la maison en journée :** 25 à 40 %.
- **Installation bien dimensionnée, quelques habitudes adaptées :** 50 à 70 %.
- **Petite installation (kit 400 à 1 000 Wc) qui couvre la consommation de base :** 80 à 100 %.
- **Avec pilotage du ballon d'eau chaude, de la recharge de voiture électrique ou du lave-linge en journée :** +10 à +25 points.

## 2.3 Le coût réel installé

Ordres de grandeur constatés en 2026, pose comprise, TVA 5,5 % :

| Puissance | Fourchette de prix TTC |
|---|---|
| Kit prêt-à-brancher 400 à 800 Wc (sans installateur) | 400 à 1 200 € |
| 3 kWc | 6 500 à 9 000 € |
| 6 kWc | 10 000 à 14 000 € |
| 9 kWc | 14 000 à 19 000 € |

**Signal d'alarme :** au-delà d'environ **3 €/Wc** (soit 9 000 € pour 3 kWc), demande des explications et d'autres devis.

## 2.4 Le prix de ton électricité

Regarde ta facture : prix du kWh TTC, hors abonnement. Au Tarif Bleu Base 6 kVA, il est d'environ **0,20 €**. Si tu es en Heures Creuses, note le prix des **heures pleines**, puisque le solaire produit en journée.

---

# 3. Le calcul, expliqué simplement

**Gain par an ≈ (production × taux d'autoconsommation × prix du kWh) + (production × part revendue × tarif de rachat)**

**Exemple 1 : la grosse installation mal dimensionnée.** Une maison en Île-de-France, 6 kWc, 40 % d'autoconsommation, 12 000 €.

- Production : 6 × 1 050 = 6 300 kWh.
- Autoconsommé : 2 520 kWh × 0,20 € = **504 €**.
- Revendu : 3 780 kWh × 0,011 € = **42 €**.
- **Total : ~546 €/an.** Retour sur investissement : **~22 ans**, sans compter le remplacement de l'onduleur. **Pas rentable.**

**Exemple 2 : la même maison, bien dimensionnée.** 3 kWc, 70 % d'autoconsommation (ballon d'eau chaude piloté), 7 500 €.

- Production : 3 150 kWh.
- Autoconsommé : 2 205 kWh × 0,20 € = **441 €**.
- Revendu : 945 kWh × 0,011 € = **10 €**.
- **Total : ~451 €/an.** Retour : **~15 à 17 ans** (onduleur compris), puis ~8 à 10 ans de gains. **Correct, sans plus.**

**Exemple 3 : le kit prêt-à-brancher.** 800 Wc sur un balcon ou un jardin orienté sud, en Occitanie, 900 €, 95 % autoconsommés.

- Production : 0,8 × 1 300 = 1 040 kWh.
- Autoconsommé : 988 kWh × 0,20 € = **~198 €/an**.
- Retour : **~4,5 à 5 ans.** **Le meilleur rendement en 2026.**

> **À retenir :** en 2026, **plus petit et mieux utilisé** bat **plus grand et revendu**. Le simulateur fait ce calcul pour toi sur 25 ans, avec la hausse du prix de l'électricité, l'usure des panneaux et le remplacement de l'onduleur.

---

# 4. Bien dimensionner : la méthode en 3 étapes

1. **Trouve ta consommation « de fond » en journée.** Sur ton espace client Enedis (gratuit, avec ton compteur Linky), active la courbe de charge horaire. Regarde ta consommation entre 10 h et 16 h. Le frigo, la box, la VMC et les appareils en veille consomment souvent 150 à 400 W en permanence.
2. **Ajoute les usages que tu peux décaler** : ballon d'eau chaude, lave-linge, lave-vaisselle, recharge de voiture.
3. **Choisis une puissance qui couvre ça, pas plus.** Règle approximative : en kWc, vise **environ 1 kWc par 1 500 à 2 000 kWh de consommation qui peut avoir lieu en journée**. Le simulateur t'indique le taux d'autoconsommation probable selon la puissance.

**Le levier le plus rentable : le ballon d'eau chaude.** Un routeur solaire (150 à 400 €) envoie le surplus dans le ballon au lieu de le revendre 1 c€. Chaque kWh « sauvé » vaut alors ~20 c€.

**Et la batterie ?** En 2026, une batterie domestique coûte encore ~500 à 900 € par kWh de capacité, avec une TVA à 20 %. Elle est rarement rentable seule. Fais le calcul avec le simulateur (onglet « Batterie ») avant d'en acheter une.

---

# 5. Kit prêt-à-brancher ou installateur ?

| | Kit prêt-à-brancher | Installation par un pro |
|---|---|---|
| Puissance | 300 Wc à ~1 kWc | 3 à 9 kWc |
| Coût | 400 à 1 200 € | 6 500 à 19 000 € |
| Démarches | Déclaration (Convention d'Autoconsommation Sans Injection, CACSI) auprès d'Enedis, et mairie si visible depuis la rue | Déclaration préalable de travaux, raccordement, contrat EDF OA |
| TVA | 20 % | 5,5 % si tous les critères sont remplis |
| Rachat du surplus | Non | Oui (~1,1 c€) |
| Pour qui | Locataires, appartements avec balcon, petits budgets | Propriétaires, toiture bien orientée, consommation en journée importante |

**Important pour les kits :** la prise doit être sur un circuit dédié ou un circuit conforme, il faut respecter la puissance maximale admise et faire la déclaration à Enedis. Lis la notice et la norme indiquées par le fabricant.

---

# 6. Les arnaques à éviter (checklist)

Le solaire est **l'un des secteurs les plus touchés par le démarchage abusif en France**. Les signaux qui doivent t'alerter :

- ❌ Démarchage par téléphone, ou par un commercial qui se présente « de la part de l'État », « d'EDF » ou « de la mairie ». **Ces organismes ne démarchent pas.**
- ❌ Promesse « **autofinancée** » ou « **gratuite grâce aux aides** ». En 2026, ce n'est pas possible.
- ❌ Signature le jour même, « offre valable aujourd'hui seulement ».
- ❌ Crédit affecté proposé sur place, sans explication claire du TAEG.
- ❌ Prix au-delà de ~3 €/Wc sans justification.
- ❌ Batterie ou « optimiseur » imposés dans le pack.
- ❌ Pas de certificat **RGE** vérifiable sur france-renov.gouv.fr.

**Tes protections :**
- **Délai de rétractation de 14 jours** pour un contrat signé chez toi, et aucun paiement pendant 7 jours.
- Vérifie le SIRET sur annuaire-entreprises.data.gouv.fr et le label RGE sur france-renov.gouv.fr.
- Demande **au moins 3 devis**, détaillés (marque et modèle des panneaux et de l'onduleur, puissance, garanties, démarches incluses).
- En cas de problème : signale-le sur signal.conso.gouv.fr.

---

# 7. Comparer les devis : la grille

Pour chaque devis, note :

1. La puissance (kWc) et le **prix par Wc** (prix TTC ÷ puissance en W).
2. La marque et le modèle des panneaux, la garantie produit (≥ 12 ans) et la garantie de performance (≥ 80 % à 25 ans).
3. Le type d'onduleur (central ou micro-onduleurs) et sa garantie.
4. Le taux de TVA appliqué, avec la mention écrite de l'éligibilité à 5,5 % et les attestations.
5. Ce qui est inclus : démarches mairie, Enedis et EDF OA, Consuel, assurance décennale (demande l'attestation).
6. La production annuelle estimée **et le taux d'autoconsommation retenu**. S'il n'est pas indiqué, demande-le.
7. Le délai d'installation et les conditions de paiement (évite un acompte de plus de 30 %).

Reporte ces chiffres dans l'onglet « Comparer devis » du simulateur.

---

# 8. Ton plan d'action en 7 jours

| Jour | Action |
|---|---|
| 1 | Récupère ta consommation annuelle et ta courbe horaire sur ton espace Enedis |
| 2 | Calcule ta production sur PVGIS |
| 3 | Remplis le simulateur : teste 3 tailles (kit, 3 kWc, 6 kWc) |
| 4 | Décide : kit, installation, ou ne rien faire (c'est aussi une bonne décision) |
| 5 | Si installation : contacte 3 installateurs RGE (trouvés par toi, pas par démarchage) |
| 6 | Compare les devis avec la grille du chapitre 7 |
| 7 | Vérifie RGE, SIRET et décennale, puis signe uniquement si les chiffres tiennent |

---

# Sources officielles à consulter

- Légifrance : arrêtés tarifaires photovoltaïques.
- EDF OA (edf-oa.fr) : tarifs d'achat en vigueur et démarches.
- CRE (cre.fr) : tarifs réglementés de l'électricité.
- PVGIS (re.jrc.ec.europa.eu/pvg_tools) : production solaire chez toi.
- France Rénov' (france-renov.gouv.fr) : annuaire RGE et conseillers gratuits.
- Service-public.fr : fiches « panneaux solaires » et TVA.
- SignalConso (signal.conso.gouv.fr) : signaler un démarchage abusif.

*Ce guide fournit une information générale à jour à sa date de rédaction. Il ne remplace pas l'avis d'un conseiller France Rénov' (gratuit) ni la lecture des textes officiels.*
