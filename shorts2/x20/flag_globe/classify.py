import json,subprocess,os,numpy as np,cv2,colorsys
F='/home/claude/npm/flag-icons/package/flags/4x3/'
wc={c['cca2'].lower():c for c in json.load(open('/home/claude/npm/world-countries/package/countries.json'))}
isos=sorted([k for k,c in wc.items() if c.get('unMember')]+[k for k in('va','ps') if not wc[k].get('unMember')])
print(len(isos), 'ca' in isos)
os.makedirs('png',exist_ok=True); out={}
for i in isos:
    p=f'png/{i}.png'
    if not os.path.exists(p): subprocess.run(['rsvg-convert','-w','640','-h','480','-o',p,F+i+'.svg'],check=True)
    im=cv2.imread(p)[...,:3]; h=cv2.cvtColor(im,cv2.COLOR_BGR2HSV); H,S,V=[h[...,k].astype(int) for k in range(3)]; n=H.size
    c=(S>90)&(V>60); f=lambda m:round(100*m.sum()/n,2)
    out[i]=dict(name=wc[i]['name']['common'],green=f(c&(H>=38)&(H<=88)),yellow=f(c&(H>=17)&(H<38)&(V>120)),orange=f(c&(H>=8)&(H<17)),blue=f(c&(H>88)&(H<=135)),black=f(V<45),red=f(c&((H<8)|(H>165))))
json.dump(out,open('cls.json','w'),indent=0)
T=.03
for col in('green','yellow','orange','blue','black'):
    a=sorted([(v[col],v['name']) for v in out.values() if v[col]>0]); print(col,len([x for x in a if x[0]>T]),'| small:',[x for x in a if x[0]<2.5])
