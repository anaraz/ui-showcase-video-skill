/* ui-showcase-video launch presets (fx) — load after runtime.js.
 * Fourteen scene-level techniques taken from launch / promo reels. Each builder returns an update function f(t)
 * (deterministic, call it from window.render) with f.el = its root. Pieces are cut from real exports only:
 * the UI is never redrawn. Stage coords are 1920×1080; `size` is an export's plane size (desktop default C.W×C.H).
 *
 *   ring      card rush (axis 'y') / wheel reveal (axis 'x'): screens on a spinning ring land on a hero, which fills the frame
 *   prompt    AI prompt send: oversized input over a blurred screen, I-beam click, focus glow, typing, send
 *   flow      integration flow: node cards joined by drawn curves, a dot runs the line, camera follows node to node
 *   expand    expand & fill: tilted screen, a card opens into its panel (clip grows), panel rows fill in
 *   board     snap board: cards fly in scattered and snap into a grid with overshoot
 *   morph     chart morph: element A collapses to a pill, then a dot, travels and opens into element B
 *   tour      page tour: a frosted glass panel grows over the page, the page changes under it, the glass shrinks away
 *   stack     stack & build: layout guides draw in, then blocks build into them
 *   unfold    ui unfold: cards stand up from the floor one by one, with reflection
 *   spin      spin cut: a layered UI spins in from edge-on, layers separate in depth (or spins out as a cut)
 *   drop      hover drop: a card hovers above a tilted plane and drops onto it, shadow tightening
 *   device    desk reveal: full-frame screen pulls back into a monitor (photo quad or built-in frame)
 *   horizon   horizon title: big title over a glowing planet horizon, tracking tightens, blur clears
 */
(function(){
const SR=window.SR;if(!SR)throw new Error('load runtime.js before fx.js');
const {el,P,E,clamp}=SR,C=SR.cfg,fx={};SR.fx=fx;
const px=v=>v+'px',lerp=(a,b,p)=>a+(b-a)*p,lr=(a,b,p)=>a.map((v,i)=>lerp(v,b[i],p));
const rnd=s=>{const x=Math.sin(s*127.1+311.7)*43758.5453;return x-Math.floor(x);};   // seeded, deterministic

/* a piece cut from an export: r = [x,y,w,h] in the export's plane, drawn at scale k */
function piece(parent,src,o){o=o||{};const [W,H]=o.size||[C.W,C.H],r=o.r||[0,0,W,H],k=o.k||1;
  const e=el(parent,'fxp',{width:px(r[2]*k),height:px(r[3]*k),backgroundImage:SR.url(src),backgroundSize:`${W*k}px ${H*k}px`,
    backgroundPosition:`${-r[0]*k}px ${-r[1]*k}px`,borderRadius:px(o.rad??12*k),boxShadow:o.shadow??'var(--shadow)'});
  e._w=r[2]*k;e._h=r[3]*k;return e;}
const place=(e,x,y)=>{e.style.left=px(x);e.style.top=px(y);};
const root=(s,st)=>el(s.c,'fx3',st);
fx.piece=piece;

/* ---------- 1/14 ring: card rush (axis y) and wheel reveal (axis x) ----------
   o: {srcs[], axis:'y'|'x', t0, d (spin), land (index), turns, w (card width), dz (push to full), persp, fadeOthers} */
fx.ring=(s,o)=>{const n=o.srcs.length,ax=o.axis||'y',w=o.w||(ax=='y'?640:820),h=w*C.H/C.W,land=o.land||0,step=360/n;
  const R=o.radius||((ax=='y'?w:h)*n*1.04/(2*Math.PI));const rot=ax=='y'?'rotateY':'rotateX',sg=ax=='y'?1:-1;
  const R0=root(s,{perspective:px(o.persp||1500)}),rig=el(R0,'fx3',{transformStyle:'preserve-3d'});
  const cards=o.srcs.map((src,i)=>{const c=piece(rig,src,{k:w/C.W,size:o.size});place(c,960-w/2,540-h/2);c.style.backfaceVisibility='hidden';
    c.style.transform=`${rot}(${sg*i*step}deg) translateZ(${R}px)`;return c;});
  s.motionRef=cards[land];const full=(o.fit??C.fit)*1920/w,turns=o.turns??1.25;
  const f=t=>{const p=P(t,o.t0,o.t0+o.d),q=E.io(P(t,o.t0+o.d-.05,o.t0+o.d+(o.dz??.9)));
    const a=-land*step-turns*360*(1-E.oq(p));
    rig.style.transform=`translateZ(${-R}px) ${rot}(${sg*a}deg)`;
    R0.style.transform=`scale(${lerp(1,full,q)})`;
    cards.forEach((c,i)=>{if(i!==land)c.style.opacity=1-q;});};
  f.el=R0;return f;};

/* ---------- 2 prompt: AI prompt send ----------
   o: {bg (screen src, blurred backdrop), pill:{src,size,r}, k, cover:[x,y,w,h] (placeholder, in pill px), coverBg,
       typed:{src,size,r,at:[x,y]} (typed-state export, preferred) | text + textAt:[x,y] + font + color,
       move:t, t0 (click), t1 (typing ends), send (time, optional), glow} */
fx.prompt=(s,o)=>{const R0=root(s),k=o.k||2.4;
  let bg=null;if(o.bg){bg=piece(R0,o.bg,{k:1920*1.25/C.W,rad:0,shadow:'none'});place(bg,-240,-135);bg.style.filter='blur(38px) saturate(1.25)';}
  const pill=piece(R0,o.pill.src,{size:o.pill.size,r:o.pill.r,k,rad:o.rad??o.pill.r[3]*k/2,shadow:'0 40px 90px rgba(20,30,70,.22),0 2px 8px rgba(20,30,70,.08)'});
  pill.style.overflow='hidden';const x0=960-pill._w/2,y0=540-pill._h/2;place(pill,x0,y0);
  let cov=null;if(o.cover){const [x,y,w,hh]=o.cover;cov=el(pill,'box',{left:px(x*k),top:px(y*k),width:px(w*k),height:px(hh*k),background:o.coverBg||'#fff'});}
  const glow=el(pill,'box',{left:'0',top:'0',width:px(pill._w),height:px(pill._h),opacity:0});
  let ty,tw=0;if(o.typed){ty=piece(pill,o.typed.src,{size:o.typed.size,r:o.typed.r,k,rad:0,shadow:'none'});place(ty,o.typed.at[0]*k,o.typed.at[1]*k);tw=ty._w;}
  else{ty=el(pill,'box',{left:px(o.textAt[0]*k),top:px(o.textAt[1]*k),whiteSpace:'nowrap',font:o.font||`400 ${15*k}px/1.25 Geist,Inter,system-ui,sans-serif`,color:o.color||'#1f2a5c'});}
  const caret=el(pill,'box',{width:px(Math.max(2,1.6*k)),height:px(18*k),background:o.caret||'#4f46e5',borderRadius:'2px'});
  const ib=el(R0,'box',{width:'30px',height:'52px',zIndex:5});
  ib.innerHTML='<svg viewBox="0 0 15 26" width="30" height="52"><path d="M3 1.5h3.2l1.3 1.2 1.3-1.2H12M7.5 2.7v20.6M3 24.5h3.2l1.3-1.2 1.3 1.2H12" fill="none" stroke="#fff" stroke-width="3.2" stroke-linecap="round"/><path d="M3 1.5h3.2l1.3 1.2 1.3-1.2H12M7.5 2.7v20.6M3 24.5h3.2l1.3-1.2 1.3 1.2H12" fill="none" stroke="#111" stroke-width="1.5" stroke-linecap="round"/></svg>';
  const n=o.text?o.text.length:0,tx0=(o.typed?o.typed.at[0]:o.textAt[0])*k,ty0=(o.typed?o.typed.at[1]:o.textAt[1])*k;
  const f=t=>{const mv=o.move??o.t0-.7,pm=E.oc(P(t,mv,o.t0)),pr=SR.pressV(t,o.t0,.24);
    const tgt=[x0+tx0+10,y0+pill._h/2-26],src=[tgt[0]+260,tgt[1]+200];const [ix,iy]=lr(src,tgt,pm);
    place(ib,ix,iy);ib.style.opacity=clamp((t-mv)*5,0,1)*(1-P(t,o.t0+.5,o.t0+.8));ib.style.transform=`scale(${1-.12*pr})`;
    const foc=E.oc(P(t,o.t0,o.t0+.45)),dr=Math.sin((t-o.t0)*1.3);
    glow.style.opacity=foc*(o.send!=null?1-P(t,o.send,o.send+.5):1);
    glow.style.background=`radial-gradient(34% 140% at ${32+18*dr}% 50%,${o.glow||'rgba(90,120,255,.30)'},rgba(90,120,255,0) 72%)`;
    if(cov)SR.vis(cov,t>=o.t0);
    const ts=o.t0+.25,p=P(t,ts,o.t1);let cx;
    if(o.typed){SR.vis(ty,t>=ts);const st=o.steps||28;const q=Math.floor(p*st)/st;ty.style.clipPath=`inset(0 ${tw*(1-q)}px 0 0)`;cx=tx0+tw*q;}
    else{const m=Math.round(p*n);ty.textContent=o.text.slice(0,m);cx=tx0+(m?ty.offsetWidth:0);}
    place(caret,cx+2*k,ty0+(o.typed?(o.typed.r[3]*k-18*k)/2:(ty.offsetHeight||18*k)/2-9*k));
    const blink=(t<ts||t>o.t1)?(Math.floor((t-o.t0)*2.2)%2==0):true;SR.vis(caret,t>=o.t0&&blink&&(o.send==null||t<o.send));
    if(o.send!=null){const ps=P(t,o.send,o.send+.45);pill.style.transform=`scale(${1-.035*Math.sin(Math.PI*P(t,o.send,o.send+.3))})`;
      ty.style.transform=`translateY(${-30*E.ic(ps)}px)`;ty.style.opacity=1-ps;}
    if(bg)bg.style.transform=`scale(${1+.03*P(t,o.move??o.t0-.7,(o.send??o.t1)+1)})`;};
  f.el=R0;return f;};

/* ---------- 3 flow: integration flow ----------
   o: {nodes:[{src,size,r,at:[x,y],k}] (plane coords), t0, each (s per node), z (camera zoom), curve (control offset), color, dot} */
fx.flow=(s,o)=>{const k0=o.k||1,NS='http://www.w3.org/2000/svg';
  const svg=document.createElementNS(NS,'svg');svg.setAttribute('class','fxsvg');Object.assign(svg.style,{left:'0',top:'0',width:'1px',height:'1px',overflow:'visible'});s.c.appendChild(svg);
  const nodes=o.nodes.map(nd=>{const e=piece(s.c,nd.src,{size:nd.size,r:nd.r,k:nd.k||k0,rad:nd.rad});place(e,nd.at[0],nd.at[1]);return e;});
  const links=[],each=o.each||1.4,col=o.color||'#4f46e5';
  for(let i=0;i<nodes.length-1;i++){const a=nodes[i],b=nodes[i+1];const A=[+a.style.left.slice(0,-2)+a._w,+a.style.top.slice(0,-2)+a._h/2],B=[+b.style.left.slice(0,-2),+b.style.top.slice(0,-2)+b._h/2];
    const cv=o.curve??Math.max(120,Math.abs(B[0]-A[0])*.5);const p=document.createElementNS(NS,'path');
    p.setAttribute('d',`M${A[0]} ${A[1]} C${A[0]+cv} ${A[1]},${B[0]-cv} ${B[1]},${B[0]} ${B[1]}`);
    Object.assign(p.style,{fill:'none',stroke:col,strokeWidth:'3',strokeLinecap:'round'});svg.appendChild(p);const L=p.getTotalLength();p.style.strokeDasharray=L;
    const dot=document.createElementNS(NS,'circle');dot.setAttribute('r',o.dot||8);dot.style.fill='#fff';dot.style.stroke=col;dot.style.strokeWidth='4';svg.appendChild(dot);links.push({p,L,dot});}
  const cen=e=>[+e.style.left.slice(0,-2)+e._w/2,+e.style.top.slice(0,-2)+e._h/2],z=o.z||1.25;const keys=[];
  nodes.forEach((e,i)=>{const [x,y]=cen(e),ti=o.t0+i*each;keys.push([ti,x,y,z]);if(i<nodes.length-1)keys.push([ti+each*.45,x+30,y,z*1.02]);});
  const cam=SR.path(keys);
  const f=t=>{SR.cam(s.c,cam(t));nodes.forEach((e,i)=>{const ti=o.t0+i*each-(i?.05:.4);const p=P(t,ti,ti+.35);e.style.opacity=Math.min(1,p*2);e.style.transform=`scale(${.9+.1*E.ob(p)})`;});
    links.forEach((l,i)=>{const ti=o.t0+i*each+each*.3,p=E.io(P(t,ti,ti+each*.7));l.p.style.strokeDashoffset=l.L*(1-p);
      const pt=l.p.getPointAtLength(l.L*p);l.dot.setAttribute('cx',pt.x);l.dot.setAttribute('cy',pt.y);l.dot.style.opacity=p>0&&p<1?1:0;});};
  f.el=svg;return f;};

/* ---------- 4 expand: expand & fill ----------
   o: {src (base screen), from:[x,y,w,h] (card on base), panel (full-screen export of the opened state), to:[x,y,w,h] (panel rect),
       rows:[[x,y,w,h]] (panel rows), rowsCover:[x,y,w,h], coverBg, t0, d, tilt:[rx0,rz0,rx1,rz1], k (plane scale), dim} */
fx.expand=(s,o)=>{const k=o.k||.95,R0=root(s,{perspective:'2600px'});const pl=el(R0,'box',{left:px(960-C.W/2),top:px(540-C.H/2),width:px(C.W),height:px(C.H),transformStyle:'preserve-3d'});
  const base=piece(pl,o.src,{});const dim=el(pl,'box',{left:'0',top:'0',width:px(C.W),height:px(C.H),background:'#0b0b14',borderRadius:'12px',opacity:0});
  const win=el(pl,'box',{overflow:'hidden',borderRadius:'14px',boxShadow:'0 30px 80px rgba(20,20,50,.28)'});
  const pan=piece(win,o.panel,{rad:0,shadow:'none'});
  const cov=o.rowsCover?el(win,'box',{background:o.coverBg||'#fff'}):null;
  const rows=(o.rows||[]).map(r=>piece(win,o.panel,{r,rad:0,shadow:'none'}));
  const tl=o.tilt||[38,-18,10,-4];s.motionRef=pl;
  const f=t=>{const d=o.d||1.1,p=E.io(P(t,o.t0,o.t0+d)),pt=E.io(P(t,o.t0-.6,o.t0+d+1.6));
    pl.style.transform=`scale(${k*lerp(.78,1,pt)}) rotateX(${lerp(tl[0],tl[2],pt)}deg) rotateZ(${lerp(tl[1],tl[3],pt)}deg)`;
    const [x,y,w,h]=lr(o.from,o.to,p);Object.assign(win.style,{left:px(x),top:px(y),width:px(w),height:px(h)});SR.vis(win,t>=o.t0);
    place(pan,-x,-y);pan.style.opacity=E.oc(P(t,o.t0,o.t0+d*.35));dim.style.opacity=(o.dim??.28)*p;
    if(cov){const [cx,cy,cw,ch]=o.rowsCover;Object.assign(cov.style,{left:px(cx-x),top:px(cy-y),width:px(cw),height:px(ch)});}
    rows.forEach((e,i)=>{const r=o.rows[i],q=E.oc(P(t,o.t0+d*.8+i*.08,o.t0+d*.8+i*.08+.4));place(e,r[0]-x,r[1]-y);e.style.opacity=q;e.style.transform=`translateY(${24*(1-q)}px)`;});};
  f.el=R0;return f;};

/* ---------- 5 board: snap board ----------
   o: {cards:[{src,size,r,to:[x,y],k}] (stage coords), t0, stg, d, spread, pop:{src,size,r,to,k,t}} */
fx.board=(s,o)=>{const R0=root(s);const sp=o.spread||1;
  const cs=o.cards.map((c,i)=>{const e=piece(R0,c.src,{size:c.size,r:c.r,k:c.k||1,rad:c.rad});place(e,c.to[0],c.to[1]);
    e._o=[(rnd(i+1)-.5)*1300*sp,(rnd(i+7)-.5)*800*sp+260,(rnd(i+3)-.5)*46];return e;});
  let pop=null;if(o.pop){const c=o.pop;pop=piece(R0,c.src,{size:c.size,r:c.r,k:c.k||1,rad:c.rad,shadow:'0 12px 30px rgba(0,0,0,.35)'});place(pop,c.to[0],c.to[1]);}
  s.motionRef=cs[0];
  const f=t=>{const stg=o.stg??.09,d=o.d||.7;cs.forEach((e,i)=>{const p=P(t,o.t0+i*stg,o.t0+i*stg+d),q=E.oq(p),b=E.ob(p);const [dx,dy,rz]=e._o;
      e.style.opacity=clamp(p*3,0,1);e.style.transform=`translate(${dx*(1-q)}px,${dy*(1-q)}px) rotate(${rz*(1-q)}deg) scale(${.72+.28*b})`;});
    if(pop){const p=P(t,o.pop.t,o.pop.t+.45);SR.vis(pop,p>0);pop.style.transform=`scale(${E.ob(p)}) rotate(${-14*(1-E.oq(p))}deg)`;}
    R0.style.transform=`scale(${1+.03*P(t,o.t0,o.t0+cs.length*(o.stg??.09)+2.5)})`;};
  f.el=R0;return f;};

/* ---------- 6 morph: chart morph ----------
   o: {a:{src,size,r,at:[x,y],k}, b:{src,size,r,at,k}, t0, d, color, pill:[w,h], dot} — A shrinks into a pill, the pill into a dot,
   the dot travels to B and opens into it. Pair with countUpd / barsUpd / wipeUpd on B for the data build-in. */
fx.morph=(s,o)=>{const R0=root(s);const A=o.a,B=o.b,ka=A.k||1,kb=B.k||1;
  const ra=[A.at[0],A.at[1],A.r[2]*ka,A.r[3]*ka],rb=[B.at[0],B.at[1],B.r[2]*kb,B.r[3]*kb];
  const box=el(R0,'box',{overflow:'hidden',boxShadow:'var(--shadow)'});const pa=piece(box,A.src,{size:A.size,r:A.r,k:ka,rad:0,shadow:'none'});
  const pb=piece(box,B.src,{size:B.size,r:B.r,k:kb,rad:0,shadow:'none'});const fill=el(box,'box',{left:'0',top:'0',width:'100%',height:'100%',background:o.color||'#4f46e5'});
  s.motionRef=box;const [pw,ph]=o.pill||[260,72],dt=o.dot||36;
  const ca=[ra[0]+ra[2]/2,ra[1]+ra[3]/2],cb=[rb[0]+rb[2]/2,rb[1]+rb[3]/2];
  const f=t=>{const d=o.d||1.6,p=P(t,o.t0,o.t0+d);let r,rad,fa,fb,fl;
    const p1=E.io(P(p,0,.3)),p2=E.io(P(p,.3,.62)),p3=E.io(P(p,.62,1));
    if(p<.3){r=lr(ra,[ca[0]-pw/2,ca[1]-ph/2,pw,ph],p1);rad=lerp(12,ph/2,p1);fl=E.oc(P(p,.05,.26));}
    else if(p<.62){const c=lr(ca,cb,p2),sz=lr([pw,ph],[dt,dt],E.oc(P(p,.3,.42)));r=[c[0]-sz[0]/2,c[1]-sz[1]/2-Math.sin(Math.PI*p2)*80,sz[0],sz[1]];rad=sz[1]/2;fl=1;}
    else{r=lr([cb[0]-dt/2,cb[1]-dt/2,dt,dt],rb,p3);rad=lerp(dt/2,12,p3);fl=1-E.oc(P(p,.7,.95));}
    fa=p<.3;fb=p>=.62;Object.assign(box.style,{left:px(r[0]),top:px(r[1]),width:px(r[2]),height:px(r[3]),borderRadius:px(rad)});
    SR.vis(pa,fa);SR.vis(pb,fb);fill.style.opacity=fl;
    if(fa)pa.style.transform=`translate(${(r[2]-ra[2])/2}px,${(r[3]-ra[3])/2}px) scale(${Math.max(r[2]/ra[2],r[3]/ra[3])})`;
    if(fb)place(pb,rb[0]-r[0],rb[1]-r[1]);};
  f.el=R0;return f;};

/* ---------- 7 tour: page tour with glass ----------
   o: {first (src), steps:[{t, from:[x,y,w,h], src, to:[x,y,w,h], d}], caption:{text,t0,t1,style}, tint, k}
   Rects are plane coords (C.W×C.H). The page fits the stage at k (default cfg.fit). */
fx.tour=(s,o)=>{const k=o.k||(o.caption?.74:C.fit),cy=o.caption?470:540,R0=root(s);const pl=el(R0,'box',{left:px(960-C.W/2),top:px(cy-C.H/2),width:px(C.W),height:px(C.H),transformOrigin:'50% 50%',transform:`scale(${k})`});
  const base=SR.scr(pl,o.first);const g=el(pl,'fxglass',{background:o.tint||'linear-gradient(135deg,rgba(120,150,255,.42),rgba(255,255,255,.12) 60%,rgba(160,190,255,.3))'});
  let cap=null;if(o.caption){cap=el(R0,'fxcap',o.caption.style||{});cap.textContent=o.caption.text;}
  s.motionRef=null;
  const f=t=>{let src=o.first;let on=false;
    for(const st of o.steps){const d=st.d||1.2,p=P(t,st.t,st.t+d);if(t>=st.t+d/2)src=st.src;
      if(p>0&&p<1){on=true;let r,a;if(p<.5){const q=E.io(p/.5);r=lr(st.from,[-30,-30,C.W+60,C.H+60],q);a=E.oc(Math.min(1,p*6));}
        else{const q=E.io((p-.5)/.5);r=lr([-30,-30,C.W+60,C.H+60],st.to,q);a=1-E.ic(q);}
        Object.assign(g.style,{left:px(r[0]),top:px(r[1]),width:px(r[2]),height:px(r[3]),opacity:a});}}
    SR.vis(g,on);SR.setImg(base,src);pl.style.transform=`scale(${k*(1+.04*P(t,o.steps[0].t-1,o.steps[o.steps.length-1].t+2))})`;
    if(cap){const c=o.caption,q=E.oc(P(t,c.t0,c.t0+.6))*(1-P(t,c.t1-.3,c.t1));cap.style.opacity=q;cap.style.transform=`translateY(${20*(1-q)}px)`;cap.style.filter=`blur(${8*(1-q)}px)`;}};
  f.el=R0;return f;};

/* ---------- 8 stack: stack & build ----------
   s from sscene. o: {src (state shown), cover:[x,y,w,h], coverBg, guides:{x:[...],y:[...]}, blocks:[[x,y,w,h]], t0, stg, color} */
fx.stack=(s,o)=>{const [cx,cy,cw,ch]=o.cover;const cov=SR.box(s.over,o.cover,o.coverBg||'#fff');const col=o.color||'rgba(70,70,110,.28)';
  const gx=(o.guides&&o.guides.x||[]).map(x=>SR.box(s.over,[x,cy,1,ch],col,{transformOrigin:'50% 0'}));
  const gy=(o.guides&&o.guides.y||[]).map(y=>SR.box(s.over,[cx,y,cw,1],col,{transformOrigin:'0 50%'}));
  const bl=o.blocks.map(r=>SR.crop(s.over,o.src,r));
  const f=t=>{const stg=o.stg??.06,gEnd=o.t0+.35+(gx.length+gy.length)*.04;
    gy.forEach((e,i)=>{e.style.transform=`scaleX(${E.oc(P(t,o.t0+i*.04,o.t0+i*.04+.5))})`;});
    gx.forEach((e,i)=>{e.style.transform=`scaleY(${E.oc(P(t,o.t0+.1+i*.04,o.t0+.1+i*.04+.5))})`;});
    const bEnd=gEnd+bl.length*stg+.45;[...gx,...gy].forEach(e=>e.style.opacity=1-P(t,bEnd,bEnd+.4));
    bl.forEach((e,i)=>{const q=E.oq(P(t,gEnd+i*stg,gEnd+i*stg+.45));e.style.opacity=q;e.style.transform=`translateY(${30*(1-q)}px) scale(${.97+.03*q})`;});
    SR.vis(cov,t<bEnd+.4);};
  f.el=cov;return f;};

/* ---------- 9 unfold: ui unfold ----------
   o: {items:[{src,size,r,at:[x,y],k}] (stage coords), t0, stg, d, reflect} */
fx.unfold=(s,o)=>{const R0=root(s,{perspective:'1700px'});
  const it=o.items.map(c=>{const e=piece(R0,c.src,{size:c.size,r:c.r,k:c.k||1,rad:c.rad});place(e,c.at[0],c.at[1]);e.style.transformOrigin='50% 100%';
    if(o.reflect!==false)e.style.webkitBoxReflect='below 10px linear-gradient(transparent 62%,rgba(255,255,255,.28))';return e;});
  const f=t=>{const stg=o.stg??.12,d=o.d||.8;it.forEach((e,i)=>{const p=P(t,o.t0+i*stg,o.t0+i*stg+d),q=E.oq(p);
      e.style.transform=`rotateX(${84*(1-q)}deg) translateY(${40*(1-q)}px)`;e.style.opacity=clamp(p*4,0,1);});
    R0.style.transform=`scale(${1+.035*P(t,o.t0,o.t0+it.length*(o.stg??.12)+2)})`;};
  f.el=R0;return f;};

/* ---------- 10 spin: spin cut ----------
   o: {layers:[{src,size,r,at:[x,y],k,z}] (stage coords), t0, d, from:88, to:-12, rx, out:false} */
fx.spin=(s,o)=>{const R0=root(s,{perspective:'2200px'});const g=el(R0,'fx3',{transformStyle:'preserve-3d'});
  const ls=o.layers.map(c=>{const e=piece(g,c.src,{size:c.size,r:c.r,k:c.k||1,rad:c.rad});place(e,c.at[0],c.at[1]);e._z=c.z||0;return e;});
  s.motionRef=ls[0];
  const f=t=>{const d=o.d||1.1;let p=E.oq(P(t,o.t0,o.t0+d));if(o.out)p=1-E.ic(P(t,o.t0,o.t0+d));
    const ry=lerp(o.from??88,o.to??-12,p)+(o.out?0:-4*P(t,o.t0+d,o.t0+d+3));
    g.style.transform=`rotateX(${o.rx??8}deg) rotateY(${ry}deg)`;ls.forEach(e=>e.style.transform=`translateZ(${e._z*E.oc(P(t,o.t0+d*.4,o.t0+d*1.4))}px)`);
    R0.style.opacity=o.out?1-P(t,o.t0+d*.7,o.t0+d):clamp((t-o.t0)*6,0,1);};
  f.el=R0;return f;};

/* ---------- 11 drop: hover drop ----------
   o: {item:{src,size,r,k}, t0, d, h (hover height), tilt:[rx,rz], drift:[dx,dy] (px over the shot), dur} */
fx.drop=(s,o)=>{const R0=root(s,{perspective:'1500px'});const pl=el(R0,'fx3',{transformStyle:'preserve-3d'});
  const c=o.item,e=piece(pl,c.src,{size:c.size,r:c.r,k:c.k||1,rad:c.rad,shadow:'none'});const w=e._w,h=e._h;place(e,960-w/2,540-h/2);
  const sh=el(pl,'box',{left:px(960-w/2),top:px(540-h/2),width:px(w),height:px(h),borderRadius:'16px',background:'rgba(0,0,0,.55)'});pl.insertBefore(sh,e);
  s.motionRef=e;const [rx,rz]=o.tilt||[50,-22],[dx,dy]=o.drift||[-160,60],H=o.h??260;
  const f=t=>{const d=o.d||1.1,p=E.oq(P(t,o.t0,o.t0+d)),m=P(t,o.t0-.4,o.t0+(o.dur||3));
    pl.style.transform=`rotateX(${rx}deg) rotateZ(${rz}deg) translate(${dx*m}px,${dy*m}px)`;
    e.style.transform=`translateZ(${H*(1-p)}px)`;e.style.opacity=clamp((t-o.t0+.2)*4,0,1);
    sh.style.filter=`blur(${lerp(46,12,p)}px)`;sh.style.opacity=lerp(.25,.8,p)*e.style.opacity;sh.style.transform=`translate(${18+30*(1-p)}px,${22+40*(1-p)}px) scale(${lerp(1.1,1,p)})`;};
  f.el=R0;return f;};

/* ---------- 12 device: desk reveal ----------
   o: {src (screen), t0, d, bg:{src,size} (photo / render with a monitor) + quad:[[x,y]×4] (screen corners in stage px, clockwise from top-left),
       or no bg → built-in monitor frame, k (screen scale inside the frame)} */
function homog(w,h,q){const [[x0,y0],[x1,y1],[x2,y2],[x3,y3]]=q;const dx1=x1-x2,dx2=x3-x2,dy1=y1-y2,dy2=y3-y2,sx=x0-x1+x2-x3,sy=y0-y1+y2-y3;
  const den=dx1*dy2-dx2*dy1,g=(sx*dy2-dx2*sy)/den,hh=(dx1*sy-sx*dy1)/den;const a=x1-x0+g*x1,b=x3-x0+hh*x3,d=y1-y0+g*y1,e=y3-y0+hh*y3;
  return `matrix3d(${a/w},${d/w},0,${g/w},${b/h},${e/h},0,${hh/h},0,0,1,0,${x0},${y0},0,1)`;}
fx.homog=homog;
fx.device=(s,o)=>{const R0=root(s);let bg,quad=o.quad;const set=el(R0,'box',{left:'0',top:'0',width:'1920px',height:'1080px',transformOrigin:'50% 46%'});
  if(o.bg){bg=piece(set,o.bg.src,{size:o.bg.size,k:1920/o.bg.size[0],rad:0,shadow:'none'});}
  else{const sw=o.w||1040,sh=sw*C.H/C.W,x=960-sw/2,y=130,b=22;
    bg=el(set,'fxdesk');el(bg,'fxmon',{left:px(x-b),top:px(y-b),width:px(sw+2*b),height:px(sh+2*b+34)});
    el(bg,'fxneck',{left:px(960-70),top:px(y+sh+b+34),width:'140px',height:px(1080-(y+sh+b+34)-120)});el(bg,'fxfoot',{left:px(960-190),top:px(1080-128),width:'380px',height:'18px'});
    quad=quad||[[x,y],[x+sw,y],[x+sw,y+sh],[x,y+sh]];}
  const scn=piece(R0,o.src,{rad:0,shadow:'none'});scn.style.transformOrigin='0 0';s.motionRef=scn;set.style.transformOrigin='0 0';R0.style.transformOrigin='50% 50%';
  const cq=[(quad[0][0]+quad[1][0]+quad[2][0]+quad[3][0])/4,(quad[0][1]+quad[1][1]+quad[2][1]+quad[3][1])/4],S0=1920*C.fit/(quad[1][0]-quad[0][0]);
  const f=t=>{const d=o.d||1.8,p=E.io(P(t,o.t0,o.t0+d)),S=lerp(S0,1,p),c=lr([960,540],cq,p);
    const m=pt=>[c[0]+S*(pt[0]-cq[0]),c[1]+S*(pt[1]-cq[1])];
    set.style.transform=`translate(${c[0]}px,${c[1]}px) scale(${S}) translate(${-cq[0]}px,${-cq[1]}px)`;set.style.opacity=E.oc(P(t,o.t0+d*.1,o.t0+d*.7));
    scn.style.transform=homog(C.W,C.H,quad.map(m));scn.style.borderRadius=px(lerp(12/C.fit*C.W/1920,o.bg?0:4*C.W/(quad[1][0]-quad[0][0]),p));
    R0.style.transform=`scale(${1+.025*P(t,o.t0+d,o.t0+d+3)})`;};
  f.el=R0;return f;};

/* ---------- 13 horizon: horizon title ----------
   o: {text, t0, d, font, color, glow ('#7fb2ff'), y (title baseline area), sub} */
fx.horizon=(s,o)=>{const R0=root(s,{background:'#020308',overflow:'hidden'});const glow=o.glow||'120,170,255';
  const atm=el(R0,'fxatm',{background:`radial-gradient(60% 40% at 50% 100%,rgba(${glow},.35),rgba(${glow},0) 70%)`});
  const pl=el(R0,'fxplanet',{boxShadow:`0 -3px 10px 1px rgba(${glow},.95),0 -18px 60px 10px rgba(${glow},.45),0 -80px 220px 60px rgba(${glow},.18)`});
  const ti=el(R0,'fxtitle',Object.assign({font:o.font||'600 230px/1 Geist,Inter,system-ui,sans-serif'},o.style||{}));ti.textContent=o.text;
  let sub=null;if(o.sub){sub=el(R0,'fxsub');sub.textContent=o.sub;}
  const f=t=>{const d=o.d||2.2,p=E.oq(P(t,o.t0,o.t0+d)),q=E.oc(P(t,o.t0,o.t0+d*.6));
    pl.style.transform=`translateY(${220*(1-p)}px)`;atm.style.opacity=p;pl.style.opacity=clamp(p*1.6,0,1);
    ti.style.opacity=q;ti.style.letterSpacing=`${lerp(.28,-.035,p)}em`;ti.style.filter=`blur(${16*(1-q)}px)`;ti.style.transform=`translateY(${50*(1-p)}px)`;
    if(sub){const r=E.oc(P(t,o.t0+d*.55,o.t0+d*.55+.6));sub.style.opacity=r;sub.style.transform=`translateY(${14*(1-r)}px)`;}
    R0.style.transform=`scale(${1+.04*P(t,o.t0,o.t0+d+3)})`;};
  f.el=R0;return f;};

/* wheel reveal = ring around the x axis */
fx.wheel=(s,o)=>fx.ring(s,Object.assign({axis:'x'},o));
fx.cardRush=(s,o)=>fx.ring(s,Object.assign({axis:'y'},o));
})();
