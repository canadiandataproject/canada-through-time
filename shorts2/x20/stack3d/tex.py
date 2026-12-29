# top texture in the projection plane: relief tint + every HydroLAKES lake at its real spot
import numpy as np,cv2,zipfile,struct,json
from pyproj import Transformer
from PIL import Image;Image.MAX_IMAGE_PIXELS=None
from shapely.geometry import shape
P="+proj=laea +lat_0=66 +lon_0=-92 +units=km";N=8192;R=11.5   # +-R units (1000 km)
F=Transformer.from_crs(4326,P,always_xy=True);I=Transformer.from_crs(P,4326,always_xy=True)
g=(np.arange(N)+.5)/N*2*R*1000-R*1000;small=2048;gs=(np.arange(small)+.5)/small*2*R*1000-R*1000
X,Y=np.meshgrid(gs,-gs);lo,la=I.transform(X,Y);lo=np.nan_to_num(lo,posinf=0,neginf=0,nan=0);la=np.nan_to_num(la,posinf=0,neginf=0,nan=0)
sr=np.array(Image.open('/home/claude/x36/SR_50M.tif').convert('L'));h,w=sr.shape
mx=cv2.resize(((np.cos(np.radians(lo))*1000)).astype(np.float32),(N,N));  # interpolate lon safely through cos/sin
my=cv2.resize((np.sin(np.radians(lo))*1000).astype(np.float32),(N,N));lon=np.degrees(np.arctan2(my,mx));lat=cv2.resize(la.astype(np.float32),(N,N),interpolation=cv2.INTER_CUBIC)
rel=cv2.remap(sr,((lon+180)/360*w-.5).astype(np.float32),((90-lat)/180*h-.5).astype(np.float32),cv2.INTER_CUBIC,borderMode=cv2.BORDER_WRAP).astype(np.float32)/255
del mx,my,lon
z=zipfile.ZipFile('/home/claude/lakes/p.zip');b=z.read('HydroLAKES_points_v10_shp/HydroLAKES_points_v10.shp')
n=(len(b)-100)//28;pt=np.ndarray((n,),dtype=np.dtype({'names':['x','y'],'formats':['<f8','<f8'],'offsets':[12,20],'itemsize':28}),buffer=b,offset=100)
f=z.open('HydroLAKES_points_v10_shp/HydroLAKES_points_v10.dbf');hd=f.read(32);nn,hl,rl=struct.unpack('<IHH',hd[4:12]);fd=f.read(hl-32);o=1
for i in range(0,len(fd)-1,32):
    if fd[i]==13:break
    nm=fd[i:i+11].split(b'\0')[0]
    if nm==b'Lake_area':off,ln=o,fd[i+16]
    o+=fd[i+16]
ar=np.empty(nn);k=0
while k<nn:
    q=f.read(rl*20000);m=min(len(q)//rl,nn-k);q=q[:m*rl]
    ar[k:k+m]=np.frombuffer(np.frombuffer(q,np.uint8).reshape(m,rl)[:,off:off+ln].tobytes(),dtype=f'S{ln}').astype(float);k+=m
assert n==nn;print(n,ar.sum())
x,y=F.transform(pt['x'],pt['y']);px=(x/1000+R)/(2*R)*N;py=(R-y/1000)/(2*R)*N;pa=(2*R*1000/N)**2
ok=np.isfinite(px)&(px>1)&(px<N-2)&(py>1)&(py<N-2)&(ar<400)
cov=np.zeros((N,N),np.float32);s=ok&(ar<pa*3)
np.add.at(cov,(py[s].astype(int),px[s].astype(int)),(np.maximum(ar[s],.6)/pa*2.2).astype(np.float32))
for a,b_,c in zip(px[ok&~s],py[ok&~s],ar[ok&~s]):cv2.circle(cov,(int(a*16),int(b_*16)),int((c/pa/np.pi)**.5*16),1.,-1,cv2.LINE_AA,4)
cov=np.clip(cv2.GaussianBlur(cov,(0,0),.7),0,1)
big=np.zeros((N,N),np.uint8)
for ft in json.load(open('/home/claude/x36/ne_10m_lakes.geojson'))['features']:
    s_=shape(ft['geometry'])
    for p in getattr(s_,'geoms',[s_]):
        c=np.array(p.exterior.coords)[:,:2];u,v=F.transform(c[:,0],c[:,1])
        if np.isfinite(u).all():cv2.fillPoly(big,[np.stack([(np.array(u)/1000+R)/(2*R)*N*16,(R-np.array(v)/1000)/(2*R)*N*16],1).astype(np.int32)],255,cv2.LINE_AA,4)
cov=np.maximum(cov,big/255.)
def lay(lo_,hi_):
    t=np.clip((rel-.45)/.5,0,1)[...,None];return np.array(lo_,np.float32)*(1-t)+np.array(hi_,np.float32)*t
W=np.array((20,118,255),np.float32)
for nm,a,b_ in(('green',(10,30,34),(86,132,116)),('red',(96,2,12),(226,26,38))):
    im=lay(a,b_);im=im*(1-cov[...,None])+W*cov[...,None];Image.fromarray(im.clip(0,255).astype(np.uint8)).save(nm+'.png',compress_level=2)
cv2.imwrite('chk.jpg',cv2.resize(cv2.imread('red.png')[2200:6200,2000:6000],(1100,1100),interpolation=cv2.INTER_AREA))
