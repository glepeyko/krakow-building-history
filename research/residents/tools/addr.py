# usage: addr.py PAGE STREETTOKEN NUMBER [up]
import sys,subprocess,re
S="/tmp/claude-0/-home-user-krakow-building-history/ab9c0e4b-661b-5eff-b788-ffaf18f39a01/scratchpad/residents"
p=int(sys.argv[1]); st=sys.argv[2]; num=sys.argv[3]; up=float(sys.argv[4]) if len(sys.argv)>4 else 45
out=subprocess.run(["pdftotext","-f",str(p),"-l",str(p),"-bbox",f"{S}/pdf/ksiega1913.pdf","-"],capture_output=True,text=True).stdout
m=re.search(r'<page width="([\d.]+)" height="([\d.]+)"',out); W,H=float(m[1]),float(m[2])
ws=[(tuple(map(float,w.groups()[:4])),w[5]) for w in re.finditer(r'xMin="([\d.]+)" yMin="([\d.]+)" xMax="([\d.]+)" yMax="([\d.]+)">([^<]*)<',out)]
for i in range(1,len(ws)):
    t=re.sub(r"[^0-9a-zA-Z]","",ws[i][1]).replace("l","1").replace("I","1")
    if t.rstrip(".")==num and re.search(st,ws[i-1][1]+" "+(ws[i-2][1] if i>1 else "")):
        (x0,y0,x1,y1)=ws[i][0]
        # find line start: leftmost word on same y within 240pt to the left
        xs=[w[0][0] for w in ws if abs(w[0][1]-y0)<3 and x0-260<w[0][0]<=x0]
        lx=min(xs)
        out_=subprocess.run(["python3",f"{S}/tools/crop.py",str(p),f"{max(0,(lx-25)/W):.4f}",f"{max(0,(y0-up)/H):.4f}",f"{min(1,(x1+15)/W):.4f}",f"{min(1,(y1+6)/H):.4f}","300","1.3"],capture_output=True,text=True).stdout
        print(p, ws[i-1][1], ws[i][1], out_.split()[0])
