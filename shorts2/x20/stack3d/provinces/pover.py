# X46 labels over pscene.py frames (engine from stack3d/over.py)
import json,sys,subprocess,os,numpy as np
from PIL import Image,ImageDraw,ImageFont,ImageFilter
from functools import lru_cache
A='/usr/share/fonts/truetype/google-fonts/ofl/anton/Anton-Regular.ttf';O='ov800.ttf';W,H=1080,1920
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
def big(im,d,k,key,t,t0,t1,n,tot,sub):   # big centred count that then shrinks onto its tower
    if t<t0:return
    r=d[key];w=max(0,min(1,(t-t1)/.9));w=w*w*(3-2*w);x,y,_=d[k];X=540*(1-w)+max(.17,min(.83,x))*W*w;Y=900*(1-w)+(y*H+170)*w;s=1-.60*w;a=ease((t-t0)/.2)
    put(im,X,Y-105*s,n,A,170,al=a,k=s);put(im,X,Y+70*s,f'{int(round(tot*r)):,}',O,150,YE if r>=.999 and w<.5 else (255,255,255),a,s);put(im,X,Y+180*s,'LAKES',A,84,BL,a*(1-w),s)
def draw(im,i):
    t=i/FPS;d=TR[i];al=1-max(0,min(1,(t-2.3)/.2))
    put(im,540,235,'WHICH PROVINCE HAS',A,118,al=al);put(im,540,362,'THE MOST LAKES?',A,118,YE,al)
    if t<2.5:put(im,540,1330,'Guess before they stack up',O,54,al=al)
    lab(im,d,'Alberta',t,2.75,4.0,'ALBERTA',13528,92,40,40);lab(im,d,'British Columbia',t,3.1,4.0,'B.C.',15048,80,90,-60)
    lab(im,d,'Saskatchewan',t,4.45,5.5,'SASKATCHEWAN',42759,70,150,70);lab(im,d,'Manitoba',t,4.7,5.5,'MANITOBA',53000,80,130,-70)
    lab(im,d,'Ontario',t,6.0,7.05,'ONTARIO',79164,112,60,40)
    if t<9.35 or t>12.1:big(im,d,'Québec','r_Québec',t,7.1,8.9,'QUÉBEC',191876,'')
    a=win(t,8.35,9.3)
    if a:put(im,540,300,'SO IT\u2019S QUÉBEC?',A,140,(255,255,255),a,.85+.15*ease((t-8.35)/.25))
    a=win(t,9.45,11.9)
    if a:put(im,540,235,'TRICK QUESTION',A,140,YE,a,.8+.2*ease((t-9.45)/.25));put(im,540,362,'IT\u2019S NOT EVEN A PROVINCE',A,96,al=a)
    big(im,d,'Nunavut','r_Nunavut',t,9.9,11.9,'NUNAVUT',270605,'')
    if t>12.1:a=ease((t-12.1)/.3);put(im,540,235,'NUNAVUT WINS',A,140,YE,a);put(im,540,362,'270,605 LAKES',A,110,al=a)
    if t>12.3:x,y,_=d['Northwest Territories'];a=ease((t-12.3)/.3);put(im,max(190,x*W),y*H+105,'N.W.T.',A,68,al=a);put(im,max(190,x*W),y*H+172,'161,312',O,58,al=a)
    a=ease((t-12.9)/.3)
    if t>12.9:put(im,500,1400,'Best lake you\u2019ve ever swum in?',O,54,al=a)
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
