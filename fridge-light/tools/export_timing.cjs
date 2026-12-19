// Dump sound-design data from the live scene: SFX cues, beat times, per-frame states (fridge light,
// camera inside/outside, bulb). Writes audio/timing.json
const http = require('http'), fs = require('fs'), path = require('path');
const { chromium } = require('playwright');
const ROOT = path.resolve(__dirname, '..');
(async () => {
  const srv = http.createServer((q, r) => fs.readFile(path.join(ROOT, q.url.split('?')[0]), (e, d) => r.end(d))).listen(0);
  const b = await chromium.launch({ args: ['--use-angle=swiftshader', '--enable-unsafe-swiftshader'] });
  const p = await b.newPage();
  await p.goto(`http://localhost:${srv.address().port}/index.html?w=64&h=114`);
  await p.waitForFunction(() => window.ready, null, { timeout: 300000 });
  const data = await p.evaluate(() => {
    const w = window.world, out = { cues: window.cues, times: window.TIMES, states: [] };
    const N = Math.ceil(window.duration * 30);
    for (let f = 0; f <= N; f += 2) {
      const t = f / 30; window.storyUpdate(t);
      const c = w.camera.position;
      const inside = c.z < 0.05 && c.x > -4.2 && c.x < 3.5 && c.y < 2.6;
      out.states.push([+t.toFixed(3), w.lights.fridgeSpot.intensity > 0.01 ? 1 : 0, inside ? 1 : 0, +c.x.toFixed(2), +c.z.toFixed(2)]);
    }
    return out;
  });
  fs.writeFileSync(path.join(ROOT, 'audio/timing.json'), JSON.stringify(data));
  console.log('cues', data.cues.length, 'states', data.states.length);
  await b.close(); srv.close();
})();
