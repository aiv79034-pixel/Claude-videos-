// Ray-marched planet as raw float RGB. usage (from geoshorts/): node projects/_brand/planet_shot.mjs out.bin W H cx cy R samples [debrisX sunX sunY mode]  (mode 1 = no sky, 2 = mask)
// logo: build/logo.bin 1600 1600 745 850 545 20 | banner planet: build/pl.bin 1200 1200 570 630 400 12 1 0 0 1 and build/pm.bin 1200 1200 570 630 400 8 1 0 0 2, then banner.py projects/_brand
import http from 'node:http';import fs from 'node:fs';import path from 'node:path';import {createRequire} from 'node:module';
const ROOT=process.cwd(),{chromium}=createRequire(ROOT+'/engine/render.mjs')('playwright');
const M={'.js':'text/javascript','.html':'text/html','.json':'application/json'};
const s=http.createServer((q,r)=>{const p=path.join(ROOT,decodeURIComponent(q.url.split('?')[0]));if(!p.startsWith(ROOT)||!fs.existsSync(p)||fs.statSync(p).isDirectory()){r.writeHead(404);return r.end()}r.writeHead(200,{'Content-Type':M[path.extname(p)]||'application/octet-stream'});fs.createReadStream(p).pipe(r)});
await new Promise(r=>s.listen(0,'127.0.0.1',r));const b=await chromium.launch({args:[`--use-angle=${process.env.GS_ANGLE||'swiftshader'}`,'--enable-unsafe-swiftshader','--ignore-gpu-blocklist']}),g=await b.newPage();g.on('pageerror',e=>console.log(e.message));
await g.goto(`http://127.0.0.1:${s.address().port}/projects/_brand/planet.html`);await g.waitForFunction(()=>window.READY,{timeout:60000});g.setDefaultTimeout(0);
const a=process.argv.slice(3).map(Number);const d=await g.evaluate(a=>window.shot(...a),a);fs.writeFileSync(process.argv[2],Buffer.from(d,'base64'));await b.close();s.close();
