// Build-time: turn "KNOWLEDGE / BASE" (Geist Bold) into wall outlines + card slots for the 3D gallery.
//   node glyphs.mjs <Geist-Bold.ttf> <out.json>
import { createRequire } from 'node:module';
import fs from 'node:fs';
const require = createRequire(import.meta.url);
const opentype = require(process.env.OPENTYPE || 'opentype.js');

const [ttf, out] = process.argv.slice(2);
const font = opentype.parse(fs.readFileSync(ttf).buffer);
const CAP = 40;                                   // cap height in metres
const size = CAP / (font.tables.os2.sCapHeight / font.unitsPerEm);
const TRACK = 5.5, LINE_GAP = 22;
const lines = ['KNOWLEDGE', 'BASE'];

function flatten(path) {          // -> array of closed polygons [[x,y],...] (y down, font size units)
  const polys = []; let cur = null, x = 0, y = 0;
  const push = (px, py) => { cur.push([px, py]); x = px; y = py; };
  for (const c of path.commands) {
    if (c.type === 'M') { cur = []; polys.push(cur); push(c.x, c.y); }
    else if (c.type === 'L') push(c.x, c.y);
    else if (c.type === 'Q') { const x0 = x, y0 = y; for (let i = 1; i <= 12; i++) { const t = i / 12, u = 1 - t;
      push(u * u * x0 + 2 * u * t * c.x1 + t * t * c.x, u * u * y0 + 2 * u * t * c.y1 + t * t * c.y); } }
    else if (c.type === 'C') { const x0 = x, y0 = y; for (let i = 1; i <= 16; i++) { const t = i / 16, u = 1 - t;
      push(u*u*u*x0 + 3*u*u*t*c.x1 + 3*u*t*t*c.x2 + t*t*t*c.x, u*u*u*y0 + 3*u*u*t*c.y1 + 3*u*t*t*c.y2 + t*t*t*c.y); } }
  }
  return polys.map(p => { const q = p.filter((pt, i) => i === 0 || Math.hypot(pt[0] - p[i - 1][0], pt[1] - p[i - 1][1]) > 1e-3);
    if (Math.hypot(q[0][0] - q.at(-1)[0], q[0][1] - q.at(-1)[1]) < 1e-3) q.pop(); return q; }).filter(p => p.length > 2);
}
const inside = (polys, x, y) => { let c = false;
  for (const p of polys) for (let i = 0, j = p.length - 1; i < p.length; j = i++) {
    const [xi, yi] = p[i], [xj, yj] = p[j];
    if ((yi > y) !== (yj > y) && x < (xj - xi) * (y - yi) / (yj - yi) + xi) c = !c; }
  return c; };

// lay out the two lines, centred
const letters = [];
const lineW = lines.map(l => [...l].reduce((w, ch) => w + font.charToGlyph(ch).advanceWidth * size / font.unitsPerEm + TRACK, -TRACK));
lines.forEach((l, li) => {
  let x = -lineW[li] / 2; const baseY = li === 0 ? -LINE_GAP / 2 : CAP + LINE_GAP / 2;  // y down: line 1 above
  for (const ch of l) {
    const g = font.charToGlyph(ch);
    const polys = flatten(g.getPath(x, baseY, size));
    letters.push({ ch, line: li, polys });
    x += g.advanceWidth * size / font.unitsPerEm + TRACK;
  }
});
// recentre vertically: letters occupy y in [-LINE_GAP/2 - CAP, CAP + LINE_GAP/2]
// card slots: walk each contour, every SPACING metres, skip corners, face away from the solid
const SPACING = 1.9, HALF = 0.95;
const slots = [];
letters.forEach((L, li) => {
  L.polys.forEach((p, pi) => {
    const n = p.length, cum = [0];
    for (let i = 1; i <= n; i++) { const a = p[i - 1], b = p[i % n]; cum.push(cum[i - 1] + Math.hypot(b[0] - a[0], b[1] - a[1])); }
    const per = cum[n];
    const at = s => { s = ((s % per) + per) % per; let i = 1; while (cum[i] < s) i++;
      const a = p[i - 1], b = p[i % n], k = (s - cum[i - 1]) / (cum[i] - cum[i - 1] || 1); return [a[0] + (b[0] - a[0]) * k, a[1] + (b[1] - a[1]) * k]; };
    const count = Math.floor(per / SPACING), step = per / count;
    for (let k = 0; k < count; k++) {
      const s = k * step + step / 2, A = at(s - HALF), C = at(s), Bp = at(s + HALF);
      const t1 = Math.atan2(C[1] - A[1], C[0] - A[0]), t2 = Math.atan2(Bp[1] - C[1], Bp[0] - C[0]);
      let d = Math.abs(t1 - t2); if (d > Math.PI) d = 2 * Math.PI - d;
      if (d > 0.42) continue;                                    // corner: no card
      const tx = Bp[0] - A[0], ty = Bp[1] - A[1], tl = Math.hypot(tx, ty);
      let nx = ty / tl, ny = -tx / tl;
      if (inside(L.polys, C[0] + nx * 0.3, C[1] + ny * 0.3)) { nx = -nx; ny = -ny; }
      if (inside(L.polys, C[0] + nx * 0.3, C[1] + ny * 0.3)) continue;
      // chord midpoint sits slightly inside a convex curve: push onto the wall surface
      slots.push([+(C[0]).toFixed(3), +(C[1]).toFixed(3), +nx.toFixed(4), +ny.toFixed(4), li, pi, +(s / per).toFixed(4)]);
    }
  });
});
const round = p => p.map(([x, y]) => [+x.toFixed(3), +y.toFixed(3)]);
fs.writeFileSync(out, JSON.stringify({ cap: CAP, letters: letters.map(L => ({ ch: L.ch, line: L.line, polys: L.polys.map(round) })), slots }));
console.log(letters.length, 'letters', slots.length, 'slots', 'width', lineW.map(w => w.toFixed(1)));
