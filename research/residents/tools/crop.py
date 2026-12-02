import sys, os, subprocess
from PIL import Image
S="/tmp/claude-0/-home-user-krakow-building-history/ab9c0e4b-661b-5eff-b788-ffaf18f39a01/scratchpad/residents"
n=int(sys.argv[1]); x0,y0,x1,y1=map(float,sys.argv[2:6]); dpi=sys.argv[6] if len(sys.argv)>6 else "220"
full=f"{S}/img/p{n}_{dpi}.png"
if not os.path.exists(full):
    subprocess.run(["pdftoppm","-f",str(n),"-l",str(n),"-r",dpi,"-png","-singlefile",f"{S}/pdf/ksiega1913.pdf",full[:-4]],check=True)
im=Image.open(full); W,H=im.size
out=f"{S}/img/c{n}_{x0}_{y0}_{x1}_{y1}.png"
im.crop((int(x0*W),int(y0*H),int(x1*W),int(y1*H))).save(out); print(out, im.size)
if len(sys.argv)>7:
    f=float(sys.argv[7]); c=Image.open(out); c=c.resize((int(c.width*f),int(c.height*f)),Image.LANCZOS); c.save(out); print("scaled",c.size)
