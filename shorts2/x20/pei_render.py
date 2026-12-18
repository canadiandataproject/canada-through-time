import json, math, subprocess, sys, numpy as np, cairocffi as cairo
from shapely.geometry import shape
from shapely import transform as stf
W,H,FPS,DUR=1080,1920,30,14.0
D=json.load(open('packed.json')); ab=shape(D['alberta']); pe=shape(D['pei']); pos=D['pos']
N=len(pos); RATIO=round(D['ab_area']/D['pei_area'])
x0,y0,x1,y1=ab.bounds; S=1230/(y1-y0); MX=(W-(x1-x0)*S)/2-40; MY=380
def px(x,y): return MX+(x-x0)*S, MY+(y1-y)*S
def path(cr,g,dx=0,dy=0):
    for q in (g.geoms if g.geom_type=='MultiPolygon' else [g]):
        for ring in [q.exterior,*q.interiors]:
            pts=np.array(ring.coords); cr.move_to(*px(pts[0,0]+dx,pts[0,1]+dy))
            for p in pts[1:]: cr.line_to(*px(p[0]+dx,p[1]+dy))
            cr.close_path()
pc=pe.centroid.coords[0]
u=np.linspace(0,1,N); times=-0.2+8.85*(1-(1-u)**1.6)
def ease(x): x=min(max(x,0),1); return 1-(1-x)**3
def back(x):
    x=min(max(x,0),1); s=1.7; x-=1; return x*x*((s+1)*x+s)+1
bg=cairo.ImageSurface(cairo.FORMAT_RGB24,W,H); cr=cairo.Context(bg)
g=cairo.LinearGradient(0,0,0,H); g.add_color_stop_rgb(0,0.36,0.62,0.85); g.add_color_stop_rgb(1,0.15,0.36,0.60); cr.set_source(g); cr.paint()
path(cr,ab); cr.set_source_rgb(0.55,0.74,0.45); cr.fill_preserve(); cr.set_source_rgb(1,1,1); cr.set_line_width(4); cr.stroke()
def text(cr,s,x,y,size,font='Anton',rgb=(1,1,1),bold=False,alpha=1,sh=0.45):
    cr.select_font_face(font,cairo.FONT_SLANT_NORMAL,cairo.FONT_WEIGHT_BOLD if bold else cairo.FONT_WEIGHT_NORMAL); cr.set_font_size(size)
    e=cr.text_extents(s); cr.move_to(x-e[4]/2,y); cr.text_path(s)
    cr.set_source_rgba(0.05,0.12,0.22,sh*alpha); cr.set_line_width(size*0.09); cr.stroke_preserve()
    cr.set_source_rgba(*rgb,alpha); cr.fill()
RED=(0.80,0.10,0.15); YEL=(1.0,0.86,0.2)
def frame(tt):
    s=cairo.ImageSurface(cairo.FORMAT_RGB24,W,H); cr=cairo.Context(s); cr.set_source_surface(bg,0,0); cr.paint()
    cnt=0
    for (dx,dy),t0 in zip(pos,times):
        k=(tt-t0)/0.3
        if k<=0: continue
        cnt+=1; sc=1+0.8*(1-back(k)); a=ease(k*1.8)
        cx,cy=px(pc[0]+dx,pc[1]+dy); cr.save(); cr.translate(cx,cy); cr.scale(sc,sc); cr.translate(-cx,-cy)
        path(cr,pe,dx,dy); cr.set_source_rgba(*RED,a); cr.fill_preserve(); cr.set_source_rgba(1,1,1,a*0.9); cr.set_line_width(1.6/sc); cr.stroke(); cr.restore()
    text(cr,'HOW MANY P.E.I.s',W/2,170,118)
    text(cr,'FIT IN ALBERTA?',W/2,300,118,rgb=YEL)
    # counter at right, in the empty side
    cxr=W-170
    if tt<9.4:
        text(cr,str(cnt),cxr,760,190,rgb=YEL); text(cr,'P.E.I.s',cxr,840,56)
    else:
        k=ease((tt-9.4)/0.4); text(cr,str(cnt),cxr,760,190,rgb=YEL,alpha=1); text(cr,'P.E.I.s',cxr,840,56)
    yb=1740
    k1=ease((tt-9.6)/0.5); k2=ease((tt-11.0)/0.5)
    if k1>0: text(cr,f'Math says {RATIO}.',W/2,yb,74,alpha=k1)
    if k2>0: text(cr,f'The shape says {N}.',W/2,yb+90,74,rgb=YEL,alpha=k2)
    cr.select_font_face('Overpass',0,0)
    text(cr,'True size, no rotating, main island only. Natural Earth 1:10m, equal-area.',W/2,H-36,24,font='Overpass',rgb=(0.92,0.95,1),sh=0.3)
    return s
if __name__=='__main__':
    if len(sys.argv)>1:
        for v in sys.argv[1:]: frame(float(v)).write_to_png(f'still_{v}.png')
        sys.exit()
    p=subprocess.Popen(['ffmpeg','-v','error','-y','-f','rawvideo','-pix_fmt','bgra','-s',f'{W}x{H}','-r',str(FPS),'-i','-','-c:v','libx264','-preset','veryfast','-crf','18','-pix_fmt','yuv420p','video.mp4'],stdin=subprocess.PIPE)
    for i in range(int(DUR*FPS)):
        s=frame(i/FPS); s.flush(); p.stdin.write(bytes(s.get_data()))
    p.stdin.close(); p.wait()
