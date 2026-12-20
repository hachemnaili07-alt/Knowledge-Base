# Vidéos TikTok « histoire racontée » : Cristiano Ronaldo

Le format qu'on voit partout sur TikTok : une **voix off** qui raconte une histoire courte,
un **titre d'accroche**, un **gros mot-choc** animé par scène, des **sous-titres mot par mot**,
un flash à chaque coupe et une **barre de progression**.

Les sous-titres reprennent **exactement le texte du script**, donc sans faute.
Whisper sert seulement à les caler sur la voix.

## Les 3 vidéos prêtes

| Script | Accroche |
|---|---|
| `scripts/01_coeur.txt` | Le cœur de Ronaldo a failli tout arrêter |
| `scripts/02_alcool.txt` | Pourquoi Ronaldo ne boit jamais d'alcool |
| `scripts/03_euro2016.txt` | Le jour où Ronaldo est devenu entraîneur |

## Fabriquer une vidéo

```bash
pip install piper-tts faster-whisper numpy
# voix : fr/fr_FR/tom/medium/fr_FR-tom-medium.onnx (+ .json) sur huggingface.co/rhasspy/piper-voices
python3 monter.py scripts/01_coeur.txt --voix fr_FR-tom-medium.onnx
```

### Avec tes propres images ou extraits de Ronaldo

Mets des `.jpg`, `.png` ou `.mp4` dans un dossier. Ils passent en fond, un par scène :
zoom lent pour les photos, extrait pour les vidéos.

```bash
python3 monter.py scripts/01_coeur.txt --voix fr_FR-tom-medium.onnx --medias mes_images/ --musique son.mp3
```

Autres réglages : `--couleur vert|rose|cyan|blanc`, `--palette nuit`, `--vitesse 0.8` (voix plus rapide), `--mots 2`.

## Écrire une nouvelle histoire

```
TITRE: LE TITRE D'ACCROCHE EN MAJUSCULES
[MOT-CHOC] Ce que dit la voix pendant cette scène.
[AUTRE] Scène suivante.
```

Garde 6 à 8 scènes, soit 25 à 40 secondes. La 1re phrase doit donner envie de rester.

## Avant de publier

- Coche « contenu généré par IA » sur TikTok (la vidéo affiche déjà « voix IA »).
- Ajoute un son tendance directement dans l'appli TikTok, à volume bas.
- Les images ou extraits de matchs appartiennent à leurs auteurs (chaînes TV, ligues) et
  peuvent être retirés pour droits d'auteur. Préfère des images libres de droits ou les tiennes.
