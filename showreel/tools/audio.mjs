// Render a page's window.renderAudio() (OfflineAudioContext) to a WAV file.
//   node audio.mjs <html> <out.wav>
import { createRequire } from 'node:module';
import { pathToFileURL } from 'node:url';
import path from 'node:path';
import fs from 'node:fs';
const { chromium } = createRequire(import.meta.url)('playwright');
const [html, out] = process.argv.slice(2);
const browser = await chromium.launch();
const page = await browser.newPage();
await page.goto(pathToFileURL(path.resolve(html)).href + '?render');
await page.waitForFunction(() => window.ready === true);
const b64 = await page.evaluate(() => window.renderAudio());
fs.writeFileSync(out, Buffer.from(b64, 'base64'));
await browser.close();
console.log('wrote', out);
