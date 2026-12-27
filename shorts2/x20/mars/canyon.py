import numpy as np,cv2,cairocffi as cairo,math
from pyproj import Transformer
from scipy import ndimage as nd
W,H=1080,1920;S=.226;CX,CY=560,960   # px per km
T=Transformer.from_crs(4326,"+proj=laea +lat_0=53 +lon_0=-97 +units=km",always_xy=True)
gx,gy=np.meshgrid(np.arange(W),np.arange(H));lo,la=T.transform((gx-CX)/S,(CY-gy)/S,direction='INVERSE')
E=cv2.imread('earth.jpg');q=6000/180
m=cv2.remap(E,((lo+180)*q).astype(np.float32),((90-la)*q).astype(np.float32),cv2.INTER_LINEAR).astype(np.float32)
m=m*.80+np.array([14,6,0]);shade=np.clip(1.05-np.abs(gy-930)/1500,.35,1)[...,None];m=m*shade
P=lambda lon,lat:(lambda x,y:np.array([CX+x*S,CY-y*S]))(*T.transform(lon,lat))
van,que,hal,wpg,edm=P(-123.12,49.28),P(-71.21,46.81),P(-63.57,44.65),P(-97.14,49.9),P(-113.49,53.55)
# canyon cut-out from MOLA: how far each point sits below the ground around it
v=np.load('vm.npy').astype(np.float32);sm=cv2.resize(v,None,fx=.25,fy=.25,interpolation=cv2.INTER_AREA)
bg=nd.gaussian_filter(nd.percentile_filter(sm,82,size=(75,75)),6);dep=cv2.resize(bg,(v.shape[1],v.shape[0]))-v
LON=lambda c:-112+c/32
mk=(cv2.GaussianBlur(dep,(0,0),1.2)>1150).astype(np.uint8);mk[:,:int(11*32)]=0;mk[:,int(78.5*32):]=0
lat=5-np.arange(v.shape[0])/32
mk[lat>-2.2]=0;L2=-112+np.arange(v.shape[1])/32;LG,LT=np.meshgrid(L2,lat);mk[(LG<-88)&(LT<-14.2)]=0;mk[(LG>-66)&(LG<-48)&(LT<-16.2)]=0;mk[(LG<-58)&(LG>-64)&(LT>-7.5)&(LT>-(LG+64)*.2-7.5)]=0;mk[(LG>-56)&(LG<-46)&(LT>-5.2)]=0
mk=cv2.morphologyEx(mk,cv2.MORPH_CLOSE,np.ones((9,9),np.uint8));n,l,st,_=cv2.connectedComponentsWithStats(mk);keep=np.isin(l,[i for i in range(1,n) if st[i,4]>2500]).astype(np.float32)*np.clip((-2.6-LT)/1.6,0,1).astype(np.float32)*np.clip((-33.6-LG)/2.2,0,1).astype(np.float32)
col=cv2.imread('vmc.png');col=cv2.resize(col,(v.shape[1],v.shape[0]),interpolation=cv2.INTER_AREA).astype(np.float32)
# relight from elevation, colour by depth: glowing rim to dark floor
gy_,gx_=np.gradient(cv2.GaussianBlur(v,(0,0),1));hs=np.clip(.72+(gx_+gy_)/900,.25,1.6)
d=np.clip(dep/7000,0,1)[...,None];pal=np.array([70,150,255])*(1-d)+np.array([18,38,190])*d
tex=np.clip((col*.55+pal*.75)*hs[...,None],0,255)
# place on map: 59.27 km per degree of longitude at Mars's equator
kpp=59.27/32;c0,c1=11*32,int((11+4000/59.27)*32);r0=(5+9.2)*32
u=(que-van)/np.linalg.norm(que-van);w=np.array([-u[1],u[0]]);k=S*kpp
A=np.float32([[u[0]*k,w[0]*k,0],[u[1]*k,w[1]*k,0]]);off=van-(A[:,:2]@np.array([c0,r0]));A[:,2]=off
ss=3;B=A*ss
al=cv2.resize(cv2.warpAffine(keep,B,(W*ss,H*ss),flags=cv2.INTER_LINEAR),(W,H),interpolation=cv2.INTER_AREA)
tx=cv2.resize(cv2.warpAffine(tex.astype(np.float32),B,(W*ss,H*ss),flags=cv2.INTER_LINEAR),(W,H),interpolation=cv2.INTER_AREA)
xs=np.nonzero(al>.15)[1];print('canyon px',xs.min(),xs.max(),'km',(xs.max()-xs.min())/S,'van',van,'que',que,'hal',hal)
def comp(lift=0):
    g=cv2.GaussianBlur(al,(0,0),26)[...,None];g2=cv2.GaussianBlur(al,(0,0),7)[...,None];o=m.copy()
    o=o*(1-.55*np.clip(g2*1.3,0,1))+np.array([10,70,255])*np.clip(g*1.1,0,1)*.75
    return np.clip(o*(1-al[...,None])+tx*1.15*al[...,None],0,255).astype(np.uint8)
def surf(a): b=np.dstack([a,np.full(a.shape[:2],255,np.uint8)]).copy();return cairo.ImageSurface.create_for_data(memoryview(b).cast('B') if 0 else bytearray(b.tobytes()),cairo.FORMAT_ARGB32,W,H)
def text(cr,s,x,y,size,font='Anton',rgb=(1,1,1),bold=False,out=.12,al='c'):
    cr.select_font_face(font,0,1 if bold else 0);cr.set_font_size(size);e=cr.text_extents(s);assert e[4]<1050,(s,e[4])
    cr.move_to(x-e[4]/2 if al=='c' else x if al=='l' else x-e[4],y);cr.text_path(s);cr.set_line_join(1);cr.set_source_rgba(.02,.02,.05,.85);cr.set_line_width(size*out);cr.stroke_preserve();cr.set_source_rgb(*rgb);cr.fill()
OR=(1,.55,.25)
def pin(cr,p,name,dx,dy,al='c'):
    cr.set_source_rgb(1,1,1);cr.set_line_width(3);cr.move_to(*p);cr.line_to(p[0]+dx,p[1]+dy);cr.stroke();cr.arc(p[0],p[1],8,0,7);cr.fill();cr.arc(p[0],p[1],4,0,7);cr.set_source_rgb(.8,.1,.1);cr.fill()
    text(cr,name,p[0]+dx,p[1]+dy+(-10 if dy<0 else 40),40,'Overpass',bold=True,al=al)
def frame(k):
    s=surf(comp());cr=cairo.Context(s)
    text(cr,'IF MARS’S CANYON',540,230,132);text(cr,'WAS IN CANADA',540,372,132,rgb=OR)
    pin(cr,van,'Vancouver',0,-120,'l') if 0 else pin(cr,van,'Vancouver',20,-130)
    pin(cr,que,'Québec City',-40,-150)
    if k==0: text(cr,'How many Grand Canyons long?',540,1330,62,'Overpass',bold=True)
    else:
        L=446*S;n0=np.array([0,1.])
        for i in range(9):
            a=van+u*L*i+np.array([0,235]);b=a+u*(L-7);cr.set_line_cap(1);cr.set_line_width(26);cr.move_to(*(a+u*13));cr.line_to(*(b-u*13));cr.set_source_rgba(0,0,0,.7);cr.stroke_preserve();cr.set_line_width(20);cr.set_source_rgb(1,.78,.42) if i%2==0 else cr.set_source_rgb(1,.93,.8);cr.stroke()
            mid=(a+b)/2;text(cr,str(i+1),mid[0],mid[1]+62,44)
        text(cr,'9 GRAND CANYONS',540,1455,124,rgb=(1,.85,.55));text(cr,'end to end',540,1525,52,'Overpass',bold=True)
    text(cr,'Mars’s canyon: Valles Marineris, about 4,000 km (ESA). Grand Canyon: 446 km by river (U.S. National Park Service).',540,1850,19,'Overpass')
    text(cr,'Shown at true size on an equal-area map. Imagery and elevation: NASA, USGS.',540,1878,19,'Overpass')
    s.write_to_png(f'canyon{k}.png')
frame(0);frame(1)
