/* ui-showcase-video runtime
 * Deterministic animation helpers. Every frame is a pure function of t: window.render(t).
 * No CSS transitions, no timers. Screens are 2x exports shown at 1x on a W×H plane.
 *
 * Usage in a scene file:
 *   <link rel="stylesheet" href="runtime.css"><script src="runtime.js"></script>
 *   <script> SR.install(); SR.setup({W:1440,H:900,def:[720,450,1.1]}); ... window.render=t=>{...} </script>
 * SR.install() copies every helper to window so scene code stays short.
 */
(function(){
const SR={};

/* ---------- math & easing ---------- */
const clamp=(v,a,b)=>Math.max(a,Math.min(b,v));
const P=(t,a,b)=>clamp((t-a)/(b-a),0,1);
const E={
  lin:p=>p,
  io:p=>p<.5?4*p*p*p:1-Math.pow(-2*p+2,3)/2,          // cubic in-out: default camera
  ioq:p=>p<.5?16*p*p*p*p*p:1-Math.pow(-2*p+2,5)/2,     // quint in-out: whips, sweeps
  oc:p=>1-Math.pow(1-p,3),                              // cubic out: cursor, reveals
  oq:p=>1-Math.pow(1-p,5),                              // quint out: drawers, phones
  ox:p=>p===1?1:1-Math.pow(2,-10*p),                    // expo out
  ic:p=>p*p*p,                                          // cubic in: logo zoom in
  ob:p=>{const c1=1.70158,c3=c1+1;return 1+c3*Math.pow(p-1,3)+c1*Math.pow(p-1,2)}, // back out: pops
};
/* keyframes: [[t0,[v...]],[t1,[v...],ease],...] — ease belongs to the segment that ends at that key */
function K(t,ks){
  if(t<=ks[0][0])return ks[0][1].slice();
  for(let i=1;i<ks.length;i++){if(t<=ks[i][0]){const [t0,v0]=ks[i-1];const [t1,v1,e]=ks[i];const p=(e||E.io)(P(t,t0,t1));return v0.map((a,j)=>a+(v1[j]-a)*p);}}
  return ks[ks.length-1][1].slice();
}
Object.assign(SR,{clamp,P,K,E},E);

/* ---------- config ---------- */
const C={W:1440,H:900,base:'',ext:'.png',def:[720,450,1.1],stageW:1920,stageH:1080};
SR.cfg=C;
SR.setup=o=>{Object.assign(C,o||{});SR.DEF=C.def;return C;};
SR.DEF=C.def;

/* ---------- camera ---------- */
SR.cam=(el,c)=>{const [cx,cy,s]=c;el._cam=c;el.style.transform=`translate(${C.stageW/2}px,${C.stageH/2}px) scale(${s}) translate(${-cx}px,${-cy}px)`;};
SR.cam3=(el,c)=>{const [cx,cy,s,rx,rz]=c;el.style.transform=`translate(${C.stageW/2}px,${C.stageH/2}px) perspective(2400px) rotateX(${rx}deg) rotateZ(${rz}deg) scale(${s}) translate(${-cx}px,${-cy}px)`;};

/* ---------- dom ---------- */
function el(parent,cls,st){const d=document.createElement('div');d.className=cls;Object.assign(d.style,st||{});parent.appendChild(d);return d;}
const url=s=>`url(${C.base}${s}${C.ext})`;
SR.url=url;
function setImg(e,src){if(e._s!==src){e.style.backgroundImage=url(src);e._s=src;}}
/* full screen with rounded corners and shadow */
function scr(parent,src,x,y){const e=el(parent,'scr',{left:(x||0)+'px',top:(y||0)+'px',width:C.W+'px',height:C.H+'px',backgroundSize:`${C.W}px ${C.H}px`});setImg(e,src);return e;}
/* a rectangle cut from any screen export, placed at the same plane position (+offset) */
function crop(parent,src,r,ox,oy){const [x,y,w,h]=r;return el(parent,'crop',{left:(x+(ox||0))+'px',top:(y+(oy||0))+'px',width:w+'px',height:h+'px',backgroundImage:url(src),backgroundSize:`${C.W}px ${C.H}px`,backgroundPosition:`${-x}px ${-y}px`});}
function box(parent,r,bg,extra){const [x,y,w,h]=r;return el(parent,'box',Object.assign({left:x+'px',top:y+'px',width:w+'px',height:h+'px',background:bg},extra||{}));}
function vis(e,v){e.style.display=v?'block':'none';}
Object.assign(SR,{el,setImg,scr,crop,box,vis});

/* ---------- cursor & press ---------- */
SR.cursorEl=parent=>{const d=el(parent,'cur');d.innerHTML=`<svg viewBox="0 0 24 30"><path d="M3 2 L3 23 L8.5 18 L12.5 27 L16.5 25.3 L12.6 16.5 L19.5 16.2 Z" fill="#111" stroke="#fff" stroke-width="1.6" stroke-linejoin="round"/></svg>`;return d;};
/* 0→1→0 pulse over 0.22 s starting at t0 */
SR.pressV=(t,t0,d)=>{d=d||.22;const x=t-t0;if(x<0||x>d)return 0;return Math.sin(Math.PI*x/d);};

/* ---------- scenes ---------- */
const SC={},ORDER=[];
SR.SC=SC;
let stage=null;
SR.stage=()=>stage||(stage=document.getElementById('stage'));
/* bare layer + camera */
SR.scene=id=>{const L=el(SR.stage(),'L');const c=el(L,'cam');const s={L,c,id};SC[id]=s;ORDER.push(id);return s;};
/* screen scene: base screen + overlay container (clipped to the screen) + cursor + press list */
SR.sscene=(id,first)=>{const s=SR.scene(id);s.base=scr(s.c,first);s.over=el(s.c,'box',{left:'0',top:'0',width:C.W+'px',height:C.H+'px',borderRadius:'12px',overflow:'hidden'});s.cur=SR.cursorEl(s.c);s.pr=[];return s;};
/* darkening flash inside a button shape: [x,y,w,h,radius] */
SR.addPress=(s,t0,r)=>{const [x,y,w,h,rad]=r;const e=el(s.over,'press',{left:x+'px',top:y+'px',width:w+'px',height:h+'px',borderRadius:(rad||8)+'px'});s.pr.push([t0,e]);return e;};
/* o: {imgs:[[t,'src'],...], cam:[keys], cur:[keys], upd:t=>{}} */
SR.runScene=(s,t,o)=>{
  let src=o.imgs[0][1];for(const [ti,sv] of o.imgs)if(t>=ti)src=sv;setImg(s.base,src);
  SR.cam(s.c,typeof o.cam=='function'?o.cam(t):K(t,o.cam)); // o.cam: keyframes for K, or a SR.path()
  if(o.cur){const show=t>=o.cur[0][0]-0.05;vis(s.cur,show);
    if(show){const p=K(t,o.cur);let sc=1;for(const [t0] of s.pr)sc-=0.12*SR.pressV(t,t0);
      s.cur.style.left=p[0]+'px';s.cur.style.top=p[1]+'px';s.cur.style.transform=`scale(${sc})`;}}
  else vis(s.cur,false);
  for(const [t0,e] of s.pr)e.style.opacity=0.16*SR.pressV(t,t0);
  if(o.upd)o.upd(t);
};
/* show only these layers; resets whip offsets */
SR.only=(...ids)=>{for(const k of ORDER){const s=SC[k];s.L.classList.toggle('on',ids.includes(k));s.L.style.transform='';s.L.style.opacity=1;}};
/* whip pan between two layers, ~0.55 s (0.45 felt too fast) */
SR.whip=(a,b,t,t0,d)=>{d=d||.55;const w=E.ioq(P(t,t0,t0+d));const W=C.stageW;SC[a].L.style.transform=`translateX(${-W*w}px)`;SC[b].L.style.transform=`translateX(${W-W*w}px)`;};

/* ---------- recipes ---------- */
/* rows build-in: a cover hides the body, row crops slide up one by one */
SR.rowsBuild=(s,src,rows,cover,coverBg)=>{const cv=box(s.over,cover,coverBg||'#fff');const rs=rows.map(r=>crop(s.over,src,r));return {cv,rs,src};};
SR.rowsUpd=(R,t,t0,active,stg)=>{stg=stg||.07;vis(R.cv,active);R.rs.forEach((e,i)=>{vis(e,active);if(!active)return;const p=E.oc(P(t,t0+stg*i,t0+stg*i+.35));e.style.opacity=p;e.style.transform=`translateY(${26*(1-p)}px)`;});};
/* pop-in (popover, card, modal) with back-out scale */
SR.popUpd=(e,t,t0,d,org)=>{const p=P(t,t0,t0+(d||.3));vis(e,p>0);e.style.opacity=Math.min(1,p*2.5);e.style.transform=`scale(${.92+.08*E.ob(p)})`;e.style.transformOrigin=org||'50% 50%';};
/* counter badge bump (cart, notifications) */
SR.badgeUpd=(e,t,t0)=>{const p=P(t,t0,t0+.4);vis(e,t>=t0);e.style.transform=`scale(${1+.5*Math.sin(Math.PI*p)})`;};
/* side drawer: dim + drawer crop sliding in from the right edge; x = drawer left edge */
SR.drawer=(s,src,x,dimA)=>{const d=el(s.over,'dim',{width:C.W+'px',height:C.H+'px'});const dr=crop(s.over,src,[x,0,C.W-x,C.H]);dr.style.boxShadow='-20px 0 60px rgba(0,0,0,.12)';return {d,dr,x,dimA:dimA||.5};};
SR.drawerUpd=(D,t,t0,t1)=>{const p=P(t,t0,t0+.4);const on=t>=t0&&t<t1;vis(D.d,on);vis(D.dr,on);D.d.style.opacity=D.dimA*E.oc(p);D.dr.style.transform=`translateX(${(C.W-D.x)*(1-E.oq(p))}px)`;};
/* typing: reveal a crop of the typed text left→right */
SR.typeUpd=(e,t,t0,t1,w,tEnd)=>{const p=P(t,t0,t1);vis(e,t>=t0&&(tEnd==null||t<tEnd));e.style.clipPath=`inset(0 ${w*(1-p)}px 0 0)`;};
/* theme sweep: a full-screen layer revealed by a moving diagonal edge */
SR.sweep=(e,p,slant)=>{slant=slant||250;vis(e,p>0);const X=-2*slant+(C.W+4*slant)*E.ioq(p);e.style.clipPath=`polygon(0 0, ${X+slant}px 0, ${X-slant}px ${C.H}px, 0 ${C.H}px)`;};
/* bars / columns growing from the bottom: pairs of cover + crop */
SR.barsBuild=(s,src,rects,bg)=>({cov:rects.map(r=>box(s.over,r,bg||'#fff')),bars:rects.map(r=>crop(s.over,src,r)),h:rects.map(r=>r[3])});
SR.barsUpd=(B,t,t0,active,stg,d)=>{stg=stg||.07;d=d||.7;B.cov.forEach(e=>vis(e,active));B.bars.forEach((e,i)=>{vis(e,active);const p=E.oc(P(t,t0+stg*i,t0+stg*i+d));e.style.clipPath=`inset(${B.h[i]*(1-p)}px 0 0 0)`;});};
/* ring / donut drawn with a conic mask; centre kept visible */
SR.ringBuild=(s,src,cx,cy,r,inner,bg)=>{const cov=box(s.over,[cx-r,cy-r,2*r,2*r],bg||'#fff',{borderRadius:'50%'});const ring=crop(s.over,src,[cx-r,cy-r,2*r,2*r]);const inn=crop(s.over,src,[cx-inner,cy-inner,2*inner,2*inner]);inn.style.borderRadius='50%';return {cov,ring,inn};};
SR.ringUpd=(R,t,t0,t1,active)=>{[R.cov,R.ring,R.inn].forEach(e=>vis(e,active));const deg=360*E.oc(P(t,t0,t1));const m=`conic-gradient(#000 0deg,#000 ${deg}deg,transparent ${deg}deg)`;R.ring.style.maskImage=m;R.ring.style.webkitMaskImage=m;};

/* ---------- logo ---------- */
/* o: {src,w,h,origin:'14% 50%'} */
SR.logo=o=>{const L=document.createElement('div');L.id='logoL';document.body.appendChild(L);const g=el(L,'',{});g.id='logo';
  Object.assign(g.style,{width:o.w+'px',height:o.h+'px',marginLeft:-o.w/2+'px',marginTop:-o.h/2+'px',backgroundImage:url(o.src),backgroundSize:`${o.w}px ${o.h}px`,transformOrigin:o.origin||'50% 50%'});
  SR._logo={L,g};return SR._logo;};
/* zoom into the logo at the start and out of it at the end, same frame at both ends (loop)
   z: {hold, inEnd, inFade:[a,b], outStart, outEnd, outFade:[a,b], scale} */
SR.logoUpd=(t,z)=>{const {L,g}=SR._logo;const S=z.scale||10;let s=1,o=1,show=true;
  if(t<z.hold){}
  else if(t<z.inEnd+0.1){const p=P(t,z.hold,z.inEnd);s=1+(S-1)*E.ic(p);o=1-P(t,z.inFade[0],z.inFade[1]);}
  else if(t<z.outStart){show=false;}
  else{const p=P(t,z.outStart,z.outEnd);s=S-(S-1)*E.oc(p);o=P(t,z.outFade[0],z.outFade[1]);}
  vis(L,show&&o>0.001);g.style.transform=`scale(${s})`;g.style.opacity=o;};

/* ---------- smooth camera (default) ----------
   One continuous path through keyframes: monotone cubic (PCHIP) on x and y, zoom in log space, so there is no
   stop-and-go between keys and no overshoot. Zoom z is relative to the "fit" view (whole screen on the stage);
   scale = cfg.fit * z. Approved preset (Tessera cover v3): moves 1.1–1.65 s, at most one per ~2 s, then a hold
   with a slow drift (+3–8% zoom); peak corner speed 300–1050 px/s at 1080p. */
C.fit=0.86;
SR.ZOOM={ // [arrive, end of hold], hold seconds
  open:[1.00,1.10,4.0], kpi:[2.00,2.06,.7], section:[1.65,1.70,.7], sheet:[2.35,2.45,1.0], tableSheet:[1.72,1.82,2.7],
  gauge:[1.90,2.20,1.2], nav:[1.15,1.16,.5], filter:[2.05,2.12,1.0], bulk:[1.70,1.85,2.7], end:[1.10,1.10,0]};
function pchip(xs,ys){ // Fritsch–Carlson monotone cubic Hermite
  const n=xs.length,h=[],d=[],m=new Array(n);
  for(let i=0;i<n-1;i++){h[i]=xs[i+1]-xs[i];d[i]=(ys[i+1]-ys[i])/h[i];}
  if(n==2){m[0]=m[1]=d[0];}
  else{for(let i=1;i<n-1;i++){if(d[i-1]*d[i]<=0)m[i]=0;else{const w1=2*h[i]+h[i-1],w2=h[i]+2*h[i-1];m[i]=(w1+w2)/(w1/d[i-1]+w2/d[i]);}}
    const end=(h0,h1,d0,d1)=>{let v=((2*h0+h1)*d0-h0*d1)/(h0+h1);if(Math.sign(v)!=Math.sign(d0))v=0;else if(Math.sign(d0)!=Math.sign(d1)&&Math.abs(v)>Math.abs(3*d0))v=3*d0;return v;};
    m[0]=end(h[0],h[1],d[0],d[1]);m[n-1]=end(h[n-2],h[n-3],d[n-2],d[n-3]);}
  return t=>{if(t<=xs[0])return ys[0];if(t>=xs[n-1])return ys[n-1];let i=0;while(t>xs[i+1])i++;
    const s=(t-xs[i])/h[i],s2=s*s,s3=s2*s;return (2*s3-3*s2+1)*ys[i]+(s3-2*s2+s)*h[i]*m[i]+(-2*s3+3*s2)*ys[i+1]+(s3-s2)*h[i]*m[i+1];};}
/* keys: [[t,cx,cy,z],...] in plane px. opts.clamp=[x0,y0,x1,y1] keeps the view inside that plane box when zoomed in */
SR.path=(keys,opts)=>{opts=opts||{};const ts=keys.map(k=>k[0]);const fx=pchip(ts,keys.map(k=>k[1])),fy=pchip(ts,keys.map(k=>k[2])),fz=pchip(ts,keys.map(k=>Math.log(k[3])));
  const f=t=>{let cx=fx(t),cy=fy(t);const s=C.fit*Math.exp(fz(t));
    if(opts.clamp){const [x0,y0,x1,y1]=opts.clamp,hw=C.stageW/2/s,hh=C.stageH/2/s;
      cx=(x1-x0)>2*hw?clamp(cx,x0+hw,x1-hw):(x0+x1)/2;cy=(y1-y0)>2*hh?clamp(cy,y0+hh,y1-hh):(y0+y1)/2;}
    return [cx,cy,s];};
  f.keys=keys;return f;};
/* shots → keys. Each shot arrives at t on (x,y) with the preset zoom, then drifts to the hold zoom.
   shots: [{t,x,y,z:'kpi'|number, hold, z1, dx, dy}] ; a numeric z needs z1 or gets +4% drift */
SR.shots=list=>{const keys=[];for(const s of list){const pr=typeof s.z=='string'?SR.ZOOM[s.z]:[s.z,s.z1??s.z*1.04,s.hold??.8];
  keys.push([s.t,s.x,s.y,pr[0]]);const hold=s.hold??pr[2];if(hold>0)keys.push([s.t+hold,s.x+(s.dx||0),s.y+(s.dy||0),s.z1??pr[1]]);}return keys;};

/* ---------- motion measuring (adaptive blur, camera QA) ----------
   __motion(t,dt): peak output-pixel travel of any visible screen's corners between t and t+dt (1080p px).
   Cuts and fades are not motion. Used by scripts/render.js (sub = auto) and SR.camcheck. */
function snap(){const o={};for(const k of ORDER){const s=SC[k];if(!s.L.classList.contains('on'))continue;
  const m=/translateX\(([-\d.e]+)px\)/.exec(s.L.style.transform||'');const tx=m?+m[1]:0;
  if(s.c._cam&&!/rotate/.test(s.c.style.transform))o[k]={c:s.c._cam.slice(),tx};
  else{const ref=s.motionRef||s.c.firstElementChild;if(!ref)continue;const r=ref.getBoundingClientRect();o[k]={r:[r.left,r.top,r.right,r.bottom]};}}return o;}
/* what the eye sees: how far the content under each frame corner moves (same measure as live-site/camcheck.py) */
function travel(a,b){if(a.c&&b.c){const [cx,cy,s]=a.c,[cx2,cy2,s2]=b.c;let m=0;
    for(const qx of [0,C.stageW])for(const qy of [0,C.stageH]){const px=cx+(qx-C.stageW/2)/s,py=cy+(qy-C.stageH/2)/s;
      const x2=C.stageW/2+s2*(px-cx2)+b.tx-a.tx,y2=C.stageH/2+s2*(py-cy2);m=Math.max(m,Math.abs(x2-qx),Math.abs(y2-qy));}return m;}
  if(a.r&&b.r){let m=0;for(let i=0;i<4;i++)m=Math.max(m,Math.abs(a.r[i]-b.r[i]));return m;}return 0;}
window.__motion=(t,dt)=>{window.render(t);const a=snap();window.render(t+dt);const b=snap();window.render(t);let m=0;
  for(const k in a)if(b[k])m=Math.max(m,travel(a[k],b[k]));return m*(1080/C.stageH);};
/* list of camera moves with duration and peak corner speed; flags moves that break the preset */
SR.camcheck=(t0,t1,fps)=>{fps=fps||60;const sp=[];for(let t=t0;t<t1;t+=1/fps)sp.push([t,window.__motion(t,1/fps)*fps]);
  const mv=[];let st=null,pk=0;for(const [t,v] of sp){if(v>60){if(st==null){st=t;pk=0;}pk=Math.max(pk,v);}else if(st!=null){mv.push({start:+st.toFixed(2),end:+t.toFixed(2),dur:+(t-st).toFixed(2),peak:Math.round(pk)});st=null;}}
  const zoomAt=t=>{window.render(t);let z=0;for(const k of ORDER){const s=SC[k];if(s.L.classList.contains('on')&&s.c._cam)z=Math.max(z,s.c._cam[2]);}return z;};
  mv.forEach((m,i)=>{const w=[];const z0=zoomAt(m.start),z1=zoomAt(m.end),zr=Math.max(z0,z1)/Math.max(1e-6,Math.min(z0,z1));m.zoom=+zr.toFixed(2);
    if(m.peak>(zr>=1.8?1350:1050))w.push('fast');if(m.dur<1.0)w.push('short');if(i&&m.start-mv[i-1].start<2)w.push('<2 s after previous');m.warn=w.join(', ');});
  window.render(t0);return mv;};

/* ---------- metrics build-in ----------
   Numbers count up from 0 with a fade-up, keeping the target's format (prefix, thousands, decimals, suffix).
   Cover the printed number with a patch of the card colour, then draw the text in the product font. */
/* r: patch over the printed number; tr: text box (defaults to r). Right-aligned numbers: style {justifyContent:'flex-end'} */
SR.countBuild=(s,r,bg,style,tr)=>{const cov=box(s.over,r,bg);tr=tr||r;const tx=el(s.over,'box',Object.assign({left:tr[0]+'px',top:tr[1]+'px',width:tr[2]+'px',height:tr[3]+'px',display:'flex',alignItems:'center',whiteSpace:'nowrap',fontVariantNumeric:'tabular-nums'},style||{}));return {cov,tx};};
SR.fmtLike=(target,v)=>{const m=String(target).match(/^([^\d-]*)(-?[\d,]*\.?\d*)(.*)$/);if(!m)return String(target);const [,pre,num,suf]=m;
  const dec=(num.split('.')[1]||'').length,th=num.includes(',');let s=Math.abs(v).toFixed(dec);if(th){const [a,b]=s.split('.');s=a.replace(/\B(?=(\d{3})+(?!\d))/g,',')+(b?'.'+b:'');}return pre+(v<0?'-':'')+s+suf;};
SR.countUpd=(N,t,t0,t1,target,active)=>{const on=active!==false;vis(N.cov,on);vis(N.tx,on);if(!on)return;const p=P(t,t0,t1);
  const num=parseFloat(String(target).replace(/[^\d.-]/g,''))||0;N.tx.textContent=SR.fmtLike(target,num*E.oc(p));
  const f=E.oc(P(t,t0,t0+.35));N.tx.style.opacity=f;N.tx.style.transform=`translateY(${8*(1-f)}px)`;};
/* progress fills, segmented bars and line/area charts wipe in left → right */
SR.wipeUpd=(e,t,t0,t1,active)=>{vis(e,active!==false);e.style.clipPath=`inset(0 ${100*(1-E.io(P(t,t0,t1)))}% 0 0)`;};

/* ---------- assets ---------- */
/* decode every export up front so the first frame of a scene is never blank */
SR.preload=names=>{const pre=document.createElement('div');pre.style.cssText='position:absolute;left:-9999px;top:0;width:1px;height:1px;overflow:hidden';document.body.appendChild(pre);
  for(const n of names){const i=new Image();i.src=C.base+n+C.ext;pre.appendChild(i);}};

SR.install=()=>{for(const k of Object.keys(SR))if(!['install','cfg','SC','setup'].includes(k))window[k]=SR[k];window.SR=SR;};
window.SR=SR;
})();
