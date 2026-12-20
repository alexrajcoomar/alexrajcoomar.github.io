"""Recompute the research plates from package data with Python 3.10+ (no dependencies)."""
from pathlib import Path
from math import pi, degrees, radians, sin, cos, sqrt, atan2, asin
from html import escape
import json

folder = Path(__file__).resolve().parent
def source(filename):
    s = (folder.parent.parent / "dist" / filename).read_text(encoding="utf8")
    return json.JSONDecoder().raw_decode(s.split("=",1)[1].strip())[0]
docs = source("atlas/meridianData.js")
audit = next(r["pieces"] for r in source("corpus.js")["roles"] if r["id"]=="audit")
essay = next(a for a in docs if a["slug"]=="flagged-in-hindsight")
marks = [(a,m) for a in docs for m in a["marks"]]
assert len(marks)==1834 and len(audit)==12
assert sum(len(m[4]) for a,m in marks)==1982
assert sum(len(m[4])>1 for a,m in marks)==54
assert sum(m[1] for a,m in marks if a["origin"]=="independent")==279331
assert sum(a["words"] for a in docs if a["origin"]=="independent")==279616
assert sum(m[1] for a,m in marks)==sum(a["words"] for a in docs)==527300
assert essay["marks"][13][3]=="The specification used, and its one weakness"

# Count cuts in longitude, not the length of projected leader lines.
def lon(p):
    return degrees(atan2(p[0],p[2]))
def wrap(l,central):
    return (l-central+180)%360-180
def cuts(c):
    listed,pairs,solo,words = [],0,0,0
    for doc,m in marks:
        def crosses(p):
            return abs(wrap(lon(m[0]),c)-wrap(lon(p),c))>180
        pairs += sum(crosses(docs[i]["c"]) for i in m[4])
        if crosses(doc["c"]):
            listed.append(doc["slug"])
            words += m[1]
            solo += len(m[4])==1
    return len(listed),pairs,solo,words,len(set(listed))
sweep={c:cuts(c) for c in range(-180,180)}
assert sweep[0]==(75,96,64,16326,10) and sweep[51]==(13,26,10,4738,7)
for i,key in enumerate(["Listed marks","All owner pairs","Solo marks","Words","Groups"]):
    best=min(r[i] for r in sweep.values())
    print(key,"at 0 and 51:",sweep[0][i],sweep[51][i],"minimum",best,"at",[c for c in sweep if sweep[c][i]==best])

gold,blue,gray,white,rule="#efc384","#80d6e9","#a9bbc6","#f5f3e8","#364958"
def start(desc,h):
    global svg
    svg=[f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 900 {h}" width="900" height="{h}" role="img"><title>{escape(desc)}</title><rect width="100%" height="100%" fill="#09131c"/>']
def save(name):
    (folder / (name+".svg")).write_text("\n".join(svg+["</svg>"]),encoding="utf8")
def label(x,y,s,c=gray,size=15,align="middle",font="monospace"):
    svg.append(f'<text x="{x}" y="{y}" fill="{c}" font-size="{size}" text-anchor="{align}" font-family="{font}">{escape(s)}</text>')
def line(x,y,u,v,c=rule,w=1):
    svg.append(f'<path d="M{x:.2f} {y:.2f}L{u:.2f} {v:.2f}" stroke="{c}" stroke-width="{w}"/>')
def dot(x,y,r,c=blue,stroke="none",w=1):
    svg.append(f'<circle cx="{x:.2f}" cy="{y:.2f}" r="{r:.2f}" fill="{c}" stroke="{stroke}" stroke-width="{w}"/>')
def path(pts,c=rule,w=1):
    d="M"+" ".join(f"{x:.1f},{y:.1f}" for x,y in pts)
    svg.append(f'<path d="{d}" stroke="{c}" stroke-width="{w}" fill="none"/>')

# Orthographic view centred on Flagged in Hindsight, then a detail at fixed orientation.
start("All catalogue positions, twelve Audit selections, and the twenty-two marks of Flagged in Hindsight.",324)
for i,(cx,title,subtitle) in enumerate([(150,"Catalogue","78 works + author"),(450,"Audit","12 works selected"),(750,"Flagged in Hindsight","22 marks")]):
    if i: line(cx-150,26,cx-150,298)
    label(cx,44,title,white,24,font="Georgia,serif")
    label(cx,297,subtitle)
    dot(cx,165,102,"none",gray)
    for r in ((.25,.5,.75) if i==2 else (.33,.66)): dot(cx,165,r*102,"none",rule)
    line(cx-112,165,cx+112,165);line(cx,53,cx,277)
    a,b,c=essay["c"];u=atan2(a,c);v=atan2(b,sqrt(a*a+c*c))
    def project(p):
        x,y,z=p
        s=cos(u)*z+sin(u)*x
        return cos(u)*x-sin(u)*z,cos(v)*y-sin(v)*s,cos(v)*s+sin(v)*y
    if i!=2:
        for obj in sorted(docs,key=lambda a:project(a["c"])[2]):
            x,y,z=project(obj["c"])
            highlight=obj["slug"] in audit and i==1
            color=gold if highlight else (rule if i==1 else blue)
            dot(cx+102*x,165-102*y,4 if highlight else 2.6,color if z>0 else "none",color)
    else:
        for j,m in enumerate(essay["marks"]):
            x,y,_=project(m[0])
            dot(cx+590*x,165-590*y,4,blue)
            if j==13:dot(cx+590*x,165-590*y,9,"none",gold,2)
save("register")

# Equal Earth projection with central meridian c and conventional spherical coordinates.
start("Moving the central meridian from zero to 51 degrees reduces cut crossings from 75 to 13.",462)
for cx,c in [(229,0),(671,51)]:
    label(cx,38,f"{c}° centre   /   {sweep[c][0]} crossings",white,20)
    def xy(l,f):
        a,b,u,v=1.340264,-.081106,.000893,.003796
        t=asin(sqrt(.75)*sin(radians(f)))
        return (cx+70*(2*sqrt(3)*radians(l)*cos(t)/(3*(a+3*b*t**2+7*u*t**6+9*v*t**8))),
                157-70*t*(a+b*t*t+u*t**6+v*t**8))
    for l in range(-180,181,30):
        path([xy(l,f) for f in range(-90,91,2)],gray if abs(l)==180 else rule)
    for f in range(-90,91,30): path([xy(-180,f),xy(180,f)],gray if abs(f)==90 else rule)
    points=[]
    for doc,m in marks:
        p=m[0]
        l=wrap(lon(p),c)
        f=degrees(atan2(p[1],sqrt(p[0]**2+p[2]**2)))
        points.append((abs(l-wrap(lon(doc["c"]),c))>180,*xy(l,f)))
    pts=[]
    for crossed,x,y in sorted(points):
        if crossed: dot(x,y,2.4,gold)
        else: pts.append(f"M{x:.1f},{y:.1f}h.1")
    svg.insert(len(svg)-sweep[c][0],f'<path d="{"".join(pts)}" stroke="{blue}" stroke-width="1.65" stroke-linecap="round" opacity=".7"/>')
x=lambda c:54+2.2*(c+180)
y=lambda n:397-1.23*n
for n in (0,40,80):
    line(x(-180),y(n),x(180),y(n))
    label(43,y(n)+5,str(n),gray,14,'end')
path([(x(c),y(r[0])) for c,r in sweep.items()],blue,1.8)
for c in (-180,-90,0,51,90,180):
    if c in [0,51]:
        line(x(c),y(85),x(c),401,gold,1)
        dot(x(c),y(sweep[c][0]),4.5,gold)
    label(x(c),429,f"{c}°",gold if c in [0,51] else gray)
save("seam")

start("The cash-flow score lies between two cut-offs. Changing the accounting treatment also changes the score.",310)
reference=source('proof/filing.js')['reference']
x=lambda m:280+470*(m+2.4)/1.2
for c in [-2.22,-1.78]:
    label(x(c),42,f"{c:.2f}",gold,17)
    line(x(c),52,x(c),256,gold,2)
label(38,42,"FY2010  /  SINO-FOREST",gray,15,"start")
label(860,42,"M-score",gray,15,"end")
for i,title in enumerate(["Cash flow","Working capital","Including depletion","Timber as hard asset"]):
    y=83+i*49
    label(38,y+5,title,white,18,"start","sans-serif")
    line(280,y,750,y)
    m=reference[i]['M']
    dot(x(m),y,6,blue)
    label(860,y+5,f"{m:.4f}",blue,17,"end")
for c in (-2.40,-2.10,-1.80,-1.50,-1.20):
    label(x(c),282,f"{c:.2f}",gray,14)
save("decision")

start("Whole-word occurrences of evidence in seven paragraph extracts, scaled to equal width.",322)
works=source("echo/words.js")
label(36,41,"EVIDENCE",gold,16,"start")
label(860,41,"Hits",gold,16,"end")
for pct in range(0,101,25):
    label(200+5.85*pct,41,f"{pct}%",gray,14)
    line(200+5.85*pct,57,200+5.85*pct,293)
for i,a in enumerate(works):
    y=73+i*34
    label(36,y+6,a['label'],white,17,"start","sans-serif")
    line(200,y,785,y)
    hits=a["hits"]["evidence"]
    label(860,y+6,str(len(hits)),blue,17,"end")
    for h in hits:
        x=200+585*h[0]/a["n"]
        line(x,y-9,x,y+9,blue,1.8)
save("evidence")
