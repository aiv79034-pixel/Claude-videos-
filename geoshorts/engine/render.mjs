// GeoShorts frame renderer: static server + headless Chromium (SwiftShader WebGL2) -> PNG frames -> ffmpeg.
// usage:
//   node engine/render.mjs <project> [--w 1080 --h 1920 --from 0 --to <sec> --step 1 --stills t1,t2 --out file.mp4]
import http from 'node:http';
import fs from 'node:fs';
import path from 'node:path';
import { spawn } from 'node:child_process';
import { createRequire } from 'node:module';
import { fileURLToPath } from 'node:url';
const require = createRequire(import.meta.url);
const { chromium } = require('playwright');

const ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
const args = process.argv.slice(2);
const project = args[0];
const opt = (k, d) => { const i = args.indexOf('--' + k); return i >= 0 ? args[i + 1] : d; };
const W = +opt('w', 1080), H = +opt('h', 1920), FPS = +opt('fps', 30);
const stills = opt('stills', null);
const out = opt('out', path.join(ROOT, 'build', project, `${project}_${W}x${H}.mp4`));

const MIME = { '.html': 'text/html', '.js': 'text/javascript', '.mjs': 'text/javascript', '.json': 'application/json',
  '.png': 'image/png', '.jpg': 'image/jpeg', '.ttf': 'font/ttf', '.otf': 'font/otf', '.svg': 'image/svg+xml', '.webp': 'image/webp' };
const server = http.createServer((req, res) => {
  const p = path.join(ROOT, decodeURIComponent(req.url.split('?')[0]));
  if (!p.startsWith(ROOT) || !fs.existsSync(p) || fs.statSync(p).isDirectory()) { res.writeHead(404); return res.end(); }
  res.writeHead(200, { 'Content-Type': MIME[path.extname(p)] || 'application/octet-stream', 'Cache-Control': 'no-store' });
  fs.createReadStream(p).pipe(res);
});
await new Promise((r) => server.listen(0, '127.0.0.1', r));
const port = server.address().port;

// GS_ANGLE=metal uses a Mac's GPU (faster); the default software renderer is what every delivered video used.
const browser = await chromium.launch({ args: [`--use-angle=${process.env.GS_ANGLE || 'swiftshader'}`, '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist',
  '--disable-gpu-driver-bug-workarounds', '--js-flags=--max-old-space-size=8192'] });
const page = await browser.newPage({ viewport: { width: W, height: H }, deviceScaleFactor: 1 });
page.on('console', (m) => { if (m.type() === 'error' || m.text().startsWith('[gs]')) console.log('[page]', m.text()); });
page.on('pageerror', (e) => console.log('[pageerror]', e.message));
await page.goto(`http://127.0.0.1:${port}/engine/web/index.html`);
await page.waitForFunction(() => window.GS_BOOT);
if (process.env.GS_DEBUG) await page.evaluate(() => (window.GS_DEBUG = 1));
const info = await page.evaluate(async ([proj, W, H, FPS]) => await window.GS_BOOT(proj, W, H, FPS), [project, W, H, FPS]);
fs.mkdirSync(path.join(ROOT, 'build', project), { recursive: true });
fs.writeFileSync(path.join(ROOT, 'build', project, 'cues.json'), JSON.stringify({ duration: info.duration, sfx: info.sfx, T: info.T }, null, 1));
console.log('booted', { duration: info.duration, regions: info.regions, cues: info.sfx.length, haveChars: info.haveChars });
if (process.env.GS_PROBE) console.log('probe', await page.evaluate(() => { const R = window.GS_R; const gl = R.gl; window.GS.frame(2);
  const px = (fbo, fl) => { gl.bindFramebuffer(gl.FRAMEBUFFER, fbo); const a = fl ? new Float32Array(4) : new Uint8Array(4); gl.readPixels(R.W/2, R.H/2, 1, 1, gl.RGBA, fl ? gl.FLOAT : gl.UNSIGNED_BYTE, a); return Array.from(a); };
  return { floatBlend: !!gl.getExtension('EXT_float_blend'), scene: px(R.sceneFbo.f, false), acc: px(R.accFbo.f, true), err: gl.getError() }; }));

async function grab(t) {
  await page.evaluate((t) => window.GS.frame(t), t);
  if (await page.evaluate(() => { const c = document.getElementById('gl'), g = c && (c.getContext('webgl2')); return !g || g.isContextLost(); })) { console.error(`GL context lost at ${t}s (out of memory?): render fewer parts at once`); process.exit(3); }   // else the rest of the video is silently white
  return await page.locator('#gl').screenshot({ type: 'png', animations: 'disabled', caret: 'initial' });
}

if (stills) {
  const dir = path.join(ROOT, 'build', project, 'stills'); fs.mkdirSync(dir, { recursive: true });
  for (const s of stills.split(',')) {
    const t = +s; const buf = await grab(t);
    fs.writeFileSync(path.join(dir, `still_${t.toFixed(2)}.png`), buf); console.log('still', t);
  }
} else {
  const from = +opt('from', 0), to = +opt('to', info.duration), step = +opt('step', 1);
  const n0 = Math.round(from * FPS), n1 = Math.round(to * FPS);
  const ff = spawn('ffmpeg', ['-y', '-v', 'error', '-f', 'image2pipe', '-framerate', String(FPS / step), '-c:v', 'png', '-i', '-',
    '-c:v', 'libx264', '-preset', 'slow', '-crf', W >= 1440 ? '14' : '16', '-pix_fmt', 'yuv420p', '-profile:v', 'high',
    '-r', String(FPS), '-movflags', '+faststart', out + '.video.mp4'], { stdio: ['pipe', 'inherit', 'inherit'] });
  const t0 = Date.now();
  for (let n = n0; n < n1; n += step) {
    const buf = await grab(n / FPS);
    if (!ff.stdin.write(buf)) await new Promise((r) => ff.stdin.once('drain', r));
    if ((n - n0) % 30 === 0) console.log(`frame ${n}/${n1}  ${((Date.now() - t0) / 1000 / Math.max(1, (n - n0) / step + 1)).toFixed(2)} s/frame`);
  }
  ff.stdin.end(); await new Promise((r) => ff.on('close', r));
  console.log('video', out + '.video.mp4');
}
await browser.close(); server.close();
