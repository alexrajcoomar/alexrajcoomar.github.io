"""python tools/meridian.py /path/to/staging [optional_output_folder]
Uses the published Atlas. No changes to the original files.
Requires Python 3.10+, numpy and contourpy.
"""
import re,sys,json,html,math
from pathlib import Path
import numpy as np
import contourpy

out=Path(sys.argv[2]) if len(sys.argv)>2 else Path(__file__).resolve().parents[1]/'dist'/'atlas'
source=Path(sys.argv[1])
out.mkdir(parents=True,exist_ok=True)
s=(source/'atlas.html').read_text()

def get(t,key):
    m=re.search(r'\b'+key+'="([^"]*)"',t)
    return html.unescape(m[1]) if m else ''

docs=[]
for sec in s.split('class="areg"')[1:]:
    a=sec.split('>')[0]
    title,slug,origin,url=[get(a,'data-'+key) for key in ['t','s','surface','u']]
    centre=list(map(float,get(a,'data-c').split(',')))
    total=int((re.findall(r'([\d,]+) words',sec.split('<ol')[0]) or ['0'])[0].replace(',',''))
    docs.append(dict(slug=slug,title=title,origin=origin,url=url,kind=get(a,'data-k'),words=total,c=centre,marks=[]))
    for a,href,label in re.findall(r'<li (data-p="[^>]+)><a href="([^"]+)">(.+?)</a></li>',sec):
        owners=(get(a,'data-o') or slug).split(',')
        assert slug in owners
        docs[-1]['marks'].append([list(map(float,get(a,'data-p').split(','))),int(get(a,'data-w')),html.unescape(href),html.unescape(label),owners])
marks=[p for d in docs for p in d['marks']]
assert (len(docs),len(marks))==(79,1834)
assert sum(p[1] for p in marks)==sum(d['words'] for d in docs)==527300
print('shared',sum(len(p[-1])>1 for p in marks))
lookup={d['slug']:i for i,d in enumerate(docs)}
# The Atlas carries only a pooled weight on shared headings. Re-run its
# harvest on temporary copies, preserving the snapshot untouched.
import importlib.util, tempfile, shutil
sys.dont_write_bytecode=True
spec=importlib.util.spec_from_file_location("snapshot_atlas",source/"build"/"atlas.py")
atlas=importlib.util.module_from_spec(spec)
spec.loader.exec_module(atlas)
with tempfile.TemporaryDirectory(dir=out.parent.parent) as tmp:
    pieces=[]
    for d in docs:
        if d["slug"]=="author": continue
        shutil.copy(source/d["url"],Path(tmp)/d["url"])
        pieces.append(dict(slug=d["slug"],url=d["url"],words=d["words"],t=d["title"],k=d["kind"]))
    entries,wrote=atlas.harvest(tmp,pieces)
    assert wrote==0
owners={(x["slug"],x["t"].lower()):x for x in entries}
for p in marks:
    if p[4]!=["author"]:
        parts=[owners[k,p[3].lower()] for k in p[4]]
        assert sum(t["w"] for t in parts)==p[1]
        if len(parts)>1:
            p.append([[t["w"],t["url"]+"#"+t["id"]] for t in parts])
    p[4]=[lookup[k] for k in p[4]]
# A shared mark's listed document is the first owner printed by the
# index. Count shorter-longitude paths which cross the cut, once per mark.
def angle(v):
    return math.degrees(math.atan2(v[0],v[2]))
pairs=[(angle(d['c']),angle(p[0])) for d in docs for p in d['marks']]
def crossings(c):
    return sum(abs((a-c+180)%360-(b-c+180)%360)>180 for a,b in pairs)
best=min(range(-180,180),key=crossings)
assert best==51, "update map centre and key"
print("central meridian",best,"crossings",crossings(best),"at zero",crossings(0))
# Generate word and mark intensity contours in physical space, before
# projection. A spherical Gaussian (von Mises-Fisher) on unit directions.
vec=np.array([p[0] for p in marks])
vec/=np.linalg.norm(vec,axis=1,keepdims=True)
mass=np.array([p[1] for p in marks])
weight=np.stack((mass,np.ones(len(marks))),axis=1)
weight/=weight.sum(axis=0)
k=1/math.radians(5)**2
# Equal Earth, published coefficients. Map centred at +51 degrees.
def project(lon,lat):
    a,b,c,d=1.340264,-.081106,.000893,.003796
    t=np.arcsin(np.sqrt(.75)*np.sin(lat))
    x=2*np.sqrt(3)*lon*np.cos(t)/(3*(a+3*b*t**2+7*c*t**6+9*d*t**8))
    y=-t*(a+b*t**2+c*t**6+d*t**8)
    return x,y
L,P=np.meshgrid(np.linspace(-np.pi,np.pi,361),np.linspace(-np.pi/2,np.pi/2,181))
longitude=L+np.radians(best)
xyz=np.stack([np.sin(longitude)*np.cos(P), np.sin(P),np.cos(longitude)*np.cos(P)],axis=-1)
fields=[]
for chunk in np.array_split(xyz.reshape(-1,3),250):
    fields.append(np.exp((chunk@vec.T-1)*k)@weight*(2*k/(1-np.exp(-2*k))))
fields=np.concatenate(fields).reshape(*L.shape,2)
def trace(curve):
    x,y=project(curve[:,0],curve[:,1])
    points=np.rint(np.stack((x,y),axis=1)*2000).astype(int)
    # Bound the perpendicular error on the printed map to 1.15 units
    # across a ~10,826-unit width (0.10 px on a 960 px chart).
    pts=points.tolist()
    keep={0,len(pts)-1}
    work=[(0,len(pts)-1)]
    while work:
        start,end=work.pop()
        x,y=pts[start];u,v=pts[end]
        a,b=u-x,v-y
        mag=a*a+b*b
        err,far=1.15**2,None
        for i in range(start+1,end):
            c,d=pts[i][0]-x,pts[i][1]-y
            t=max(0,min(1,(a*c+b*d)/mag)) if mag else 0
            e=(c-t*a)**2+(d-t*b)**2
            if e>err: err,far=e,i
        if far is not None:
            keep.add(far)
            work.extend(((start,far),(far,end)))
    idx=sorted(keep)
    parts=[f'M{pts[0][0]},{pts[0][1]}l']
    for i,j in zip(idx,idx[1:]):
        parts.append(f'{pts[j][0]-pts[i][0]},{pts[j][1]-pts[i][1]} ')
    return ''.join(parts)+'Z'
layers=[]
for index in range(2):
    field=fields[:,:,index]
    print(np.quantile(field,[0,.1,.25,.5,.75,.9,.96,1]))
    gen=contourpy.contour_generator(x=L,y=P,z=field, fill_type='OuterOffset')
    cuts=[.06,.10,.15,.21,.28,.36,.45,.55,.66,.78,.91,1.05,1.2,1.36,1.53,1.71,1.90,2.1,2.4,2.9,3.6,4.8,6.5,9,13,18,25,34,47]
    layers.append([])
    for cut in cuts:
        contours,offsets=gen.filled(cut,1e5)
        path=''.join(trace(line[i:j]) for line,breaks in zip(contours,offsets) for i,j in zip(breaks,breaks[1:]) if j-i>=4)
        if path: layers[-1].append([cut,path])
def write(name,data):
    (out/(name+'.js')).write_text('const '+name+'='+json.dumps(data,ensure_ascii=False,separators=(',',':'))+';\n')
write('meridianData',docs)
write('meridianRelief',layers)
