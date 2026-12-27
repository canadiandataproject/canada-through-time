import struct,requests,numpy as np,cv2
from concurrent.futures import ThreadPoolExecutor as P
U='https://asc-pds-services.s3.us-west-2.amazonaws.com/mosaic/Mars_MGS_MOLA_DEM_mosaic_global_463m.tif'
S=requests.Session()
def rng(a,n): 
    r=S.get(U,headers={'Range':f'bytes={a}-{a+n-1}'},timeout=120); assert r.status_code==206; return r.content
h=rng(0,4096); print(h[:4]); off=struct.unpack('<I',h[4:8])[0]; d=rng(off,4096); n=struct.unpack('<H',d[:2])[0]; T={}
for i in range(n): t,ty,c=struct.unpack('<HHI',d[2+12*i:10+12*i]); T[t]=(ty,c,struct.unpack('<I',d[10+12*i:14+12*i])[0]); 
print(T); W,H=T[256][2],T[257][2]
rps=T.get(278,(0,0,1))[2]; ns=T[273][1]; so=struct.unpack('<%dI'%ns,rng(T[273][2],4*ns)); PD=W/360; print(W,H,rps,PD)
def grab(lo0,lo1,la0,la1,st):
    c0=int((lo0+180)*PD);c1=int((lo1+180)*PD); rows=range(int((90-la1)*PD),int((90-la0)*PD),st)
    f=lambda r:np.frombuffer(rng(so[r//rps]+(r%rps)*W*2+c0*2,(c1-c0)*2),'<i2')[::st]
    with P(24) as p: return np.array(list(p.map(f,rows)))
vm=grab(-112,-25,-20,5,4); np.save('vm.npy',vm); ol=grab(-146,-122,8,30,4); np.save('ol.npy',ol); print(vm.shape,vm.min(),vm.max(),ol.shape,ol.min(),ol.max())
def tiles(z,lo0,lo1,la0,la1,name):
    d=180/2**z; cs=range(int((lo0+180)//d),int((lo1+180)//d)+1); rs=range(int((90-la1)//d),int((90-la0)//d)+1)
    def g(rc): return cv2.imdecode(np.frombuffer(S.get(f'https://trek.nasa.gov/tiles/Mars/EQ/Mars_Viking_MDIM21_ClrMosaic_global_232m/1.0.0/default/default028mm/{z}/{rc[0]}/{rc[1]}.jpg',timeout=60).content,np.uint8),1)
    k=[(r,c) for r in rs for c in cs]
    with P(12) as p: im=list(p.map(g,k))
    m=np.vstack([np.hstack(im[i*len(cs):(i+1)*len(cs)]) for i in range(len(rs))]); q=256/d
    x0=int((lo0+180-cs[0]*d)*q);y0=int((90-rs[0]*d-la1)*q); m=m[y0:y0+int((la1-la0)*q),x0:x0+int((lo1-lo0)*q)]; cv2.imwrite(name,m); print(name,m.shape,q)
tiles(6,-112,-25,-20,5,'vmc.png'); tiles(5,-146,-122,8,30,'olc.png')
