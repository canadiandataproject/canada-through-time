"""X41: sink all land with under 1 person per km2. python3 anim.py t 0,3,8 | full out.mp4 ; EDM=1 = TikTok Alberta cut"""
import numpy as np,cv2,sys,os,math,subprocess
from PIL import Image,ImageDraw,ImageFont,ImageFilter
from functools import lru_cache
cv2.setNumThreads(1);EDM=os.environ.get('EDM')=='1';W,H,FPS=1080,1920,30;DUR=16.8
z=np.load('ll.npz');C=z['C'];A=z['A'];import json;ID=json.load(open('ids.json'));CA,AB=int(z['ca']),int(z['ab']);O=np.load('order.npy');bm=cv2.imread('bm9.png').astype('f4')/255
LM=(C>0).astype('f4');LAKE=((C>0)&~z['land']).astype('f4');CAN=(C==CA).astype('f4');ABM=(A==AB).astype('f4')
g=bm.mean(2,keepdims=True);TOP=(g+(bm-g)*1.25)*1.5+.035
TOP=np.clip(TOP,0,1);r=np.clip(g[...,0]*1.1+.42,0,1);RED=np.stack([r*.25,r*.17,r*.98],2);TOP=TOP*(1-CAN[...,None]*.78)+RED*CAN[...,None]*.78
TOP=TOP*(1-LAKE[...,None])+np.array([.36,.17,.05])*LAKE[...,None];TOP=TOP.astype('f4');del bm,g,RED,r
LON=(-180+(np.arange(9000)+.5)*.04)[None];LATT=(90-(np.arange(4500)+.5)*.04)[:,None]
_l=np.interp(LON,[-180,-168,-35,-22,48,68,180],[4.9,.3,.3,2.7,2.7,4.9,4.9]);_a=np.clip((LON-105)/8,0,1)*np.clip((-8-LATT)/4,0,1)
T0=np.broadcast_to(_l,(4500,9000))*(1-_a)+7.35*_a;T0=T0.astype('f4');del _a
ss=lambda x:(lambda x:x*x*x*(x*(6*x-15)+10))(min(1,max(0,x)))
# camera: t, lon, lat, R px, centre y
KF=[(0,-88,38,520,960),(1.9,-80,36,530,960),(3.3,14,20,640,960),(4.5,20,21,660,960),(5.4,82,42,660,980),(6.8,96,40,670,980),(7.7,134,-24,900,960),(8.7,134,-25,920,960),(9.9,262,57,900,1000),(13.2,264,59,980,1000)]
KF+=[(14.3,246,53.5,2500,960),(17.6,246,54,2700,960)] if EDM else [(14.2,262,47,1010,960),(17.6,263,46.5,1040,960)]
def cam(t):
    for a,b in zip(KF,KF[1:]):
        if t<=b[0]:break
    u=ss((t-a[0])/(b[0]-a[0]));return [p+(q-p)*u for p,q in zip(a[1:],b[1:])]
# sinking progress 0..1 (compared with the order map) for Canada and for everybody else
SPAN=1.35
PC=lambda t:min(1,max(0,(t-10.0)/2.7))
yy,xx=np.mgrid[0:H,0:W].astype('f4')
def globe(t):
    lo0,la0,R,cy=cam(t);X=(xx-540)/R;Y=(cy-yy)/R;rr=X*X+Y*Y;on=rr<1;Z=np.sqrt(np.clip(1-rr,0,1));s,c=math.sin(math.radians(la0)),math.cos(math.radians(la0))
    la=np.degrees(np.arcsin(np.clip(Y*c+Z*s,-1,1)));lo=np.degrees(np.arctan2(X,Z*c-Y*s))+lo0;lo=(lo+180)%360-180
    mx=(lo/.04+4499.5).astype('f4');my=((90-la)/.04-.5).astype('f4');s_=lambda im,i=cv2.INTER_LINEAR:cv2.remap(im,mx,my,i,borderMode=cv2.BORDER_WRAP)
    lm=s_(LM)*on;can=s_(CAN);od=s_(O,cv2.INTER_NEAREST)
    p=np.where(s_(T0)<1,np.clip((t+.05)/2.5,0,1)**.55,np.clip((t-s_(T0))/SPAN,0,1))*(1-can)+PC(t)*can;q=np.where(od>5,1,od-p)          # >0 still standing
    st=np.clip(q/.012+.5,0,1)*lm;gone=np.clip(1-st,0,1)*lm;foam=np.clip(1+q/.05,0,1)*(q<0)*lm
    if R<1500:st=cv2.GaussianBlur(st,(0,0),.7)
    # sea, with the drowned land just visible under it
    lim=np.clip(Z,0,1);sea=np.stack([.30+.16*lim,.105+.10*lim,.012+.02*lim],2)
    top=s_(TOP);sea=sea*(1-.26*gone[...,None])+top*np.array([1.0,.62,.35])*.30*gone[...,None]
    sea=sea+foam[...,None]*np.array([.95,.90,.62])*.60
    # block height: raised land with walls, tilted a little toward the viewer
    h=R*.017 if R<1000 else 17-3*min(1,(R-1000)/1500);k=8;hr=h/R;sd=cv2.warpAffine(st,np.float32([[1,0,h*.9],[0,1,h*1.0]]),(W,H));sea*=(1-.55*cv2.GaussianBlur(sd,(0,0),h*.35))[...,None]
    im=sea*on[...,None];dim=1-.45*s_(1-ABM)*ss((t-13.4)/.8)*(1 if EDM else 0);top=top*dim[...,None];cr=np.array([.13,.21,.30]);cc=np.array([.08,.06,.42])
    for j in range(k+1):
        f=1+hr*j/k;M=np.float32([[f,0,540*(1-f)],[0,f,cy*(1-f)-h*.75*j/k]]);w=cv2.warpAffine(st,M,(W,H))[...,None]
        if j<k:cn=cv2.warpAffine(can,M,(W,H))[...,None];col=(cr*(1-cn)+cc*cn)*(.55+.75*j/k)
        else:
            lx=np.clip(.62+.55*(-X*.5+Y*.6)+.35*lim,0,1.25);col=cv2.warpAffine((top*lx[...,None]).astype('f4'),M,(W,H))
        im=im*(1-w)+col*w
    # limb, glow, space
    rd=np.sqrt(rr);im*=np.clip((1.0-rd)*R/2+1,0,1)[...,None] if 0 else 1
    glow=np.exp(-np.clip(rd-1,0,9)*9)*(rd>=1)*.55;im=im+glow[...,None]*np.array([.62,.30,.08]);rim=np.clip((rd-.90)/.10,0,1)**2*(rd<1);im=im+rim[...,None]*np.array([.35,.17,.05])
    im=np.where((rd>=1)[...,None],np.maximum(im,np.array([.045,.02,.008])),im)
    v=1-.55*np.clip((330-yy)/330,0,1);im*=v[...,None]
    return (np.clip(im,0,1)*255).astype('u1'),(lo0,la0,R,cy)
def P(c,lon,lat):
    lo0,la0,R,cy=c;a,b=math.radians(lat),math.radians(lon-lo0);l=math.radians(la0);return 540+R*math.cos(a)*math.sin(b),cy-R*(math.cos(l)*math.sin(a)-math.sin(l)*math.cos(a)*math.cos(b))
AN='/usr/share/fonts/truetype/google-fonts/ofl/anton/Anton-Regular.ttf'
@lru_cache(None)
def F(p,s):
    if p==AN:return ImageFont.truetype(p,s)
    f=ImageFont.truetype('ov.ttf',s);f.set_variation_by_axes([800]);return f
@lru_cache(3000)
def spr(t,p,s,c):
    f=F(p,s);b=f.getbbox(t,anchor='ls');m=34;w,h=int(b[2]-b[0]+2*m),int(b[3]-b[1]+2*m);a=Image.new('L',(w,h),0);ImageDraw.Draw(a).text((m-b[0],m-b[1]),t,font=f,fill=255,anchor='ls')
    im=Image.new('RGBA',(w,h),(2,6,20,0));im.putalpha(a.filter(ImageFilter.GaussianBlur(9)).point(lambda v:min(255,int(v*1.8))));l=Image.new('RGBA',(w,h),c+(0,));l.putalpha(a);im.alpha_composite(l);return im
ez=lambda x:1-(1-max(0,min(1,x)))**3
win=lambda t,a,b,f=.18:ez((t-a)/f)*(1-max(0,min(1,(t-b)/f)))
def put(im,x,y,t,p,s,c=(255,255,255),al=1,k=1):
    if al<=.01:return
    q=spr(t,p,s,c)
    if k!=1:q=q.resize((max(1,int(q.width*k)),max(1,int(q.height*k))),Image.BILINEAR)
    if al<1:q=q.copy();q.putalpha(q.getchannel('A').point(lambda v:int(v*al)))
    X=int(max(6,min(W-6-q.width,x-q.width/2))) if q.width<W-12 else int((W-q.width)/2)
    if X<0:q=q.crop((-X,0,-X+W,q.height));X=0
    im.alpha_composite(q,(X,max(0,int(y-q.height/2))))
YE=(255,222,70);IC=(150,225,255);RD=(255,92,92)
def frame(i):
    t=i/FPS;g,c=globe(t);im=Image.fromarray(g[...,::-1]).convert('RGBA')
    a=1-max(0,min(1,(t-2.45)/.2));put(im,540,262,'SINK ALL THE LAND WHERE',AN,104,al=a);put(im,540,378,'ALMOST NOBODY LIVES',AN,116,YE,a)
    if t<2.7:x,y=P(c,-102,61);put(im,x,y-20,'?',AN,170,YE,a,1+.07*math.sin(t*7))
    for n,C_,T_,lon,lat,t0,t1,col in(('LIBYA','Libya',2.7,18,27,2.85,4.6,RD),('INDIA','India',4.9,79,22,5.0,6.95,(130,240,150)),('RUSSIA','Russia',4.9,98,63,5.1,6.95,RD),('AUSTRALIA','Australia',7.35,134,-25,7.35,8.95,RD)):
        a=win(t,t0,t1)
        if a:x,y=P(c,lon,lat);k=.8+.2*ez((t-t0)/.22);put(im,x,y-46,n,AN,92,al=a,k=k);put(im,x,y+44,f'{100-100*CV[C_](min(1,max(0,(t-T_)/SPAN))):.0f}% GONE',AN,72,col,a,k)
    a=win(t,8.95,10.0)
    if a:put(im,540,300,'AND CANADA?',AN,160,YE,a,.85+.15*ez((t-8.95)/.25))
    if t>10.0:
        # share of Canada's land still standing at this moment (measured from the same order map)
        left=int(round(100*CV['Canada'](PC(t))));a=win(t,10.0,13.2)
        put(im,540,262,'CANADA',AN,150,al=a);put(im,540,420,f'{left}% LEFT',AN,150,YE if left<=8 else (255,255,255),a)
    if not EDM:
        a=ez((t-13.55)/.25)
        if t>13.5:put(im,540,262,'THE U.S. IS NOW ALMOST',AN,104,al=a);put(im,540,392,'6 TIMES BIGGER',AN,140,YE,a)
        a=win(t,13.9,99);x,y=P(c,-97,38.5);put(im,x,y,'USA 46% LEFT',AN,62,al=a);x,y=P(c,-101,60);put(im,x,y,'CANADA 8% LEFT',AN,62,al=a)
    else:
        a=ez((t-13.75)/.25)
        if t>13.7:put(im,540,262,'ALBERTA KEEPS 24%',AN,130,YE,a);put(im,540,392,'B.C. KEEPS 6%',AN,130,al=a)
        a=win(t,14.2,99)
        if a:
            for n,lo,la,dy in(('Edmonton',-113.49,53.55,-34),('Calgary',-114.07,51.05,-34),('Fort McMurray',-111.38,56.73,-34)):
                x,y=P(c,lo,la);y-=11;ImageDraw.Draw(im).ellipse((x-7,y-7,x+7,y+7),fill=(255,255,255,255),outline=(0,0,0,255),width=2);put(im,x,y+dy,n,'o',44,al=a)
    a=ez((t-14.9)/.3)
    if t>14.9:put(im,470,1452,'Would your town still be here?' ,'o',44,YE,a)
    put(im,470,1522,'Under 1 person per km² = gone. Data: Kontur 2023','o',30,(205,225,245),.95)
    return np.asarray(im.convert('RGB'))
_w=np.cos(np.radians(LATT))*np.ones((1,9000));_s=np.linspace(0,1,201);CV={}
for _n,_i in dict(Canada=CA,**ID).items():
    m=z['land']&(C==_i);a_,b_=O[m],_w[m];_c=np.array([b_[a_>v].sum() for v in _s])/b_.sum();CV[_n]=(lambda c:lambda p:float(np.interp(p,_s,c)))(_c)
del _w
if __name__=='__main__':
    if sys.argv[1]=='t':
        fs=[]
        for t in map(float,sys.argv[2].split(',')):fs.append(cv2.resize(frame(int(t*30))[...,::-1],(432,768),interpolation=cv2.INTER_AREA))
        n=5;fs+= [fs[0]*0]*((-len(fs))%n);cv2.imwrite(sys.argv[3],np.vstack([np.hstack(fs[i:i+n]) for i in range(0,len(fs),n)]))
    else:
        from multiprocessing import Pool
        ff=subprocess.Popen(['ffmpeg','-y','-loglevel','error','-f','rawvideo','-pix_fmt','rgb24','-s','1080x1920','-r','30','-i','-','-c:v','libx264','-crf','17','-preset','medium','-pix_fmt','yuv420p',sys.argv[2]],stdin=subprocess.PIPE)
        with Pool(int(os.environ.get("NP","2"))) as p:
            for f in p.imap(frame,range(int(DUR*FPS)),chunksize=4):ff.stdin.write(f.tobytes())
        ff.stdin.close();ff.wait()
