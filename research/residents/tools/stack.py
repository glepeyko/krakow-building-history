import sys
from PIL import Image, ImageDraw
out=sys.argv[1]; fs=sys.argv[2:]
ims=[Image.open(f).convert("RGB") for f in fs]
W=max(i.width for i in ims)
H=sum(i.height+30 for i in ims)
c=Image.new("RGB",(W,H),"white"); d=ImageDraw.Draw(c); y=0
for f,i in zip(fs,ims):
    d.text((5,y+5),f.split("/")[-1][:40],fill="red"); y+=30; c.paste(i,(0,y)); y+=i.height
c.save(out); print(out,c.size)
