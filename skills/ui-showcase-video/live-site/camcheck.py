"""Camera QA: output-pixel speed of the frame's corners (what the eye sees), per move."""
import math, sys, numpy as np
c=open(sys.argv[1]).read(); END=float(sys.argv[2]); F=0.86; OX=(1920-1440*F)/2; OY=104
exec(c[c.index("CAM = ["):c.index("def camera(t):")].replace("from scipy.interpolate import PchipInterpolator","from scipy.interpolate import PchipInterpolator\nimport numpy as np, math"))
exec(c[c.index("def camera(t):"):c.index("# ---- before/after slider")])
def box(t):
    cx,cy,z=camera(t); vw,vh=1920/z,1080/z
    x0=min(max(OX+cx*F-vw/2,0),1920-vw); y0=min(max(OY+cy*F-vh/2,0),1080-vh); return np.array([x0,y0,x0+vw,y0+vh]),z
ts=np.arange(0.5,END,1/60); sp=[]
for a,b in zip(ts,ts[1:]):
    (A,za),(B,zb)=box(a),box(b); sp.append(np.abs(B-A).max()*zb*60)
sp=np.array(sp); mv=sp>60; segs=[]; st=None
for i,m in enumerate(mv):
    if m and st is None: st=i
    if not m and st is not None: segs.append((ts[st],ts[i],sp[st:i].max())); st=None
for a,b,p in segs: print(f'move {a:5.2f}–{b:5.2f}  {b-a:4.2f}s  peak {p:5.0f} px/s')
