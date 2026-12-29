"""X33: "Your state is OUT if it's smaller than..." (YouTube, 15 s). Sequel to X30 (countries) with the same timings, so X30's sound
track fits it as is. 50 U.S. states as outline cards; Canadian provinces and territories are the ruler; the twist: even Alaska is smaller
than Nunavut. Areas = published land areas: U.S. Census Bureau (states, 2010) and Statistics Canada (provinces/territories). Land vs land, since Census
totals count coastal water (Delaware Bay) and Statistics Canada's do not.
Every cut is cross-checked below against areas measured from Natural Earth 1:10m outlines (equal-area).
Run anywhere with the repo at ROOT and Anton + Overpass fonts installed.
    python3 eliminate_states.py 0 3 8   # stills      python3 eliminate_states.py   # video_elim_states.mp4 (silent; mux X30's audio)"""
import sys, json, math, random, subprocess, numpy as np, cairocffi as cairo
from shapely.geometry import shape, MultiPolygon, Polygon
from shapely import transform as stf
from pyproj import Transformer
W, H, FPS, DUR = 1080, 1920, 30, 15.0
ROOT = '/home/claude/ctt2/'; NE = ROOT + 'data/raw/naturalearth/'
AREA = {'Alaska': 1477953, 'Texas': 676587, 'California': 403466, 'Montana': 376962, 'New Mexico': 314161, 'Arizona': 294207, 'Nevada': 284332,
        'Colorado': 268431, 'Wyoming': 251470, 'Oregon': 248608, 'Idaho': 214045, 'Utah': 212818, 'Kansas': 211754, 'Minnesota': 206232,
        'Nebraska': 198974, 'South Dakota': 196350, 'North Dakota': 178711, 'Missouri': 178040, 'Oklahoma': 177660, 'Washington': 172119,
        'Georgia': 148959, 'Michigan': 146435, 'Iowa': 144669, 'Illinois': 143793, 'Wisconsin': 140268, 'Florida': 138887, 'Arkansas': 134771,
        'Alabama': 131171, 'North Carolina': 125920, 'New York': 122057, 'Mississippi': 121531, 'Pennsylvania': 115883, 'Louisiana': 111898,
        'Tennessee': 106798, 'Ohio': 105829, 'Virginia': 102279, 'Kentucky': 102269, 'Indiana': 92789, 'Maine': 79883, 'South Carolina': 77857,
        'West Virginia': 62259, 'Maryland': 25142, 'Vermont': 23871, 'New Hampshire': 23187, 'Massachusetts': 20202, 'New Jersey': 19047,
        'Hawaii': 16635, 'Connecticut': 12542, 'Delaware': 5047, 'Rhode Island': 2678}   # km², U.S. Census Bureau land area (2010)
feat = json.load(open(NE + 'ne_10m_admin_1_states_provinces.geojson'))['features']
def laea(g, c=None):
    c = c or g.centroid; t = Transformer.from_crs(4326, f'+proj=laea +lat_0={c.y} +lon_0={c.x} +units=km', always_xy=True)
    return stf(g, lambda a: np.column_stack(t.transform(a[:, 0], a[:, 1])))
GEO = {}
for f in feat:
    p = f['properties']
    if p.get('adm0_a3') == 'USA' and p['name'] in AREA:
        g = shape(f['geometry']).buffer(0)
        if p['name'] == 'Alaska':   # keep the western hemisphere part (outer Aleutians past 180° are left out of the outline)
            g = MultiPolygon([q for q in (g.geoms if g.geom_type == 'MultiPolygon' else [g]) if q.centroid.x < 0])
        if p['name'] == 'Hawaii':   # main islands only, so the card shows a shape (the Northwestern Hawaiian Islands are specks)
            g = MultiPolygon([q for q in g.geoms if q.centroid.x > -160.6])
        GEO[p['name']] = laea(g)
assert len(GEO) == 50, len(GEO)
P = sorted([dict(iso=n, name=n, area=a) for n, a in AREA.items()], key=lambda e: e['name'])
prov = {f['properties']['name']: shape(f['geometry']).buffer(0) for f in feat if f['properties'].get('adm0_a3') == 'CAN'}
R_ = [('P.E.I.', 5660, 'Prince Edward Island', 1.3), ('NOVA SCOTIA', 53338, 'Nova Scotia', 3.3), ('NEW BRUNSWICK', 71248, 'New Brunswick', 5.3),
      ('ALBERTA', 640081, 'Alberta', 7.3), ('BRITISH COLUMBIA', 925186, 'British Columbia', 9.2), ('NUNAVUT', 1936113, 'Nunavut', 11.1)]   # Statistics Canada land area, km²
LIVE = [P]
for r in R_: LIVE.append([c for c in LIVE[-1] if c['area'] > r[1]])
print([len(x) for x in LIVE], [c['name'] for c in LIVE[4]])
assert [len(x) for x in LIVE] == [50, 48, 41, 40, 2, 1, 0] and LIVE[5][0]['name'] == 'Alaska'
SIL = []
for r in R_:
    g = laea(prov[r[2]]); SIL.append(g)
# cross-check: every cut gives the same survivors with areas measured from Natural Earth outlines, with at least 2% to spare (closest: Texas vs Alberta, 5.7% published, 3.3% by outline)
for k, r in enumerate(R_):
    ne_r = SIL[k].area
    for c in LIVE[k]: a = GEO[c['name']].area; assert (a > ne_r) == (c['area'] > r[1]) and abs(a / ne_r - 1) > .02, (r[0], c['name'], round(a), round(ne_r))
SIL = [g.simplify(1 if 'Edward' in r[2] else 4) for g, r in zip(SIL, R_)]
GEO = {n: g.simplify(max(.5, math.sqrt(g.area) / 150)) for n, g in GEO.items()}
DM = [(.55, .95)] * 5 + [(1.25, 1.65)]
GX0, GX1, GY0, GY1 = 36, 1044, 700, 1545
def layout(L):
    n = len(L); best = None; lab = True
    if n == 0: return {}
    for c in range(1, 20):
        r = math.ceil(n / c); cw = (GX1 - GX0) / c; ch = (GY1 - GY0) / r; w = min(cw * .92, (ch * (.74 if lab else .92)) * 4 / 3)
        if best is None or w > best[0]: best = (w, c, r)
    w, c, r = best; w = min(w, 620); h = w * .75; ph = h * 1.32; pw = max(w * 1.08, (GX1 - GX0) / c) if n > 1 else 0; top = (GY0 + GY1) / 2 - r * ph / 2; out = {}
    for i, e in enumerate(L):
        row = i // c; k = min(c, n - row * c); out[e['iso']] = ((GX0 + GX1) / 2 + (i % c - (k - 1) / 2) * pw, top + row * ph + h / 2, w)
    return out
LAY = [layout(L) for L in LIVE]
RED, NAVY = (.84, .07, .16), (.03, .10, .22); clamp = lambda x: min(max(x, 0), 1); smooth = lambda x: clamp(x) ** 2 * (3 - 2 * clamp(x))
def back(x): x = clamp(x) - 1; return x * x * (2.7 * x + 1.7) + 1
bg = cairo.ImageSurface(cairo.FORMAT_RGB24, W, H); cr = cairo.Context(bg); g = cairo.LinearGradient(0, 0, 0, H); g.add_color_stop_rgb(0, .80, .90, .97); g.add_color_stop_rgb(.5, .90, .95, .99); g.add_color_stop_rgb(1, .70, .83, .93); cr.set_source(g); cr.paint()
r = random.Random(5)
for _ in range(260): cr.arc(r.uniform(0, W), r.uniform(0, H), r.choice([2, 3, 4, 5]), 0, 7); cr.set_source_rgba(1, 1, 1, r.uniform(.35, .9)); cr.fill()
def text(cr, s, x, y, size, font='Anton', rgb=NAVY, bold=False, mx=1010, a=1):
    cr.select_font_face(font, 0, 1 if bold else 0); cr.set_font_size(size); w = cr.text_extents(s)[4]
    if w > mx: size *= mx / w; cr.set_font_size(size); w = mx
    cr.move_to(x - w / 2, y); cr.set_source_rgba(*rgb, a); cr.show_text(s); return w, size
def ribbon(cr, s, y, size, k=1, mx=960):
    cr.save(); cr.translate(W / 2, y - size * .38); cr.scale(k, k); cr.translate(-W / 2, -(y - size * .38)); cr.select_font_face('Anton', 0, 0); cr.set_font_size(size); w = min(mx, cr.text_extents(s)[4]) / 2 + 34
    cr.rectangle(W / 2 - w, y - size * .98, 2 * w, size * 1.2); cr.set_source_rgb(*RED); cr.fill(); text(cr, s, W / 2, y, size, rgb=(1, 1, 1), mx=mx); cr.restore()
def path(cr, g, x, y, sc):
    a, b, c, d_ = g.bounds; mx, my = (a + c) / 2, (b + d_) / 2
    for q in (g.geoms if g.geom_type == 'MultiPolygon' else [g]):
        for rr in [q.exterior, *q.interiors]: z = np.array(rr.coords); cr.move_to(x + (z[0, 0] - mx) * sc, y - (z[0, 1] - my) * sc); [cr.line_to(x + (p[0] - mx) * sc, y - (p[1] - my) * sc) for p in z[1:]]; cr.close_path()
def shape_(cr, g, x, y, s, k, rgb=RED):
    a, b, c, d_ = g.bounds; sc = min(s * 1.35 / (c - a), s / (d_ - b)) * k
    path(cr, g, x, y, sc); cr.set_source_rgb(*rgb); cr.fill_preserve(); cr.set_source_rgb(1, 1, 1); cr.set_line_width(3); cr.stroke()
rnd = random.Random(8); FALL = {c['iso']: (rnd.uniform(-160, 160), rnd.uniform(-1.6, 1.6), rnd.uniform(0, .18)) for c in P}
def put(cr, c, x, y, w, rot=0, a=1, name=False):   # white card with the state's outline, like X30's flag cards
    cr.save(); cr.translate(x, y); cr.rotate(rot); h = w * .75
    cr.rectangle(-w / 2 - 1.5, -h / 2 - 1.5, w + 3, h + 3); cr.set_source_rgba(*NAVY, .55 * a); cr.fill(); cr.rectangle(-w / 2, -h / 2, w, h); cr.set_source_rgba(1, 1, 1, a); cr.fill()
    g = GEO[c['name']]; bx0, by0, bx1, by1 = g.bounds; sc = min(w * .84 / (bx1 - bx0), h * .84 / (by1 - by0))
    path(cr, g, 0, 0, sc); cr.set_source_rgba(*NAVY, a); cr.fill(); cr.restore()
    if name: text(cr, c['name'], x, y + h / 2 + (95 if w > 500 else w * .19), 84 if w > 500 else max(17, min(30, w * .2)), 'Overpass', bold=True, mx=w * 1.02, a=a)
AK, NU = GEO['Alaska'], SIL[5]
def ending(cr, q):   # Alaska next to Nunavut, same scale
    a = clamp(q / .35); sc = 330 / math.sqrt(NU.area) * .62
    for g, x, rgb, nm in ((NU, 300, RED, 'NUNAVUT'), (AK, 790, NAVY, 'ALASKA')):
        cr.save(); cr.translate(x, 1085); cr.scale(.8 + .2 * back(a), .8 + .2 * back(a)); path(cr, g, 0, 0, sc); cr.restore()
        cr.set_source_rgba(*rgb, a); cr.fill_preserve(); cr.set_source_rgba(1, 1, 1, a); cr.set_line_width(3); cr.stroke()
        text(cr, nm, x, 1420, 64, a=a)
def frame(t):
    s = cairo.ImageSurface(cairo.FORMAT_RGB24, W, H); cr = cairo.Context(s); cr.set_source_surface(bg, 0, 0); cr.paint()
    k = max([i for i, r in enumerate(R_) if t >= r[3]], default=-1); q = t - R_[k][3] if k >= 0 else 0; DROP, MOVE = DM[max(k, 0)]; end = k == 5 and q > MOVE + .3
    cnt = len(LIVE[k + 1]) if k >= 0 and q > DROP + .2 else len(LIVE[max(k, 0)])
    if not end: text(cr, 'YOUR STATE IS OUT', W / 2, 210, 112); text(cr, 'IF IT’S SMALLER THAN' + ('…' if k < 0 else ''), W / 2, 312, 76)
    else: text(cr, 'EVEN ALASKA IS', W / 2, 210, 112); text(cr, 'SMALLER THAN', W / 2, 312, 76)
    if k >= 0: ribbon(cr, R_[k][0], 440, 104, .6 + .4 * back(q / .22)); shape_(cr, SIL[k], 330, 588, 165, .7 + .3 * back(q / .25))
    else: ribbon(cr, 'WHO SURVIVES?', 440, 104)
    x, y, rr = (770 if k >= 0 else W / 2), 588, 74; cr.new_path(); cr.arc(x, y, rr + 14, 0, 7); cr.set_source_rgb(*NAVY); cr.fill(); cr.arc(x, y, rr, 0, 7); cr.set_line_width(13); cr.set_source_rgba(1, 1, 1, .2); cr.stroke()
    if cnt: cr.arc(x, y, rr, -math.pi / 2, -math.pi / 2 + 2 * math.pi * cnt / 50); cr.set_source_rgb(*RED); cr.stroke()
    text(cr, str(cnt), x, y + 20, 66, rgb=(1, 1, 1)); text(cr, 'left', x, y + 48, 25, 'Overpass', rgb=(1, 1, 1), bold=True)
    if k < 0:
        for c in P: put(cr, c, *LAY[0][c['iso']], name=True)
    else:
        A, B = LAY[k], LAY[k + 1]; m = smooth((q - MOVE) / .4)
        for c in LIVE[k]:
            i = c['iso']; ax, ay, aw = A[i]
            if i in B: bx, by, bw = B[i]; put(cr, c, ax + (bx - ax) * m, ay + (by - ay) * m, aw + (bw - aw) * m, name=True)
        for c in LIVE[k]:
            i = c['iso']
            if i in B: continue
            ax, ay, aw = A[i]; f = (q - DROP - FALL[i][2]) / .5
            if f < 1: f = clamp(f); put(cr, c, ax + FALL[i][0] * f, ay + 1500 * f * f, aw, FALL[i][1] * f, 1, name=f == 0)
            if q > DROP - .35 and f <= 0: h = aw * .75; cr.rectangle(ax - aw / 2, ay - h / 2, aw, h); cr.set_source_rgba(*RED, .6 * clamp((q - DROP + .35) / .15)); cr.fill()
    if end: ending(cr, q - MOVE - .3); text(cr, 'Which round did yours fall in?', W / 2, 1560, 56, 'Overpass', bold=True)
    text(cr, 'Land area. U.S. Census Bureau (states); Statistics Canada (provinces and territories).', W / 2, 1850, 20, 'Overpass', mx=1000)
    return s
if __name__ == '__main__':
    if len(sys.argv) > 1:
        for v in sys.argv[1:]: frame(float(v)).write_to_png(f'elims_{v}.png')
        sys.exit()
    p = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'bgra', '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-', '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '18', '-pix_fmt', 'yuv420p', 'video_elim_states.mp4'], stdin=subprocess.PIPE)
    for i in range(int(DUR * FPS)): s = frame(i / FPS); s.flush(); p.stdin.write(bytes(s.get_data()))
    p.stdin.close(); p.wait()
