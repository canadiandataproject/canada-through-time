# lon/lat grid (0.04 deg): country, province, density (Kontur 2023 r6 hexagons, ~36 km2), then distance to the nearest kept cell
import sqlite3,numpy as np,h3,rasterio.features,shapefile,json,cv2,warnings;warnings.filterwarnings('ignore')
from rasterio.transform import from_origin
from shapely.geometry import shape
import h3.api.numpy_int as hn
W,H=9000,4500;tr=from_origin(-180,90,.04,.04)
def ras(p,fld):
    r=shapefile.Reader(p);F=[f.name for f in r.fields[1:]];n=[];s=[]
    for i,x in enumerate(r.shapeRecords()):
        n.append(dict(zip(F,x.record)).get(fld) if fld else '');s.append((x.shape.__geo_interface__,i+1))
    return rasterio.features.rasterize(s,(H,W),transform=tr,dtype='int16'),n
C,cn=ras('ne10/ne_10m_admin_0_countries.shp','ADMIN');A,an=ras('a1/ne_10m_admin_1_states_provinces.shp','name');LK,_=ras('lk10/ne_10m_lakes.shp',None)
D={int(i,16):p for i,p in sqlite3.connect('k6.gpkg').execute('select h3,population from population')}
ys,xs=np.nonzero(C);ar={};den=np.zeros((H,W),'f4')
for y,x in zip(ys,xs):
    q=int(hn.latlng_to_cell(90-(y+.5)*.04,-180+(x+.5)*.04,6));p=D.get(q)
    if p:
        a=ar.get(q) or ar.setdefault(q,h3.cell_area(h3.int_to_str(q),'km^2'));den[y,x]=p/a
w=np.cos(np.radians(90-(np.arange(H)+.5)*.04))[:,None]*(111.195*.04)**2*np.ones((1,W));land=(C>0)&(LK==0);keep=land&(den>=1)
def st(M,names,want):
    for n in want:
        m=(M==names.index(n)+1)&land;print(n,round(w[m].sum()/1e6,3),'left',round(w[m&keep].sum()/1e6,3),'gone %.1f%%'%(100-100*w[m&keep].sum()/w[m].sum()))
st(C,cn,['Canada','United States of America','Russia','Australia','Libya','India','China','Turkey','Nigeria','Ethiopia','Argentina','Mexico','Brazil','Egypt','Mongolia'])
st(A,an,['Alberta','Saskatchewan','British Columbia','Manitoba','Ontario','Quebec' if 'Quebec' in an else 'Québec','Nunavut','Yukon','Northwest Territories'])
for th in(.5,1,2):
    k2=land&(den>=th);b=np.bincount(C[k2],w[k2],len(cn)+1);o=np.argsort(-b);print(th,[(cn[i-1],round(b[i]/1e6,2)) for i in o[:14] if i])
np.savez_compressed('ll.npz',C=C,A=A,land=land,keep=keep,ca=cn.index('Canada')+1,ab=an.index('Alberta')+1)
