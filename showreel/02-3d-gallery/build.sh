#!/usr/bin/env bash
# Inline the wordmark plan, the poster atlas (covers from ../../images) and Geist into one self-contained index.html.
#   ./build.sh <geist-bold.ttf> <opentype.js dir>
set -euo pipefail
cd "$(dirname "$0")"
TTF=$1; export OPENTYPE=$2 TTF_PATH=$1
WORK=$(mktemp -d)
node ../tools/glyphs.mjs "$TTF" "$WORK/glyphs.json"
mkdir -p "$WORK/cells"; i=0
ls ../../images | grep -Ei '^(orly|oreilly).*\.(jpe?g|png|webp)$' | head -80 | while read -r f; do
  ffmpeg -loglevel error -y -i "../../images/$f" -frames:v 1 -vf "scale=240:320:force_original_aspect_ratio=increase,crop=240:320,format=rgb24" "$WORK/cells/$(printf %03d $i).png" </dev/null
  i=$((i+1)); done
ffmpeg -loglevel error -y -framerate 1 -i "$WORK/cells/%03d.png" -vf tile=10x8 -frames:v 1 -q:v 6 "$WORK/atlas.jpg"
ls ../../images | grep -Ei '^(orly|oreilly).*\.(jpe?g|png|webp)$' | head -80 | sed -n '57p;39p' > "$WORK/hi.txt"
n=0; while read -r f; do ffmpeg -loglevel error -y -i "../../images/$f" -vf "scale=900:1200:force_original_aspect_ratio=increase,crop=900:1200" -q:v 4 "$WORK/hi$n.jpg" </dev/null; n=$((n+1)); done < "$WORK/hi.txt"
python3 - "$WORK" <<'PY'
import sys, base64, pathlib
w = pathlib.Path(sys.argv[1]); src = pathlib.Path('src.html').read_text()
import os
font = base64.b64encode(pathlib.Path(os.environ['TTF_PATH']).read_bytes()).decode()
out = (src.replace('@GLYPHS_JSON@', (w / 'glyphs.json').read_text())
          .replace('@ATLAS_B64@', base64.b64encode((w / 'atlas.jpg').read_bytes()).decode())
          .replace('@HIA_B64@', base64.b64encode((w / 'hi1.jpg').read_bytes()).decode())
          .replace('@HIB_B64@', base64.b64encode((w / 'hi0.jpg').read_bytes()).decode())
          .replace('@FONT_B64@', font))
pathlib.Path('index.html').write_text(out)
print('index.html', len(out) // 1024, 'KB')
PY
