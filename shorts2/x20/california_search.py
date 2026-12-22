exec(open('california_pack.py').read().split("best=None")[0])
def greedy(bl,out):
    while True:
        ok=cv2.matchTemplate(bl,m,cv2.TM_CCORR)<0.5
        if not ok.any(): return out
        touch=cv2.matchTemplate(bl,ring,cv2.TM_CCORR)/ring.sum()
        y,x=np.unravel_index(np.argmax(np.where(ok,touch,-9)),ok.shape)
        bl=bl.copy(); bl[y:y+h,x:x+w]=np.maximum(bl[y:y+h,x:x+w],m); out=out+[(x,y)]
best=[]
ok0=np.argwhere(cv2.matchTemplate(base,m,cv2.TM_CCORR)<0.5)
print('feasible first spots',len(ok0))
for (y,x) in ok0[::max(1,len(ok0)//400)]:
    bl=base.copy(); bl[y:y+h,x:x+w]=np.maximum(bl[y:y+h,x:x+w],m)
    ok1=np.argwhere(cv2.matchTemplate(bl,m,cv2.TM_CCORR)<0.5)
    for (y2,x2) in ok1[::max(1,len(ok1)//25)]:
        b2=bl.copy(); b2[y2:y2+h,x2:x2+w]=np.maximum(b2[y2:y2+h,x2:x2+w],m)
        o=greedy(b2,[(x,y),(x2,y2)])
        if len(o)>len(best): best=o; print(len(best),flush=True)
print('BEST',len(best))
pos=[(x0+x*R-(gx0-R),y0+(H-y-h)*R-(gy0-R)) for x,y in best]
cs=[dict(name=f'Texas {i+1}',iso='tx',area=T.area,full=T.area,angle=0,geom=mapping(stf(T,lambda c,dx=dx,dy=dy:c+[dx,dy]))) for i,(dx,dy) in enumerate(pos)]
json.dump(dict(canada=mapping(can),countries=cs,ratio=can.area/T.area),open('packed_up.json','w'))
