import json, numpy as np, cv2, random
from shapely.geometry import shape, mapping
from shapely import transform as stf
from pyproj import Transformer
from shapely.ops import unary_union
d=json.load(open('/home/claude/canada-through-time/data/raw/naturalearth/ne_10m_admin_1_states_provinces.geojson'))
F={f['properties']['name']:f for f in d['features'] if f['properties'].get('admin')=='Canada'}
print(list(F))
crs="+proj=laea +lat_0=54 +lon_0=-115 +units=km"
t=Transformer.from_crs(4326,crs,always_xy=True)
P=lambda g:stf(g,lambda c:np.column_stack(t.transform(c[:,0],c[:,1])))
ab=P(shape(F['Alberta']['geometry']).segmentize(0.05))
pg=shape(F['Prince Edward Island']['geometry']); c=pg.centroid
tp=Transformer.from_crs(4326,f"+proj=laea +lat_0={c.y} +lon_0={c.x} +units=km",always_xy=True)
pe=stf(pg,lambda c:np.column_stack(tp.transform(c[:,0],c[:,1])))
parts=sorted(pe.geoms,key=lambda q:-q.area) if pe.geom_type=='MultiPolygon' else [pe]
pe=parts[0]  # main island only
print('alberta',ab.area,'pei main',pe.area,'ratio',ab.area/pe.area)
R=2.0
x0,y0,x1,y1=ab.bounds; W=int((x1-x0)/R)+2; H=int((y1-y0)/R)+2
def raster(g,ox,oy,w,h):
    m=np.zeros((h,w),np.uint8)
    for q in (g.geoms if g.geom_type=='MultiPolygon' else [g]):
        pts=(np.array(q.exterior.coords)-[ox,oy])/R; pts[:,1]=h-pts[:,1]
        cv2.fillPoly(m,[np.round(pts*16).astype(np.int32)],1,cv2.LINE_8,shift=4)
    return m
base=(1-raster(ab,x0,y0,W,H)).astype(np.float32)
gx0,gy0,gx1,gy1=pe.bounds; w=int((gx1-gx0)/R)+3; h=int((gy1-gy0)/R)+3
m=raster(pe,gx0-R,gy0-R,w,h).astype(np.float32)
ring=cv2.dilate(m,np.ones((5,5),np.uint8))-m
def run(wy,wx):
    bl=base.copy(); out=[]
    while True:
        ov=cv2.matchTemplate(bl,m,cv2.TM_CCORR); ok=ov<0.5
        if not ok.any(): break
        touch=cv2.matchTemplate(bl,ring,cv2.TM_CCORR)/ring.sum()
        yy,xx=np.mgrid[0:ok.shape[0],0:ok.shape[1]]
        sc=np.where(ok,touch+wy*yy/ok.shape[0]+wx*xx/ok.shape[1],-9)
        y,x=np.unravel_index(np.argmax(sc),sc.shape)
        bl[y:y+h,x:x+w]=np.maximum(bl[y:y+h,x:x+w],m)
        out.append((x0+x*R-(gx0-R),y0+(H-y-h)*R-(gy0-R)))
    return out,bl
best=None
for wy in (0,0.3,0.6,1.0):
  for wx in (-0.5,0,0.5):
    o,bl=run(wy,wx); print(wy,wx,len(o),flush=True)
    if best is None or len(o)>len(best[0]): best=(o,bl)
o,bl=best
print('BEST',len(o))
json.dump(dict(alberta=mapping(ab),pei=mapping(pe),pei_area=pe.area,ab_area=ab.area,pos=o),open('packed.json','w'))
cv2.imwrite('check.png',(255-bl*200).astype(np.uint8))
