#!/usr/bin/env bash
# Récupère les DONNÉES MakeHuman utilisées pour les humains réalistes.
# Seules les données (maillages, morphologies, squelette, textures) sont lues
# par notre code (src/human.py) ; aucun code tiers n'est exécuté.
#
# Licences : données MakeHuman / MPFB (base, morphologies, squelette : CC0) ;
# vêtements et cheveux du dépôt d'assets : en-têtes AGPLv3 (usage à vérifier
# avant une diffusion commerciale du film).
set -euo pipefail
cd "$(dirname "$0")/../assets"
mkdir -p ext && cd ext

[ -d mpfb2 ] || git clone --depth 1 https://github.com/makehumancommunity/mpfb2

if [ ! -d mha ]; then
  git clone --depth 1 --filter=blob:none --no-checkout https://github.com/dmaugis/makehuman-py3-assets mha
  (cd mha && git sparse-checkout init --no-cone && git sparse-checkout set \
     'base/eyebrows/eyebrow001/*' 'base/eyelashes/eyelashes01/*' \
     'base/teeth/teeth_base/*' 'base/tongue/tongue01/*' \
     'base/hair/short02/*' 'base/hair/long01/*' 'base/hair/ponytail01/*' \
     'base/hair/short04/*' 'base/hair/bob02/*' \
     'base/clothes/male_casualsuit0*/*' 'base/clothes/female_casualsuit0*/*' \
     'base/clothes/shoes0*/*' 'base/skins/textures/young_*' \
     && GIT_LFS_SKIP_SMUDGE=1 git checkout -q HEAD)
fi

# Les textures sont stockées en Git LFS : on les télécharge via media.githubusercontent.com
cd mha
grep -rl "^version https://git-lfs" base --include=*.png --include=*.jpg | grep -v thumb | while read -r f; do
  curl -fsSL -o "$f.tmp" "https://media.githubusercontent.com/media/dmaugis/makehuman-py3-assets/master/$f" \
    && mv "$f.tmp" "$f"
done
find base/hair -type d -name materials -prune -exec rm -r {} +
echo "Ressources prêtes dans assets/ext/"
