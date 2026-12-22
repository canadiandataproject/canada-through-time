import json, numpy as np, cv2, random
from shapely.geometry import shape, mapping
from shapely import transform as stf
from pyproj import Transformer
NE='/home/claude/canada-through-time/data/raw/naturalearth/'
d=json.load(open(NE+'ne_50m_admin_0_countries.geojson'))
can_g=[f for f in d['features'] if f['properties']['NAME']=='Canada'][0]
CA="+proj=laea +lat_0=62 +lon_0=-96 +units=km"
def proj(g,crs):
    t=Transformer.from_crs(4326,crs,always_xy=True); return stf(g,lambda c: np.column_stack(t.transform(c[:,0],c[:,1])))
can=proj(shape(can_g['geometry']).segmentize(0.25),CA)
S1=json.load(open(NE+'ne_10m_admin_1_states_provinces.geojson'))
tx=shape([f for f in S1['features'] if f['properties']['name']=='California' and f['properties']['admin']=='United States of America'][0]['geometry'])
c=tx.centroid; T=proj(tx,f"+proj=laea +lat_0={c.y} +lon_0={c.x} +units=km")
if T.geom_type=='MultiPolygon': T=max(T.geoms,key=lambda q:q.area)
print('canada',round(can.area),'texas',round(T.area),'ratio',can.area/T.area)
R=8.0; x0,y0,x1,y1=can.bounds; W=int((x1-x0)/R)+2; H=int((y1-y0)/R)+2
def raster(g,ox,oy,w,h):
    m=np.zeros((h,w),np.uint8)
    for q in (g.geoms if g.geom_type=='MultiPolygon' else [g]):
        for k,ring in enumerate([q.exterior,*q.interiors]):
            p=(np.array(ring.coords)-[ox,oy])/R; p[:,1]=h-p[:,1]
            cv2.fillPoly(m,[np.round(p*16).astype(np.int32)],0 if k else 1,cv2.LINE_8,shift=4)
    return m
base=cv2.dilate((1-raster(can,x0,y0,W,H)).astype(np.float32),np.ones((3,3),np.uint8))
gx0,gy0,gx1,gy1=T.bounds; w=int((gx1-gx0)/R)+3; h=int((gy1-gy0)/R)+3
m=raster(T,gx0-R,gy0-R,w,h).astype(np.float32); ring=cv2.dilate(m,np.ones((7,7),np.uint8))-m
best=None
for wy in (0,0.3,0.6):
  for wx in (-0.4,0,0.4):
    bl=base.copy(); out=[]
    while True:
        ok=cv2.matchTemplate(bl,m,cv2.TM_CCORR)<0.5
        if not ok.any(): break
        touch=cv2.matchTemplate(bl,ring,cv2.TM_CCORR)/ring.sum(); yy,xx=np.mgrid[0:ok.shape[0],0:ok.shape[1]]
        y,x=np.unravel_index(np.argmax(np.where(ok,touch+wy*yy/ok.shape[0]+wx*xx/ok.shape[1],-9)),ok.shape)
        bl[y:y+h,x:x+w]=np.maximum(bl[y:y+h,x:x+w],m); out.append((x0+x*R-(gx0-R),y0+(H-y-h)*R-(gy0-R)))
    print(wy,wx,len(out))
    if best is None or len(out)>len(best): best=out
print('BEST',len(best))
cs=[dict(name=f'Texas {i+1}',iso='tx',area=T.area,full=T.area,angle=0,geom=mapping(stf(T,lambda c,dx=dx,dy=dy:c+[dx,dy]))) for i,(dx,dy) in enumerate(best)]
json.dump(dict(canada=mapping(can),countries=cs,ratio=can.area/T.area),open('packed_up.json','w')); json.dump([],open('missing.json','w'))
