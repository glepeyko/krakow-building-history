import re,sys,json,glob,os
D="/home/user/krakow-building-history/source-data/raw/library/ksiega-adresowa-1913"
pats={
 "Floriańska":r"F\s?l\s?o\s?r\s?y\s?[aą]\s?[nń]\s?s\s?k\s?a",
 "Rynek Główny":r"R[yv\\]\s?n\s?e\s?k\s+g\s?[łl1i]",
 "Sławkowska":r"S\s?[łl]\s?a\s?w\s?k\s?o\s?w\s?s\s?k\s?a",
 "Świętego Jana":r"(?:[śs]w|iw|sw)\.?\s*[JjI]\s?a\s?n\s?a",
 "Grodzka":r"G\s?r\s?o\s?d\s?z\s?k\s?a",
 "Szeroka":r"S\s?z\s?e\s?r\s?o\s?k\s?a",
 "Józefa":r"J\s?[óoń]\s?[zź/]\s?e\s?[fl]\s?a",
}
targets=json.load(open(f"{os.path.dirname(__file__)}/../targets.json"))
num={"1":"[1lIi]","0":"[0oO]"}
def numre(n):
    return "".join(num.get(c,c) for c in n)
for t in targets:
    st=pats[t["street"]]; n=numre(t["number"])
    rx=re.compile(st+r"[\s.,]*(?:l\.\s*|L\.\s*|I\.?\s*)?"+n+r"(?![0-9]|\s?[0-9])")
    hits=[]
    for f in sorted(glob.glob(D+"/p*.txt")):
        p=int(f[-8:-4])
        if not (40<=p<=318): continue
        for ln in open(f):
            for seg in re.split(r"\s{3,}",ln.strip()):
                if rx.search(seg): hits.append((p,seg))
    print("##",t["street"],t["number"],len(hits))
    for h in hits: print("  ",h[0],h[1][:110])
