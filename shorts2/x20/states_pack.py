import sys, json, random, numpy as np, cv2
from shapely.geometry import shape, mapping
from shapely import transform as stf
from shapely.affinity import rotate
from pyproj import Transformer
from shapely.ops import unary_union
d=json.load(open('/home/claude/canada-through-time/data/raw/naturalearth/ne_50m_admin_0_countries.geojson'))
F={f['properties']['NAME']:f for f in d['features']}
CA="+proj=laea +lat_0=62 +lon_0=-96 +units=km"
def proj(g,crs):
    t=Transformer.from_crs(4326,crs,always_xy=True)
    return stf(g,lambda c: np.column_stack(t.transform(c[:,0],c[:,1])))
S1=json.load(open('/home/claude/canada-through-time/data/raw/naturalearth/ne_10m_admin_1_states_provinces.geojson'))
eu=[]
for f in S1['features']:
    p=f['properties']
    if p.get('admin')!='United States of America' or p.get('type_en')!='State': continue
    p={'NAME':p['name'],'ISO_A2_EH':p['postal']}
    g=shape(f['geometry']); parts=list(g.geoms) if g.geom_type=='MultiPolygon' else [g]
    big=max(parts,key=lambda q:q.area); c=big.centroid
    loc=f"+proj=laea +lat_0={c.y} +lon_0={c.x} +units=km"
    pp=[proj(q,loc) for q in parts]; pb=proj(big,loc)
    g2=unary_union([q for q in pp if q.distance(pb)<400])
    eu.append(dict(name=p['NAME'],iso=p['ISO_A2_EH'].lower(),geom=g2,area=g2.area,full=proj(g,loc).area))
can=proj(shape(F['Canada']['geometry']).segmentize(0.25),CA)
x0,y0,x1,y1=can.bounds; R=8.0
W=int((x1-x0)/R)+2; H=int((y1-y0)/R)+2
def raster(g,ox,oy,w,h):
    m=np.zeros((h,w),np.uint8)
    for q in (g.geoms if g.geom_type=='MultiPolygon' else [g]):
        pts=(np.array(q.exterior.coords)-[ox,oy])/R; pts[:,1]=h-pts[:,1]
        cv2.fillPoly(m,[np.round(pts*16).astype(np.int32)],1,cv2.LINE_8,shift=4)
        for i in q.interiors:
            pi=(np.array(i.coords)-[ox,oy])/R; pi[:,1]=h-pi[:,1]
            cv2.fillPoly(m,[np.round(pi*16).astype(np.int32)],0,cv2.LINE_8,shift=4)
    return m
base=cv2.dilate((1-raster(can,x0,y0,W,H)).astype(np.float32),np.ones((3,3),np.uint8))
ANG=[0]
cache={}
def masks(e,a):
    k=(e['name'],a)
    if k not in cache:
        g=rotate(e['geom'],a,origin='centroid') if a else e['geom']
        gx0,gy0,gx1,gy1=g.bounds; w=int((gx1-gx0)/R)+3; h=int((gy1-gy0)/R)+3
        m=raster(g,gx0-R,gy0-R,w,h); ring=cv2.dilate(m,np.ones((7,7),np.uint8)).astype(np.float32)-m
        cache[k]=(g,m.astype(np.float32),ring,gx0,gy0,w,h)
    return cache[k]
def run(seed):
    rnd=random.Random(seed)
    order=sorted(eu,key=lambda e:-((e['geom'].bounds[2]-e['geom'].bounds[0])*(e['geom'].bounds[3]-e['geom'].bounds[1]))*rnd.uniform(0.7,1.3))
    wb,wy=rnd.uniform(0,0.6),rnd.uniform(-0.6,0.6)
    bl=base.copy(); out=[]; rots=0
    for e in order:
        for a in ANG:
            g,m,ring,gx0,gy0,w,h=masks(e,a)
            ov=cv2.matchTemplate(bl,m,cv2.TM_CCORR); ok=ov<0.5
            if not ok.any(): continue
            touch=cv2.matchTemplate(bl,ring,cv2.TM_CCORR)/max(ring.sum(),1)
            yy,xx=np.mgrid[0:ok.shape[0],0:ok.shape[1]]
            sc=np.where(ok,touch+wb*yy/ok.shape[0]+wy*xx/ok.shape[1],-9)
            y,x=np.unravel_index(np.argmax(sc),sc.shape)
            bl[y:y+h,x:x+w]=np.maximum(bl[y:y+h,x:x+w],m)
            out.append((e,a,x0+x*R-(gx0-R),y0+(H-y-h)*R-(gy0-R)))
            rots+=a!=0; break
    return len(out),-rots,sum(o[0]['area'] for o in out),out,bl
best=None
N=int(sys.argv[1]) if len(sys.argv)>1 else 200
for s in range(N):
    r=run(s)
    if best is None or r[:3]>best[:3]:
        best=r; print(s,r[0],'placed, rotated',-r[1],flush=True)
n,nr,area,out,bl=best
print('BEST',n,'of',len(eu),'rotated',-nr,[ (o[0]['name'],o[1]) for o in out if o[1]], 'missing',[e['name'] for e in eu if e['name'] not in {o[0]['name'] for o in out}])
res=dict(canada=mapping(can),countries=[dict(name=e['name'],iso=e['iso'],area=e['area'],full=e['full'],angle=a,
  geom=mapping(stf(masks(e,a)[0],lambda c,dx=dx,dy=dy:c+[dx,dy]))) for e,a,dx,dy in out])
json.dump(res,open('packed_up.json','w')); json.dump([e['name'] for e in eu if e['name'] not in {o[0]['name'] for o in out}],open('missing.json','w')); cv2.imwrite('check_up.png',(255-bl*200).astype(np.uint8))
