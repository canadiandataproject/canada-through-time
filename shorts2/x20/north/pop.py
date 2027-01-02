import sqlite3,numpy as np,h3.api.numpy_int as hn,h3
r=sqlite3.connect('k6.gpkg').execute('select h3,population from population').fetchall()
ids=[x[0] for x in r];P=np.array([x[1] for x in r],float);LL=np.array([h3.cell_to_latlng(i) for i in ids])
np.savez('pop.npz',ll=LL,p=P);la=LL[:,0];T=P.sum();print('total',T,len(P))
for n,l in dict(Edmonton=53.546,Calgary=51.05,Vancouver=49.28,Winnipeg=49.895,Toronto=43.65,Saskatoon=52.13).items():
  print(n,'north',round(P[la>l].sum()/1e6,1),'M %.2f%%'%(100*P[la>l].sum()/T),'| band +-1: %.1fM'%(P[abs(la-l)<1].sum()/1e6))
n=la>53.546;print('north in N.America lon<-50',P[n&(LL[:,1]<-50)&(LL[:,1]>-170)].sum()/1e6)
