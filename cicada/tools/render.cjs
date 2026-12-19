// node tools/render.cjs stills <t,t,...> <outdir> [w h sub]   -> jpg per time
// node tools/render.cjs frames <f0> <f1> <out.mp4> [w h sub]  -> 30 fps chunk (lossless-ish, crf 12)
const http = require('http'), fs = require('fs'), path = require('path'); const { chromium } = require('playwright'); const { spawn } = require('child_process');
const ROOT = path.resolve(__dirname, '..');
const [mode, a, b, c, w, h, sub] = process.argv.slice(2);
const MIME = { '.html': 'text/html', '.js': 'text/javascript', '.json': 'application/json', '.woff2': 'font/woff2', '.woff': 'font/woff' };
(async () => {
  const srv = http.createServer((q, r) => { const f = path.join(ROOT, decodeURIComponent(q.url.split('?')[0])); fs.readFile(f, (e, d) => { if (e) { r.statusCode = 404; return r.end(); } r.setHeader('content-type', MIME[path.extname(f)] || 'application/octet-stream'); r.end(d); }); }).listen(0);
  const br = await chromium.launch({ args: ['--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--disable-gpu-sandbox'] });
  const W = +(w || (mode === 'stills' ? 540 : 1080)), H = +(h || (mode === 'stills' ? 960 : 1920)), SUB = +(sub || (mode === 'stills' ? 1 : 4));
  const p = await br.newPage({ viewport: { width: W, height: H } });
  p.on('console', (m) => { const s = m.text(); if (!s.includes('GL Driver') && !s.includes('GPU stall')) console.log('[page]', s.slice(0, 400)); });
  p.on('pageerror', (e) => console.log('[pageerror]', e.message));
  await p.goto(`http://localhost:${srv.address().port}/index.html?w=${W}&h=${H}&sub=${SUB}`);
  await p.waitForFunction(() => window.ready, null, { timeout: 600000 });
  const shot = async (t) => { const u = await p.evaluate((t) => window.renderAt(t), t); return Buffer.from(u.split(',')[1], 'base64'); };
  if (mode === 'stills') {
    fs.mkdirSync(b, { recursive: true });
    for (const t of a.split(',').map(Number)) { const t0 = Date.now(); fs.writeFileSync(`${b}/t${t.toFixed(2).padStart(5, '0')}.jpg`, await shot(t)); console.log('t', t, Date.now() - t0, 'ms'); }
  } else {
    const f0 = +a, f1 = +b;
    const ff = spawn('ffmpeg', ['-y', '-loglevel', 'error', '-f', 'image2pipe', '-framerate', '30', '-c:v', 'mjpeg', '-i', '-', '-c:v', 'libx264', '-preset', 'medium', '-crf', '12', '-pix_fmt', 'yuv420p', c], { stdio: ['pipe', 'inherit', 'inherit'] });
    for (let f = f0; f < f1; f++) { const t0 = Date.now(); const buf = await shot(f / 30); if (!ff.stdin.write(buf)) await new Promise((r) => ff.stdin.once('drain', r)); if (f % 30 === 0) console.log('frame', f, Date.now() - t0, 'ms'); }
    ff.stdin.end(); await new Promise((r) => ff.on('close', r));
  }
  await br.close(); srv.close();
})();
