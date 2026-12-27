import numpy as np,cv2,math,json,cairocffi as cairo
from pyproj import Transformer
from shapely.geometry import shape,box,Point
from shapely.ops import unary_union
from shapely.prepared import prep
from scipy import ndimage as nd
W,H=1080,1920;S=.222;CX,CY=556,985;rg=np.random.default_rng(11)
T=Transformer.from_crs(4326,"+proj=laea +lat_0=53 +lon_0=-97 +units=km",always_xy=True)
def P(lo,la): x,y=T.transform(lo,la);return np.array([CX+np.asarray(x)*S,CY-np.asarray(y)*S]).T
def fbm(h,w,s0,o=6,ax=1.):
    out=np.zeros((h,w),np.float32);a=1.;t=0
    for i in range(o):
        n=rg.standard_normal((int(h/s0*2**i)+3,int(w/s0/ax*2**i)+3)).astype(np.float32);out+=a*cv2.resize(n,(w,h),interpolation=cv2.INTER_CUBIC);t+=a;a*=.55
    return out/t
NE='/home/claude/canada-through-time/data/raw/naturalearth/'
def rings(path,clip=box(-179.5,2,-8,84),flt=lambda p:True):
    out=[]
    for f in json.load(open(path))['features']:
        if not flt(f['properties']): continue
        g=shape(f['geometry']).buffer(0).intersection(clip)
        for q in getattr(g,'geoms',[g]):
            if q.geom_type=='Polygon' and not q.is_empty: out.append(q)
    return out
land=rings('src/ne_50m_land.geojson');lakes=rings('src/ne_50m_lakes.geojson',flt=lambda p:p.get('scalerank',9)<=2)
K=2;m=np.zeros((H*K,W*K),np.uint8)
def fill(m,q,v):
    for i,r in enumerate([q.exterior,*q.interiors]):
        a=P(*np.array(r.segmentize(.5).coords)[:,:2].T);cv2.fillPoly(m,[np.round(a*K).astype(np.int32)],v if i==0 else 1-v)
for q in land: fill(m,q,1)
for q in lakes: fill(m,q,0)
# hand wobble
yy,xx=np.mgrid[:H*K,:W*K].astype(np.float32);wx,wy=fbm(H*K,W*K,26*K,3)*3.2*K,fbm(H*K,W*K,26*K,3)*3.2*K
m=cv2.remap(m.astype(np.float32),xx+wx,yy+wy,cv2.INTER_LINEAR);land_=(cv2.GaussianBlur(m,(0,0),1.6)>.5).astype(np.uint8)
dsea=cv2.distanceTransform(1-land_,cv2.DIST_L2,5)/K;dland=cv2.distanceTransform(land_,cv2.DIST_L2,5)/K
dn=lambda a:cv2.resize(a.astype(np.float32),(W,H),interpolation=cv2.INTER_AREA)
ink=np.zeros((H*K,W*K),np.float32);line=lambda d,c,w:np.clip(1-np.abs(d-c)/w,0,1)
wv=fbm(H*K,W*K,40,4)
ink=np.maximum(ink,np.clip(1.5-np.maximum(dsea,dland-.6)*1.0,0,1)*(dsea<2.2)*(dland<1.6))
for i,c in enumerate((7,14,22,31)): ink=np.maximum(ink,line(dsea+wv*2.2,c,.95)*(.62-.13*i)*np.clip(.75+wv*1.6,0,1)*(dsea>3))
ink=dn(ink);lm=dn(land_)
# parchment
b1,b2,b3=fbm(H,W,420,7),fbm(H,W,90,6),fbm(H,W,7,3)
pap=np.array([150,196,226.])*(1+.10*b1+.055*b2+.035*b3)[...,None]
st=np.clip(b1*1.5-.35,0,1)[...,None];pap=pap*(1-st*np.array([.38,.24,.14]))
Y,X=np.mgrid[:H,:W];ed=np.minimum.reduce([X,Y,W-1-X,H-1-Y]).astype(np.float32)+b2*38;burn=np.exp(-np.clip(ed,0,None)/62)[...,None];pap=pap*(1-burn*np.array([.72,.56,.42]))
for (h_,pos) in ((1,640),(1,1280),(0,540)):
    d=np.abs((Y if h_ else X)-pos+b2*2.);pap*=(1-.16*np.exp(-d/5)-.05*np.exp(-d/40))[...,None]
pap=pap*(1-(1-lm)[...,None]*np.array([.03,.075,.13]))*(1+lm[...,None]*.035)
INK=np.array([22,40,66.]);pap=pap*(1-ink[...,None]*.92)+INK*ink[...,None]*.92
# canyon from NASA elevation
src=open('canyon2.py').read();a0=src.index("v=np.load('vm2.npy')");a1=src.index("# cast shadow");exec(src[a0:a1])
van,que=P(-123.12,49.28),P(-71.21,46.81);u=(que-van)/np.linalg.norm(que-van);w_=np.array([-u[1],u[0]]);k=S*kp
A=np.float32([[u[0]*k,w_[0]*k,0],[u[1]*k,w_[1]*k,0]]);A[:,2]=van-A[:,:2]@np.array([(-101-LON[0])*PD,(-2+9.2)*PD])
SS=3;wr=lambda z:cv2.warpAffine(z.astype(np.float32),A*SS,(W*SS,H*SS),flags=cv2.INTER_LINEAR)
al=cv2.GaussianBlur(wr(a),(0,0),2.2);cm=(al>.42).astype(np.uint8);dd=wr(cv2.GaussianBlur(dep,(0,0),2.));hh=wr(hs)
din=cv2.distanceTransform(cm,cv2.DIST_L2,5)/SS;dou=cv2.distanceTransform(1-cm,cv2.DIST_L2,5)/SS
gy,gx=np.gradient(cv2.GaussianBlur(dd,(0,0),3));ys3,xs3=np.mgrid[:H*SS,:W*SS].astype(np.float32)
ph=(xs3*w_[1]*0+ (xs3+ys3*.55))/SS;hat=np.clip(np.sin(ph*2*np.pi/4.6)*1.3+.1,0,1)
dk=np.clip(dd/8000,0,1);cink=np.clip(1.7-din,0,1)*cm
cink=np.maximum(cink,cm*hat*np.clip((.52-hh)*2.6,0,1)*.9);cink=np.maximum(cink,np.clip(1.0-dou*.9,0,1)*(1-cm)*.9)
ti=np.clip(np.sin(ph*2*np.pi/5.2)*1.6-.2,0,1)*np.clip(1-dou/6.5,0,1)*(1-cm)*.75;cink=np.maximum(cink,ti)
D=lambda z:cv2.resize(z.astype(np.float32),(W,H),interpolation=cv2.INTER_AREA)
wash=D(cm)[...,None];deep=D(dk*cm)[...,None];sh=D(np.clip(hh,0,1))[...,None];ci=D(cink)[...,None]
halo=cv2.GaussianBlur(wash,(0,0),9)[...,None]
RED=np.array([34,52,168.])
def can(p):
    p=p*(1-halo*.30*np.array([.75,.6,.25]));c=RED*(1.55-.95*deep)*(.52+.85*sh)*(1+.10*b2[...,None]);p=p*(1-wash*.93)+np.clip(c,0,255)*wash*.93;return p*(1-ci*.93)+np.array([12,18,40.])*ci*.93
def surf(a): b=np.dstack([np.clip(a,0,255).astype(np.uint8),np.full(a.shape[:2],255,np.uint8)]);return cairo.ImageSurface.create_for_data(bytearray(b.tobytes()),cairo.FORMAT_ARGB32,W,H)
IK=(.25,.15,.085);PAP=(.875,.765,.585);RD=(.62,.13,.09)
def txt(cr,s,x,y,size,font='IM FELL English',it=False,rgb=IK,al='c',bold=0,halo=.0,sp=0,rot=0,a=1):
    cr.save();cr.translate(x,y);cr.rotate(rot);cr.select_font_face(font,1 if it else 0,0);cr.set_font_size(size);w=sum(cr.text_extents(c)[4]+sp for c in s)-sp if sp else cr.text_extents(s)[4]
    assert w<1040,(s,w);x0=-w/2 if al=='c' else 0;cr.move_to(x0,0)
    if sp:
        for c in s: cr.move_to(x0,0);cr.text_path(c);x0+=cr.text_extents(c)[4]+sp
    else: cr.text_path(s)
    cr.set_line_join(1)
    if halo: cr.set_source_rgba(*PAP,.86);cr.set_line_width(size*halo);cr.stroke_preserve()
    if bold: cr.set_source_rgba(*rgb,a);cr.set_line_width(bold);cr.stroke_preserve()
    cr.set_source_rgba(*rgb,a);cr.fill();cr.restore()
okL=lambda p:0<=p[0]<W and 0<=p[1]<H and lm[int(p[1]),int(p[0])]>.9
cmask=cv2.dilate((wash[...,0]>.1).astype(np.uint8),np.ones((23,23)))
def mountain(cr,x,y,s):
    j=lambda v:rg.normal(0,v*s);w=s*rg.uniform(.85,1.1);h=s*rg.uniform(1.0,1.45);px=x+j(.08);L=[(x-w,y),(x-w*.55+j(.05),y-h*.42),(x-w*.3+j(.04),y-h*.62),(px,y-h)];R=[(px,y-h),(x+w*.25+j(.05),y-h*.7),(x+w*.5+j(.05),y-h*.36),(x+w,y)]
    cr.set_line_join(1);cr.set_line_cap(1);cr.move_to(*L[0]);[cr.line_to(*q) for q in L[1:]+R[1:]];cr.set_source_rgba(PAP[0]*1.02,PAP[1]*1.02,PAP[2]*1.02,.96);cr.fill()
    cr.move_to(px,y-h);cr.line_to(x+w*.06,y-h*.55);cr.line_to(x-w*.08,y-h*.25);cr.line_to(x+w*.1,y);[cr.line_to(*q) for q in R[::-1]];cr.set_source_rgba(.45,.29,.16,.34);cr.fill()
    cr.set_source_rgba(*IK,.92);cr.set_line_width(max(1.3,s*.085));cr.move_to(*L[0]);[cr.line_to(*q) for q in L[1:]+R[1:]];cr.stroke();cr.set_line_width(max(.9,s*.05))
    for t in np.linspace(.14,.88,6): yy_=y-h*(1-t);x1=px+(x+w-px)*t*.93;cr.move_to(x1,yy_);cr.line_to(x1-w*.42*t-j(.04),yy_+h*.17);cr.stroke()
def tree(cr,x,y,s):
    cr.set_source_rgba(*IK,.80);cr.set_line_width(1.1);cr.move_to(x,y);cr.line_to(x,y-s*.3);cr.stroke();cr.move_to(x-s*.36,y-s*.25);cr.line_to(x,y-s*1.25);cr.line_to(x+s*.36,y-s*.25);cr.close_path();cr.set_source_rgba(.62,.55,.36,.85);cr.fill_preserve();cr.set_source_rgba(*IK,.85);cr.stroke();cr.move_to(x+s*.02,y-s*1.0);cr.line_to(x+s*.2,y-s*.3);cr.stroke()
RNG=[([(-150,62.5),(-141,60.5),(-135,59),(-130,55.5),(-126,52),(-122.5,50)],17,22),([(-137,65),(-130,63.5),(-126,59.5),(-122.5,55.5),(-118.5,53),(-115.5,50.8),(-113.5,47.5),(-110.5,44),(-107,40),(-106,36)],19,30),([(-121.5,47),(-121.5,43),(-119.5,38.5),(-118,36)],15,11),([(-152,68.5),(-144,69),(-138,68)],13,9),([(-84,35.5),(-80.5,38.5),(-76.5,41.5),(-73.5,44),(-70,45.3)],12,13),([(-64,59.5),(-63,57.5)],13,3),([(-80,73),(-73,70.5),(-66,67)],12,9),([(-82,80.5),(-73,82)],12,5),([(-104,26),(-105.5,22),(-101,19.5)],13,8)]
items=[]
for pl,s,n in RNG:
    q=P(*np.array(pl,float).T);dl=np.r_[0,np.cumsum(np.hypot(*np.diff(q,axis=0).T))]
    for t in np.linspace(0,dl[-1],n):
        for r in range(2):
            p=np.array([np.interp(t,dl,q[:,0]),np.interp(t,dl,q[:,1])])+rg.normal(0,s*.42,2)+(r*s*.9,0);ss=s*rg.uniform(.8,1.2)*(1 if r==0 else .75)
            if okL(p) and cmask[int(p[1]),int(p[0])]==0 and all((p[0]-i[1])**2+((p[1]-i[2])*1.5)**2>(s*.8)**2 for i in items): items.append(('m',p[0],p[1],ss))
nt=0
for _ in range(9000):
    if nt>330: break
    lo,la=rg.uniform(-128,-58),rg.uniform(49.5,60.5)+rg.normal(0,.8);p=P(lo,la)
    if fb if (fb:=False) else (okL(p) and b2[int(p[1]),int(p[0])]>.02 and cmask[int(p[1]),int(p[0])]==0 and all((p[0]-i[1])**2+(p[1]-i[2])**2>(13 if i[0]=='t' else 30)**2 for i in items)): items.append(('t',p[0],p[1],rg.uniform(11,14)));nt+=1
LB=[(330,770,150,45),(715,700,120,50)]
def compass(cr,x,y,r):
    cr.save();cr.translate(x,y);cr.set_source_rgba(*IK,.9)
    for q in (1,.93,.60): cr.arc(0,0,r*.72*q,0,7);cr.set_line_width(1.6);cr.stroke()
    for i in range(32): cr.save();cr.rotate(i*math.pi/16);cr.move_to(0,-r*.67);cr.line_to(0,-r*.72);cr.stroke();cr.restore()
    for ln,off in ((.62,math.pi/4),(1.0,0)):
        for i in range(4):
            cr.save();cr.rotate(off+i*math.pi/2)
            for sg,c in ((-1,IK),(1,PAP)): cr.move_to(0,-r*ln);cr.line_to(sg*r*.13,-r*.13);cr.line_to(0,0);cr.close_path();cr.set_source_rgb(*(RD if i==0 and off==0 and sg<0 else c));cr.fill_preserve();cr.set_source_rgb(*IK);cr.set_line_width(1.4);cr.stroke()
            cr.restore()
    cr.restore();txt(cr,'N',x,y-r*1.08,r*.42,'IM FELL English SC')
base=can(pap)
def frame(k):
    global rg;rg=np.random.default_rng(4)
    s=surf(base);cr=cairo.Context(s)
    # frame border
    for o,lw in ((30,5),(42,1.8)): cr.rectangle(o,o,W-2*o,H-2*o);cr.set_source_rgba(*IK,.85);cr.set_line_width(lw);cr.stroke()
    for i in sorted(items,key=lambda i:i[2]): (mountain if i[0]=='m' else tree)(cr,*i[1:])
    txt(cr,'Hudson',*P(-85.5,60.4),36,it=True,sp=3,halo=.12);txt(cr,'Bay',*P(-85.3,57.9),36,it=True,sp=3,halo=.12)
    txt(cr,'C A N A D A',*(P(-111,60.8)),42,'IM FELL English SC',sp=5,halo=.22)
    txt(cr,'Here be Martians',182,1690,36,it=True,rot=-.12);compass(cr,900,1610,92)
    # title on a strip of clean paper
    cr.rectangle(43,43,W-86,365);g=cairo.LinearGradient(0,300,0,420);g.add_color_stop_rgba(0,*PAP,.93);g.add_color_stop_rgba(1,*PAP,0);cr.set_source(g);cr.fill()
    txt(cr,'If Mars’s Canyon',540,205,124,'IM FELL English SC',bold=5);txt(cr,'was in Canada',540,340,136,'IM FELL English SC',bold=5,rgb=RD)
    for p,n,dx,dy in ((van,'Vancouver',52,88),(que,'Québec City',-52,-104)):
        cr.set_source_rgb(*IK);cr.set_line_width(2.4);cr.move_to(*p);cr.line_to(p[0]+dx*.8,p[1]+dy*.72);cr.stroke();cr.arc(*p,9,0,7);cr.set_source_rgb(*PAP);cr.fill_preserve();cr.set_source_rgb(*IK);cr.set_line_width(4);cr.stroke();txt(cr,n,p[0]+dx,p[1]+dy+(14 if dy>0 else 0),46,halo=.28,bold=1.2)
    if k==0: txt(cr,'How many Grand Canyons long?',540,1345,68,halo=.25,bold=2)
    else:
        L=446*S
        for i in range(9):
            a_=van+u*L*i+w_*172;b_=a_+u*L;cr.set_source_rgb(*RD);cr.set_line_cap(0);cr.set_dash([13,7]);cr.set_line_width(8);cr.move_to(*(a_+u*8));cr.line_to(*(b_-u*4));cr.stroke();cr.set_dash([])
            for q in ((a_,b_) if i==8 else (a_,)): cr.move_to(*(q-w_*15));cr.line_to(*(q+w_*15));cr.set_line_width(5);cr.set_source_rgb(*IK);cr.stroke()
            md=(a_+b_)/2+w_*56;txt(cr,str(i+1),md[0],md[1],50,halo=.3,bold=2)
        txt(cr,'9 Grand Canyons',540,1428,130,'IM FELL English SC',bold=5,rgb=RD,halo=.16);txt(cr,'end to end',540,1498,58,it=True,halo=.25,bold=1.5)
    txt(cr,'Mars’s canyon: Valles Marineris, about 4,000 km (ESA). Grand Canyon: 446 km by river (U.S. National Park Service).',540,1838,20,halo=.3)
    txt(cr,'Canyon shape from NASA elevation data, same scale as the map. Coast: Natural Earth. Mountains and trees are decoration.',540,1864,19,halo=.3);s.write_to_png(f'o_{k}.png')
frame(0);frame(1)
