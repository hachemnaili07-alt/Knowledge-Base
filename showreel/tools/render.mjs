// Frame-accurate capture of a page that exposes window.seek(t).
//   node render.mjs stills <html> <outDir> <w> <h> <t1,t2,...>
//   node render.mjs video  <html> <out.mp4> <w> <h> <fps> <subframes> <duration> [query] [shutter]
// Video: <subframes> evenly spaced samples per output frame are piped to ffmpeg,
// blended with tmix (motion blur) and decimated back to <fps>.
import { createRequire } from 'node:module';
const { chromium } = createRequire(import.meta.url)('playwright');
import { spawn } from 'node:child_process';
import { pathToFileURL } from 'node:url';
import path from 'node:path';
import fs from 'node:fs';

const [mode, html, out, W, H, ...rest] = process.argv.slice(2);
const w = +W, h = +H;

async function open(query) {
  const browser = await chromium.launch({ args: ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'] });
  const page = await browser.newPage({ viewport: { width: w, height: h }, deviceScaleFactor: 1 });
  page.on('console', m => { if (m.type() === 'error') console.error('[page]', m.text()); });
  page.on('pageerror', e => console.error('[pageerror]', e.message));
  const libDir = process.env.LOCAL_LIBS;   // optional: serve CDN modules from disk when the CDN is unreachable
  if (libDir) await page.route(/cdn\.jsdelivr\.net\/npm\/three@[^/]+\/(.*)$/, (route) => {
    const rel = route.request().url().replace(/^.*three@[^/]+\//, '');
    route.fulfill({ path: path.join(libDir, 'three', rel), contentType: 'application/javascript' });
  });
  await page.goto(pathToFileURL(path.resolve(html)).href + (query ? '?' + query : '?render'));
  await page.waitForFunction(() => typeof window.seek === 'function' && (window.ready === undefined || window.ready === true), null, { timeout: 120000 });
  await page.evaluate(() => document.fonts.ready);
  return { browser, page };
}

const seekAndShot = async (page, t, type = 'png') => {
  await page.evaluate(async t => { await window.seek(t); }, t);
  await page.evaluate(() => new Promise(r => requestAnimationFrame(() => requestAnimationFrame(r))));
  return page.screenshot({ type, ...(type === 'jpeg' ? { quality: 96 } : {}) });
};

if (mode === 'stills') {
  const times = rest[0].split(',').map(Number);
  fs.mkdirSync(out, { recursive: true });
  const { browser, page } = await open(rest[1]);
  for (const t of times) {
    const buf = await seekAndShot(page, t);
    fs.writeFileSync(path.join(out, `t${t.toFixed(3).padStart(7, '0')}.png`), buf);
  }
  await browser.close();
} else {
  const [fps, sub, dur, query, shutterArg] = rest;
  const F = Math.round(+fps * +dur), N = +sub, shutter = shutterArg ? +shutterArg : 0.5;
  const ff = spawn('ffmpeg', ['-y', '-loglevel', 'error', '-f', 'image2pipe', '-framerate', String(+fps * N), '-i', '-',
    '-vf', N > 1 ? `tmix=frames=${N},select='not(mod(n+1\\,${N}))',setpts=N/(${fps}*TB),format=yuv420p` : 'format=yuv420p',
    '-r', fps, '-c:v', 'libx264', '-preset', 'slow', '-crf', '16', '-pix_fmt', 'yuv420p', out], { stdio: ['pipe', 'inherit', 'inherit'] });
  const { browser, page } = await open(query);
  const t0 = Date.now();
  for (let f = 0; f < F; f++) {
    for (let s = 0; s < N; s++) {
      // samples spread across the shutter, centred on the frame time
      const t = (f + (N > 1 ? (s / (N - 1) - 0.5) * shutter : 0)) / +fps;
      const buf = await seekAndShot(page, t, N > 1 ? 'png' : 'png');
      if (!ff.stdin.write(buf)) await new Promise(r => ff.stdin.once('drain', r));
    }
    if (f % 60 === 0) console.log(`frame ${f}/${F}  ${((Date.now() - t0) / 1000).toFixed(0)}s`);
  }
  ff.stdin.end();
  await new Promise(r => ff.on('close', r));
  await browser.close();
  console.log('done', out);
}
