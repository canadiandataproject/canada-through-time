import json,sys,subprocess,os,numpy as np
from PIL import Image,ImageDraw,ImageFont,ImageFilter
from functools import lru_cache
A='/usr/share/fonts/truetype/google-fonts/ofl/anton/Anton-Regular.ttf';O='/home/claude/x36/ov800.ttf';W,H=1080,1920
TR=json.load(open('track.json'));FPS=30;N=len(TR);TOT=879987;REST=547701
F=lru_cache(None)(lambda p,s:ImageFont.truetype(p,s))
@lru_cache(4000)
def spr(t,p,s,c):
    f=F(p,s);b=f.getbbox(t,anchor='ls');m=34;w,h=b[2]-b[0]+2*m,b[3]-b[1]+2*m
    a=Image.new('L',(w,h),0);ImageDraw.Draw(a).text((m-b[0],m-b[1]),t,font=f,fill=255,anchor='ls')
    im=Image.new('RGBA',(w,h),(2,8,24,0));sh=a.filter(ImageFilter.GaussianBlur(10)).point(lambda v:min(255,int(v*1.5)));im.putalpha(sh);l=Image.new('RGBA',(w,h),c+(0,));l.putalpha(a);im.alpha_composite(l);return im
ease=lambda x:1-(1-max(0,min(1,x)))**3
def win(t,a,b,f=.18):return ease((t-a)/f)*(1-max(0,min(1,(t-b)/f)))
def put(im,x,y,t,p,s,c=(255,255,255),al=1,k=1):
    if al<=.01:return
    q=spr(t,p,s,c)
    if k!=1:q=q.resize((max(1,int(q.width*k)),max(1,int(q.height*k))),Image.BILINEAR)
    if al<1:q=q.copy();q.putalpha(q.getchannel('A').point(lambda v:int(v*al)))
    X=int(x-q.width/2);X=max(8,min(W-8-q.width,X)) if q.width<W-16 else X
    im.alpha_composite(q,(max(0,X),max(0,int(y-q.height/2)))) if X>=0 else im.alpha_composite(q.crop((-X,0,q.width,q.height)),(0,int(y-q.height/2)))
BL=(130,205,255);YE=(255,214,64)
def lab(im,d,k,t,a,b,n,num,s=58,dx=0,dy=0):
    al=win(t,a,b)
    if al<=0:return
    x,y,_=d[k];x=x*W+dx;y=y*H+dy;e=ease((t-a)/.55);z=.8+.2*ease((t-a)/.22)
    put(im,x,y-s*.62,n,A,s,al=al,k=z);put(im,x,y+s*.42,f'{int(num*e):,} lakes',O,int(s*.74),BL,al,z)
def draw(im,i):
    t=i/FPS;d=TR[i]
    al=1-max(0,min(1,(t-2.35)/.2))
    put(im,540,235,"EVERY COUNTRY'S LAKES",A,112,al=al);put(im,540,352,'STACKED INTO THE SKY',A,92,BL,al)
    x,y,_=d['Canada']
    if t<2.5:put(im,x*W+125,y*H-78,'?',A,int(150),YE,al,1+.07*np.sin(t*7))
    lab(im,d,'Sweden',t,3.0,4.95,'SWEDEN',22626,60,30,-30);lab(im,d,'Norway',t,3.25,4.95,'NORWAY',20131,60,-40,90);0
    lab(im,d,'Russia',t,5.7,7.25,'RUSSIA',201288,112,260,190)
    lab(im,d,'USA',t,7.9,9.75,'USA',104419,100,10,20)
    a=win(t,9.0,10.05)
    if a:put(im,540,300,'AND CANADA?',A,150,YE,a,.85+.15*ease((t-9.0)/.25))
    r=d['rise']
    if t>=10.05:
        n=int(round(TOT*r));m=d['CanadaMid'];w=max(0,min(1,(t-13.2)/1.4));w=w*w*(3-2*w)
        X=540*(1-w)+m[0]*W*w;Y=760*(1-w)+m[1]*H*w;s=1-.42*w
        a=ease((t-10.05)/.2);put(im,X,Y-105*s,'CANADA',A,190,al=a,k=s);put(im,X,Y+75*s,f'{n:,}',O,150,YE if r>=.999 else (255,255,255),a,s);put(im,X,Y+185*s,'LAKES',A,88,BL,a,s)
    if t>=15.6:
        a=ease((t-15.6)/.3);x,y,_=d['Rest'];put(im,x*W-4,y*H-172,'THE REST OF',A,50,al=a);put(im,x*W-4,y*H-116,'THE WORLD',A,50,al=a);put(im,x*W-4,y*H-60,f'{int(REST*d["rest"]):,}',O,46,BL,a)
    a=ease((t-16.7)/.3)
    if t>16.7:put(im,540,222,'MORE LAKES THAN THE REST',A,100,al=a);put(im,540,335,'OF THE WORLD COMBINED',A,100,YE,a)
    a=ease((t-17.4)/.3)
    if t>17.4:put(im,470,1452,'Explore Canada, free: link in bio',O,42,al=a)
    put(im,470,1520,'Lakes of 10+ hectares. Data: HydroLAKES',O,30,(190,215,240),.92)
    return im
def comp(p,i):
    im=Image.open(p).convert('RGB').resize((W,H),Image.LANCZOS).filter(ImageFilter.UnsharpMask(1.6,55,2)).convert('RGBA');return draw(im,i).convert('RGB')
if __name__=='__main__':
    if sys.argv[1]=='t':
        for t in map(float,sys.argv[2].split(',')):
            i=min(N-1,int(round(t*30)));p=f'f/{i:04d}.jpg';p=p if os.path.exists(p) else f'pv_{t:05.2f}.jpg'
            comp(p,i).save(f'ov_{t:05.2f}.jpg',quality=90)
    else:
        from concurrent.futures import ProcessPoolExecutor
        ff=subprocess.Popen(['ffmpeg','-y','-loglevel','error','-f','rawvideo','-pix_fmt','rgb24','-s','1080x1920','-r','30','-i','-','-c:v','libx264','-crf','14','-preset','veryfast','-pix_fmt','yuv420p','v.mp4'],stdin=subprocess.PIPE)
        g=lambda i:0
        with ProcessPoolExecutor(2) as ex:
            for im in ex.map(comp,[f'f/{i:04d}.jpg' for i in range(N)],range(N),chunksize=8):ff.stdin.write(im.tobytes())
        ff.stdin.close();ff.wait()
