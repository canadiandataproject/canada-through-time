"""Original drum-led track, synthesized and seeded. Steady; hits only when something lands."""
import numpy as np,sys;from scipy.io import wavfile;from scipy.signal import butter,lfilter
SR=48000;D=19.0;n=int(SR*D);rng=np.random.default_rng(21);x=np.zeros((n,2));B=60/104
def add(t,s,g=1,p=.5):
    i=int(t*SR)
    if i>=n:return
    s=s[:n-i];x[i:i+len(s),0]+=s*g*(1-p)*2;x[i:i+len(s),1]+=s*g*p*2
T=lambda d:np.arange(int(d*SR))/SR;m=lambda k:440*2**((k-69)/12)
t=T(.6);bb,aa=butter(2,900/(SR/2));taiko=np.sin(2*np.pi*(62*t+2.2*(1-np.exp(-26*t))))*np.exp(-t*7.5)+.35*lfilter(bb,aa,rng.standard_normal(len(t)))*np.exp(-t*38)
t=T(.22);tom=np.sin(2*np.pi*(120*t+1.4*(1-np.exp(-35*t))))*np.exp(-t*17)
t=T(.05);bh,ah=butter(2,6500/(SR/2),'high');tick=lfilter(bh,ah,rng.standard_normal(len(t)))*np.exp(-t*90)
t=T(1.6);boom=np.sin(2*np.pi*(41*t+3*(1-np.exp(-18*t))))*np.exp(-t*3.0)
root=[38,38,34,36];k=0
while k*B<D:
    t0=k*B;r=root[(k//4)%4]
    add(t0,taiko,.62 if k%4 in(0,2) else .30)
    for h,g in((.5,.16),(.75,.24)):add(t0+h*B,tom,g,.35 if h==.5 else .65)
    for h in(0,.25,.5,.75):add(t0+h*B,tick,.045,.6)
    for h in(0,.5):
        t=T(.34);f=m(r);add(t0+h*B,(np.sin(2*np.pi*f*t)+.45*np.sin(4*np.pi*f*t)+.2*np.sin(6*np.pi*f*t))*np.exp(-t*5.5)*np.minimum(1,t/.005),.22)
    for j,iv in enumerate((12,19,24,27,24,19)):
        t=T(.4);f=m(r+iv);add(t0+j*B/6,(np.sin(2*np.pi*f*t)+.4*np.sin(4*np.pi*f*t)*np.exp(-t*9))*np.exp(-t*8)*np.minimum(1,t/.003),.05,.25+.1*j)
    k+=1
for a,g in((.85,.8),(9.0,.55),(11.0,.7)):add(a,boom,g)
for i in range(9):add(4.35+.33*i,tom,.6,.2+.075*i);add(4.35+.33*i,taiko,.35)
add(7.45,boom,.8);add(7.45,taiko,.8)
for j in range(8):add(12.15+.46*j,taiko,.5)
x=np.tanh(x*.95);x/=abs(x).max()/.8;x[-int(.05*SR):]*=np.linspace(1,0,int(.05*SR))[:,None];wavfile.write('snd.wav',SR,(x*32767).astype(np.int16))
