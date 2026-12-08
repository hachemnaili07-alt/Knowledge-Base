// Génère les vidéos verticales (1080x1920, 30 i/s) à partir de outils/videos.json.
// Usage : NODE_PATH=$(npm root -g) node outils/generer_videos.js [jour ...]
const { chromium } = require('playwright');
const { spawn } = require('child_process');
const path = require('path');
const fs = require('fs');

const ROOT = path.resolve(__dirname, '..');
const OUT = path.join(ROOT, 'marketing', 'videos');
const FPS = 30;
const T = { hook: 0, p: [2700, 5200, 7700], outro: 10300, end: 14500 }; // ms
const WORKERS = 4;

// Typographie : espaces insécables avant : ? ! et entre un nombre et son unité.
const nb = (s) => s.replace(/ ([:?!»])/g, '\u00a0$1').replace(/« /g, '«\u00a0').replace(/(\d) (?=[a-zA-Zc€%\d])/g, '$1\u00a0');
const esc = (s) => nb(s).replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;');
// Met en valeur les chiffres (prix, %, puissances, durées).
const hl = (s) => esc(s).replace(
  /(~?\d[\d\u00a0,.]*(?:–\d+)?\u00a0?(?:c€\/kWh|€\/an|€\/Wc|kWh\/kWc|c€|€|%|kWc|kWh|Wc|ans|jours|h)?)/g,
  '<b>$1</b>');

function html(v) {
  const hookSize = v.accroche.length < 35 ? 112 : v.accroche.length < 55 ? 96 : 84;
  const points = v.points.map((p, i) => `
    <div class="pt" style="animation-delay:${T.p[i]}ms"><span class="n">${i + 1}</span><span>${hl(p)}</span></div>`).join('');
  return `<!DOCTYPE html><html lang="fr"><head><meta charset="utf-8"><style>
  *{box-sizing:border-box;margin:0}
  body{width:1080px;height:1920px;overflow:hidden;font-family:Inter,"Noto Color Emoji",sans-serif;color:#fff;
    background:radial-gradient(circle at 80% 8%,#E8760A55 0,transparent 45%),radial-gradient(circle at 10% 95%,#F5B40033 0,transparent 40%),#14162b}
  .sun{position:absolute;right:-160px;top:-160px;width:520px;height:520px;border-radius:50%;
    background:radial-gradient(circle,#F5B400 0,#E8760A 60%,transparent 61%);opacity:.35;animation:spin 20s linear infinite}
  .sun:before{content:"";position:absolute;inset:-60px;border-radius:50%;border:18px dashed #F5B40055}
  @keyframes spin{to{transform:rotate(360deg)}}
  .bar{position:absolute;left:0;top:0;height:14px;background:linear-gradient(90deg,#E8760A,#F5B400);width:0;animation:grow ${T.end}ms linear forwards}
  @keyframes grow{to{width:100%}}
  .brand{position:absolute;top:150px;left:80px;font-weight:800;font-size:38px;letter-spacing:3px;color:#F5B400}
  .day{position:absolute;top:150px;right:80px;font-size:34px;color:#ffffff99;font-weight:600}
  .scene{position:absolute;left:80px;right:150px;top:300px;bottom:420px;display:flex;flex-direction:column;justify-content:center}
  b{color:#F5B400;font-weight:900}
  /* Accroche */
  .hook{opacity:0;animation:pop 600ms cubic-bezier(.2,1.4,.4,1) forwards, out 400ms ease-in ${T.p[0] - 400}ms forwards}
  .hook h1{font-size:${hookSize}px;line-height:1.08;font-weight:900}
  .hook .u{display:block;width:0;height:16px;margin-top:40px;background:#E8760A;border-radius:8px;animation:line 900ms 500ms ease-out forwards}
  @keyframes line{to{width:260px}}
  @keyframes pop{from{opacity:0;transform:scale(.7)}to{opacity:1;transform:scale(1)}}
  @keyframes out{to{opacity:0;transform:translateY(-80px)}}
  /* Points */
  .pts{opacity:1;animation:out 400ms ease-in ${T.outro - 400}ms forwards}
  .q{font-size:46px;font-weight:700;color:#ffffffaa;margin-bottom:60px;opacity:0;animation:fade 400ms ${T.p[0]}ms forwards}
  @keyframes fade{to{opacity:1}}
  .pt{display:flex;align-items:center;gap:34px;font-size:66px;font-weight:800;line-height:1.15;margin:34px 0;
    opacity:0;transform:translateX(120px);animation:slide 500ms cubic-bezier(.2,1.2,.4,1) forwards}
  @keyframes slide{to{opacity:1;transform:none}}
  .n{flex:none;width:104px;height:104px;border-radius:50%;background:#E8760A;display:flex;align-items:center;justify-content:center;font-size:56px;font-weight:900}
  /* Conclusion */
  .outro{opacity:0;align-items:flex-start;animation:pop 600ms cubic-bezier(.2,1.4,.4,1) ${T.outro}ms forwards}
  .card{background:linear-gradient(135deg,#E8760A,#F5B400);border-radius:40px;padding:70px 60px;box-shadow:0 30px 80px #0008}
  .card p{font-size:70px;font-weight:900;line-height:1.1}
  .card .s{font-size:40px;font-weight:600;margin-top:30px;opacity:.95}
  .arrow{font-size:120px;margin-top:50px;animation:bounce 700ms ${T.outro}ms ease-in-out infinite alternate}
  @keyframes bounce{to{transform:translateY(30px)}}
  .scene>*{position:absolute;inset:0;display:flex;flex-direction:column;justify-content:center}
  </style></head><body>
  <div class="sun"></div><div class="bar"></div>
  <div class="brand">☀️ PACK SOLAIRE 2026</div><div class="day">#${v.jour}</div>
  <div class="scene">
    <div class="hook"><h1>${hl(v.accroche)}</h1><span class="u"></span></div>
    <div class="pts"><div class="q">${esc(v.accroche)}</div>${points}</div>
    <div class="outro"><div class="card"><p>${hl(v.conclusion.replace(/: bio$/, ': lien en bio'))}</p><div class="s">Checklist anti-arnaque gratuite 🛡️</div></div><div class="arrow">👇</div></div>
  </div></body></html>`;
}

async function render(browser, v) {
  const page = await browser.newPage({ viewport: { width: 1080, height: 1920 } });
  await page.setContent(html(v), { waitUntil: 'load' });
  await page.evaluate(() => document.fonts.ready);
  await page.evaluate(() => document.getAnimations().forEach((a) => a.pause()));
  const file = path.join(OUT, `jour-${String(v.jour).padStart(2, '0')}.mp4`);
  const ff = spawn('ffmpeg', ['-y', '-loglevel', 'error', '-f', 'image2pipe', '-framerate', String(FPS), '-i', '-',
    '-f', 'lavfi', '-i', 'anullsrc=channel_layout=stereo:sample_rate=44100', '-shortest',
    '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '21', '-pix_fmt', 'yuv420p', '-c:a', 'aac', '-b:a', '64k',
    '-movflags', '+faststart', file], { stdio: ['pipe', 'inherit', 'inherit'] });
  const frames = Math.round((T.end / 1000) * FPS);
  for (let f = 0; f < frames; f++) {
    const t = (f * 1000) / FPS;
    await page.evaluate((t) => document.getAnimations().forEach((a) => { a.currentTime = t; }), t);
    const buf = await page.screenshot({ type: 'jpeg', quality: 92 });
    if (!ff.stdin.write(buf)) await new Promise((r) => ff.stdin.once('drain', r));
  }
  ff.stdin.end();
  await new Promise((res, rej) => ff.on('close', (c) => (c === 0 ? res() : rej(new Error('ffmpeg ' + c)))));
  await page.close();
  console.log('OK', path.relative(ROOT, file));
}

(async () => {
  fs.mkdirSync(OUT, { recursive: true });
  let videos = JSON.parse(fs.readFileSync(path.join(__dirname, 'videos.json'), 'utf8'));
  const only = process.argv.slice(2).map(Number);
  if (only.length) videos = videos.filter((v) => only.includes(v.jour));
  const browser = await chromium.launch();
  const queue = [...videos];
  await Promise.all(Array.from({ length: WORKERS }, async () => {
    while (queue.length) await render(browser, queue.shift());
  }));
  await browser.close();
})();
