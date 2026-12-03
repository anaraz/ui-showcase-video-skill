# usage: python3 segments.py TOTAL_SECONDS "a-b,c-d,..." [fps] → segs.txt + list.txt
# fast intervals (whips, logo zoom) get more sub-frames and a shorter shutter.
import sys
tot=float(sys.argv[1]);fast=[tuple(map(float,x.split('-'))) for x in sys.argv[2].split(',') if x]
F=int(sys.argv[3]) if len(sys.argv)>3 else 60;N=int(round(tot*F))
b=sorted(set([0,N]+[int(a*F) for a,_ in fast]+[int(c*F) for _,c in fast]))
segs=[]
for a,c in zip(b,b[1:]):
    isf=any(int(x*F)<=a and c<=int(y*F) for x,y in fast);mx=60 if isf else 240;s=a
    while s<c:e=min(c,s+mx);segs.append((s,e,16 if isf else 6,0.6 if isf else 0.9));s=e
with open('segs.txt','w') as f,open('list.txt','w') as g:
    for i,(a,c,sb,sh) in enumerate(segs):f.write(f'seg{i:02d} {a} {c} {sb} {sh}\n');g.write(f"file 'seg/seg{i:02d}.mp4'\n")
print(len(segs),'segments')
