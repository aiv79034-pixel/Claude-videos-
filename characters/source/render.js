const {chromium}=require('playwright');
(async()=>{const b=await chromium.launch();const p=await b.newPage({viewport:{width:700,height:1000},deviceScaleFactor:2});
for(const n of process.argv.slice(2)){await p.goto('file://'+process.cwd()+'/'+n+'.svg');await p.screenshot({path:n+'.png'});}
await b.close();})();
