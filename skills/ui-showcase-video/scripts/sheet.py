# usage: python3 sheet.py out.png 'dir/s_*.png' [cols]  → labelled contact sheet, sorted by time
import sys,glob,re
from PIL import Image,ImageDraw
out,pat=sys.argv[1],sys.argv[2];cols=int(sys.argv[3]) if len(sys.argv)>3 else 6
key=lambda f:float(re.search(r's_([\d.]+)\.png',f).group(1))
files=sorted(glob.glob(pat),key=key);w,h=480,270;rows=(len(files)+cols-1)//cols
sh=Image.new('RGB',(cols*w,rows*h),'black');d=ImageDraw.Draw(sh)
for i,f in enumerate(files):
    sh.paste(Image.open(f).convert('RGB').resize((w,h)),((i%cols)*w,(i//cols)*h));d.text(((i%cols)*w+6,(i//cols)*h+4),f'{key(f):.2f}',fill=(255,0,0))
sh.save(out)
