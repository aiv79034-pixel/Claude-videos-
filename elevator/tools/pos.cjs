const http = require('http'), fs = require('fs'), path = require('path'); const { chromium } = require('playwright');
const ROOT = path.resolve(__dirname, '..');
(async () => {
  const srv = http.createServer((q, r) => fs.readFile(path.join(ROOT, decodeURIComponent(q.url.split('?')[0])), (e, d) => { if (e) { r.statusCode = 404; return r.end(); } if (q.url.includes('.html')) r.setHeader('content-type', 'text/html'); r.end(d); })).listen(0);
  const br = await chromium.launch({ args: ['--use-angle=swiftshader', '--enable-unsafe-swiftshader'] });
  const p = await br.newPage(); p.on('console', (m) => { if (m.text().startsWith('ERR')) console.log(m.text()); });
  await p.goto(`http://localhost:${srv.address().port}/index.html?w=64&h=114`);
  await p.waitForFunction(() => window.ready, null, { timeout: 600000 });
  const ts = []; for (let t = 0; t < 31.6; t += 0.25) ts.push(+t.toFixed(2));
  for (const r of await p.evaluate((ts) => window.dbgPos(ts), ts)) console.log(r.join('\t'));
  await br.close(); srv.close();
})();
