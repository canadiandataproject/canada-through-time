
import numpy as np,cv2
Z=np.load('mid.npz');lat_,rel_,cov_,lo=Z['lat'],Z['rel'],Z['cov'],Z['lo'];N=8192
c4=cv2.resize(np.cos(np.radians(lo)).astype(np.float32)*1000,(N,N)).astype(np.float32);s4=cv2.resize(np.sin(np.radians(lo)).astype(np.float32)*1000,(N,N)).astype(np.float32)
lon_=np.degrees(np.arctan2(s4,c4)).astype(np.float32);del c4,s4
e=cv2.imread('earth12.jpg')
O={k:np.zeros((N,N,3),np.uint8) for k in('land2','red2')};SEA=np.zeros((N//2,N//2,3),np.uint8)
B=1024;P=16
for y in range(0,N,B):
    a,b=max(0,y-P),min(N,y+B+P);lat,rel,cov,lon=[v[a:b].astype(np.float32) for v in(lat_,rel_,cov_,lon_)]
    sat=cv2.remap(e,((lon+180)/360*12000-.5),np.clip((90-lat)/90*3000-.5,0,2999),cv2.INTER_CUBIC,borderMode=cv2.BORDER_REPLICATE).astype(np.float32)/255
    south=np.clip((1-lat)/2,0,1)[...,None];sh=np.clip(.55+1.25*(rel-.60)+.35,.3,1.4)[...,None]
    gm=sat.mean(2,keepdims=True);land=np.clip(gm+(sat-gm)*1.45,0,1)**.78*1.1*sh;land=land*(1-south)+np.array([.10,.24,.16],np.float32)*sh*south
    lum=np.clip(cv2.GaussianBlur(land.mean(2),(0,0),1.2),0,1)[...,None]
    red=np.array([.10,.045,.76],np.float32)*(.40+.95*lum)*sh**.8;w=np.clip((lum-.70)*1.2,0,.22);red=red*(1-w)+np.array([.80,.78,.95])*w
    c3=cov[...,None];LK=np.array([1.0,.55,.06],np.float32)
    for k,im in(('land2',land),('red2',red)):O[k][y:y+B]=(np.clip(im*(1-c3)+LK*c3,0,1)*255)[y-a:y-a+B]
    q=sat*np.array([.62,.50,.35])*(.75+.5*np.clip(rel,0,1)[...,None])*(1-south)+np.array([.12,.045,.012])*south
    SEA[y//2:(y+B)//2]=cv2.resize((np.clip(q[y-a:y-a+B],0,1)*255).astype(np.uint8),(N//2,B//2),interpolation=cv2.INTER_AREA)
for k in O:cv2.imwrite(k+'.png',O[k],[1,2])
cv2.imwrite('cov.png',cv2.resize((cov_.astype(np.float32)*255).astype(np.uint8),(N//2,N//2),interpolation=cv2.INTER_AREA));cv2.imwrite('sea2.png',SEA)
