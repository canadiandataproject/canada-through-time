import shapefile,networkx as nx,json,math,numpy as np
from pyproj import Geod
from scipy.spatial import cKDTree
g=Geod(ellps='WGS84')
G=nx.Graph()
from shapely.geometry import LineString,box
cor=LineString([(-113.5,53.5),(-106.6,52.1),(-101,50),(-97.1,49.9),(-94,49.5),(-90,48.6),(-88,49.3),(-83.7,49.7),(-80,48.7),(-77.8,49),(-77.6,51.5),(-77.4,53.4),(-73.5,53.8),(-69.8,54.8)]).buffer(.9);from shapely.prepared import prep;pc=prep(cor)
for f in('ne_10m_roads_north_america','ne_10m_roads'):
    r=shapefile.Reader(shp=open(f+'.shp','rb'))
    for i,s in enumerate(r.iterShapes()):
        b=s.bbox if s.points else None
        if not b or b[2]<-125 or b[0]>-55 or b[3]<44 or b[1]>62 or not pc.intersects(box(*b)): continue
        ps=list(s.parts)+[len(s.points)]
        for a,c in zip(ps,ps[1:]):
            L=[(round(x,3),round(y,3)) for x,y in s.points[a:c]]
            for p,q in zip(L,L[1:]):
                if p!=q: G.add_edge(p,q,w=g.inv(*p,*q)[2]/1000)
N=np.array(list(G.nodes));k=np.cos(np.radians(52));T=cKDTree(N*[k,1]);
# bridge small gaps between datasets
for a,b in T.query_pairs(.012):
    p,q=tuple(N[a]),tuple(N[b])
    if not G.has_edge(p,q): G.add_edge(p,q,w=g.inv(*p,*q)[2]/1000*1.5)
W=[('Edmonton',-113.4938,53.5461),('Winnipeg',-97.1384,49.8951),('Hearst',-83.67,49.69),('Matagami',-77.63,49.76),('TTR start',-77.4451,53.3233),('End',-69.8580,54.8278)]
pts=[];tot=0
for n,x,y in W:
    d,i=T.query([x*k,y]);print(n,'snap',round(d*111,1),'km',N[i]);pts.append(tuple(N[i]))
R=[]
for a,b in zip(pts,pts[1:]):
    try: p=nx.dijkstra_path(G,a,b,weight='w');l=nx.path_weight(G,p,'w');print(a,b,round(l));R.append([list(map(float,q)) for q in p])
    except Exception as e: print('no path',a,b)
json.dump(R,open('route.json','w'))
print('End->Iqaluit km',g.inv(-69.8580,54.8278,-68.517,63.7467)[2]/1000,'Radisson->',g.inv(-77.617,53.79,-68.517,63.7467)[2]/1000,'Goose Bay->',g.inv(-60.33,53.30,-68.517,63.7467)[2]/1000,'Edm->Iqa',g.inv(-113.4938,53.5461,-68.517,63.7467)[2]/1000)
for n,x,y in(('Yellowknife end Hwy4 Tibbitt',-113.36,62.55),('Gillam/Churchill? Sundance',-94.2,56.5),('Fermont',-67.08,52.79),('Tuktoyaktuk',-133.03,69.44),('Chisasibi',-78.9,53.8),('Cartwright NL',-57.0,53.7)): print(n,round(g.inv(x,y,-68.517,63.7467)[2]/1000))
