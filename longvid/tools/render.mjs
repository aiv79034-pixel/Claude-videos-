// LongVid renderer: node longvid/tools/render.mjs <scene.js relative to longvid/> [--w 1920 --h 1080 --fps 30 --stills a,b --out file --from --to]
import http from 'node:http'; import fs from 'node:fs'; import path from 'node:path'; import { spawn } from 'node:child_process';
import { createRequire } from 'node:module'; const require = createRequire(import.meta.url); const { chromium } = require('playwright');
const ROOT = path.resolve(path.dirname(new URL(import.meta.url).pathname), '..');
const a = process.argv.slice(2), scene = a[0], opt = (k, d) => { const i = a.indexOf('--' + k); return i >= 0 ? a[i + 1] : d; };
const W = +opt('w', 1920), H = +opt('h', 1080), FPS = +opt('fps', 30), stills = opt('stills', null);
const out = opt('out', path.join(ROOT, 'build', path.basename(path.dirname(scene))));
const MIME = { '.html': 'text/html', '.js': 'text/javascript', '.json': 'application/json', '.png': 'image/png', '.jpg': 'image/jpeg', '.ttf': 'font/ttf', '.otf': 'font/otf', '.woff2': 'font/woff2' };
const srv = http.createServer((q, r) => { const p = path.join(ROOT, decodeURIComponent(q.url.split('?')[0]));
  if (!p.startsWith(ROOT) || !fs.existsSync(p) || fs.statSync(p).isDirectory()) { r.writeHead(404); return r.end(); }
  r.writeHead(200, { 'Content-Type': MIME[path.extname(p)] || 'application/octet-stream' }); fs.createReadStream(p).pipe(r); }).listen(0);
const port = srv.address().port;
const browser = await chromium.launch(); const page = await browser.newPage({ viewport: { width: W, height: H } });
page.on('console', (m) => console.log('[page]', m.text())); page.on('pageerror', (e) => console.log('[pageerror]', e.message));
await page.goto(`http://127.0.0.1:${port}/web/player.html?scene=${scene}&w=${W}&h=${H}`);
await page.waitForFunction(() => window.LV_READY === true, null, { timeout: 120000 });
const dur = await page.evaluate(() => window.LV.duration);
const grab = async (t) => { await page.evaluate((t) => window.LV.frame(t), t); return page.locator('#c').screenshot({ type: 'png' }); };
fs.mkdirSync(path.dirname(out + '.x'), { recursive: true });
if (stills) { for (const s of stills.split(',')) { fs.writeFileSync(`${out}_still_${(+s).toFixed(2)}.png`, await grab(+s)); console.log('still', s); } }
else {
  fs.writeFileSync(out + '_cues.json', JSON.stringify(await page.evaluate(() => ({ duration: window.LV.duration, sfx: window.LV.sfx })), null, 1));
  const n0 = Math.round(+opt('from', 0) * FPS), n1 = Math.round(+opt('to', dur) * FPS);
  const ff = spawn('ffmpeg', ['-y', '-v', 'error', '-f', 'image2pipe', '-framerate', String(FPS), '-c:v', 'png', '-i', '-', '-c:v', 'libx264', '-preset', 'slow', '-crf', '17', '-pix_fmt', 'yuv420p', '-r', String(FPS), out + '.video.mp4'], { stdio: ['pipe', 'inherit', 'inherit'] });
  for (let n = n0; n < n1; n++) { const b = await grab(n / FPS); if (!ff.stdin.write(b)) await new Promise((r) => ff.stdin.once('drain', r)); if (n % 60 === 0) console.log('frame', n, '/', n1); }
  ff.stdin.end(); await new Promise((r) => ff.on('close', r));
}
await browser.close(); srv.close();
