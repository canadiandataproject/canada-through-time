import zipfile,struct,numpy as np,shapefile,json,collections
from shapely.geometry import shape,Point
from shapely import STRtree,points
z=zipfile.ZipFile('p.zip');print(z.namelist())
b=z.read('HydroLAKES_points_v10_shp/HydroLAKES_points_v10.shp')
d=z.open('HydroLAKES_points_v10_shp/HydroLAKES_points_v10.dbf').read()
nn,hl,rl=struct.unpack('<IHH',d[4:12]);F=[];o=1
for i in range(32,hl-1,32):
  F.append((d[i:i+11].split(b'\0')[0].decode(),o,d[i+16]));o+=d[i+16]
print(F,nn)
R=np.frombuffer(d[hl:hl+nn*rl],dtype='S1').reshape(nn,rl);f=lambda n:[R[:,o:o+w] for k,o,w in F if k==n][0]
C=np.char.strip(f('Country').copy().view(f'S{f("Country").shape[1]}').ravel())
off=100;rec=(len(b)-100)//nn;A=np.frombuffer(b[100:],dtype=np.uint8).reshape(nn,rec);xy=A[:,rec-16:].copy().view('<f8') if rec==28 else A[:,12:28].copy().view('<f8')
ca=C==b'Canada';print('Canada',ca.sum());XY=xy[ca];area=np.char.strip(f('Lake_area').copy().view(f'S{f("Lake_area").shape[1]}').ravel())[ca].astype(float)
r=shapefile.Reader('admin_1_states_provinces/ne_10m_admin_1_states_provinces.shp');S=[(x.record['name'],shape(x.shape.__geo_interface__)) for x in r.iterShapeRecords() if x.record['admin']=='Canada']
t=STRtree([s for _,s in S]);i,j=t.query(points(XY),'within') if 0 else t.query(points(XY),predicate='within')
pr=np.full(len(XY),-1);pr[i]=j;m=pr<0;nj=t.nearest(points(XY[m]));print('outside polygons',m.sum());pr[m]=nj
c=collections.Counter(S[k][0] for k in pr);c2=collections.Counter(S[k][0] for k in pr[m]);print(c.most_common(),c2)
json.dump(dict(c),open('prov.json','w'));np.savez('ca.npz',xy=XY,pr=pr,area=area,names=[s[0] for s in S])
