"""TikTok: Edmonton vs Calgary, who spread more since 1975. Same 56 km square, 100 m cells (JRC GHS-BUILT-S via web/data/sprawl)."""
import json, subprocess, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from scipy.ndimage import distance_transform_edt
W,H,FPS,DUR=1080,1920,30,18.0
AN="/root/.fonts/Anton-Regular.ttf"; OV="/root/.fonts/Overpass[wght].ttf"
_anc={}
def an(s):
    if s not in _anc: _anc[s]=ImageFont.truetype(AN,s)
    return _anc[s]
_ovc={}
def ov(s):
    if s not in _ovc:
        f=ImageFont.truetype(OV,s); f.set_variation_by_axes([750]); _ovc[s]=f
    return _ovc[s]
meta=json.load(open("s.json")); Ep=meta["epochs"]
INK=(27,26,24); CREAM=(250,245,234); ORG=(226,76,28)
COL=np.array([INK,INK,(240,150,40),(238,124,34),(232,98,30),ORG,(214,48,24)],np.float32)
PW,PH=320,260   # cells shown per panel (32 x 26 km), drawn at 3 px per cell
def load(slug,n):
    ep=np.array(Image.open(slug+".png")); o=(n-320)//2; ep=ep[o:o+320,o:o+320]
    ap=np.full(ep.shape,np.inf,np.float32); ap[ep==1]=1975
    for k in range(2,7):
        m=ep==k; d=distance_transform_edt(~((ep>=1)&(ep<k))); r=d[m].argsort().argsort()/max(1,m.sum()-1)
        ap[m]=Ep[k-2]+(Ep[k-1]-Ep[k-2])*(.04+.96*r)
    rel=np.array(Image.open(slug+"_relief.png").convert("L").resize((n,n),Image.LANCZOS),np.float32)[o:o+320,o:o+320]/255
    wat=np.array(Image.open(slug+"_water.png").convert("L").resize((n,n)))[o:o+320,o:o+320]>100
    land=np.array((243,236,221),np.float32)*(.80+.24*rel[...,None]); land[wat]=(120,178,210)
    cy,cx=160,160; sl=(slice(cy-PH//2,cy-PH//2+PH),slice(cx-PW//2,cx-PW//2+PW))
    full=[int(((ep>=1)&(ep<=k)).sum()) for k in range(1,7)]
    return dict(ep=ep,ap=ap,land=np.clip(land,0,255),sl=sl,full=full)
E_,C_=load("saskatoon",360),load("regina",320)
assert E_["full"][0]==4209 and E_["full"][-1]==8140 and C_["full"][0]==4527 and C_["full"][-1]==7692
def area(c,y):  # km² of built-up squares by year y, whole 56 km square
    return float((c["ap"]<=y).sum())/100
def panel(c,y):
    on=c["ap"]<=y+1e-4; im=c["land"].copy(); im[on]=COL[c["ep"][on]]
    im=im[c["sl"]]; im=np.kron(im,np.ones((3,3,1),np.float32)); out=np.full((2*PH if False else 3*PH,W,3),CREAM,np.float32); out[:,60:60+3*PW]=im; return out
def yr(t):
    if t<1.2: return 2020.
    if t<3.4: x=(t-1.2)/2.2; return 2020-45*(x*x*(3-2*x))
    if t<4.2: return 1975.
    if t<12.0: return 1975+45*(t-4.2)/7.8
    return 2020.
def ease(x): x=min(1,max(0,x)); return x*x*(3-2*x)
TOPS=(290,1080)
def tx(d,xy,s,f,fill,anchor="mm",sw=0,sf=CREAM): d.text(xy,s,font=f,fill=fill,anchor=anchor,stroke_width=sw,stroke_fill=sf)
def frame(i):
    t=i/FPS; y=yr(t)
    can=np.full((H,W,3),CREAM,np.float32)
    for c,top in zip((E_,C_),TOPS): can[top:top+3*PH]=panel(c,y)
    im=Image.fromarray(can.astype(np.uint8)); d=ImageDraw.Draw(im,"RGBA")
    # header
    tx(d,(W/2,118),"SASKATOON vs REGINA",an(108),INK)
    tx(d,(W/2,232),"Who spread more since 1975?",ov(58),ORG)
    ea,ca=area(E_,y),area(C_,y)
    for name,a,top in (("SASKATOON",ea,TOPS[0]),("REGINA",ca,TOPS[1])):
        d.rounded_rectangle([24,top+20,460,top+170],22,fill=(*CREAM,235))
        tx(d,(46,top+58),name,an(60),INK,"lm"); tx(d,(46,top+128),f"{a:.0f} km²",an(70),ORG if y>1975.5 else INK,"lm")
    # year pill between panels
    Y=str(int(y+1e-3)); cy=(TOPS[0]+3*PH+TOPS[1])//2
    d.rounded_rectangle([W/2-150,cy-62,W/2+150,cy+62],40,fill=(*INK,255)); tx(d,(W/2,cy),Y,an(96),CREAM)
    # captions over the bottom of the Calgary panel
    def cap(s,f,fill,yy,a=1):
        w=d.textlength(s,font=f)/2+26; d.rounded_rectangle([W/2-w,yy-44,W/2+w,yy+44],24,fill=(*CREAM,int(235*a))); tx(d,(W/2,yy),s,f,(*fill,int(255*a)))
    if t<1.2: cap("2020. Now rewind.",ov(54),INK,1730)
    elif t<4.2: cap("Black = built by 1975",ov(54),INK,1730)
    elif t<12.0: cap("Orange = built since",ov(54),ORG,1730)
    else:
        k1=ease((t-12.0)/0.4); k2=ease((t-13.6)/0.4); k3=ease((t-15.4)/0.4)
        de,dc=(E_["full"][-1]-E_["full"][0])/100,(C_["full"][-1]-C_["full"][0])/100
        cap(f"Saskatoon +{de:.0f} km²  ·  Regina +{dc:.0f} km²",ov(46),INK,1600,k1)
        if k2>0: cap("Regina was bigger in 1975.",ov(52),INK,1700,k2); cap("Saskatoon passed it by 2000.",ov(52),ORG,1790,k2)
        if k3>0:
            d.rounded_rectangle([60,640,W-60,800],30,fill=(*INK,int(240*k3))); tx(d,(W/2,720),"WHICH SIDE ARE YOU ON?",an(92),(*CREAM,int(255*k3)))
    tx(d,(W/2,H-40),"Built-up = 100 m squares at least 20% covered by buildings, same 32 km square",ov(22),(95,90,82),"ms"); tx(d,(W/2,H-12),"EU JRC GHS-BUILT-S satellite data, 1975-2020",ov(22),(95,90,82),"ms")
    return np.asarray(im.convert("RGB")).tobytes()
if __name__=="__main__":
    if len(sys.argv)>1 and sys.argv[1]=="stills":
        ims=[Image.frombytes("RGB",(W,H),frame(int(t*FPS))).resize((360,640)) for t in (0,2.4,4.0,8,12.5,14.2,16.5)]
        o=Image.new("RGB",(360*7,640)); [o.paste(m,(i*360,0)) for i,m in enumerate(ims)]; o.save("stills.jpg")
    else:
        p=subprocess.Popen(["ffmpeg","-y","-v","error","-f","rawvideo","-pix_fmt","rgb24","-s",f"{W}x{H}","-r",str(FPS),"-i","-","-c:v","libx264","-crf","18","-preset","veryfast","-pix_fmt","yuv420p","video.mp4"],stdin=subprocess.PIPE)
        for i in range(int(DUR*FPS)): p.stdin.write(frame(i))
        p.stdin.close(); p.wait()
