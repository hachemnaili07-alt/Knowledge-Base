#!/usr/bin/env bash
# Convertit les guides Markdown en PDF (pandoc -> HTML -> Chromium).
set -euo pipefail
cd "$(dirname "$0")/.."
for f in produit/guide-solaire-2026 produit/checklist-anti-arnaque; do
  pandoc "$f.md" -s --embed-resources --css outils/style.css -o "$f.html" --metadata lang=fr
  node -e "
    const { chromium } = require('playwright');
    (async () => {
      const b = await chromium.launch(); const p = await b.newPage();
      await p.goto('file://' + require('path').resolve('$f.html'));
      await p.pdf({ path: '$f.pdf', format: 'A4', printBackground: true,
        margin: { top: '16mm', bottom: '16mm', left: '14mm', right: '14mm' } });
      await b.close();
    })();"
  rm "$f.html"
  echo "OK $f.pdf"
done
