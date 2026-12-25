// Offline renderer: static server + headless Chromium (SwiftShader WebGL2) + ffmpeg.
// usage: node tools/render.cjs video <out.mp4> <startFrame> <endFrame> [W H]
//        node tools/render.cjs stills <outPrefix> <f1,f2,...> [W H]
const http = require('http'), fs = require('fs'), path = require('path'), { spawn } = require('child_process');
const { chromium } = require('playwright');
const ROOT = path.resolve(__dirname, '..');
const MIME = { '.html': 'text/html', '.js': 'text/javascript', '.jpg': 'image/jpeg', '.png': 'image/png', '.hdr': 'application/octet-stream', '.json': 'application/json' };

function serve() {
  return new Promise((res) => {
    const s = http.createServer((req, rsp) => {
      const p = path.join(ROOT, decodeURIComponent(req.url.split('?')[0]));
      fs.readFile(p, (e, d) => { if (e) { rsp.writeHead(404); rsp.end(); return; } rsp.writeHead(200, { 'Content-Type': MIME[path.extname(p)] || 'application/octet-stream' }); rsp.end(d); });
    });
    s.listen(0, () => res(s));
  });
}

(async () => {
  const [mode, out, a, b, W = '1080', H = '1920'] = process.argv.slice(2);
  const srv = await serve();
  const browser = await chromium.launch({ args: ['--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist', '--js-flags=--max-old-space-size=4096'] });
  const page = await browser.newPage({ viewport: { width: 400, height: 400 } });
  page.on('console', (m) => { if (m.type() === 'error' || m.type() === 'warning') console.error('[page]', m.text()); });
  page.on('pageerror', (e) => console.error('[pageerror]', e.message));
  await page.goto(`http://localhost:${srv.address().port}/index.html?w=${W}&h=${H}`);
  await page.waitForFunction(() => window.ready || window.initError, null, { timeout: 600000 });
  const err = await page.evaluate(() => window.initError);
  if (err) { console.error(err); process.exit(1); }
  if (process.env.DEBUGCAM) await page.evaluate((d) => { window.DEBUGCAM = d.split(',').map(Number); }, process.env.DEBUGCAM);
  const t0 = Date.now();
  if (mode === 'stills') {
    const frames = b.split(',').map(Number);
    for (const f of frames) {
      const url = await page.evaluate((f) => window.renderAt(f, { type: 'image/jpeg' }), f);
      fs.writeFileSync(`${out}${String(f).padStart(5, '0')}.jpg`, Buffer.from(url.split(',')[1], 'base64'));
      console.log('still', f, ((Date.now() - t0) / 1000).toFixed(1) + 's');
    }
  } else {
    const s = +a, e = +b;
    const ff = spawn('ffmpeg', ['-y', '-v', 'error', '-f', 'image2pipe', '-framerate', '30', '-c:v', 'png', '-i', '-',
      '-c:v', 'libx264', '-preset', 'slow', '-crf', '14', '-pix_fmt', 'yuv420p', '-r', '30', out], { stdio: ['pipe', 'inherit', 'inherit'] });
    for (let f = s; f < e; f++) {
      const url = await page.evaluate((f) => window.renderAt(f), f);
      const buf = Buffer.from(url.split(',')[1], 'base64');
      if (!ff.stdin.write(buf)) await new Promise((r) => ff.stdin.once('drain', r));
      if ((f - s) % 10 === 0) console.log(`frame ${f} / ${e}  ${((Date.now() - t0) / 1000 / (f - s + 1)).toFixed(2)} s/f`);
    }
    ff.stdin.end(); await new Promise((r) => ff.on('close', r));
  }
  await browser.close(); srv.close();
})();
