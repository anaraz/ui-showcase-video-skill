// usage: node render.js page.html out.mp4 fps sub startFrame endFrame [shutter]
//   sub = number  → fixed sub-samples per frame (e.g. 6; whips 12–16)
//   sub = auto    → adaptive motion blur: samples = ceil(corner travel over the shutter / 1 px), at most 11,
//                   one sample on holds. Needs the engine (window.__motion). Default shutter for auto: 0.75 (270°).
// env SCALE=2 → 3840×2160 (4K). Draft preview: fps 30, sub 1 (no motion blur).
const {chromium}=require('playwright');const path=require('path');const {spawn}=require('child_process');
(async()=>{
  const [,,html,out,fps,sub,f0,f1,shut]=process.argv;const F=+fps;const AUTO=sub==='auto';
  const SB=AUTO?11:+sub, SH=+(shut||(AUTO?0.75:1)), MAXS=11;
  const ff=spawn('ffmpeg',['-v','error','-y','-f','image2pipe','-c:v','mjpeg','-framerate',String(F*SB),'-i','-',
    '-vf',`tmix=frames=${SB},select='eq(mod(n\\,${SB})\\,${SB-1})',setpts=N/${F}/TB`,'-r',String(F),
    '-c:v','libx264','-crf','15','-preset','medium','-pix_fmt','yuv420p',out],{stdio:['pipe','inherit','inherit']});
  const b=await chromium.launch();
  const pg=await b.newPage({viewport:{width:1920,height:1080},deviceScaleFactor:+(process.env.SCALE||1)});
  pg.on('pageerror',e=>console.log('ERR',e.message));
  await pg.goto('file://'+path.resolve(html)); await pg.waitForLoadState('networkidle');
  await pg.evaluate(()=>Promise.allSettled([...document.images].map(i=>i.decode())));await pg.waitForTimeout(800);
  const hasMotion=AUTO&&await pg.evaluate(()=>typeof window.__motion==='function');
  if(AUTO&&!hasMotion)console.log('page has no __motion: using 6 fixed samples');
  const write=async buf=>{if(!ff.stdin.write(buf))await new Promise(r=>ff.stdin.once('drain',r));};
  let samples=0;
  for(let f=+f0;f<+f1;f++){
    // how many distinct samples this frame needs
    let n=SB;
    if(AUTO){if(hasMotion){const px=await pg.evaluate(([t,dt])=>window.__motion(t,dt),[f/F,SH/F]);n=Math.min(MAXS,Math.max(1,Math.ceil(px)));}else n=6;}
    // render n samples spread over a centered shutter, then fill the SB slots (repeating a sample weights it equally)
    const bufs=[];
    for(let j=0;j<n;j++){
      const t=n==1?f/F:(f-SH/2+SH*(j+0.5)/n)/F;
      await pg.evaluate(t=>window.render(t),Math.max(0,t));
      bufs.push(await pg.screenshot({type:'jpeg',quality:93}));samples++;
    }
    for(let k=0;k<SB;k++)await write(bufs[Math.floor(k*n/SB)]);
  }
  if(AUTO)console.log(`avg samples/frame ${(samples/(f1-f0)).toFixed(2)}`);
  ff.stdin.end();await new Promise(r=>ff.on('close',r));await b.close();
})();
