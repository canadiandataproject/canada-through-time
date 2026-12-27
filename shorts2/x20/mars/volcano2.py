import numpy as np,cv2
exec(open('canyon.py').read().split('OR=(1')[0].split('def surf')[1].join(['import cairocffi as cairo\nW,H=1080,1920\ndef surf','']))
OR=(1,.83,.50);rg=np.random.default_rng(5)
def fbm(h,w,s0,o=6,ax=1.):
    out=np.zeros((h,w),np.float32);a=1.;t=0
    for i in range(o):
        n=rg.standard_normal((max(3,int(h/s0*2**i)+3),max(3,int(w/s0/ax*2**i)+3))).astype(np.float32);out+=a*cv2.resize(n,(w,h),interpolation=cv2.INTER_CUBIC);t+=a;a*=.52
    return out/t
def field(h,col,sx,sz,w,hh,base):
    out=np.zeros((hh,w,3),np.float32);A=np.zeros((hh,w),np.float32);dep=np.zeros((hh,w),np.float32);R=h.shape[0];n=int(R*sz)*2;X=np.arange(w);ymin=np.full(w,hh,np.float32);y=np.arange(hh)[:,None]
    c=np.clip((X-w/2)/sx+h.shape[1]/2,0,h.shape[1]-1).astype(np.float32)[None];pt=None;pc=None
    for i in range(n,-1,-1):
        r=np.full((1,w),min(i/2/sz,R-1),np.float32);hv=cv2.remap(h,c,r,1)[0];cv=cv2.remap(col,c,r,1)[0];top=base+(i/2)-hv
        f=(y>=np.floor(top))&(y<np.floor(ymin))
        if f.any():
            if pt is None: pt,pc=ymin.copy(),cv.copy()
            k=np.clip((y-top)/np.maximum(ymin-top,1),0,1)[...,None];z=cv[None]*(1-k)+pc[None]*k;out[f]=z[f];A[f]=1;dep[f]=1-i/n
        pc=np.where((top<ymin)[:,None],cv,pc);ymin=np.minimum(ymin,top)
    return out,A,dep
SS=2;VP,HP=33.,1.72
o=np.load('ol1.npy').astype(np.float32)/1000;km=59.27/128;o=cv2.resize(o,(int(1600*.947),1600),interpolation=cv2.INTER_AREA)
r0,c0=int((25-18.65)*128),int((139.5-133.8)*128*.947);hw=min(c0,o.shape[1]-c0)-2;o=o[:,c0-hw:c0+hw]
o=cv2.GaussianBlur(o,(0,0),1.6);print(o.shape,'half width km',hw*km)
dy,dx=np.gradient(o/km);cs=o-cv2.GaussianBlur(o,(0,0),9);cl=o-cv2.GaussianBlur(o,(0,0),40)
nx,ny=-dx*11,-dy*11;nn=np.sqrt(nx**2+ny**2+1);sun=np.clip((nx*.80+ny*.10+.42)/nn,0,1);sk=np.clip((-nx*.4+ny*.45+.8)/nn,0,1)
occ=np.clip(1+cs*5+cl*.45,.35,1.5);nz=fbm(*o.shape,60,6)
alb=np.array([.17,.33,.72])*(1+.28*nz[...,None])
col=(alb*((sun**1.3)[...,None]*np.array([.75,1.25,1.95])*1.25+sk[...,None]*np.array([.36,.30,.34])*.55)*occ[...,None]).astype(np.float32)
w,h=W*SS,H*SS
BASE=1085*SS;im,a,dep=field(o*VP*SS,col,HP*km*SS,.17*HP*km*SS,w,h,BASE);top_y=np.nonzero(a.any(1))[0][0]/SS;print('summit y',top_y)
# sky: butterscotch dusk with the blue glow Mars really has round the Sun
yy,xx=np.mgrid[:h,:w].astype(np.float32);t=(yy/h)[...,None];HZ=1130/1920
stops=[(0,(.035,.018,.022)),(.22,(.10,.055,.085)),(.40,(.20,.20,.38)),(.52,(.30,.44,.78)),(.60,(.42,.62,.98)),(1,(.4,.6,.95))]
sky=np.zeros((h,w,3),np.float32)
for i in range(3): sky[...,i]=np.interp(yy[:,0]/h,[q[0] for q in stops],[q[1][i] for q in stops])[:,None]
SX,SY=905*SS,640*SS;ds=np.hypot(xx-SX,(yy-SY)*1.05)/SS;bg=np.exp(-(ds/210)**1.15)[...,None];sky=sky*(1-.55*bg)+np.array([1.1,.80,.52])*bg*.95+np.array([1.4,1.25,1.05])*np.exp(-(ds/46)**1.2)[...,None]
stars=np.zeros_like(sky)
for _ in range(900):
    x,y=int(rg.integers(3,w-3)),int(rg.random()**1.4*h*.42);b=rg.random()**5;cv2.circle(stars,(x,y),1+int(b>.55),tuple(float(q) for q in np.array([1,.96,.92])*(.12+b)),-1)
sky+=stars*np.clip(1-yy/h/.42,0,1)[...,None]*(1-bg)
ci=fbm(h,w,520*SS/2,6,5.)
sky+=np.clip(ci*1.6-.1,0,1)[...,None]*np.array([.55,.50,.55])*np.exp(-((yy/h-.40)/.10)**2)[...,None]*.42
haze=np.array([.40,.55,.86])
fog=np.clip((yy/SS-820)/420,0,1)[...,None]**1.6*.50+.10*(1-dep[...,None])
m=im*(1-fog)+haze*fog*(.75+.5*bg)
aa=cv2.GaussianBlur(a,(0,0),1.)[...,None];rim=np.clip(a-cv2.warpAffine(cv2.GaussianBlur(a,(0,0),5),np.float32([[1,0,-7],[0,1,6]]),(w,h)),0,1)[...,None]
m+=rim*np.array([.9,1.05,1.25])*.75*np.exp(-((xx-SX)/SS/420)**2)[...,None]
b=sky*(1-aa)+m*aa
# ground: near dunes in perspective
gy0=int(1175*SS);gh=h-gy0;dist=1/((np.arange(gh)+18*SS)/(gh))[:,None];gx=((np.arange(w)-w/2)[None]*dist/w*2.2).astype(np.float32);gz=np.repeat(dist,w,1).astype(np.float32)
tex=fbm(2048,2048,260,8);rip=np.sin(np.linspace(0,2*np.pi*70,2048)[:,None]+cv2.GaussianBlur(tex,(0,0),8)*16)*.10;tex=(tex+rip).astype(np.float32)
ux=((gx*190+1024)%2047).astype(np.float32);uz=((gz*150)%2047).astype(np.float32);ty,txg=np.gradient(tex);lit=np.clip(.52+txg*5.5-ty*2.0,0,1.6).astype(np.float32);gl=cv2.remap(lit,ux,uz,1);nf=np.clip(1-(dist-1)/16,0,1);gl=gl*nf+.52*(1-nf)
gr=np.array([.12,.25,.60])*(gl[...,None]**1.5)*1.75;fz=np.clip((dist-1.2)/13,0,1)[...,None]**.7;gr=gr*(1-fz)+haze*.82*fz;glow=np.exp(-((np.arange(w)-SX)/SS/330)**2)[None,:,None]*np.clip(1-np.arange(gh)/gh*1.7,0,1)[:,None,None];gr+=glow*np.array([.22,.28,.34])*(.4+gl[...,None])
k=np.clip((yy[gy0:]-gy0)/(70*SS),0,1)[...,None];b[gy0:]=b[gy0:]*(1-k)+gr*k
# rocks
for _ in range(150):
    q=rg.random()**.55;y=gy0+90*SS+q*(gh-110*SS);x=rg.integers(0,w);r=(1.5+q**3*26*rg.random())*SS;ang=np.sort(rg.random(9)*6.28);rr=r*(.7+.4*rg.random(9));pt=np.stack([x+np.cos(ang)*rr*1.3,y+np.sin(ang)*rr*.75],1)
    c=np.array([.05,.10,.24]);cv2.ellipse(b,(int(x-r*1.5),int(y+r*.45)),(int(r*2.3),int(r*.35)),0,0,360,tuple(float(v) for v in c*.45),-1,16);cv2.fillPoly(b,[pt.astype(np.int32)],tuple(float(v) for v in c*1.2),16);p2=pt*.62+np.array([x+r*.35,y-r*.22])*.38;cv2.fillPoly(b,[p2.astype(np.int32)],tuple(float(v) for v in np.array([.22,.42,.85])*.8),16)
# clouds round the flanks
cl=np.clip(fbm(h,w,330*SS/2,7,3.2)*1.9+.10,0,1);env=np.exp(-((yy/SS-985)/62)**2)+.75*np.exp(-((yy/SS-1120)/55)**2);cm=(cl*env*.72)[...,None];b=b*(1-cm)+np.array([.80,.88,1.0])*(.62+.45*bg)*cm
lo=cv2.resize(b,(W,H),interpolation=cv2.INTER_AREA)
bl=np.clip(lo-.75,0,None);lo=lo+cv2.GaussianBlur(bl,(0,0),16)*.7+cv2.GaussianBlur(bl,(0,0),60)*.6
# Everest from real terrain
e=np.load('ev.npy').astype(np.float32)/1000;e=cv2.GaussianBlur(e,(0,0),2.2);py,px,q=521,642,500;e=e[py-q:py+q,px-q:px+q];ek=.0675;Y_,X_=np.mgrid[-q:q,-q:q]*ek;rr=np.hypot(X_,Y_)/30;fall=np.clip(1-rr**1.7,0,1)**.8;eh=np.clip(e,0,None)*fall;eh*=8.849/eh.max()
g1,g2=np.gradient(eh/ek);nx,ny=-g2*1.5,-g1*1.5;nn=np.sqrt(nx**2+ny**2+1);es=np.clip((nx*.75+ny*.15+.45)/nn,0,1);ek2=np.clip((-nx*.4+ny*.4+.8)/nn,0,1);eo=np.clip(1+(eh-cv2.GaussianBlur(eh,(0,0),10))*1.6,.35,1.5)
sn=np.clip((eh-2.6)/1.6+(1.25-np.hypot(g1,g2))*.45,0,1)[...,None];al=np.array([1.,.97,.95])*sn+np.array([.34,.29,.27])*(1-sn)
ec=(al*(es[...,None]*np.array([.95,1.05,1.2])*1.15+ek2[...,None]*np.array([.62,.46,.36])*.62)*eo[...,None]).astype(np.float32)
EW=400;ei,ea,_=field(eh*VP*3,ec,EW*3/1000,.14*EW*3/1000,EW*3,420*3,330*3);msk,_,_=field(eh*VP*3,np.repeat((eh>.12).astype(np.float32)[...,None],3,2),EW*3/1000,.14*EW*3/1000,EW*3,420*3,330*3)
ea=ea*(msk[...,0]>.5);ei=cv2.resize(ei*ea[...,None],(EW,420),interpolation=cv2.INTER_AREA);ea=cv2.resize(ea,(EW,420),interpolation=cv2.INTER_AREA);PK=int(np.nonzero((ea>.3).any(1))[0][0]);print('peak',PK)
X0=208;PXH=8.849*VP;zero=top_y+21.9*VP
def ev(b,peak,al):
    y1=int(round(peak))-PK;x0=max(0,X0-EW//2);cut=x0-(X0-EW//2);t=max(0,-y1);sl=b[y1+t:y1+420,x0:X0-EW//2+EW];q=al[t:420,None,None] if not np.isscalar(al) else al
    sh=cv2.GaussianBlur(ea,(0,0),12)[t:,cut:,None]*q*.45;sl[:]=sl*(1-sh);sl[:]=sl*(1-ea[t:,cut:,None]*q)+ei[t:,cut:]*q
def finish(b):
    b=1-np.exp(-b*1.55);yv=np.arange(H)[:,None,None];b=b*np.clip(1.22-np.maximum(yv-1350,0)/900,.4,1);b=(b-.5)*1.10+.5+.01;b+=np.random.default_rng(1).normal(0,.006,b.shape);return np.clip(b*255,0,255).astype(np.uint8)
for k in (0,1):
    b=lo.copy()
    if k: r=np.arange(420)+int(round(zero-3*PXH))-PK;ev(b,zero-3*PXH,np.where(r<top_y,.12,1.));ev(b,zero-2*PXH,1.);ev(b,zero-PXH,1.)
    s=surf(finish(b));cr=cairo.Context(s);text(cr,'HOW MANY EVERESTS',540,215,124);text(cr,'TALL IS THIS?',540,350,124,rgb=OR)
    if k==0: text(cr,'Olympus Mons, Mars',540,1420,62,'Overpass',bold=True);text(cr,'the tallest volcano we know of',540,1482,44,'Overpass',bold=True)
    else:
        cr.set_dash([18,12]);cr.set_line_width(5);cr.set_source_rgb(1,1,1);cr.move_to(20,top_y-2);cr.line_to(1060,top_y-2);cr.stroke();cr.set_dash([]);text(cr,'21.9 km',930,top_y-22,48,'Overpass',bold=True)
        for i,n in enumerate(('1','2','2.5')): text(cr,n,X0,zero-(i*8.849+(2.6 if i<2 else 1.3))*VP,86 if i<2 else 72)
        text(cr,'2.5 EVERESTS',540,1475,156,rgb=OR);text(cr,'and twice as wide as Calgary to Edmonton',540,1536,46,'Overpass',bold=True)
    text(cr,'Heights from each world’s zero level: Olympus Mons 21.9 km, Everest 8.85 km. Heights are to scale with each other, widths are not.',540,1850,17,'Overpass')
    text(cr,'Shaped from NASA elevation data and stretched taller so you can see it. Sky, clouds and foreground are illustrated.',540,1878,18,'Overpass');s.write_to_png(f'v2_{k}.png')
