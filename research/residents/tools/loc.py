import sys,subprocess,re
S="/tmp/claude-0/-home-user-krakow-building-history/ab9c0e4b-661b-5eff-b788-ffaf18f39a01/scratchpad/residents"
D="/home/user/krakow-building-history/source-data/raw/library/ksiega-adresowa-1913"
p=int(sys.argv[1]); s=sys.argv[2]; span=float(sys.argv[3]) if len(sys.argv)>3 else 0.07
lines=open(f"{D}/p{p:04d}.txt").read().split("\n")
while lines and not lines[-1].strip(): lines.pop()
W=max(len(l) for l in lines)
for i,l in enumerate(lines):
    j=l.find(s)
    if j>=0:
        y=0.075+0.9*i/len(lines); right = j > W*0.42
        x0,x1=(0.47,1.0) if right else (0.0,0.56)
        y0=max(0,y-span*0.6); y1=min(1,y+span)
        print(p,i,len(lines),"R" if right else "L")
        subprocess.run(["python3",f"{S}/tools/crop.py",str(p),f"{x0}",f"{y0:.3f}",f"{x1}",f"{y1:.3f}","300","1.3"])
