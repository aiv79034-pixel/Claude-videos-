// Positions of everything window.GS_MOTION() reports, 30 per second. usage: node tools/check_motion.mjs <p> out.json && python3 tools/check_motion.py out.json
import http from 'node:http';import fs from 'node:fs';import path from 'node:path';import {createRequire} from 'node:module';
const ROOT=process.cwd(),{chromium}=createRequire(ROOT+'/engine/render.mjs')('playwright');
const M={'.js':'text/javascript','.html':'text/html','.json':'application/json'};
const s=http.createServer((q,r)=>{const p=path.join(ROOT,decodeURIComponent(q.url.split('?')[0]));if(!p.startsWith(ROOT)||!fs.existsSync(p)||fs.statSync(p).isDirectory()){r.writeHead(404);return r.end()}r.writeHead(200,{'Content-Type':M[path.extname(p)]||'application/octet-stream'});fs.createReadStream(p).pipe(r)});
await new Promise(r=>s.listen(0,'127.0.0.1',r));const b=await chromium.launch({args:[`--use-angle=${process.env.GS_ANGLE||'swiftshader'}`,'--enable-unsafe-swiftshader','--ignore-gpu-blocklist']}),g=await b.newPage();g.on('pageerror',e=>console.log(e.message));
await g.goto(`http://127.0.0.1:${s.address().port}/engine/web/index.html`);await g.waitForFunction(()=>window.GS_BOOT);await g.evaluate(p=>window.GS_BOOT(p,1080,1920,30),process.argv[2]);
fs.writeFileSync(process.argv[3],JSON.stringify(await g.evaluate(()=>window.GS_MOTION())));await b.close();s.close();
