import numpy as np,cv2,sys
import importlib.util,cairocffi as cairo
W,H=1080,1920
def heightfield(h,col,sx,sz,tilt,w,hh,base):
    """orthographic side view: rows drawn far to near. h in px, col BGR float. returns image+alpha"""
    out=np.zeros((hh,w,3),np.float32);a=np.zeros((hh,w),np.float32)
    X=np.arange(w);R=h.shape[0];n=int(R*sz)*2
    y=np.arange(hh)[:,None]
    ymin=np.full(w,hh,float)
    for i in range(n,-1,-1):   # near to far, fill only above what is already covered
        r=min(i/2/sz,R-1);c=np.clip((X-w/2)/sx+h.shape[1]/2,0,h.shape[1]-1).astype(np.float32)
        hv=cv2.remap(h,c[None],np.full((1,w),r,np.float32),1)[0];cv=cv2.remap(col,c[None],np.full((1,w),r,np.float32),1)[0]
        top=base+(i/2)*tilt-hv
        f=(y>=top)&(y<ymin);out[f]=np.broadcast_to(cv[None],(hh,w,3))[f];a[f]=1;ymin=np.minimum(ymin,top)
    return out,a
o=np.load('ol.npy').astype(np.float32);c=cv2.resize(cv2.imread('olc.png'),(o.shape[1],o.shape[0])).astype(np.float32)
r0,c0=int((30-18.65)*32),int((146-133.8)*32);R=int(380/59.27*32)
o=cv2.resize(o,(int(o.shape[1]*.947),o.shape[0]));c=cv2.resize(c,(o.shape[1],o.shape[0]));c0=int(c0*.947)
hw=min(c0,o.shape[1]-c0)-1;o=o[r0-R:r0+R,c0-hw:c0+hw];c=c[r0-R:r0+R,c0-hw:c0+hw]
KM=59.27/32   # km per sample
VP=37.;HP=1.62  # px per km up / across
h=cv2.GaussianBlur(o,(0,0),1)/1000
gy,gx=np.gradient(h/KM);sh=np.clip(.80-gx*7.5-gy*1.5,.16,1.7)[...,None]
tint=c/np.array([115,130,165])*np.array([62,96,176]);colr=np.clip(tint*sh,0,255).astype(np.float32)
up=2;h2=cv2.resize(h,None,fx=up,fy=up,interpolation=cv2.INTER_CUBIC);col2=cv2.resize(colr,None,fx=up,fy=up)
BASE=1150
im,a=heightfield((h2*VP).astype(np.float32),col2,HP*KM/up,.18*HP*KM/up,1.,W,H,BASE)
summit_px=np.nonzero(a.any(1))[0][0];print('visible top y',summit_px)
# Everest: real terrain, faded to sea level around the edge
e=np.load('ev.npy').astype(np.float32)/1000;py,px=521,642;q=500;e=e[py-q:py+q,px-q:px+q];km=.0675
yy,xx=np.mgrid[-q:q,-q:q]*km;rr=np.hypot(xx,yy*.9);fall=np.clip(1-(rr/27)**1.25,0,1)
eh=np.maximum(e,0)*fall;eh=eh*8.849/eh.max()
g1,g2=np.gradient(cv2.GaussianBlur(e,(0,0),1.5)/km);s2=np.clip(.78-g2*.55-g1*.18,.2,1.35)[...,None]
sn=np.clip((eh-3.2)/1.8+ (.5-np.hypot(g1,g2))*.5,0,1)[...,None];ec=(np.array([255,248,240])*sn+np.array([120,98,84])*(1-sn))*s2
EW=430
ei,ea=heightfield((eh*VP).astype(np.float32),np.clip(ec,0,255).astype(np.float32),EW/1000,.13*EW/1000,1.,EW,460,340)
mk3=np.repeat((eh>.25).astype(np.float32)[...,None],3,2);ek,_=heightfield((eh*VP).astype(np.float32),mk3,EW/1000,.13*EW/1000,1.,EW,460,340);ea=ea*cv2.GaussianBlur(ek[...,0],(0,0),1.2);PK=int(np.nonzero(ea.any(1))[0][0]);print('peak',PK)
np.savez('v.npz',im=im,a=a,ei=ei,ea=ea,VP=VP)
exec(open('canyon.py').read().split('OR=(1')[0].split('def surf')[1].join(['def surf','']))
OR=(1,.80,.45)
X0T=215
def sky():
    t=np.linspace(0,1,H)[:,None,None];a0=np.array([28,16,22.]);a1=np.array([72,98,190.]);a2=np.array([150,190,240.]);k=np.clip(t/.62,0,1)
    b=np.where(k<.6,a0+(a1*.55-a0)*(k/.6),a1*.55+(a2*.85-a1*.55)*((k-.6)/.4));b=np.broadcast_to(b,(H,W,3)).copy()
    rg=np.random.default_rng(3)
    for _ in range(170):
        x,y=rg.integers(0,W),int(rg.random()**1.5*620);b[y:y+2,x:x+2]+=rg.uniform(50,170)
    yy,xx=np.mgrid[:H,:W];d=np.hypot(xx-905,yy-560);b+=np.exp(-(d/150)**1.1)[...,None]*np.array([120,130,120]);b[d<17]=[255,250,245]
    return b
Bg=sky()
# ground in front
yy=np.arange(H)[:,None,None]
def frame(k):
    b=Bg.copy();hz=1180
    near=np.array([48,74,138.])*np.clip(1.1-(yy-hz)/900,.25,1.1);b=np.where(yy>=hz,near,b)
    b=b*(1-a[...,None])+im*a[...,None]
    # merge the bottom of the terrain into the ground
    f=np.clip((yy-1235)/170,0,1);b=b*(1-f)+near*f
    zero=1310   # drawing baseline: Mars zero level, front of the volcano
    top=zero-21.9*VP
    X0=215
    PXH=8.849*VP
    def ev(b,peak,al=1.):
        y1=int(round(peak))-PK;x0=max(0,X0-EW//2);cut=x0-(X0-EW//2);t=max(0,-y1)
        sl=b[y1+t:y1+460,x0:X0-EW//2+EW];AA=ea[t:460,cut:,None]*(al if np.isscalar(al) else al[t:460,None,None]);sl[:]=sl*(1-AA)+ei[t:460,cut:]*AA
    if k:
        r=np.arange(460)+int(round(zero-3*PXH))-PK;ev(b,zero-3*PXH,np.where(r<top,.10,1.));ev(b,zero-2*PXH);ev(b,zero-PXH)
    s=surf(np.clip(b,0,255).astype(np.uint8));cr=cairo.Context(s)
    return s,cr,zero,top
def caption(cr):
    text(cr,'Heights from each world’s zero level: Olympus Mons 21.9 km, Everest 8.85 km. Heights are to scale with each other, widths are not.',540,1850,17,'Overpass')
    text(cr,'Olympus Mons drawn from NASA elevation data, stretched taller so you can see it.',540,1878,19,'Overpass')
for k in (0,1):
    s,cr,z,top=frame(k)
    text(cr,'HOW MANY EVERESTS',540,205,122);text(cr,'TALL IS THIS?',540,335,122,rgb=OR)
    if k==0: text(cr,'Olympus Mons, Mars',540,1420,58,'Overpass',bold=True);text(cr,'the tallest volcano we know of',540,1480,42,'Overpass',bold=True)
    else:
        cr.set_dash([18,12]);cr.set_line_width(5);cr.set_source_rgb(1,1,1);cr.move_to(20,top);cr.line_to(1060,top);cr.stroke();cr.set_dash([])
        text(cr,'21.9 km',930,top-18,46,'Overpass',bold=True)
        for i,n in enumerate(('1','2','2.5')): text(cr,n,X0T,z-(i*8.849+(3.0 if i<2 else 1.4))*VP,84 if i<2 else 70)
        text(cr,'2.5 EVERESTS',540,1465,150,rgb=OR);text(cr,'and twice as wide as Calgary to Edmonton',540,1532,44,'Overpass',bold=True)
    caption(cr);s.write_to_png(f'volcano{k}.png')
