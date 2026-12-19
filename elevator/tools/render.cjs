// node tools/render.cjs stills <t,t,...> <outdir> [w h]     -> jpg per time
// node tools/render.cjs frames <f0> <f1> <out.mp4> [w h]     -> 30 fps chunk via ffmpeg
const http = require('http'), fs = require('fs'), path = require('path'); const { chromium } = require('playwright'); const { spawn } = require('child_process');
const ROOT = path.resolve(__dirname, '..');
const [mode, a, b, c, w, h] = process.argv.slice(2);
(async () => {
  const srv = http.createServer((q, r) => fs.readFile(path.join(ROOT, decodeURIComponent(q.url.split('?')[0])), (e, d) => { if (e) { r.statusCode = 404; return r.end(); } if (q.url.includes('.html')) r.setHeader('content-type', 'text/html'); r.end(d); })).listen(0);
  const br = await chromium.launch({ args: ['--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--disable-gpu-sandbox'] });
  const p = await br.newPage(); p.on('console', (m) => { const s = m.text(); if (!s.includes('GL Driver') && !s.includes('GPU stall')) console.log('[page]', s.slice(0, 500)); });
  const W = mode === 'stills' ? (c && w ? +w : 540) : (w ? +w : 1080), H = mode === 'stills' ? (h ? +h : 960) : (h ? +h : 1920);
  const WW = mode === 'stills' ? (w ? +w : 540) : W, HH = mode === 'stills' ? (h ? +h : 960) : H;
  await p.goto(`http://localhost:${srv.address().port}/index.html?w=${WW}&h=${HH}&story=${process.env.STORY || ''}`);
  await p.waitForFunction(() => window.ready, null, { timeout: 600000 });
  const shot = async (t) => { const u = await p.evaluate((t) => window.renderAt(t), t); return Buffer.from(u.split(',')[1], 'base64'); };
  if (mode === 'stills') {
    fs.mkdirSync(b, { recursive: true });
    for (const t of a.split(',').map(Number)) { const t0 = Date.now(); fs.writeFileSync(`${b}/t${t.toFixed(2).padStart(6, '0')}.jpg`, await shot(t)); console.log('t', t, Date.now() - t0, 'ms'); }
  } else {
    const f0 = +a, f1 = +b;
    const ff = spawn('ffmpeg', ['-y', '-loglevel', 'error', '-f', 'image2pipe', '-framerate', '30', '-c:v', 'mjpeg', '-i', '-', '-c:v', 'libx264', '-preset', 'medium', '-crf', '16', '-pix_fmt', 'yuv420p', c], { stdio: ['pipe', 'inherit', 'inherit'] });
    for (let f = f0; f < f1; f++) { const buf = await shot(f / 30); if (!ff.stdin.write(buf)) await new Promise((r) => ff.stdin.once('drain', r)); if (f % 15 === 0) console.log('frame', f); }
    ff.stdin.end(); await new Promise((r) => ff.on('close', r));
  }
  await br.close(); srv.close();
})();
