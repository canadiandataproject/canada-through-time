import json, io, math, subprocess, sys, numpy as np, cairocffi as cairo, cairosvg
from shapely.geometry import shape
from shapely import transform as stf
from pyproj import Transformer
W,H,FPS,DUR=1080,1920,30,16.0
P=json.load(open('/home/claude/x21/packed_up.json'))
can=shape(P['canada']); C=P['countries']
C.sort(key=lambda c:-c['area'])
NE=json.load(open('/home/claude/canada-through-time/data/raw/naturalearth/ne_50m_admin_0_countries.geojson'))
t=Transformer.from_crs(4326,"+proj=laea +lat_0=62 +lon_0=-96 +units=km",always_xy=True)
nb=[stf(shape(f['geometry']).segmentize(0.25),lambda c:np.column_stack(t.transform(c[:,0],c[:,1]))) for f in NE['features'] if f['properties']['NAME'] in ('United States of America','Greenland')]
ALL=['Spain','Italy','Greece','Finland']  # filled below from data
placed={c['name'] for c in C}
miss=[m for m in json.load(open('/home/claude/x21/missing.json'))]
x0,y0,x1,y1=can.bounds
S=1050/(x1-x0); MX=(W-(x1-x0)*S)/2; MY=520
def to_px(x,y): return MX+(x-x0)*S, MY+(y1-y)*S
def path(cr,g):
    for q in (g.geoms if g.geom_type=='MultiPolygon' else [g]):
        for ring in [q.exterior,*q.interiors]:
            pts=np.array(ring.coords)
            cr.move_to(*to_px(*pts[0]))
            for p in pts[1:]: cr.line_to(*to_px(*p))
            cr.close_path()
FLAG='/tmp/flags/package/flags/4x3/'
PAL=[(0.84,0.15,0.22),(0.13,0.36,0.75),(0.95,0.95,0.97),(0.16,0.58,0.47),(0.48,0.25,0.62),(0.98,0.80,0.15)]
for i,c in enumerate(C):
    c['col']=PAL[i%len(PAL)]
    g=shape(c['geom']); c['g']=g
    bx0,by0,bx1,by1=g.bounds; (px0,py1),(px1,py0)=to_px(bx0,by0),to_px(bx1,by1)
    c['box']=(px0,py0,px1,py1); c['cen']=to_px(*g.centroid.coords[0])
    w,h=max(px1-px0,2),max(py1-py0,2)
    c['w']=w; c['h']=h
# timeline
n=len(C); T0=-0.2; T1=10.4
u=np.linspace(0,1,n); times=T0+(T1-T0)*(1-(1-u)**1.7)
for c,tt in zip(C,times): c['t']=float(tt)
def ease(x): x=min(max(x,0),1); return 1-(1-x)**3
def back(x):
    x=min(max(x,0),1); s=1.7; x-=1; return x*x*((s+1)*x+s)+1
# static background
bg=cairo.ImageSurface(cairo.FORMAT_RGB24,W,H); cr=cairo.Context(bg)
g=cairo.LinearGradient(0,0,0,H); g.add_color_stop_rgb(0,0.03,0.20,0.38); g.add_color_stop_rgb(1,0.02,0.12,0.25)
cr.set_source(g); cr.paint()
for q in nb: path(cr,q)
cr.set_source_rgb(0.10,0.27,0.43); cr.fill()
path(cr,can); cr.set_source_rgb(0.70,0.77,0.80); cr.fill_preserve(); cr.set_source_rgb(1,1,1); cr.set_line_width(1.2); cr.stroke()
def text(cr,s,x,y,size,font='Anton',rgb=(1,1,1),align='c',weight=cairo.FONT_WEIGHT_NORMAL,alpha=1):
    cr.select_font_face(font,cairo.FONT_SLANT_NORMAL,weight); cr.set_font_size(size)
    e=cr.text_extents(s); xx=x-e[4]/2 if align=='c' else x
    cr.move_to(xx,y); cr.text_path(s)
    cr.set_source_rgba(0,0,0,0.35*alpha); cr.set_line_width(size*0.08); cr.stroke_preserve()
    cr.set_source_rgba(*rgb,alpha); cr.fill(); return e
YEL=(1.0,0.84,0.18)
def frame(tt):
    s=cairo.ImageSurface(cairo.FORMAT_RGB24,W,H); cr=cairo.Context(s)
    cr.set_source_surface(bg,0,0); cr.paint()
    cnt=0; last=None
    for c in C:
        k=(tt-c['t'])/0.38
        if k<=0: continue
        cnt+=1; last=c
        sc=1+0.9*(1-back(k)); a=ease(k*1.6)
        cx,cy=c['cen']; cr.save(); cr.translate(cx,cy); cr.scale(sc,sc); cr.translate(-cx,-cy)
        if k<1: cr.translate(0,-60*(1-ease(k)))
        path(cr,c['g']); cr.set_source_rgba(*c['col'],a); cr.fill_preserve()
        cr.set_source_rgba(0.04,0.13,0.24,a); cr.set_line_width(1.8/sc); cr.stroke()
        if c['w']>34 and c['h']>24:
            dark=c['col'][0]>0.9 and c['col'][2]>0.9 or c['col']==(0.98,0.80,0.15)
            cr.select_font_face('Anton',0,0); cr.set_font_size(26); e=cr.text_extents(c['iso'].upper())
            cr.move_to(cx-e[4]/2,cy+12); cr.set_source_rgba(*((0.05,0.12,0.22) if dark else (1,1,1)),a); cr.show_text(c['iso'].upper())
        cr.restore()
    # title
    text(cr,'HOW MANY U.S. STATES',W/2,190,104)
    text(cr,'FIT INSIDE CANADA?',W/2,310,104,rgb=YEL)
    text(cr,'True size. All 50 states. No rotating.',W/2,375,36,font='Overpass',weight=cairo.FONT_WEIGHT_BOLD,rgb=(0.85,0.9,0.95))
    # counter
    yb=MY+(y1-y0)*S+150
    if tt<11.0:
        text(cr,str(cnt),W/2,yb+30,170,rgb=YEL)
        text(cr,'states in' if cnt!=1 else 'state in',W/2,yb+100,46,font='Overpass',weight=cairo.FONT_WEIGHT_BOLD)
        if last is not None:
            text(cr,'+ '+last['name'],W/2,yb+160,40,font='Overpass',weight=cairo.FONT_WEIGHT_BOLD,rgb=(0.8,0.86,0.92))
    else:
        k=ease((tt-11.0)/0.5)
        text(cr,f'{cnt} OF 50 FIT',W/2,yb+20,130,rgb=YEL,alpha=k)
        k2=ease((tt-12.0)/0.5)
        text(cr,"Canada is bigger than all 50 combined.",W/2,yb+100,46,font='Overpass',weight=cairo.FONT_WEIGHT_BOLD,alpha=k2)
        k3=ease((tt-13.3)/0.5)
        text(cr,f"{50-cnt} still didn't fit. Including Alaska.",W/2,yb+170,46,font='Overpass',weight=cairo.FONT_WEIGHT_BOLD,rgb=YEL,alpha=k3)
    text(cr,'Natural Earth 1:10m states, equal-area. Far islands (Aleutians, etc.) left out.',W/2,H-80,24,font='Overpass',rgb=(0.7,0.78,0.86)); text(cr,'As drawn: 50 states 9.46M km², Canada 9.92M km². Placed one at a time.',W/2,H-48,24,font='Overpass',rgb=(0.7,0.78,0.86))
    return s
if __name__=='__main__':
    if len(sys.argv)>1:
        for v in sys.argv[1:]: frame(float(v)).write_to_png(f'/home/claude/x21/still_{v}.png'); 
        sys.exit()
    p=subprocess.Popen(['ffmpeg','-v','error','-y','-f','rawvideo','-pix_fmt','bgra','-s',f'{W}x{H}','-r',str(FPS),'-i','-','-c:v','libx264','-preset','veryfast','-crf','18','-pix_fmt','yuv420p','/home/claude/x21/video.mp4'],stdin=subprocess.PIPE)
    for i in range(int(DUR*FPS)):
        s=frame(i/FPS); s.flush(); p.stdin.write(bytes(s.get_data()))
    p.stdin.close(); p.wait()
