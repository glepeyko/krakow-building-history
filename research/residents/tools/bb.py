import sys,subprocess,re
S="/tmp/claude-0/-home-user-krakow-building-history/ab9c0e4b-661b-5eff-b788-ffaf18f39a01/scratchpad/residents"
p=int(sys.argv[1]); s=sys.argv[2]; up=float(sys.argv[3]) if len(sys.argv)>3 else 20; down=float(sys.argv[4]) if len(sys.argv)>4 else 12
out=subprocess.run(["pdftotext","-f",str(p),"-l",str(p),"-bbox",f"{S}/pdf/ksiega1913.pdf","-"],capture_output=True,text=True).stdout
m=re.search(r'<page width="([\d.]+)" height="([\d.]+)"',out); W,H=float(m[1]),float(m[2])
k=0
for w in re.finditer(r'xMin="([\d.]+)" yMin="([\d.]+)" xMax="([\d.]+)" yMax="([\d.]+)">([^<]*)<',out):
    if s in w[5]:
        x0,y0,x1,y1=map(float,w.groups()[:4])
        cx0,cx1=max(0,(x0-40)/W),min(1,(x0+225)/W)
        k+=1
        print(p,w[5],round(x0),round(y0))
        subprocess.run(["python3",f"{S}/tools/crop.py",str(p),str(cx0),f"{max(0,(y0-up)/H):.4f}",str(cx1),f"{min(1,(y1+down)/H):.4f}","300","1.3"])
