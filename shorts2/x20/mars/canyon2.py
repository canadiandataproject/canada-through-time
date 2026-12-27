import numpy as np,cv2,math
from scipy import ndimage as nd
exec(open('canyon.py').read().split('OR=(1')[0].split('def surf')[1].join(['import cairocffi as cairo\nW,H=1080,1920\ndef surf','']))
OR=(1,.60,.28)
R=6371.;K=2;w,h=W*K,H*K;S=.2265*K;LA0,LO0=math.radians(33),math.radians(-96.5);CX,CY=w*.5,1530*K
xx,yy=np.meshgrid(np.arange(w,dtype=np.float32),np.arange(h,dtype=np.float32));X=(xx-CX)/S/R;Y=(CY-yy)/S/R;rr=np.hypot(X,Y);on=rr<1;Z=np.sqrt(np.clip(1-rr**2,0,1))
sl,cl=math.sin(LA0),math.cos(LA0);la=np.arcsin(np.clip(Y*cl+Z*sl,-1,1));lo=LO0+np.arctan2(X,Z*cl-Y*sl)
vec=lambda la,lo:np.array([np.cos(la)*np.cos(lo),np.cos(la)*np.sin(lo),np.sin(la)])
def P(lon,lat):
    a,b=math.radians(lat),math.radians(lon)-LO0;x=math.cos(a)*math.sin(b);y=cl*math.sin(a)-sl*math.cos(a)*math.cos(b);return np.array([(CX+x*R*S)/K,(CY-y*R*S)/K])
def smp(im,lon0,lat1,q): return cv2.remap(im,((np.degrees(lo)-lon0)*q).astype(np.float32),((lat1-np.degrees(la))*q).astype(np.float32),cv2.INTER_LINEAR,borderMode=cv2.BORDER_REPLICATE)
E1=cv2.imread('earth.jpg').astype(np.float32);E2=cv2.imread('earthNG.jpg').astype(np.float32)
E1=np.hstack([E1[:,-1000:]*0+E1[:,:1],E1]) if 0 else E1;lw=lo.copy();lo=np.where(lo<-math.pi,-math.pi,lo);g1=smp(E1,-180,90,6000/180);lo=lw;ov=np.clip((-172-np.degrees(lo))/6,0,1)[...,None];g1=g1*(1-ov)+np.array([95,48,18])*ov;g2=smp(E2,-150,80,50.);dl,dt=np.degrees(lo),np.degrees(la)
inn=np.clip(np.minimum.reduce([(dl+150)/6,(-30-dl)/6,(dt-20)/5,(80-dt)/6]),0,1)[...,None]
g=(g1*(1-inn)+g2*inn)/255;pol=np.clip((dt-83)/4,0,1)[...,None];g=g*(1-pol)+np.array([.36,.18,.07])*pol
wat=np.clip((g[...,0]-g[...,2])*9-.15,0,1)[...,None]
g=np.clip(g*1.45,0,1.5);gm=g.mean(2,keepdims=True);g=gm+(g-gm)*1.35;g=g*(1-wat*.35)+wat*np.array([.17,.075,.02])*.9
# light from upper left, limb falloff
L=np.array([-.45,.55,.70]);L/=np.linalg.norm(L);lam=np.clip(X*L[0]+Y*L[1]+Z*L[2],0,1)[...,None];g*= .22+1.0*lam
# canyon coordinates along the Vancouver - Quebec City great circle
A,B=vec(math.radians(49.28),math.radians(-123.12)),vec(math.radians(46.81),math.radians(-71.21));N=np.cross(A,B);N/=np.linalg.norm(N);U=np.cross(N,A)
p=vec(la,lo);across=np.arcsin(np.clip(np.tensordot(N,p,1),-1,1))*R;along=np.arctan2(np.tensordot(U,p,1),np.tensordot(A,p,1))*R
v=np.load('vm2.npy').astype(np.float32);PD=64;kp=59.27/PD;LON=-102+np.arange(v.shape[1])/PD;LAT=-2-np.arange(v.shape[0])/PD;LG,LT=np.meshgrid(LON,LAT)
sm=cv2.resize(v,None,fx=.125,fy=.125,interpolation=cv2.INTER_AREA);bg=nd.gaussian_filter(nd.percentile_filter(sm,82,size=(75,75)),6);dep=cv2.resize(bg,(v.shape[1],v.shape[0]),interpolation=cv2.INTER_CUBIC)-v
a=np.clip((cv2.GaussianBlur(dep,(0,0),1.5)-850)/500,0,1)
bad=((LG<-88)&(LT<-14.2))|((LG>-66)&(LG<-48)&(LT<-15.6))|((LG<-57)&(LG>-68)&(LT>-5.6))|((LG<-57)&(LG>-63.5)&(LT>-7.8))|((LG>-56)&(LG<-46)&(LT>-5.2));a[bad]=0
n,l,st,_=cv2.connectedComponentsWithStats((a>.3).astype(np.uint8));k_=np.isin(l,[i for i in range(1,n) if st[i,4]>9000]);a*=nd.binary_dilation(k_,iterations=3)
a*=np.clip((-2.4-LT)/1.6,0,1)*np.clip((-33.4-LG)/6,0,1)*np.clip((LG+101.3)/.5,0,1)
vs=cv2.GaussianBlur(v,(0,0),1.);dy,dx=np.gradient(vs/1000/kp);nx,ny=-dx*13,-dy*13;nn=np.sqrt(nx**2+ny**2+1);hs=np.clip((nx*-.5+ny*-.55+.67)/nn,0,1)
# cast shadow, sun low from upper left
sh=np.zeros_like(v);
for i in range(1,46):
    j=i*1.0;M=np.float32([[1,0,j*.68],[0,1,j*.73]]);sh=np.maximum(sh,cv2.warpAffine(vs,M,(v.shape[1],v.shape[0]),borderMode=cv2.BORDER_REPLICATE)-j*kp*1000*.135-vs)
shd=1-.72*cv2.GaussianBlur(np.clip(sh/900,0,1),(0,0),1.5)
ao=np.clip(1-(cv2.GaussianBlur(vs,(0,0),14)-vs)/5200,.45,1.25)
d=np.clip(dep/8500,0,1)[...,None];c1,c2,c3=np.array([.24,.52,1.05]),np.array([.07,.22,.88]),np.array([.03,.05,.50]);pal=np.where(d<.5,c1+(c2-c1)*d*2,c2+(c3-c2)*(d*2-1))
tx=(pal*(.05+1.9*(hs*shd)**1.5*ao**2)[...,None]).astype(np.float32)
mx=((along/59.27+(-101-LON[0]))*PD).astype(np.float32);my=((-2+9.2)*PD-across/kp).astype(np.float32);my2=my
al=cv2.remap(a.astype(np.float32),mx,my,cv2.INTER_AREA if 0 else cv2.INTER_LINEAR)*on;t=cv2.remap(tx,mx,my,cv2.INTER_LINEAR)
al=cv2.GaussianBlur(al,(0,0),.8)
halo=cv2.GaussianBlur(cv2.resize(al,(W//2,H//2),interpolation=cv2.INTER_AREA),(0,0),16);halo=cv2.resize(halo,(w,h))[...,None];hn=cv2.GaussianBlur(al,(0,0),6)[...,None]
sha=np.roll(np.roll(cv2.GaussianBlur(al,(0,0),5),-5,0),-5,1)[...,None]
g=g*(1-.72*np.clip(hn,0,1))+np.array([.05,.22,.85])*halo*.75
edge=np.clip(cv2.GaussianBlur(al,(0,0),1.6)-cv2.GaussianBlur(al,(0,0),4),0,1)[...,None]
g=g*(1-al[...,None])+t*1.55*al[...,None]+edge*np.array([.30,.70,1.2])*.75
# atmosphere and space
rim=np.clip(rr,0,1)[...,None];lit=np.clip(.35+.9*(Y*.75-X*.35),0,1.2)[...,None]
g=g*(1-.55*rim**9)+np.array([1.0,.62,.26])*(rim**11)*.95*lit
rg=np.random.default_rng(8);sp=np.zeros((h,w,3),np.float32);yy2=np.linspace(0,1,h)[:,None,None];sp+=np.array([.045,.02,.018])
for _ in range(1500):
    x,y=rg.integers(2,w-2),rg.integers(2,int(h*.35));b=rg.random()**5;cv2.circle(sp,(int(x),int(y)),1+int(b>.6),tuple(float(q) for q in np.array([1,.95,.9])*(.15+b)),-1)
dist=np.clip(rr-1,0,None)[...,None];sp=sp+np.array([1.,.55,.20])*np.exp(-dist*62)*.95*lit+np.array([1.,.8,.6])*np.exp(-dist*320)*.6*lit
im=np.where(on[...,None],g,sp).astype(np.float32)
im=cv2.resize(im,(W,H),interpolation=cv2.INTER_AREA);bl=cv2.GaussianBlur(np.clip(im-.62,0,None),(0,0),14);im=im+bl*.8
im=1-np.exp(-im*1.3);yy1=np.arange(H)[:,None,None];im*=np.clip(1.25-(yy1-1100)/1050,.22,1)
van,que=P(-123.12,49.28),P(-71.21,46.81);u=(que-van)/np.linalg.norm(que-van)
def gc(km,off): q=(A*math.cos(km/R)+U*math.sin(km/R))*math.cos(off/R)+N*math.sin(off/R);return P(math.degrees(math.atan2(q[1],q[0])),math.degrees(math.asin(q[2])))
def pin(cr,p,name,dx,dy):
    cr.set_source_rgba(1,1,1,.95);cr.set_line_width(3);cr.move_to(*p);cr.line_to(p[0]+dx,p[1]+dy);cr.stroke();cr.arc(p[0],p[1],10,0,7);cr.fill();cr.arc(p[0],p[1],5,0,7);cr.set_source_rgb(.84,.07,.16);cr.fill();text(cr,name,p[0]+dx,p[1]+dy-12,42,'Overpass',bold=True)
def frame(k):
    s=surf(np.clip(im*255,0,255).astype(np.uint8));cr=cairo.Context(s)
    text(cr,'IF MARS’S CANYON',540,250,138);text(cr,'WAS IN CANADA',540,398,138,rgb=OR);pin(cr,van,'Vancouver',25,-150);pin(cr,que,'Québec City',-50,-160)
    if k==0: text(cr,'How many Grand Canyons long?',540,1390,62,'Overpass',bold=True)
    else:
        for i in range(9):
            pts=[gc(446*i+22+(402)*t,-690) for t in np.linspace(0,1,12)];cr.set_line_cap(1);cr.set_line_join(1);cr.move_to(*pts[0]);[cr.line_to(*q) for q in pts[1:]];cr.set_line_width(28);cr.set_source_rgba(0,0,0,.65);cr.stroke_preserve();cr.set_line_width(20);cr.set_source_rgb(*((1,.66,.30) if i%2==0 else (1,.92,.76)));cr.stroke()
            q=gc(446*(i+.5),-690);text(cr,str(i+1),q[0],q[1]+64,46)
        text(cr,'9 GRAND CANYONS',540,1450,130,rgb=(1,.85,.55));text(cr,'end to end',540,1518,54,'Overpass',bold=True)
    text(cr,'Mars’s canyon: Valles Marineris, about 4,000 km (ESA). Grand Canyon: 446 km by river (U.S. National Park Service).',540,1850,19,'Overpass')
    text(cr,'Drawn on a globe at the same scale; colours and shadows are boosted. Imagery and elevation: NASA, USGS.',540,1878,19,'Overpass');s.write_to_png(f'c2_{k}.png')
frame(0);frame(1)
