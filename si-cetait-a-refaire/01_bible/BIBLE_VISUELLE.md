# Bible visuelle

## Style global
Animation 3D cinéma aux proportions réalistes : peau avec diffusion sous-surface, cheveux
détaillés, éclairage global doux, profondeur de champ, grain léger. Caméra fluide (travellings,
mise au point qui passe d'un personnage à l'autre).

## Personnages (fiches dans `personnages/`)
| Personnage | Visage / cheveux | Silhouette | Tenue de référence |
|---|---|---|---|
| **Adam** (22) | peau olive claire, cheveux bruns courts dégradés, barbe légère, yeux marron | mince, sportif, 1m80 | veste en daim camel, t-shirt blanc, jean brut, baskets blanches, montre noire |
| **Lina** (21) | taches de rousseur, longs cheveux châtains ondulés avec reflets caramel, yeux noisette-vert | menue, 1m65 | pull crème en grosse maille, manteau beige, écharpe moutarde, collier cœur doré |
| **Yanis** (23) | peau brun foncé, cheveux noirs bouclés courts, barbe courte | carrure large, 1m83 | bomber kaki, sweat gris, chaîne argent |
| **Inès** (21) | carré noir lisse avec frange, rouge à lèvres, yeux marron foncé | élancée, 1m68 | perfecto noir, col roulé bordeaux, créoles argent |

Règle : chaque plan est généré en passant la fiche du personnage en image de référence.
Le collier cœur de Lina et la veste camel d'Adam sont les fils rouges visuels (la veste
tachée de chocolat revient en clin d'œil dans la scène 10).

## Palette et ambiance par scène
| Scène | Lumière | Palette | Musique |
|---|---|---|---|
| 1 Rencontre (café) | lampes tungstène chaudes, vitres embuées, nuit | ambre, brun, crème | piano léger, jazz de café |
| 2 Messages | écrans de téléphone dans le noir | bleu nuit + lueur blanche | piano doux |
| 3 Grande roue | néons de fête foraine, ville illuminée | rose, violet, or | piano + cordes |
| 4 Toit | guirlandes guinguette, ciel étoilé | or chaud, bleu profond | piano romantique |
| 5 Disputes | lumière froide d'appartement | gris, bleu froid | silence, nappes tendues |
| 6 Séparation | pluie battante, réverbères | bleu acier, désaturé | violoncelle mélancolique |
| 7 Six mois plus tard | lumière naturelle neutre | couleurs ternes, un peu de chaleur | piano solo |
| 8 Message | lueur du téléphone, soir | bleu → légère chaleur | piano qui renaît |
| 9 Retrouvailles | même café, lumière plus dorée qu'en S1 | ambre lumineux | orchestre |
| 10 Cinq ans plus tard | soleil du matin, maison | blanc chaud, pastels | thème principal, chaleureux |

## Fiches personnages générées (bibliothèque Runway)
Ces identifiants servent d'images de référence (`referenceImages[].taskId`) pour chaque plan.

| Personnage | Task ID Runway |
|---|---|
| Adam | `97f7f7e5-f40c-49c1-8547-47ba1cb78d72` |
| Lina | `47884756-eb7d-4c94-94a2-3e942ec02401` |
| Yanis | `9d33262e-f3fe-49ae-a010-86730a412c9e` |
| Inès | `e7f2f836-c650-42e0-bc34-8151daba45f2` |

(Les PNG sont visibles dans l'onglet Assets de Runway. Le conteneur de travail n'a pas pu les
télécharger : le domaine CDN de Runway n'est pas autorisé sur son réseau.)
