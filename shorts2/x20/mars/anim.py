import numpy as np,cv2,sys,subprocess,os,math
from PIL import Image,ImageDraw,ImageFont,ImageFilter
from functools import lru_cache
cv2.setNumThreads(2)
W,H=1080,1920;FPS=30;DUR=19.0;N=int(FPS*DUR)
Z=np.load('old.npz');RL=np.load('real.npz');van,que,u,wn,S=Z['van'],Z['que'],Z['u'],Z['w'],float(Z['S']);LEN=np.linalg.norm(que-van)
L0,L1,L2=[cv2.imread(f'{k}.png').astype(np.float32) for k in('L0','L1','L2')];G=cv2.imread('G2.png').astype(np.float32);wash=Z['wash']
rg=np.random.default_rng(5)
def fbm(s0,o=5):
    out=np.zeros((H,W),np.float32);a=1.
    for i in range(o):n=rg.standard_normal((int(H/s0*2**i)+3,int(W/s0*2**i)+3)).astype(np.float32);out+=a*cv2.resize(n,(W,H),interpolation=cv2.INTER_CUBIC);a*=.55
    return out/out.std()
n1,n2,n3=fbm(160),fbm(38),fbm(9,3);Y,X=np.mgrid[:H,:W].astype(np.float32)
ss=lambda x:np.clip(x,0,1)**2*(3-2*np.clip(x,0,1));sm=lambda x:np.clip(x,0,1)**3*(np.clip(x,0,1)*(6*np.clip(x,0,1)-15)+10)
mid=(van+que)/2
inkf=np.hypot(X-mid[0],(Y-mid[1])*.8)/1150+.13*n1*.6+.05*n2          # ink spreads from the middle
along=((X-van[0])*u[0]+(Y-van[1])*u[1])/LEN;ripf=along+.018*n2+.006*n3
D=cv2.distanceTransform((wash<.5).astype(np.uint8),cv2.DIST_L2,5);burnf=D+95*n1+34*n2+7*n3;burnf-=burnf.min()
BMAX=float(np.percentile(burnf,99.99))
red=cv2.GaussianBlur(wash,(0,0),2)
# ---------- text
AN='/usr/share/fonts/truetype/google-fonts/ofl/anton/Anton-Regular.ttf';OV='/home/claude/x36/ov800.ttf';HF=os.path.expanduser('~/.fonts/');SC,RM,IT=HF+'IMFeENsc28P.ttf',HF+'IMFeENrm28P.ttf',HF+'IMFeENit28P.ttf'
INK=(64,38,22);RD=(158,30,22);PAP=(233,203,156)
FT=lru_cache(None)(lambda p,s:ImageFont.truetype(p,s))
@lru_cache(3000)
def spr(t,p,s,c,style):
    f=FT(p,s);st=int(max(2,s*.035)) if style=='map' else 0;b=f.getbbox(t,anchor='ls',stroke_width=st);m=40;sz=(b[2]-b[0]+2*m,b[3]-b[1]+2*m);o=(m-b[0],m-b[1])
    a=Image.new('L',sz,0);ImageDraw.Draw(a).text(o,t,font=f,fill=255,anchor='ls',stroke_width=st)
    if style=='map':h=a.filter(ImageFilter.MaxFilter(9)).filter(ImageFilter.GaussianBlur(7)).point(lambda v:min(225,int(v*1.15)));im=Image.new('RGBA',sz,PAP+(0,));im.putalpha(h)
    else:h=a.filter(ImageFilter.GaussianBlur(11)).point(lambda v:min(255,int(v*1.7)));im=Image.new('RGBA',sz,(0,0,0,0));im.putalpha(h)
    q=Image.new('RGBA',sz,c+(0,));q.putalpha(a);im.alpha_composite(q);return im
def put(im,x,y,t,p,s,c,al=1,k=1,style='map',rot=0):
    if al<=.01:return
    q=spr(t,p,s,c,style)
    if abs(k-1)>.004:q=q.resize((max(2,int(q.width*k)),max(2,int(q.height*k))),Image.BILINEAR)
    if rot:q=q.rotate(rot,expand=True,resample=Image.BICUBIC)
    if al<1:q=q.copy();q.putalpha(q.getchannel('A').point(lambda v:int(v*al)))
    x0,y0=int(x-q.width/2),int(y-q.height/2);im.paste(q,(x0,y0),q)
pop=lambda t,a:(ss((t-a)/.12),1+.55*(1-ss((t-a)/.17)))     # stamp: lands from above
# ---------- cameras
T_INK=(-.75,1.0);T_RIP=(.85,3.5);T_GC=4.35;GCD=.33;T_BURN=(9.0,11.0)
def key(t,K,cl=0):
    v=_key(t,K)
    if cl:v[0]=min(max(v[0],540/v[2]+4),1080-540/v[2]-4)
    return v
def _key(t,K):
    if t<=K[0][0]:return np.array(K[0][1:],float)
    for a,b in zip(K,K[1:]):
        if t<=b[0]:e=sm((t-a[0])/(b[0]-a[0]));return np.array(a[1:],float)*(1-e)+np.array(b[1:],float)*e
    return np.array(K[-1][1:],float)
def mapcam(t):    # looks at (x,y) with zoom, placed at screen (540,sy)
    p0,p1=van+(que-van)*.22,van+(que-van)*.72
    return key(t,[(0,540,960,1.0,960),(.9,540,975,1.045,960),(1.7,p0[0],p0[1]-10,1.42,960),(3.35,p1[0],p1[1]-10,1.42,960),(4.3,540,960,1.0,960),(8.9,540,968,1.03,960),(11.2,540,972,1.06,960)],1)
gm=lambda k:np.array(RL[k],float)
def globecam(t):
    gmid=(gm('van')+gm('que'))/2;a,b=gm('van')+(gm('que')-gm('van'))*.19,gm('van')+(gm('que')-gm('van'))*.76
    return key(t,[(8.9,gmid[0],gmid[1],1.10,mid[1]*1.0),(10.9,gmid[0],gmid[1],1.16,985),(12.4,a[0]+30,a[1]+25,1.92,960),(15.3,b[0]-25,b[1]+15,1.92,960),(17.0,540,960,1.0,960),(19,540,962,1.03,960)])
def warp(im,c,src=1):
    x,y,z,sy=c;M=np.float32([[z/src,0,540-x*z],[0,z/src,sy-y*z]]);return cv2.warpAffine(im,M,(W,H),flags=cv2.INTER_LINEAR if z/src>=1 else cv2.INTER_AREA,borderMode=cv2.BORDER_REPLICATE)
def scr(c,p):x,y,z,sy=c;return np.array([540+(p[0]-x)*z,sy+(p[1]-y)*z])
# ---------- flying scraps + embers
P=[dict(s=rg.uniform(0,1),r=rg.uniform(3,13),vx=rg.normal(0,260),vy=rg.uniform(-620,-140),w=rg.uniform(-9,9),off=rg.normal(0,26),sh=rg.uniform(.5,1.4,5),c=(rg.random()<.45)) for _ in range(230)]
E=[dict(a=rg.uniform(8.9,11.1),i=int(rg.integers(0,W*H)),vx=rg.normal(0,60),vy=rg.uniform(-420,-150),l=rg.uniform(.5,1.4),r=rg.uniform(1.2,3.6)) for _ in range(420)]
CITY=[('Kelowna',-119.5,49.89,'GONE'),('Calgary',-114.07,51.05,'JUST MISSES'),('Edmonton',-113.49,53.54,'ON THE EDGE'),('Saskatoon',-106.67,52.13,'GONE'),('Winnipeg',-97.14,49.9,'GONE'),('Toronto',-79.38,43.65,'SAFE'),('Ottawa',-75.7,45.42,'GONE'),('Montréal',-73.57,45.5,'GONE')]
_LA,_LO=math.radians(33),math.radians(-96.5)
def GP(lon,lat):
    a,b=math.radians(lat),math.radians(lon)-_LO;x=math.cos(a)*math.sin(b);y=math.cos(_LA)*math.sin(a)-math.sin(_LA)*math.cos(a)*math.cos(b);return np.array([540+x*6371*.2265,1530-y*6371*.2265])
assert np.allclose(GP(-113.49,53.54),gm('edm'),atol=1)
G2=np.clip((G-6)*1.17,0,255)
_y,_x=np.mgrid[:1000,:G2.shape[1]].astype(np.float32);_r=np.hypot(_x-1080,_y-3060);_R=6371*.2265*2
_poley=3060-_R*math.cos(math.radians(33));_b=np.clip(_r/4,0,None).astype(int);_sel=(_y<_poley-20)
_cnt=np.bincount(_b[_sel],minlength=_b.max()+1);_prof=np.stack([np.bincount(_b[_sel],G2[:1000][...,c][_sel],minlength=_b.max()+1)/np.maximum(_cnt,1) for c in range(3)],1)
_ok=np.where(_cnt>50)[0];_prof=np.stack([np.interp(np.arange(len(_prof)),_ok,_prof[_ok,c]) for c in range(3)],1)
_m=np.clip((_poley+10-_y)/120,0,1);_m=_m*_m*(3-2*_m)*np.clip((_R*.985-_r)/160,0,1)
G2[:1000]=G2[:1000]*(1-_m[...,None])+cv2.GaussianBlur(_prof[_b].astype(np.float32),(0,0),6)*_m[...,None]
def frame(i):
    t=i/FPS;img=None
    if t<T_BURN[1]+.05:
        ip=(t-T_INK[0])/(T_INK[1]-T_INK[0]);
        if ip<1.02:
            a=np.clip((ip*1.55-inkf)/.10,0,1)[...,None];wet=np.exp(-((ip*1.55-inkf-.03)/.05)**2)[...,None];m=L0+(L1-L0)*a;m=m*(1-.16*wet*(a>0.02))
        else:m=L1
        rp=(t-T_RIP[0])/(T_RIP[1]-T_RIP[0]);fr=-.06+1.14*(ss(rp)*.55+np.clip(rp,0,1)*.45)
        if rp>0:
            if rp<1:
                a=np.clip((fr-ripf)/.012,0,1)[...,None];m=m+(L2-m)*a
                hot=(np.exp(-np.clip(fr-ripf,0,None)/.05)*(ripf<fr)*red)[...,None];m=m+hot*np.array([40,120,255.])*1.1+cv2.GaussianBlur(hot,(0,0),16)[...,None]*np.array([20,80,210.])*.9
            else:m=L2.copy()
        c=mapcam(t);sk=0
        if 0<rp<1.05:sk=8*(1-max(0,rp-.9)/.15)
        if T_GC<=t<T_GC+9*GCD+.3:
            k=(t-T_GC)%GCD
            if t<T_GC+9*GCD:sk=5*math.exp(-k*16)
        c=c+np.array([sk*math.sin(i*2.7)/c[2],sk*math.cos(i*3.9)/c[2],0,0]);img=warp(m,c)
        if 0<rp and t<4.6:
            for p in P:
                a=T_RIP[0]+(T_RIP[1]-T_RIP[0])*p['s'];d=t-a
                if 0<=d<1.1:
                    q=scr(c,van+(que-van)*(p['s'])+np.array([0,p['off']*.6]))+np.array([p['vx']*d,p['vy']*d+760*d*d]);ang=p['w']*d;pts=np.array([[math.cos(ang+j*1.257)*p['r']*p['sh'][j],math.sin(ang+j*1.257)*p['r']*p['sh'][j]*abs(math.cos(ang*1.3))+0] for j in range(5)])+q
                    cv2.fillPoly(img,[np.round((pts+3)*16).astype(np.int32)],(40,60,80),cv2.LINE_AA,4);cv2.fillPoly(img,[np.round(pts*16).astype(np.int32)],(36,52,150) if p['c'] else (150,196,226),cv2.LINE_AA,4)
    if t>T_BURN[0]-.02:
        gc=globecam(t);g=warp(G2,gc,2)
        if t<T_BURN[1]:
            q=(t-T_BURN[0])/(T_BURN[1]-T_BURN[0]);th=BMAX*(.10*q+.90*q**2.1)+(-20 if q<.02 else 0);d=warp((burnf-th).astype(np.float32),c)
            a=np.clip(d/3+.5,0,1)[...,None];br=np.clip(d/105,0,1);ch=np.clip((d-4)/20,0,1)
            pp=img*(np.array([.25,.38,.55])+np.array([.75,.62,.45])*br[...,None]**.8)*(.08+.92*ch[...,None]);shd=np.clip(1-np.exp(-np.clip(-d,0,None)/38),.35,1)[...,None]
            out=g*shd*(1-a)+pp*a;gl=np.exp(-((d-3)/5.5)**2)*(.75+.35*np.sin(X*.05+t*23)*np.sin(Y*.043-t*17));ge=cv2.GaussianBlur(gl.astype(np.float32),(0,0),15)
            out=out+gl[...,None]*np.array([70,190,255.])*1.25+ge[...,None]*np.array([15,95,255.])*1.5;img=out
            for e in E:
                dt=t-e['a']
                if 0<=dt<e['l']:
                    y0,x0=divmod(e['i'],W)
                    if abs(burnf[y0,x0]-BMAX*(.10*((e['a']-T_BURN[0])/2)+.9*max(0,(e['a']-T_BURN[0])/2)**2.1))<150:
                        f=1-dt/e['l'];cv2.circle(img,(int(x0+e['vx']*dt+12*math.sin(dt*9+x0)),int(y0+e['vy']*dt)),max(1,int(e['r']*f+.6)),(60*f+20,170*f+40,255*f+0.),-1,cv2.LINE_AA)
        else:img=g
        if t>10.6:
            v=np.clip(1.12-((X-540)**2/1150**2+(Y-960)**2/1500**2),.35,1)[...,None];k=ss((t-10.6)/1);img=img*(1-k+k*v)
    # clean strips for text on the map
    al_t=1-ss((t-1.15)/.3)
    if al_t>0:
        k=np.clip((470-Y)/170,0,1)[...,None]*.80*al_t;img=img*(1-k)+np.array(PAP[::-1],float)*k
    ae=ss((t-7.45)/.25)*(1-ss((t-9.35)/.4))
    if ae>0:k=(np.exp(-((Y-1440)/185)**2)[...,None])*.78*ae;img=img*(1-k)+np.array(PAP[::-1],float)*k
    im=Image.fromarray(np.clip(img[...,::-1],0,255).astype(np.uint8))
    if al_t>0:put(im,540,205,'If Mars’s Canyon',SC,124,INK,al_t);put(im,540,345,'was in Canada',SC,138,RD,al_t)
    if T_RIP[0]+.1<t<4.3:
        rp=np.clip((t-T_RIP[0])/(T_RIP[1]-T_RIP[0]),0,1);km=int(round(min(1,(ss(rp)*.55+rp*.45)*1.02)*4000/10)*10);a=ss((t-1.35)/.25)*(1-ss((t-3.95)/.3));put(im,540,420,f'{km:,} km',SC,190,RD if km>=4000 else INK,a);put(im,540,540,'and still ripping' if km<4000 else 'long',IT,72,INK,a)
    if 4.0<t<9.4:
        a=ss((t-4.0)/.25)*(1-ss((t-9.05)/.3))
        for p,n,dx,dy in((van,'Vancouver',70,92),(que,'Québec City',-62,-120)):
            q=scr(c,p);d=ImageDraw.Draw(im)
            if a>.5:d.line([tuple(q),(q[0]+dx*.8,q[1]+dy*.72)],fill=INK,width=4);d.ellipse([q[0]-11,q[1]-11,q[0]+11,q[1]+11],fill=PAP,outline=INK,width=5)
            put(im,q[0]+dx,q[1]+dy,n,RM,52,INK,a)
        aq=ss((t-4.05)/.25)*(1-ss((t-7.35)/.2));put(im,540,1345,'How many Grand Canyons long?',RM,74,INK,aq)
        L=446*S;d=ImageDraw.Draw(im)
        for k in range(9):
            t0=T_GC+k*GCD
            if t<t0 or a<=.02:continue
            pa,kk=pop(t,t0);A=scr(c,van+u*L*k+wn*172);B=scr(c,van+u*L*(k+1)+wn*172)
            if a>.4:
                d.line([tuple(A+np.array([5,0])),tuple(B-np.array([5,0]))],fill=RD,width=13);
                for q in(A,B):d.line([(q[0],q[1]-17),(q[0],q[1]+17)],fill=INK,width=6)
            m=(A+B)/2;put(im,m[0],m[1]+58,str(k+1),SC,62,INK if k<8 else RD,pa*a,kk)
        if ae>0:
            q,kk=pop(t,7.45);put(im,540,1405,'9 Grand Canyons',SC,136,RD,q*(1-ss((t-9.1)/.3)),kk);put(im,540,1510,'end to end',IT,72,INK,ss((t-7.75)/.2)*(1-ss((t-9.1)/.3)))
    if t>11.2:
        WH,YE,RR=(255,255,255),(255,214,64),(255,84,72)
        a=ss((t-11.3)/.25)*(1-ss((t-13.0)/.25));put(im,540,300,'UP TO 7 KM DEEP',AN,142,WH,a,style='g');put(im,540,425,'5× THE GRAND CANYON',AN,82,YE,a,style='g')
        a=ss((t-13.1)/.25);put(im,540,300,*(('DOES EDMONTON FALL IN?',AN,100) if os.environ.get('EDM') else ('WHO FALLS IN?',AN,158)),WH,a,style='g')
        al=ss((t-12.0)/.1)
        for j,(n,lo,la,s) in enumerate(CITY):
            t0=12.15+j*.46;
            if t<t0:continue
            q=scr(gc,GP(lo,la));pa,kk=pop(t,t0);col={'GONE':RR,'SAFE':(150,235,170),'JUST MISSES':(150,235,170),'ON THE EDGE':YE}[s];d=ImageDraw.Draw(im);up={'Calgary':1,'Edmonton':-1,'Toronto':1,'Ottawa':-1,'Montréal':1,'Kelowna':-1,'Saskatoon':-1,'Winnipeg':1}[n]
            fz=min(1,max(.62,gc[2]/1.92));off=104*fz*(1+(.55 if n=='Edmonton' else 0)*np.clip((fz-.62)/.38,0,1)+(2.0 if n=='Saskatoon' else .15 if n=='Montréal' else 0)*min(1,(1-fz)/.38))
            if t>16.2 and n in('Ottawa','Kelowna'):pa*=1-ss((t-16.2)/.3)
            if pa<.05:continue
            d.line([tuple(q),(q[0],q[1]+up*(off-44*fz))],fill=WH,width=3);d.ellipse([q[0]-8,q[1]-8,q[0]+8,q[1]+8],fill=col,outline=WH,width=3)
            xx=min(max(q[0],110),970) if -60<q[0]<1140 else q[0]
            put(im,xx,q[1]+up*off-(20+(8 if 'é' in n else 0))*fz,n.upper(),AN,54,WH,pa,kk*fz,'g');put(im,xx,q[1]+up*off+26*fz,s,AN,40,col,pa,kk*fz,'g')
        a=ss((t-16.9)/.3);put(im,500,1480,'Explore Canada, free: link in bio',OV,44,WH,a,style='g')
    src='Same scale. Elevation: NASA. Sizes: ESA, U.S. NPS'
    put(im,500,1560+(45 if 7.3<t<9.5 else 0),src,OV if t>10.4 else RM,29 if t>10.4 else 34,(205,220,240) if t>10.4 else INK,.95,style='g' if t>10.4 else 'map')
    return im
if __name__=='__main__':
    if sys.argv[1]=='t':
        for t in map(float,sys.argv[2].split(',')):frame(int(round(t*30))).save(f'an_{t:05.2f}.jpg',quality=90)
    else:
        ff=subprocess.Popen(['ffmpeg','-y','-loglevel','error','-f','rawvideo','-pix_fmt','rgb24','-s','1080x1920','-r','30','-i','-','-c:v','libx264','-crf','14','-preset','veryfast','-pix_fmt','yuv420p',sys.argv[2]],stdin=subprocess.PIPE)
        for i in range(N):ff.stdin.write(frame(i).tobytes())
        ff.stdin.close();ff.wait()
