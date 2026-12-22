from commons import *
import os,re,io
from PIL import Image
Image.MAX_IMAGE_PIXELS=None
c=json.load(open('cat.json')); c.update({'C:'+k:v for k,v in json.load(open('cand.json')).items()})
P={'cal23':('Skylines of Calgary',19),'edmnight':('Skylines of Edmonton',10),'fc78':('Fort Calgary',24),'fe70':('Fort Edmonton',3),'kane':('Fort Edmonton',9),'cal89':('1889 in Calgary',0),'bar89':('1889 in Calgary',1),
'leg06':('1906 in Edmonton',0),'legfort':('1914 in Edmonton',0),'av8':('1908 in Calgary',1),'jas10':('1910 in Edmonton',4),'hlbtrain':('High Level Bridge (Edmonton)',5),'hlb09':('High Level Bridge (Edmonton)',32),'hlb26':('High Level Bridge (Edmonton)',39),'stam12':('Calgary Stampede',8),'cityhall':('1910 in Calgary',3),
'led1':('S:Leduc oil well',2),'led2':('S:Leduc oil well',1),'jello':('1951 in Edmonton',2),'jas62':('1962 in Edmonton',1),'jas62b':('1962 in Edmonton',0),'cn71':('1971 in Edmonton',1),'petro':('1955 in Calgary',2),
'tow70':('1970 in Calgary',2),'tow70b':('1970 in Calgary',1),'cal78':('Skylines of Calgary',1),'view78':('1978 in Calgary',0),'lrt78':('1978 in Edmonton',0),'lrt78b':('1978 in Edmonton',1),'wem':('West Edmonton Mall',33),'wem2':('West Edmonton Mall',34),
'saddle':('Skylines of Calgary',27),'cop':('Canada Olympic Park',9),'jasnow':('Jx',0),'legnow':('Alberta Legislature Building',39),'mutt':('Muttart Conservatory',19),'stan':('Stantec Tower',4),'edmdusk':('Stantec Tower',0),'rogers':('Rogers Place',42),
'aer21':('Skylines of Calgary',5),'peace':('Peace Bridge (Calgary)',0),'peace2':('Peace Bridge (Calgary)',1),'lib':('Central Library (Calgary)',12),'edmval':('Skylines of Edmonton',17),'nose':('C:nose',5),'princes':('Skylines of Calgary',42),'stamnow':('Calgary Stampede',4),'daw':('Skylines of Edmonton',8),'c89b':('1910 in Calgary',0)}
c['Jx']=[json.load(open('cand.json'))['jasper'][5]]
os.makedirs('img',exist_ok=True); M={}
for k,(cat,i) in P.items():
    x=c[cat][i]; M[k]=x; p=f'img/{k}.jpg'
    if os.path.exists(p): continue
    sz=next((z for z in (1920,1280,960,500) if x['w']>z),500); u=re.sub(r'/\d+px-',f'/{sz}px-',x['thumb'])
    for a in range(5):
        try: Image.open(io.BytesIO(get(u))).convert('RGB').save(p,quality=94); break
        except Exception as e: err=e; time.sleep(8)
    else: print('FAIL',k,err)
    print(k,'ok' if os.path.exists(p) else '',flush=True); time.sleep(4)
json.dump(M,open('meta.json','w'),indent=1)
for k,x in M.items(): print(k,Image.open(f'img/{k}.jpg').size if os.path.exists(f'img/{k}.jpg') else None,x['lic'],'|',x['by'][:40],'|',x['date'][:22])
