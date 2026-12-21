"""X23 YouTube render: how many Germanys fit inside Canada? 15.5 s, music only. Reads packed_up.json from germany_pack.py
(or the wider search) in the working folder. Fonts: Anton, Overpass (fontconfig).
    python3 germany_render.py 0 3 8 12 15   # stills
    python3 germany_render.py               # video.mp4"""
import json, math, subprocess, sys, numpy as np, cairocffi as cairo
from shapely.geometry import shape
from shapely import transform as stf
from pyproj import Transformer
W, H, FPS, DUR = 1080, 1920, 30, 15.5
P = json.load(open('packed_up.json')); can = shape(P['canada']); DE = shape(P['germany'])
PCS = sorted([shape(p['geom']) for p in P['pieces']], key=lambda g: g.centroid.x)   # drop west to east
N = len(PCS); RATIO = int(P['ratio'])
assert N == 10 and RATIO == 27
NE = json.load(open('/home/claude/canada-through-time/data/raw/naturalearth/ne_50m_admin_0_countries.geojson'))
t = Transformer.from_crs(4326, "+proj=laea +lat_0=62 +lon_0=-96 +units=km", always_xy=True)
nb = [stf(shape(f['geometry']).segmentize(0.25), lambda c: np.column_stack(t.transform(c[:, 0], c[:, 1])))
      for f in NE['features'] if f['properties']['NAME'] in ('United States of America', 'Greenland')]
x0, y0, x1, y1 = can.bounds; S = 1050 / (x1 - x0); MX = (W - (x1 - x0) * S) / 2; MY = 470
def px(x, y): return MX + (x - x0) * S, MY + (y1 - y) * S
def path(cr, g, dx=0, dy=0):
    for q in (g.geoms if g.geom_type == 'MultiPolygon' else [g]):
        for ring in [q.exterior, *q.interiors]:
            pts = np.array(ring.coords); cr.move_to(*px(pts[0, 0] + dx, pts[0, 1] + dy))
            for p in pts[1:]: cr.line_to(*px(p[0] + dx, p[1] + dy))
            cr.close_path()
BLK, RED, GOLD = (0.08, 0.08, 0.09), (0.86, 0.0, 0.0), (1.0, 0.81, 0.0)
YEL = (1.0, 0.84, 0.18)
def flag(cr, g, a):
    """German flag clipped to the piece: black / red / gold bands across its height."""
    bx0, by0, bx1, by1 = g.bounds; (lx, top), (rx, bot) = px(bx0, by1), px(bx1, by0); hh = (bot - top) / 3
    cr.save(); path(cr, g); cr.clip()
    for i, c in enumerate((BLK, RED, GOLD)): cr.rectangle(lx - 2, top + i * hh - 1, rx - lx + 4, hh + 2); cr.set_source_rgba(*c, a); cr.fill()
    cr.restore(); path(cr, g); cr.set_source_rgba(1, 1, 1, 0.9 * a); cr.set_line_width(1.6); cr.stroke()
times = [-0.2 + 7.0 * (1 - (1 - u) ** 1.5) for u in np.linspace(0, 1, N)]
def ease(x): x = min(max(x, 0), 1); return 1 - (1 - x) ** 3
def back(x): x = min(max(x, 0), 1); s = 1.7; x -= 1; return x * x * ((s + 1) * x + s) + 1
bg = cairo.ImageSurface(cairo.FORMAT_RGB24, W, H); cr = cairo.Context(bg)
g = cairo.LinearGradient(0, 0, 0, H); g.add_color_stop_rgb(0, 0.03, 0.20, 0.38); g.add_color_stop_rgb(1, 0.02, 0.12, 0.25); cr.set_source(g); cr.paint()
for q in nb: path(cr, q)
cr.set_source_rgb(0.10, 0.27, 0.43); cr.fill()
path(cr, can); cr.set_source_rgb(0.86, 0.90, 0.92); cr.fill_preserve(); cr.set_source_rgb(1, 1, 1); cr.set_line_width(1.2); cr.stroke()
def text(cr, s, x, y, size, font='Anton', rgb=(1, 1, 1), bold=False, alpha=1):
    cr.select_font_face(font, cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD if bold else cairo.FONT_WEIGHT_NORMAL); cr.set_font_size(size)
    e = cr.text_extents(s); cr.move_to(x - e[4] / 2, y); cr.text_path(s)
    cr.set_source_rgba(0, 0, 0, 0.4 * alpha); cr.set_line_width(size * 0.09); cr.stroke_preserve(); cr.set_source_rgba(*rgb, alpha); cr.fill()
GPATH = [(-1500, 1350), (-350, 1550), (350, 700), (850, -250), (2250, -150), (2700, 900)]   # km, through the gaps that are left
DC = DE.centroid
def frame(tt):
    s = cairo.ImageSurface(cairo.FORMAT_RGB24, W, H); cr = cairo.Context(s); cr.set_source_surface(bg, 0, 0); cr.paint()
    cnt = 0
    for g_, t0 in zip(PCS, times):
        k = (tt - t0) / 0.32
        if k <= 0: continue
        cnt += 1; sc = 1 + 0.8 * (1 - back(k)); a = ease(k * 1.8)
        cx, cy = px(*g_.centroid.coords[0]); cr.save(); cr.translate(cx, cy); cr.scale(sc, sc); cr.translate(-cx, -cy)
        if k < 1: cr.translate(0, -50 * (1 - ease(k)))
        flag(cr, g_, a); cr.restore()
    if 7.2 < tt < 10.6:   # an 11th Germany looks for room and doesn't find any
        k = (tt - 7.2) / 3.4; q = min(k * (len(GPATH) - 1), len(GPATH) - 1.001); i = int(q); f = q - i
        gx = GPATH[i][0] + (GPATH[i + 1][0] - GPATH[i][0]) * f; gy = GPATH[i][1] + (GPATH[i + 1][1] - GPATH[i][1]) * f
        sh = 5 * math.sin(tt * 40) / S if (q % 1) > 0.7 else 0
        path(cr, DE, gx - DC.x + sh, gy - DC.y); cr.set_source_rgba(1, 1, 1, 0.30); cr.fill_preserve()
        cr.set_source_rgba(0.9, 0.1, 0.15, 0.95); cr.set_dash([12, 8]); cr.set_line_width(4); cr.stroke(); cr.set_dash([])
    text(cr, 'HOW MANY GERMANYS', W / 2, 175, 108)
    text(cr, 'FIT INSIDE CANADA?', W / 2, 295, 108, rgb=YEL)
    text(cr, 'True size. No rotating.', W / 2, 362, 36, font='Overpass', bold=True, rgb=(0.85, 0.9, 0.95))
    yb = MY + (y1 - y0) * S + 140
    if tt < 10.8:
        text(cr, str(cnt), W / 2, yb + 30, 170, rgb=YEL)
        text(cr, 'Germany in' if cnt == 1 else 'Germanys in', W / 2, yb + 100, 46, font='Overpass', bold=True)
        if tt > 7.2: text(cr, 'Looking for room for #11...', W / 2, yb + 160, 40, font='Overpass', bold=True, rgb=(0.8, 0.86, 0.92))
    else:
        text(cr, f'ONLY {cnt}', W / 2, yb + 20, 150, rgb=YEL, alpha=ease((tt - 10.8) / 0.5))
        text(cr, f'Math says {RATIO}.', W / 2, yb + 105, 60, font='Overpass', bold=True, alpha=ease((tt - 11.6) / 0.5))
        text(cr, f'The shape says {cnt}.', W / 2, yb + 180, 60, font='Overpass', bold=True, rgb=YEL, alpha=ease((tt - 12.8) / 0.5))
    text(cr, 'Natural Earth 1:50m, each country in its own equal-area projection, 8 km grid.', W / 2, H - 80, 24, font='Overpass', rgb=(0.7, 0.78, 0.86))
    text(cr, 'As drawn: Germany 357,000 km², Canada 9.92M km². Best of ~1,000 layouts tried.', W / 2, H - 48, 24, font='Overpass', rgb=(0.7, 0.78, 0.86))
    return s
if __name__ == '__main__':
    if len(sys.argv) > 1:
        for v in sys.argv[1:]: frame(float(v)).write_to_png(f'still_{v}.png')
        sys.exit()
    p = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'bgra', '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-',
                          '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '18', '-pix_fmt', 'yuv420p', 'video.mp4'], stdin=subprocess.PIPE)
    for i in range(int(DUR * FPS)):
        s = frame(i / FPS); s.flush(); p.stdin.write(bytes(s.get_data()))
    p.stdin.close(); p.wait()
