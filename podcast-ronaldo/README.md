# Le Vestiaire : Cristiano Ronaldo, l'obsession

Un épisode de podcast **original** (environ 5 min 30) avec deux animateurs inventés, Léa et Karim.
Il raconte l'histoire de Cristiano Ronaldo : Madère, le Sporting, l'opération du cœur
à 15 ans, Manchester, le Real, l'Euro 2016, les 900 buts, et ce qui fait son secret.

- `episode.txt` : le script complet, une réplique par ligne (`LÉA:` ou `KARIM:`).
  Modifie-le pour changer l'épisode ou en écrire un nouveau.
- `fabriquer.py` : transforme le script en vidéo de podcast 16:9.
  Les voix sont générées par Piper (en local), la carte de l'animateur qui parle s'allume,
  et l'onde sonore est affichée.

## Fabriquer l'épisode

```bash
pip install piper-tts
# voix françaises (une seule fois), depuis huggingface.co/rhasspy/piper-voices :
#   fr/fr_FR/siwis/medium/fr_FR-siwis-medium.onnx (+ .onnx.json)  -> Léa
#   fr/fr_FR/tom/medium/fr_FR-tom-medium.onnx     (+ .onnx.json)  -> Karim
python3 fabriquer.py episode.txt --voix DOSSIER_DES_VOIX --sortie podcast
```

## En faire des clips TikTok

```bash
python3 ../tiktok-clipper/clipper.py podcast/le_vestiaire_ronaldo.mp4 \
  --clips 5 --min 20 --max 50 --langue fr --cadrage flou --modele medium
```

## À savoir avant de publier

- Les voix sont **synthétiques**. Indique-le dans la description, par exemple « voix IA ». TikTok demande
  d'étiqueter les contenus générés par IA.
- Le podcast **parle de** Ronaldo, il ne le fait pas parler. Aucune image de lui n'est utilisée.
- Les faits datent de l'écriture du script. Avant de publier, vérifie les chiffres qui bougent,
  comme son nombre de buts.
