#!/usr/bin/env bash
# Inline the real list of notes (../../*.md) into index.html.
set -euo pipefail
cd "$(dirname "$0")"
ls ../../*.md | xargs -n1 basename | sed 's/\.md$//' | python3 -c "
import sys, json, pathlib
notes = json.dumps([l.strip() for l in sys.stdin])
src = pathlib.Path('src.html').read_text()
pathlib.Path('index.html').write_text(src.replace('@NOTES@', notes))
print('index.html ok')"
