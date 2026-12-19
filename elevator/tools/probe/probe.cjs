// node tools/probe/probe.cjs <model path rel to root> <outprefix>
const http = require('http'), fs = require('fs'), path = require('path'); const { chromium } = require('playwright');
const ROOT = path.resolve(__dirname, '../..');
(async () => {
  const srv = http.createServer((q, r) => fs.readFile(path.join(ROOT, decodeURIComponent(q.url.split('?')[0])), (e, d) => { if (e) { r.statusCode = 404; return r.end(); } if (q.url.includes('.html')) r.setHeader('content-type', 'text/html'); r.end(d); })).listen(0);
  const b = await chromium.launch({ args: ['--use-angle=swiftshader', '--enable-unsafe-swiftshader'] });
  const p = await b.newPage(); p.on('console', (m) => console.log('[page]', m.text().slice(0, 200)));
  await p.goto(`http://localhost:${srv.address().port}/tools/probe/probe.html?m=/${process.argv[2]}`);
  await p.waitForFunction(() => window.ready, null, { timeout: 300000 });
  const info = await p.evaluate(() => window.info); const box = await p.evaluate(() => window.box);
  console.log(JSON.stringify({ size: info.size, box, morphs: info.morphs.map(([n, m]) => [n, m.length, m.slice(0, 80)]), meshes: info.meshes, mats: info.mats.length }, null, 0));
  const [c, sz] = box; const h = sz[1];
  const views = { three: [c[0] + h * 1.6, c[1] + h * 0.6, c[2] + h * 2.0, c[0], c[1], c[2]], full: [c[0], c[1], c[2] + h * 2.6, c[0], c[1], c[2]], face: [c[0], c[1] + h * 0.42, c[2] + h * 0.55, c[0], c[1] + h * 0.42, c[2]] };
  for (const [k, v] of Object.entries(views)) { const u = await p.evaluate((v) => window.shot(...v), v); fs.writeFileSync(`${process.argv[3]}_${k}.jpg`, Buffer.from(u.split(',')[1], 'base64')); }
  await b.close(); srv.close();
})();
