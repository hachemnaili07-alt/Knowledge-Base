# Si c'était à refaire — film d'animation 3D

Court-métrage romantique en français (10 scènes, durée cible ≈ 30 min),
produit entièrement en local avec Blender 5.3 (Cycles) piloté par Python.

## État actuel

| Élément | État |
|---------|------|
| Scénario découpé en plans, 10 scènes | `storyboard/storyboard.md` |
| Bible des personnages (source unique) | `src/bible.py`, fiches rendues dans `bible/` |
| Personnages **humains réalistes** | `src/human.py` (données MakeHuman) |
| Décor du café (scènes 1 et 9) | `src/sets/cafe.py` |
| Scène 1 pilote (≈ 41 s) | `src/scenes/s01_rencontre.py` → `output/s01.mp4` |
| Scènes 2 à 10 | à produire après validation du pilote |

## Ce que la machine permet (et ne permet pas)

- 4 CPU, **pas de GPU** : rendu Cycles CPU. Le pilote est rendu en 960×540
  (≈ 15–25 s/image). La 1080p (`QUALITY=final`) et la 4K (`QUALITY=uhd`) sont
  prévues dans le code mais demandent un GPU ou une ferme de rendu.
- **Aucune API d'IA vidéo/voix configurée.** Une clé Google AI Studio (Veo)
  permettrait de générer des plans photoréalistes ; elle n'a pas été fournie.
- Voix : synthèse locale espeak-ng + MBROLA (intelligible mais robotique).
  Déposez de vrais enregistrements dans `assets/voices/<id>.wav`
  (ex. `s01_l1.wav`) : ils remplacent la synthèse, synchro labiale comprise.
- Musique et bruitages : synthétisés (piano, ambiance café, clochette…).

## Humains réalistes

`src/human.py` lit uniquement des **données** MakeHuman (aucun code tiers) :
maillage de base, morphologies (sexe, âge, musculature, poids, taille,
origine), squelette de 163 os avec pondérations, expressions faciales
(bouche ouverte, sourire, tristesse, sourcils, clignement) converties en clés
de forme, vêtements/cheveux/sourcils/cils/dents ajustés au corps.
Les rotations d'animation sont exprimées dans un repère « personnage »
puis converties dans le repère de repos de chaque os.

Récupérer les ressources (≈ 300 Mo, non versionnées) :

    bash tools/fetch_assets.sh

## Lancer

    python3 src/charsheet.py                     # fiches personnages -> bible/
    QUALITY=preview python3 src/render.py s01 --still 60,430,600
    QUALITY=pilot   python3 src/render.py s01    # rendu complet (relançable)
    python3 src/assemble.py s01                  # mixage + sous-titres + titre -> output/

Prérequis : `pip install bpy==5.3.0`, `apt install espeak-ng mbrola-fr1
mbrola-fr2 mbrola-fr3 mbrola-fr4 ffmpeg`.

## Arborescence

    src/bible.py          apparence, voix et morphologie des personnages
    src/human.py          humains réalistes (MakeHuman)
    src/characters.py     première version stylisée (« figurines »)
    src/anim.py           marche, regards, gestes, expressions, synchro labiale
    src/sets/cafe.py      décor
    src/scenes/           une scène = un module (découpage, caméras, dialogues)
    src/audio/            voix, musique, bruitages, mixage
    src/render.py         construction + rendu relançable
    src/assemble.py       montage final (ffmpeg)
    storyboard/           découpage technique des 10 scènes
    bible/                fiches personnages rendues
    output/               vidéos et sous-titres livrés
