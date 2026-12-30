"""Original steady beat, synthesized, seeded. No swells or whooshes."""
import numpy as np; from scipy.io import wavfile; from scipy.signal import butter,lfilter
SR=48000;D=16.8;n=int(SR*D);rng=np.random.default_rng(12);x=np.zeros((n,2));B=60/116
def add(t,s,g=1,p=.5):
    i=int(t*SR); s=s[:max(0,n-i)]; x[i:i+len(s),0]+=s*g*(1-p)*2; x[i:i+len(s),1]+=s*g*p*2
T=lambda d:np.arange(int(d*SR))/SR
t=T(.28);kick=np.sin(2*np.pi*(48*t+ (110/30)*(1-np.exp(-30*t))))*np.exp(-t*13)
b,a=butter(2,7000/(SR/2),'high');t=T(.06);hat=lfilter(b,a,rng.standard_normal(len(t)))*np.exp(-t*70)
b2,a2=butter(2,[900/(SR/2),5000/(SR/2)],'band');t=T(.16);clap=lfilter(b2,a2,rng.standard_normal(len(t)))*np.exp(-t*28)
m=lambda k:440*2**((k-69)/12)
ch=[(45,(57,60,64,67)),(41,(57,60,65,69)),(48,(55,60,64,67)),(43,(55,59,62,67))]
k=0
while k*B<D:
    t0=k*B; r,c=ch[(k//4)%4]; add(t0,kick,.55); add(t0+B/2,hat,.12,.6); add(t0,hat,.05,.4)
    if k%2: add(t0,clap,.22)
    for h,off in enumerate((0,.75)):
        t=T(.24); f=m(r-0); add(t0+off*B,(np.sin(2*np.pi*f*t)+.35*np.sin(4*np.pi*f*t))*np.exp(-t*6)*np.minimum(1,t/.004),.26)
    for j in range(4):
        t=T(.35); f=m(c[(k*3+j)%4]+12); add(t0+j*B/4,(np.sin(2*np.pi*f*t)+.3*np.sin(6*np.pi*f*t)/2)*np.exp(-t*11)*np.minimum(1,t/.003),.085,.3+.4*(j%2))
    k+=1
i0,i1=int(9.45*SR),int(9.95*SR);env=np.ones(n);env[i0:i1]=0;r=int(.03*SR);env[i0-r:i0]=np.linspace(1,0,r);x*=env[:,None]
t=T(1.1);boom=np.sin(2*np.pi*(44*t+2.6*(1-np.exp(-20*t))))*np.exp(-t*4)
for a,g in((2.8,.4),(4.95,.4),(7.35,.45),(9.95,.8),(12.65,.6),(13.6,.6)):add(a,boom,g)
x=np.tanh(x*1.1); x/=abs(x).max()/.8; x[-int(.02*SR):]*=np.linspace(1,0,int(.02*SR))[:,None]
wavfile.write('beat.wav',SR,(x*32767).astype(np.int16))
