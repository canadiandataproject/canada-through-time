import requests,numpy as np,cv2
r=requests.get('https://gibs.earthdata.nasa.gov/wms/epsg4326/best/wms.cgi',params=dict(SERVICE='WMS',REQUEST='GetMap',VERSION='1.1.1',LAYERS='BlueMarble_ShadedRelief_Bathymetry',STYLES='',SRS='EPSG:4326',BBOX='-180,0,0,90',WIDTH=6000,HEIGHT=3000,FORMAT='image/jpeg'),timeout=120);print(r.status_code,r.headers.get('content-type'),len(r.content));open('earth.jpg','wb').write(r.content)
import math
z=11;lat,lon=27.988,86.925;n=2**z;x=(lon+180)/360*n;y=(1-math.asinh(math.tan(math.radians(lat)))/math.pi)/2*n
rows=[]
for j in range(int(y)-2,int(y)+3):
    rw=[]
    for i in range(int(x)-2,int(x)+3):
        q=requests.get(f'https://s3.amazonaws.com/elevation-tiles-prod/terrarium/{z}/{i}/{j}.png',timeout=60);a=cv2.imdecode(np.frombuffer(q.content,np.uint8),1).astype(float);rw.append(a[...,2]*256+a[...,1]+a[...,0]/256-32768)
    rows.append(np.hstack(rw))
e=np.vstack(rows);np.save('ev.npy',e);print(e.shape,e.max(),np.unravel_index(e.argmax(),e.shape),40075*math.cos(math.radians(lat))/n/256,'km/px')
