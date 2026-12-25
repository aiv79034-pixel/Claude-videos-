// node mtest.cjs who clips seqJSON times side out.jpg
const http = require('http'), fs = require('fs'), path = require('path'); const { chromium } = require('playwright'); const { execSync } = require('child_process');
const ROOT = path.resolve(__dirname, '../..');
const [who, clips, seqj, times, side, out] = process.argv.slice(2);
(async () => {
  const srv = http.createServer((q, r) => fs.readFile(path.join(ROOT, decodeURIComponent(q.url.split('?')[0])), (e, d) => { if (e) { r.statusCode = 404; return r.end(); } if (q.url.includes('.html')) r.setHeader('content-type', 'text/html'); r.end(d); })).listen(0);
  const b = await chromium.launch({ args: ['--use-angle=swiftshader', '--enable-unsafe-swiftshader'] });
  const p = await b.newPage(); p.on('console', (m) => console.log('[page]', m.text().slice(0, 400)));
  await p.goto(`http://localhost:${srv.address().port}/tools/mtest/mtest.html?who=${who}&clips=${clips}`);
  await p.waitForFunction(() => window.ready, null, { timeout: 300000 });
  console.log(JSON.stringify(await p.evaluate(() => window.info)));
  await p.evaluate((j) => window.seq(JSON.parse(j)), seqj);
  const dir = fs.mkdtempSync('/tmp/claude-0/s/950189618286/scratchpad/mt'); const ts = times.split(',').map(Number); let i = 0;
  for (const t of ts) { const [u, pos] = await p.evaluate(([t, sd]) => window.shot(t, sd), [t, side]); fs.writeFileSync(`${dir}/${String(i++).padStart(3, '0')}.jpg`, Buffer.from(u.split(',')[1], 'base64')); console.log(t, pos.map((v) => v.toFixed(2)).join(' ')); }
  const cols = Math.min(ts.length, 6);
  execSync(`ffmpeg -y -loglevel error -i ${dir}/%03d.jpg -vf "scale=240:-1,tile=${cols}x${Math.ceil(ts.length / cols)}" ${out}`);
  await b.close(); srv.close();
})();
