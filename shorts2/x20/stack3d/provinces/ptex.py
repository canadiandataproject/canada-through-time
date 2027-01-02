# top textures for X46: Blue Marble land + every 10 ha+ lake in Canada, LAEA 62N 95W, +-4.4 (1000 km)
import numpy as np,cv2,json,shapefile
from pyproj import Transformer
from PIL import Image
Image.MAX_IMAGE_PIXELS=None
P="+proj=laea +lat_0=62 +lon_0=-95 +units=km";N=5600;R=4.4
F=Transformer.from_crs(4326,P,always_xy=True);I=Transformer.from_crs(P,4326,always_xy=True)
g=((np.arange(N)+.5)/N*2-1)*R*1000;X,Y=np.meshgrid(g,-g);lo,la=I.transform(X,Y)
def rm(im):
    h,w=im.shape[:2];return cv2.remap(im,(((lo+180)%360)/360*w-.5).astype('f4'),((90-la)/180*h-.5).astype('f4'),cv2.INTER_CUBIC,borderMode=cv2.BORDER_WRAP).astype('f4')/255
bm=rm(cv2.imread('bm.jpg'));sr=rm(np.array(Image.open('SR_50M.tif').convert('L')))
Z=np.load('ca.npz');x,y=F.transform(Z['xy'][:,0],Z['xy'][:,1]);px=(np.array(x)/1000+R)/(2*R)*N;py=(R-np.array(y)/1000)/(2*R)*N;ar=Z['area'];pa=(2*R*1000/N)**2
cov=np.zeros((N,N),'f4');ok=(px>1)&(px<N-2)&(py>1)&(py<N-2)&(ar<400);s=ok&(ar<pa*3)
np.add.at(cov,(py[s].astype(int),px[s].astype(int)),(np.maximum(ar[s],.5)/pa*1.5).astype('f4'))
for a,b,c in zip(px[ok&~s],py[ok&~s],ar[ok&~s]):cv2.circle(cov,(int(a*16),int(b*16)),int((c/pa/np.pi)**.5*16),1.,-1,cv2.LINE_AA,4)
cov=np.clip(cv2.GaussianBlur(cov,(0,0),.7),0,1);big=np.zeros((N,N),np.uint8)
for r in shapefile.Reader('lakes/ne_10m_lakes.shp').iterShapes():
    q=np.array(r.points);pt=list(r.parts)+[len(q)]
    if q[:,0].max()>-50 or q[:,1].max()<40:continue
    u,v=F.transform(q[:,0],q[:,1]);cv2.fillPoly(big,[np.stack([(np.array(u)/1000+R)/(2*R)*N*16,(R-np.array(v)/1000)/(2*R)*N*16],1).astype(np.int32)[a:b] for a,b in zip(pt,pt[1:])],255,cv2.LINE_AA,4)
cov=np.maximum(cov,big/255.)[...,None];gm=bm.mean(2,keepdims=True);sh=np.clip(.9+1.25*(sr-.6),.35,1.4)[...,None]
land=np.clip(gm+(bm-gm)*1.5,0,1)**.72*1.25*sh;LK=np.array([1.,.55,.06],'f4')
cv2.imwrite('p/land.png',(np.clip(land*(1-cov)+LK*cov,0,1)*255).astype(np.uint8));cv2.imwrite('p/cov.png',(cov*255).astype(np.uint8))
cv2.imwrite('p/chk.jpg',cv2.resize(cv2.imread('p/land.png'),(900,900),interpolation=cv2.INTER_AREA))
