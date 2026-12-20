# Chaîne automatique de clips TikTok

Tu donnes **une vidéo longue** (podcast, live, vlog, tuto, interview).
Tu récupères **des clips verticaux prêts à publier** sur TikTok, Reels ou Shorts :

- les **meilleurs passages** sont choisis automatiquement ;
- format **9:16** (1080×1920) ;
- **sous-titres animés mot par mot** : le mot prononcé s'allume en couleur ;
- **volume normalisé** au niveau des réseaux sociaux ;
- un fichier `RESUME.md` avec, pour chaque clip, une **description et des hashtags** proposés.

Tout tourne sur ton ordinateur : aucun abonnement et rien n'est envoyé sur internet.
La seule exception est le modèle de transcription, téléchargé une fois au premier lancement.

## Installation (une seule fois)

1. **Python 3.10+** : https://www.python.org/downloads/
2. **ffmpeg** :
   - Mac : `brew install ffmpeg`
   - Windows : `winget install ffmpeg`
   - Linux : `sudo apt install ffmpeg`
3. Les dépendances Python :

```bash
pip install -r requirements.txt
```

## Utilisation

```bash
python3 clipper.py ma_video.mp4
```

C'est tout. Les clips arrivent dans le dossier `clips_ma_video/`.

### Réglages utiles

| Option | Ce que ça fait | Exemple |
|---|---|---|
| `--clips 8` | Nombre de clips voulus (5 par défaut) | `--clips 10` |
| `--min 20 --max 60` | Durée des clips en secondes | `--min 15 --max 35` |
| `--langue fr` | Langue parlée (sinon détection automatique) | `--langue en` |
| `--cadrage flou` | Garde toute l'image avec un fond flouté. Idéal pour les jeux vidéo et les écrans. Par défaut : `centre`, qui zoome sur le centre, idéal face caméra | `--cadrage flou` |
| `--couleur vert` | Couleur du mot prononcé : jaune, vert, rose, cyan, blanc | `--couleur rose` |
| `--mots 2` | Nombre de mots affichés à la fois (3 par défaut) | `--mots 1` |
| `--modele medium` | Transcription plus précise, mais plus lente : tiny, base, small, medium, large-v3 | `--modele medium` |
| `--tout` | Sort le nombre de clips demandé même si certains passages sont faibles | `--tout` |
| `--police "Montserrat Black"` + `--dossier-polices polices/` | Utilise ta propre police | |

Exemple pour un live de jeu vidéo en anglais, 10 clips courts :

```bash
python3 clipper.py live.mp4 --clips 10 --min 15 --max 40 --langue en --cadrage flou --couleur vert
```

## Comment les passages sont choisis

Chaque passage possible (des phrases entières, jamais coupées au milieu) reçoit une note selon :

- **l'accroche** : la première phrase pose une question, contient un chiffre ou des mots forts (« personne », « secret », « erreur », « attention », « pourquoi »…). C'est ce qui empêche les gens de scroller ;
- **l'intensité** : exclamations, questions, mots forts tout au long du clip ;
- **le rythme** : beaucoup de paroles, peu de blancs ;
- **l'énergie de la voix** : on parle plus fort que d'habitude, donc il se passe quelque chose ;
- **une fin propre** sur une phrase complète ;
- **une durée** proche du milieu de la fourchette demandée.

Les passages nettement moins bons que le meilleur sont écartés. Mieux vaut 3 bons clips que 5 dont 2 ennuyeux.

## Conseils pour que ça marche vraiment

- **Relis toujours les clips** avant de publier. L'outil fait 90 % du travail, ton œil fait le reste.
- **Publie régulièrement** : 1 à 3 clips par jour, c'est ce qui fait grandir un compte.
- Si tu fais des clips **pour d'autres créateurs**, demande-leur l'autorisation : c'est aussi comme ça qu'on se fait payer pour ce travail.
- Le fichier `transcription.json` est gardé : relancer avec d'autres réglages (couleur, durée…) est alors beaucoup plus rapide.

## Exemple

`exemple_clip.mp4` : un clip produit par cet outil à partir d'une vidéo de test (image de test + voix de synthèse).
