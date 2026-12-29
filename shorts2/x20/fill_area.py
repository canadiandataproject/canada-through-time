"""X27: how many countries fit in Hudson Bay, by area? Flags tile the whole bay (no gaps), smallest first, with a live count and % full.
Each tile has exactly that country's area (equal-area map, 1 px = constant km2); shapes are cut to fit, areas are not.
Container: Natural Earth 1:10m marine polygons Hudson Bay + James Bay. Countries: 194 others (UN + Vatican, Palestine), full area incl. islands, 1:50m.
    python3 fill.py 0 3 8   # stills      python3 fill.py   # video.mp4 + pops.wav"""
import json, io, math, random, subprocess, sys, os, numpy as np, cv2, cairocffi as cairo, cairosvg
from shapely.geometry import shape, box
from shapely.ops import unary_union
from shapely import transform as stf
from pyproj import Transformer
W, H, FPS, DUR = 1080, 1920, 30, 15.0
NE = '/home/claude/canada-through-time/data/raw/naturalearth/'
src = open('/home/claude/canada-through-time/shorts2/x20/world_pack.py').read().split("R = 8.0")[0]; exec(src)   # country list + projection helper (cs: name, iso, full)
cs.sort(key=lambda e: e['full'])
LAT, LON = 59.0, -86.0
T_ = Transformer.from_crs(4326, f"+proj=laea +lat_0={LAT} +lon_0={LON} +units=km", always_xy=True); pr = lambda g: stf(g, lambda c: np.column_stack(T_.transform(c[:, 0], c[:, 1])))
MODE = os.environ.get('BOX', 'hudson')
if MODE != 'moon': mar = {f['properties']['name']: shape(f['geometry']).buffer(0) for f in json.load(open('ne_10m_geography_marine_polys.geojson'))['features'] if f['properties'].get('name') in ('Hudson Bay', 'James Bay')}
if MODE != 'moon': bay = pr(unary_union(list(mar.values())).buffer(.01).segmentize(.1)).buffer(0); AREA = bay.area
if MODE == 'baffin':
    LAT, LON = 68.0, -73.0; T_ = Transformer.from_crs(4326, f"+proj=laea +lat_0={LAT} +lon_0={LON} +units=km", always_xy=True)
    _n = [shape(f['geometry']) for f in json.load(open(NE + 'ne_10m_admin_1_states_provinces.geojson'))['features'] if f['properties']['name'] == 'Nunavut'][0]
    bay = pr([q for q in _n.geoms if q.contains(shape({'type': 'Point', 'coordinates': [-71, 68.5]}))][0].segmentize(.1)).buffer(0); AREA = bay.area
if MODE == 'moon':   # whole lunar surface on one equal-area disc (Lambert azimuthal): disc area = 4 pi R^2, R = 1737.4 km
    from shapely.geometry import Point
    bay = Point(0, 0).buffer(2 * 1737.4, 256); AREA = 4 * math.pi * 1737.4 ** 2; assert abs(bay.area / AREA - 1) < 1e-3
    assert 3.7 < AREA / can.area < 3.9 if 'can' in globals() else True
HEAD, NOTE = {'moon': (("THE MOON ISN’T EVEN", '4 CANADAS BIG!'), 'Moon = 37.9 million km², whole surface laid flat (equal-area). Natural Earth country areas.'),
'hudson': (('HUDSON BAY IS BIGGER', 'THAN TEXAS!'), 'Natural Earth, equal-area map. Hudson Bay drawn with James Bay.'),
              'baffin': (('BAFFIN ISLAND IS BIGGER', 'THAN CALIFORNIA!'), 'Natural Earth, equal-area map. Island area includes its lakes.')}[MODE]
bay_only = 0 if MODE == 'moon' else pr(mar['Hudson Bay'].segmentize(.1)).area
x0, y0, x1, y1 = bay.bounds; S = min(960 / (x1 - x0), {'hudson': 860, 'baffin': 1075, 'moon': 860}[MODE] / (y1 - y0)); MX = W / 2 - (x0 + x1) / 2 * S; MY = 462 + y1 * S
px = lambda x, y: (MX + x * S, MY - y * S)
# --- mask and tiles (2x supersampled ids)
K = 2; mask = np.zeros((H * K, W * K), np.uint8)
def poly(m, g, v):
    for q in (g.geoms if g.geom_type == 'MultiPolygon' else [g]):
        for k, r in enumerate([q.exterior, *q.interiors]):
            a = np.array(r.coords); cv2.fillPoly(m, [np.round(np.column_stack([MX + a[:, 0] * S, MY - a[:, 1] * S]) * K).astype(np.int32)], 0 if k else v)
poly(mask, bay, 1)
big = max(bay.geoms, key=lambda q: q.area) if bay.geom_type == 'MultiPolygon' else bay
ys, xs = np.nonzero(mask); PIX = len(ys); km = AREA / PIX
cum = np.cumsum([c['full'] for c in cs]); N = int(np.searchsorted(cum, AREA, 'right')); PCT = cum[N - 1] / AREA; NEXT = cs[N]
ids = np.zeros(mask.shape, np.int32)
def split(ix, items):   # items: [(id, pixels)], keeps order: first half goes to the top / left
    if len(ix) == 0: return
    if len(items) == 1: ids[ys[ix], xs[ix]] = items[0][0]; return
    tot = sum(p for _, p in items); acc = 0; j = 0
    while j < len(items) - 1 and acc + items[j][1] / 2 < tot / 2: acc += items[j][1]; j += 1
    j = max(1, j); acc = sum(p for _, p in items[:j]); h = np.ptp(ys[ix]); w = np.ptp(xs[ix])
    o = np.argsort(ys[ix] * 100000 + xs[ix] if h > w * .75 else xs[ix] * 100000 + ys[ix], kind='stable'); c = int(round(len(ix) * acc / tot))
    split(ix[o[:c]], items[:j]); split(ix[o[c:]], items[j:])
items = [(i + 1, c['full'] / km) for i, c in enumerate(cs[:N])] + [(N + 1, (AREA - cum[N - 1]) / km)]
split(np.arange(PIX), items)
if __name__ == '__main__': print('bay km2', round(AREA), 'hudson only', round(bay_only), 'N', N, f'{PCT:.1%}', 'next', NEXT['name'], round(NEXT['full']), 'last', [c['name'] for c in cs[N - 4:N]])
for i, c in enumerate(cs[:N]): got = (ids == i + 1).sum() * km; assert abs(got - c['full']) < max(2.5 * km, .01 * c['full']), (c['name'], got, c['full'])
# --- tile sprites
NICE = {'Dem. Rep. Korea': 'North Korea', 'Republic of Korea': 'South Korea', 'The Gambia': 'Gambia', 'Czech Republic': 'Czechia', 'Kingdom of eSwatini': 'Eswatini', 'Macedonia': 'North Macedonia'}
def sprites(idm, lst):
    out = []; edge = cv2.dilate((cv2.morphologyEx(idm.astype(np.float32), cv2.MORPH_GRADIENT, np.ones((3, 3))) > 0).astype(np.uint8), np.ones((2, 2)))
    for i, c in enumerate(lst):
        nm = NICE.get(c['name'], c['name']); yy, xx = np.nonzero(idm == i + 1)
        if len(yy) == 0: out.append(dict(out[-1], name=nm) if out and out[-1] else None); continue   # smaller than a pixel: counted, drawn under its neighbour
        t, l, b, r = yy.min(), xx.min(), yy.max() + 1, xx.max() + 1; h, w = b - t, r - l; fw = max(w, int(math.ceil(h * 4 / 3))) + 2; fh = int(fw * .75) + 2
        im = cv2.imdecode(np.frombuffer(cairosvg.svg2png(url=f"/tmp/flags/package/flags/4x3/{c['iso']}.svg", output_width=fw, output_height=fh), np.uint8), cv2.IMREAD_COLOR)
        im = im[(fh - h) // 2:(fh - h) // 2 + h, (fw - w) // 2:(fw - w) // 2 + w].copy(); m = idm[t:b, l:r] == i + 1; e = edge[t:b, l:r].astype(bool) & m
        if min(h, w) > 14: im[e] = (255, 255, 255)
        sf = cairo.ImageSurface.create_for_data(bytearray(np.dstack([im * m[..., None], (m * 255).astype(np.uint8)]).astype(np.uint8).tobytes()), cairo.FORMAT_ARGB32, int(w), int(h), int(w) * 4)
        out.append(dict(name=nm, spr=sf, x=l / K, y=t / K, w=w / K, h=h / K, cx=float(xx.mean()) / K, cy=float(yy.mean()) / K))
    return out
C = sprites(ids, cs[:N])
# the twist: the same space filled by one country (or by Canadas, on the Moon)
CAN = next(shape(f['geometry']) for f in d['features'] if f['properties']['NAME'] == 'Canada'); CANKM = proj(CAN.segmentize(.25), CA).area
_by = {c['iso']: c for c in cs}
TW, TWT = {'hudson': ([_by['tr']], ('OR JUST ONE', 'TURKEY')), 'baffin': ([_by['es']], ('OR JUST ONE', 'SPAIN')), 'moon': ([dict(name='Canada', iso='ca', full=CANKM)] * 3, ('OR JUST', '3.8 CANADAS'))}[MODE]
_first = ids.copy(); ids[:] = 0; left = AREA - sum(c['full'] for c in TW); assert left > 0
if MODE == 'moon': assert round(AREA / CANKM, 1) == 3.8; TW = TW + [dict(name='Canada', iso='ca', full=left)]; left = 0
split(np.arange(PIX), [(i + 1, c['full'] / km) for i, c in enumerate(TW)] + ([(len(TW) + 1, left / km)] if left else []))
T = sprites(ids, TW); ids[:] = _first
if __name__ == '__main__': print('twist', [(c['name'], round(c['full'])) for c in TW], f'{sum(c["full"] for c in TW) / AREA:.0%}')
C = [c or next(q for q in C if q) for c in C]; C = [dict(c) for c in C]
OPEN, FILL0, FILL1, TWIST = .7, 1.3, 9.4, 10.9
QUICK = .10 if MODE == 'moon' else .34   # moon v3 (Dec 28 review of X27): share of the fill spent on specks. .34 left the shape ~2% full at 3 s
big_u = QUICK * np.linspace(0, 1, N) ** .8 + (1 - QUICK) * (np.concatenate([[0], cum[:N - 1]]) / cum[N - 1]) ** .8   # tiny ones fly in fast, the last big ones land slowly
for c, u in zip(C, big_u): c['t'] = FILL0 + (FILL1 - FILL0) * u
rnd = random.Random(3)
for c in C: c['fall'] = (rnd.uniform(-260, 260), rnd.uniform(-2, 2), rnd.uniform(0, .16))
# --- background: shaded relief, sea and land in our blues
def background():
    if MODE == 'moon':
        r = np.random.default_rng(4); im = np.zeros((H, W, 3), np.float32); im[:] = (34, 18, 10)
        for _ in range(420): cv2.circle(im, (int(r.integers(W)), int(r.integers(H))), int(r.choice([1, 1, 1, 2])), [float(r.uniform(90, 255))] * 3, -1, cv2.LINE_AA)
        im = np.clip(im, 0, 255).astype(np.uint8); return im
    f = f'bg_{MODE}.png'
    if not os.path.exists(f):
        from PIL import Image; Image.MAX_IMAGE_PIXELS = None
        sr = np.asarray(Image.open('SR_50M.tif').convert('L')); inv = Transformer.from_crs(f"+proj=laea +lat_0={LAT} +lon_0={LON} +units=km", 4326, always_xy=True)
        gx, gy = np.meshgrid(np.arange(W), np.arange(H)); lo, la = inv.transform((gx - MX) / S, (MY - gy) / S); hh, ww = sr.shape
        rel = cv2.remap(sr, ((lo + 180) / 360 * ww).astype(np.float32), ((90 - la) / 180 * hh).astype(np.float32), cv2.INTER_CUBIC).astype(np.float32) / 255
        land = np.zeros((H, W), np.uint8); kk = globals()['K']; globals()['K'] = 1
        w_ = box(-140, 40, -30, 83.5)
        for ft in d['features']:
            if ft['properties']['NAME'] in ('Canada', 'United States of America', 'Greenland'): poly(land, pr(shape(ft['geometry']).buffer(0).intersection(w_).segmentize(.2)), 1)
        for ft in json.load(open(NE + 'ne_50m_lakes.geojson'))['features']:
            g = shape(ft['geometry']).buffer(0)
            if g.intersects(w_): poly(land, pr(g.intersection(w_).segmentize(.2)), 0)
        globals()['K'] = kk; L = cv2.GaussianBlur(land.astype(np.float32), (0, 0), .7)[..., None]
        lc = np.array((112, 142, 98), np.float32) * (.45 + .85 * rel[..., None]); sc = np.array((92, 48, 14), np.float32) * (.9 + .2 * np.linspace(1, 0, H)[:, None, None])
        cv2.imwrite(f, np.clip(lc * L + sc * (1 - L), 0, 255).astype(np.uint8))
    b = cv2.imread(f).astype(np.float32); sh = np.ones(H, np.float32); sh[:400] = np.linspace(.35, 1, 400) ** 1; sh[1400:] = np.linspace(1, .4, H - 1400); return (b * sh[:, None, None]).astype(np.uint8)
b = background(); bgs = cairo.ImageSurface.create_for_data(bytearray(np.dstack([b, np.full((H, W), 255, np.uint8)]).tobytes()), cairo.FORMAT_RGB24, W, H, W * 4)
def bpath(cr):
    for q in (bay.geoms if bay.geom_type == 'MultiPolygon' else [bay]):
        for r in [q.exterior, *q.interiors]: a = np.array(r.coords); cr.move_to(*px(*a[0])); [cr.line_to(*px(*p)) for p in a[1:]]; cr.close_path()
cr = cairo.Context(bgs); bpath(cr); cr.set_source_rgb(*((.74, .74, .76) if MODE == 'moon' else (.90, .95, .98))); cr.fill_preserve()
if MODE == 'moon':
    cr.save(); cr.clip_preserve(); r = np.random.default_rng(9)
    for _ in range(230):   # invented craters, not a lunar map
        x, y = W / 2 + r.uniform(-480, 480), px(0, 0)[1] + r.uniform(-480, 480); q = float(min(70, 5 / r.uniform(.05, 1))); cr.new_path(); cr.arc(x, y, q, 0, 7); cr.set_source_rgba(.52, .52, .55, .5); cr.fill(); cr.arc(x + q * .12, y + q * .14, q * .84, 0, 7); cr.set_source_rgba(.80, .80, .82, .6); cr.fill()
    cr.restore(); bpath(cr)
if True: cr.set_source_rgb(1, 1, 1); cr.set_line_width(5); cr.stroke()
RED = (.84, .07, .16); ICE = (.93, .97, 1.); clamp = lambda x: min(max(x, 0), 1); ease = lambda x: 1 - (1 - clamp(x)) ** 3
def back(x): x = clamp(x) - 1; return x * x * (2.7 * x + 1.7) + 1
def text(cr, s, x, y, size, font='Anton', rgb=(1, 1, 1), bold=False, alpha=1, al='c'):
    cr.select_font_face(font, 0, 1 if bold else 0); cr.set_font_size(size); e = cr.text_extents(s); assert e[4] < 1040, (s, e[4])
    cr.move_to(x - e[4] / 2 if al == 'c' else x, y); cr.text_path(s); cr.set_line_join(cairo.LINE_JOIN_ROUND); cr.set_source_rgba(.01, .05, .12, .9 * alpha); cr.set_line_width(size * .13); cr.stroke_preserve(); cr.set_source_rgba(*rgb, alpha); cr.fill(); return e[4]
def spr(cr, c, dx=0, dy=0, sc=1, rot=0, a=1):
    cr.save(); cr.translate(c['cx'] + dx, c['cy'] + dy); cr.rotate(rot); cr.scale(sc, sc); cr.translate(c['x'] - c['cx'], c['y'] - c['cy']); cr.scale(1 / K, 1 / K); cr.set_source_surface(c['spr'], 0, 0); cr.paint_with_alpha(a); cr.restore()
AR = [c['full'] for c in cs[:N]]
HX, HY = (850, 640) if MODE == 'baffin' else (W / 2, 1462)   # baffin v3: bigger island, ring in the open water top right
def hud(cr, cnt, pct, pop=1, hide=False):   # hide = show ? instead of the answer   # one ring: count inside, share filled around it
    x, y, r = HX, HY, 122; cr.new_path(); cr.arc(x, y, r + 16, 0, 7); cr.set_source_rgba(.02, .06, .13, .93); cr.fill()
    cr.arc(x, y, r, 0, 7); cr.set_line_width(20); cr.set_source_rgba(1, 1, 1, .22); cr.stroke()
    if pct > 0: cr.set_line_cap(cairo.LINE_CAP_ROUND); cr.arc(x, y, r, -math.pi / 2, -math.pi / 2 + 2 * math.pi * pct); cr.set_source_rgb(*RED); cr.stroke(); cr.set_line_cap(cairo.LINE_CAP_BUTT)
    text(cr, '?' if hide else str(cnt), x, y + 36, 112 * pop); text(cr, 'countries', x, y + 76, 30, 'Overpass', bold=True)
    if hide: return
    px_, py_ = (x - 8, y + 214) if MODE == 'baffin' else (x + 235, y + 24)
    text(cr, f'{math.floor(pct * 100 + 1e-6)}%', px_, py_, 66); text(cr, 'full', *((px_ + 102, py_) if MODE == 'baffin' else (px_, py_ + 38)), 32 if MODE != 'baffin' else 40, 'Overpass', bold=True)
def band(cr, s, y, size, X=W / 2):   # red ribbon behind the second line
    cr.select_font_face('Anton', 0, 0); cr.set_font_size(size); w = cr.text_extents(s)[4] / 2 + 34; cr.rectangle(X - w, y - size * .98, 2 * w, size * 1.2); cr.set_source_rgb(*RED); cr.fill()
    e = cr.text_extents(s); cr.move_to(X - e[4] / 2, y); cr.text_path(s); cr.set_source_rgb(1, 1, 1); cr.fill()
def frame(tt):
    s = cairo.ImageSurface(cairo.FORMAT_RGB24, W, H); cr = cairo.Context(s); cr.set_source_surface(bgs, 0, 0); cr.paint(); last = None; cnt = 0; pct = 0
    if tt < FILL0:
        for c in reversed(C):
            k = clamp((tt - OPEN - c['fall'][2]) / .45)
            if k < 1: spr(cr, c, c['fall'][0] * k, 1500 * k * k, 1, c['fall'][1] * k)
        cnt, pct = (N, PCT) if tt < OPEN else (0, 0)
    for i, c in enumerate(C):
        k = (tt - c['t']) / .26
        if k <= 0: break
        cnt = i + 1; pct += AR[i] / AREA; last = c; q = 1 + min(2.2, 60 / max(c['w'], 12)) * (1 - back(k)); spr(cr, c, 0, -90 * (1 - ease(k)), q, 0, ease(k * 2.5))
    if tt >= TWIST:
        bpath(cr); cr.set_source_rgb(.90, .95, .98); cr.fill()
        for i, c in enumerate(T): k = (tt - TWIST - .16 * i) / .3; spr(cr, c, 0, -500 * (1 - ease(k)), 1, 0, clamp(k * 3)) if k > 0 else None
    bpath(cr); cr.set_source_rgba(1, 1, 1, .95); cr.set_line_width(4); cr.stroke()
    text(cr, HEAD[0], W / 2, 215, {'hudson': 108, 'baffin': 96, 'moon': 112}[MODE]); band(cr, HEAD[1], 350, 104)
    if tt < TWIST:
        text(cr, 'How many countries fit?', W / 2, 432, 46, 'Overpass', bold=True); hud(cr, cnt, pct, 1 + (.45 if MODE != 'hudson' and cnt == N else .1) * (1 - clamp((tt - last['t']) / (.35 if cnt == N else .15))) if last else 1, hide=MODE in ('baffin', 'moon') and tt < OPEN)
        if last and last['w'] > 60 and tt < FILL1 + .5:
            cr.select_font_face('Overpass', 0, 1); cr.set_font_size(38); w = cr.text_extents(last['name'])[4] / 2 + 18; x = min(max(last['cx'], w + 20), W - w - 20); y = last['cy']
            cr.rectangle(x - w, y - 29, 2 * w, 58); cr.set_source_rgb(1, 1, 1); cr.fill(); cr.move_to(x - w + 18, y + 13); cr.set_source_rgb(.02, .06, .13); cr.show_text(last['name'])
    else:
        a = ease((tt - TWIST - .15) / .25); cr.select_font_face('Anton', 0, 0); cr.set_font_size(104); TX, TY = (850, 610) if MODE == 'baffin' else (W / 2, 1392); text(cr, TWT[0], TX, TY, 76, alpha=a)
        if tt > TWIST + .35: band(cr, TWT[1], TY + 128, 118, TX)
        text(cr, 'What should we fill next?', W / 2, 432, 46, 'Overpass', bold=True)
    text(cr, 'By area: every flag tile = that country’s true area. Shapes cut to fit. Smallest first, 194 countries.', W / 2, 1850, 20, 'Overpass', rgb=(.8, .87, .93)); text(cr, NOTE, W / 2, 1878, 20, 'Overpass', rgb=(.8, .87, .93))
    return s
if __name__ == '__main__':
    if len(sys.argv) > 1:
        for v in sys.argv[1:]: frame(float(v)).write_to_png(f'still2_{MODE}_{v}.png')
        sys.exit()
    from scipy.io import wavfile
    sr_ = 48000; a = np.zeros(int(sr_ * DUR)); sc = [0, 2, 4, 7, 9]
    for i, c in enumerate(C):
        st = i * 15 // N; f = 330 * 2 ** ((12 * (st // 5) + sc[st % 5]) / 12); n = int(.16 * sr_); q = np.arange(n) / sr_; j = int((c['t'] + .1) * sr_); a[j:j + n] += (np.sin(2 * np.pi * f * q) + .3 * np.sin(4 * np.pi * f * q)) * np.exp(-q * 28) * np.minimum(1, q * 400) * .7
    wavfile.write(f'pops2_{MODE}.wav', sr_, (np.tanh(a) * 26000).astype(np.int16))
    p = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'bgra', '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-', '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '18', '-pix_fmt', 'yuv420p', f'video2_{MODE}.mp4'], stdin=subprocess.PIPE)
    for i in range(int(DUR * FPS)): s = frame(i / FPS); s.flush(); p.stdin.write(bytes(s.get_data()))
    p.stdin.close(); p.wait()
