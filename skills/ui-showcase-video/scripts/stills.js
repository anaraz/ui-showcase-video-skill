// usage: node stills.js page.html outDir t1 t2 ...   → outDir/s_<t>.png (1920×1080)
const {chromium}=require('playwright');const path=require('path');
(async()=>{const [,,html,out,...ts]=process.argv;const b=await chromium.launch();
const pg=await b.newPage({viewport:{width:1920,height:1080}});pg.on('pageerror',e=>console.log('ERR',e.message));
await pg.goto('file://'+path.resolve(html));await pg.waitForLoadState('networkidle');
await pg.evaluate(()=>Promise.allSettled([...document.images].map(i=>i.decode())));await pg.waitForTimeout(800);
for(const t of ts){await pg.evaluate(t=>window.render(t),+t);await pg.screenshot({path:`${out}/s_${(+t).toFixed(2).padStart(6,'0')}.png`});}
await b.close();})();
