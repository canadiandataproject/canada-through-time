"""Wider search for X23: ~1,000 starting layouts (first piece at spread-out spots, then greedy). Writes packed_up.json."""
import sys
src=open('/home/claude/canada-through-time/shorts2/x20/germany_pack.py').read().split("best = []")[0]
exec(src)
import json
best=[]
ok0=np.argwhere(cv2.matchTemplate(base,m,cv2.TM_CCORR)<0.5)
print('first spots',len(ok0))
for (y,x) in ok0[::max(1,len(ok0)//300)]:
    bl=base.copy(); bl[y:y+h,x:x+w]=np.maximum(bl[y:y+h,x:x+w],m)
    for wy,wx in ((0,0),(0.5,-0.5),(-0.5,0.5)):
        o=run(wy,wx,bl.copy(),[(x,y)])
        if len(o)>len(best): best=o; print(len(best),flush=True)
print('BEST',len(best))
pos=[(x0+x*R-(gx0-R),y0+(H-y-h)*R-(gy0-R)) for x,y in best]
cs=[dict(name=f'Germany {i+1}',area=T.area,geom=mapping(stf(T,lambda c,dx=dx,dy=dy:c+[dx,dy]))) for i,(dx,dy) in enumerate(pos)]
json.dump(dict(canada=mapping(can),germany=mapping(T),pieces=cs,ratio=can.area/T.area,can_area=can.area,de_area=T.area,layouts_tried=len(ok0[::max(1,len(ok0)//300)])*3+81),open('packed_up.json','w'))
