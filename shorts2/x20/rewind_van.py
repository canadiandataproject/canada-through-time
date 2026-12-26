"""TikTok cut: Vancouver now -> rewind to 1975 -> forward. Full-bleed, cream + orange. Data: web/data/sprawl (JRC GHS-BUILT-S)."""
import json, math, subprocess, sys
from multiprocessing import Pool
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from scipy.ndimage import distance_transform_edt
W,H,FPS,DUR=1080,1920,30,19.0
A="/root/.fonts/Anton-Regular.ttf"
def an(s): return ImageFont.truetype(A,s)
def fu(s,w=700):
    f=ImageFont.truetype("FunnelSans.ttf",s); f.set_variation_by_axes([w]); return f
meta=json.load(open("s.json")); c=next(x for x in meta["cities"] if x["slug"]=="vancouver"); Ep=meta["epochs"]
ep=np.array(Image.open("vancouver.png")); assert [int((ep==k).sum()) for k in range(1,7)]==c["new_cells"]
K=c["km2"]; assert (round(K[0]),round(K[-1]))==(165,252) and round(100*(K[-1]/K[0]-1))==53
ap=np.full(ep.shape,np.inf,np.float32); ap[ep==1]=1975
for k in range(2,7):
    n=ep==k; d=distance_transform_edt(~((ep>=1)&(ep<k))); o=d[n].argsort().argsort()/max(1,n.sum()-1)
    ap[n]=Ep[k-2]+(Ep[k-1]-Ep[k-2])*(.04+.96*o)
INK=(27,26,24); CREAM=(250,245,234); ORG=(226,76,28)
COL=np.array([INK,INK,(240,150,40),(238,124,34),(232,98,30),ORG,(214,48,24)],np.float32)
rel=np.array(Image.open("vancouver_relief.png").convert("L").resize((1680,1680),Image.LANCZOS),np.float32)/255
wat=np.array(Image.open("vancouver_water.png").convert("L").resize((1680,1680)))>100
land=np.array((243,236,221),np.float32)*(.80+.24*rel[...,None]); land[wat]=(120,178,210); land=np.clip(land,0,255)
up=lambda a:np.kron(a,np.ones((2,2),a.dtype))
EP2,AP2=up(ep),up(ap)
def yr(t):
    if t<1.3: return 2020.
    if t<3.9: x=(t-1.3)/2.6; return 2020-45*(x*x*(3-2*x))
    if t<5.2: return 1975.
    if t<12.6: return 1975+45*(t-5.2)/7.4
    return 2020.
def ease(x): x=min(1,max(0,x)); return x*x*(3-2*x)
def zoom(t):   # px per km; always moving
    if t<5.2: return 22+3.5*ease(t/5.2)
    return 25.5-3.5*ease((t-5.2)/(DUR-5.2))
LAB=[("Downtown",49.2827,-123.1207),("Richmond",49.1666,-123.1336),("Surrey",49.1913,-122.8490),("Coquitlam",49.2838,-122.7932),("White Rock",49.0253,-122.8026)]
def text(d,xy,s,f,fill,anchor="mm",sw=0,sf=CREAM): d.text(xy,s,font=f,fill=fill,anchor=anchor,stroke_width=sw,stroke_fill=sf)
CY=1010
def frame(i):
    t=i/FPS; y=yr(t); on=AP2<=y+1e-4
    im=land.copy(); im[on]=COL[EP2[on]]
    im=Image.fromarray(im.astype(np.uint8)); z=zoom(t); s=z/20.   # source 20 px/km
    im=im.resize((3360,3360),Image.NEAREST); s/=2
    x0=1680-W/2/s; y0=1680-CY/s
    im=im.transform((W,H),Image.AFFINE,(1/s,0,x0,0,1/s,y0),Image.BICUBIC,fillcolor=(236,229,213))
    d=ImageDraw.Draw(im,"RGBA")
    d.rectangle([0,0,W,470],fill=(*CREAM,255)); 
    for j in range(60): d.line([0,470+j,W,470+j],fill=(*CREAM,int(255*(1-j/60))))
    # labels once the map is settled
    if t>5.6:
        for n,la,lo in LAB:
            x=W/2+(lo+122.95)*math.cos(math.radians(49.22))*111.32*z; yy=CY-(la-49.22)*111.2*z
            x=min(max(x,150),W-150)
            f=fu(36,800); w=d.textlength(n,font=f)/2+14
            d.rounded_rectangle([x-w,yy-25,x+w,yy+25],12,fill=(*CREAM,225)); text(d,(x,yy),n,f,INK)
    Y=str(int(y+1e-3))
    if t<1.3: text(d,(W/2,235),"VANCOUVER, 2020",an(130),INK); text(d,(W/2,390),"Now watch it shrink",fu(70),ORG)
    elif t<3.9: text(d,(W/2,235),Y,an(210),ORG); text(d,(W/2,390),"Orange = built since 1975",fu(62),ORG)
    elif t<5.2: text(d,(W/2,235),"1975",an(210),INK); text(d,(W/2,390),"This was all of it",fu(70),INK)
    elif t<12.6: text(d,(W/2,235),Y,an(210),ORG if y>=1976 else INK); text(d,(W/2,390),"Orange = built since 1975",fu(62),ORG)
    elif t<15.4: text(d,(W/2,235),"165 → 252 km²",an(140),ORG); text(d,(W/2,390),"Land under buildings, Metro Vancouver: +53%",fu(46),INK)
    else: text(d,(W/2,235),"BLACK OR ORANGE?",an(132),INK); text(d,(W/2,390),"Where’s your home?",fu(74),ORG)
    text(d,(W/2,458),"EU JRC satellite data, 1975–2020. Order between snapshots is illustrative.",fu(25,600),(95,90,82))
    return np.asarray(im.convert("RGB")).tobytes()
if __name__=="__main__":
    if sys.argv[1]=="stills":
        ims=[Image.frombytes("RGB",(W,H),frame(int(t*FPS))).resize((360,640)) for t in (0,1,2.4,4.5,7,10,14,17)]
        o=Image.new("RGB",(1440,1280)); [o.paste(m,((i%4)*360,(i//4)*640)) for i,m in enumerate(ims)]; o.save("stills.png")
    else:
        p=subprocess.Popen(["ffmpeg","-y","-v","error","-f","rawvideo","-pix_fmt","rgb24","-s",f"{W}x{H}","-r",str(FPS),"-i","-","-c:v","libx264","-crf","17","-preset","medium","-pix_fmt","yuv420p","raw.mp4"],stdin=subprocess.PIPE)
        with Pool() as po:
            for b in po.imap(frame,range(int(DUR*FPS)),chunksize=4): p.stdin.write(b)
        p.stdin.close(); p.wait()
