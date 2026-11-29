# Analyse de l'environnement (29/11/2026)

## Machine
- 4 CPU, 15 Go RAM, **pas de GPU**
- `ffmpeg` installé → montage, mixage, sous-titres : OK
- **Blender non installé.** Possible via `pip install bpy`, mais sans GPU et sans modèles 3D
  de personnages, le rendu serait des mannequins simplifiés, pas un rendu « film réaliste ».

## Runway (connecté, espace « hachem »)
- Offre : **Gratuite**, 500 crédits au départ
- Disponible : génération d'images (cohérence des personnages par références)
- **Indisponible sur l'offre gratuite** : vidéo, voix, musique, bruitages, upscale 4K

## Conclusion
La voie réaliste pour un film « 3D réaliste » est : images de référence → vidéo par IA
(image-to-video avec références des personnages) → voix françaises → musique → montage ffmpeg.
Cela exige une offre Runway payante.

## Estimation budgétaire (film de ~30 min = 1 800 s)
On compte ~2 essais par plan retenu, soit ~3 600 s générées.

| Option vidéo | Crédits/s | Crédits estimés | Commentaire |
|---|---|---|---|
| Économique (720p, son natif) | ~4–9 | 15 000 – 35 000 | qualité correcte, plus de retakes |
| Cohérence personnages (Kling O3/4, 720p–1080p) | ~16–24 | 55 000 – 85 000 | meilleure stabilité des visages |
| Haut de gamme (1080p) | ~68 | ~240 000 | qualité max, très coûteux |

Voix + musique + bruitages : ~1 000 – 3 000 crédits en plus.
Repère : l'offre Max = 9 500 crédits/mois ; packs : 1 000 crédits = 10 $.

**Scène pilote (60 s)** : ~600 à 1 500 crédits selon le modèle.
