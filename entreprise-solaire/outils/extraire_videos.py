"""Lit le tableau de marketing/contenu-30-jours.md et produit outils/videos.json."""
import json, re
from pathlib import Path
root = Path(__file__).resolve().parent.parent
rows = []
for line in (root / "marketing/contenu-30-jours.md").read_text(encoding="utf-8").splitlines():
    m = re.match(r"^\|\s*(\d+)\s*\|(.*)\|(.*)\|(.*)\|\s*$", line)
    if not m:
        continue
    clean = lambda s: s.strip().strip("«»").strip()
    rows.append({
        "jour": int(m[1]),
        "accroche": clean(m[2]),
        "points": [p.strip() for p in m[3].split(" / ")],
        "conclusion": clean(m[4]),
    })
assert len(rows) == 30, len(rows)
(root / "outils/videos.json").write_text(json.dumps(rows, ensure_ascii=False, indent=1), encoding="utf-8")
print(len(rows), "vidéos")
