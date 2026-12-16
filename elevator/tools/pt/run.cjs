const http = require('http'), fs = require('fs'), path = require('path'); const { chromium } = require('playwright');
const D = __dirname;
(async () => {
  const srv = http.createServer((q, r) => fs.readFile(path.join(D, decodeURIComponent(q.url.split('?')[0])), (e, d) => { if (e) { r.statusCode = 404; return r.end(); } if (q.url.includes('.html')) r.setHeader('content-type', 'text/html'); r.end(d); })).listen(0);
  const b = await chromium.launch({ args: ['--use-angle=swiftshader', '--enable-unsafe-swiftshader'] });
  const p = await b.newPage(); p.on('console', (m) => console.log('[page]', m.text().slice(0, 300)));
  await p.goto(`http://localhost:${srv.address().port}/pt.html?w=${process.argv[2]}&h=${process.argv[3]}`);
  await p.waitForFunction(() => window.ready, null, { timeout: 600000 });
  console.log('setScene ms', await p.evaluate(() => window.times.setScene));
  for (const n of [1, 1, 4, 16, 32]) console.log('samples', n, JSON.stringify(await p.evaluate((n) => window.sample(n), n)));
  const u = await p.evaluate(() => window.img()); fs.writeFileSync(process.argv[4], Buffer.from(u.split(',')[1], 'base64'));
  await b.close(); srv.close();
})();
