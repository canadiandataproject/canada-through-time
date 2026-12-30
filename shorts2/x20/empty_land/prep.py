import numpy as np,cv2
from scipy import ndimage as nd
z=np.load('ll.npz');H,W=4500,9000;land,keep,C,A=z['land'],z['keep'],z['C'],z['A'];coslat=np.cos(np.radians(90-(np.arange(H)+.5)*.04)).clip(.05)
# distance (km, roughly) to the nearest kept cell: sinking runs from the emptiest interior toward where people live
d=nd.distance_transform_edt(~keep[::3,::3]).astype('f4')*.12*111;d=cv2.resize(d,(W,H))*np.sqrt(coslat)[:,None].astype('f4')
rng=np.random.default_rng(4);n=sum(cv2.resize(cv2.GaussianBlur(rng.standard_normal((H//s,W//s)).astype('f4'),(0,0),1.6),(W,H),interpolation=cv2.INTER_CUBIC)*g for s,g in((60,1.),(20,.7),(6,.5)));n/=n.std()
o=np.log1p(d/18)/np.log1p(1600/18)+.055*n;o=1-np.clip(o,0,1);o=.03+.94*o   # 0 = goes first
o=np.where(keep,9,o).astype('f4');np.save('order.npy',o)
bm=cv2.resize(cv2.imread('bm.jpg'),(W,H),interpolation=cv2.INTER_CUBIC).astype('f4')/255
cv2.imwrite('bm9.png',(bm*255).clip(0,255).astype('u1'))
