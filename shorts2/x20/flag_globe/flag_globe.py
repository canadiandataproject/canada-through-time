"""X34: "Your country vanishes if its flag has..." (YouTube, 15 s). 195 flags on a spinning globe; six rules; the last two are Japan and Canada.
Why a globe: Dec 29 2026 search read, flag grids of this idea sat at ~1-1.5K views, globe/map versions at 93-128K. Our own: rules chosen so a
Canadian viewer stays to the end, falling flag chips, names of the last 18, the "Sorry, eh." ending.
Flags = flag-icons 7.10 (4x3), classified from the pixels and SVG colours, then checked by eye. 193 UN members + Vatican City + Palestine.
Calls: tiny crest details count; anti-aliasing doesn't (Kazakhstan, Palau, Tuvalu have no green); Armenia's third stripe is orange, not yellow;
Malta's black is only a hairline, so it goes at "cross"; Nepal's black is the empty corner of the picture. Peru = civil flag (no arms).
Map: Natural Earth 1:50m by sovereign state; Crimea drawn with Ukraine; Taiwan, Kosovo, Western Sahara and Antarctica aren't in the 195 and stay plain.
Needs: cls.json + svgcols.json + png/ (classify.py, cls2.py), ne50.geojson, Anton + Overpass fonts.
    python3 flag_globe.py 0 3 8   # stills      python3 flag_globe.py   # video_globe.mp4 + fx_globe.wav"""
import sys, json, math, random, subprocess, os, numpy as np, cv2, cairocffi as cairo
from shapely.geometry import shape, box, MultiPolygon
W, H, FPS, DUR = 1080, 1920, 30, 15.0
C = json.load(open('cls.json')); SV = json.load(open('svgcols.json')); ALL = sorted(C, key=lambda i: C[i]['name'])
has = lambda i, k: C[i][k] > .03
OUT = [{i for i in C if (has(i, 'green') or 'green' in SV[i]) and i not in ('kz', 'pw', 'tv')},
       {i for i in C if (has(i, 'yellow') and i != 'am') or (has(i, 'black') and i not in ('np', 'mt'))},
       {i for i in C if has(i, 'blue')}, set('dk ge sg ch to tn tr mt'.split()), set('at bh id lv mc pe pl qa'.split()), {'jp'}]
RT = [1.3, 3.3, 5.3, 7.3, 9.2, 11.1]; NAME = ['GREEN', 'YELLOW OR BLACK', 'BLUE', 'A STAR OR A CROSS', 'NO SYMBOL', 'A CIRCLE']
LIVE = [set(C)]; DIED = {}
for k, o in enumerate(OUT):
    for i in LIVE[-1] & o: DIED[i] = k
    LIVE.append(LIVE[-1] - o)
assert [len(x) for x in LIVE] == [195, 98, 48, 18, 10, 2, 1] and LIVE[-1] == {'ca'}, [len(x) for x in LIVE]
DM = [.55] * 5 + [1.35]
SHORT = {'United Kingdom': 'UK', 'Switzerland': 'Switzerland'}
rnd = random.Random(8)
# ---------- texture
TW, TH = 5400, 2700; OCEAN = np.array([150, 92, 38], np.float32)   # BGR
def build():
    if os.path.exists('tex.npz'): z = np.load('tex.npz'); return z['tex'], z['ids'], z['edge'], json.load(open('cen.json'))
    d = json.load(open('ne50.geojson')); a3 = {}
    for f in d['features']:
        p = f['properties']
        if p['ISO_A2_EH'].lower() in C: a3.setdefault(p['SOVEREIGNT'], p['ISO_A2_EH'].lower()) if p['SOVEREIGNT'] == p['ADMIN'] else None
    a3.update({'Somaliland': 'so', 'Northern Cyprus': 'cy', 'Palestine': 'ps', 'Vatican': 'va', 'Cyprus': 'cy'})
    G = {}
    for f in d['features']:
        p = f['properties']; s = p['SOVEREIGNT']; iso = p['ISO_A2_EH'].lower()
        i = 'ps' if iso == 'ps' else a3.get(s) if s not in ('Taiwan', 'Kosovo', 'Western Sahara', 'Antarctica') and iso not in ('tw', 'xk', 'eh', 'aq') else None
        G.setdefault(i or '_' + s, []).append(shape(f['geometry']).buffer(0))
    print('missing on map:', [C[i]['name'] for i in C if i not in G], 'plain:', [k for k in G if k.startswith('_')])
    crim = box(32.3, 44.2, 36.62, 46.25); G['ua'] += [g.intersection(crim) for g in G['ru']]; G['ru'] = [g.difference(crim) for g in G['ru']]
    tex = np.zeros((TH, TW, 3), np.uint8); ids = np.zeros((TH, TW), np.uint8); cen = {}
    xy = lambda c: np.column_stack([(np.asarray(c)[:, 0] + 180) / 360 * TW, (90 - np.asarray(c)[:, 1]) / 180 * TH])
    for key, gs in sorted(G.items(), key=lambda e: -sum(g.area for g in e[1])):
        idx = ALL.index(key) + 1 if key in C else 250; polys = [q for g in gs for q in (g.geoms if hasattr(g, 'geoms') else [g]) if q.geom_type == 'Polygon']; polys.sort(key=lambda q: -q.area)
        cl = []   # clusters: parts near a bigger part share its flag, far parts get their own
        for q in polys:
            for c in cl:
                if q.distance(c[0]) < (9 if key in ('ca', 'id', 'nz', 'jp', 'ph') else 5): c.append(q); break
            else: cl.append([q])
        for n, c in enumerate(cl):
            m = np.zeros((TH, TW), np.uint8)
            for q in c:
                cv2.fillPoly(m, [np.round(xy(q.exterior.coords) * 16).astype(np.int32)], 1, cv2.LINE_8, 4)
                for r in q.interiors: cv2.fillPoly(m, [np.round(xy(r.coords) * 16).astype(np.int32)], 0, cv2.LINE_8, 4)
            b = MultiPolygon(c).bounds if key != 'ca' else (-141, 41.7, -52.6, 76)
            (x0, y1), (x1, y0) = xy([(b[0], b[1])])[0], xy([(b[2], b[3])])[0]
            x0, y0, x1, y1 = int(x0), int(y0), max(int(x1) + 1, int(x0) + 3), max(int(y1) + 1, int(y0) + 3)
            if n == 0: cen[key] = [polys[0].representative_point().x, polys[0].representative_point().y] if polys[0].area < 400 else [polys[0].centroid.x, polys[0].centroid.y]
            ys, xs = np.nonzero(m)
            if not len(ys): continue
            if key in C:
                fl = cv2.imread(f'png/{key}.png')[..., :3]; fx = np.clip((xs - x0) / (x1 - x0), 0, .999) * 640; fy = np.clip((ys - y0) / (y1 - y0), 0, .999) * 480; tex[ys, xs] = fl[fy.astype(int), fx.astype(int)]
            else: tex[ys, xs] = (238, 232, 222)
            ids[ys, xs] = idx
    k = np.ones((3, 3), np.uint8); edge = ((cv2.dilate(ids, k) != ids) | (cv2.erode(ids, k) != ids)).astype(np.uint8); edge = cv2.dilate(edge, k) * 255
    np.savez('tex.npz', tex=tex, ids=ids, edge=edge); json.dump(cen, open('cen.json', 'w')); return tex, ids, edge, cen
TEX, IDS, EDGE, CEN = build()
for i in C: CEN.setdefault(i, {'tv': [179, -8], 'va': [12.4, 41.9], 'mc': [7.4, 43.7]}.get(i, [0, -89]))
TEXF = TEX.astype(np.float32)
clamp = lambda x: min(max(x, 0), 1); smooth = lambda x: clamp(x) ** 2 * (3 - 2 * clamp(x))
def back(x): x = clamp(x) - 1; return x * x * (2.7 * x + 1.7) + 1
CAM = [(0, -97, 36), (1.5, -82, 22), (2.5, -20, 8), (3.7, 18, 14), (4.5, 24, 20), (5.6, -38, 42), (6.6, -92, 44), (7.5, -20, 44), (8.4, 28, 42), (9.5, 62, 24), (10.4, 105, 20), (11.3, 174, 45), (12.6, 180, 47), (13.6, 264, 56), (15, 266, 58)]
def cam(t):   # Catmull-Rom through the keys, so the spin never jerks
    T = [c[0] for c in CAM]; j = max(0, min(len(T) - 2, int(np.searchsorted(T, t, 'right')) - 1)); q = clamp((t - T[j]) / (T[j + 1] - T[j])); r = []
    for a in (1, 2):
        p = [c[a] for c in CAM]; s = lambda i: 0 if i <= 0 or i >= len(p) - 1 else ((p[i + 1] - p[i]) / (T[i + 1] - T[i]) + (p[i] - p[i - 1]) / (T[i] - T[i - 1])) / 2 if (p[i + 1] - p[i]) * (p[i] - p[i - 1]) > 0 else 0
        h = T[j + 1] - T[j]; r.append(p[j] * (2 * q**3 - 3 * q * q + 1) + s(j) * h * (q**3 - 2 * q * q + q) + p[j + 1] * (3 * q * q - 2 * q**3) + s(j + 1) * h * (q**3 - q * q))
    return r
RED, NAVY = (.84, .07, .16), (.03, .10, .22)
COL = [(.0, .53, .27), None, (.06, .28, .72), RED, NAVY, RED]
JIT = {i: rnd.uniform(0, .28) for i in C}; FALL = {i: (rnd.uniform(-170, 170), rnd.uniform(-1.6, 1.6)) for i in C}
SS = 1.5
def proj(lon, lat, l0, p0):
    a, b, c = map(math.radians, (lon - l0, lat, p0)); return math.cos(b) * math.sin(a), math.cos(c) * math.sin(b) - math.sin(c) * math.cos(b) * math.cos(a), math.sin(c) * math.sin(b) + math.cos(c) * math.cos(b) * math.cos(a)
def globe(t, R, zoom=1):
    l0, p0 = cam(t); n = int(2 * R * SS) + 4; g = (np.arange(n) - (n - 1) / 2) / (R * SS); X, Y = np.meshgrid(g, -g); rr = X * X + Y * Y; vis = rr < 1
    x, y = X / zoom, Y / zoom; z = np.sqrt(np.clip(1 - x * x - y * y, 0, 1)); s, c = math.sin(math.radians(p0)), math.cos(math.radians(p0))
    lat = np.arcsin(np.clip(y * c + z * s, -1, 1)); lon = np.arctan2(x, z * c - y * s) + math.radians(l0)
    mx = ((lon / (2 * math.pi) + .5) % 1 * TW).astype(np.float32); my = ((.5 - lat / math.pi) * TH).astype(np.float32)
    col = cv2.remap(TEXF, mx, my, cv2.INTER_LINEAR, borderMode=cv2.BORDER_WRAP); idm = cv2.remap(IDS, mx, my, cv2.INTER_NEAREST, borderMode=cv2.BORDER_WRAP); ed = cv2.remap(EDGE, mx, my, cv2.INTER_LINEAR, borderMode=cv2.BORDER_WRAP).astype(np.float32) / 255
    A = np.zeros(256, np.float32); F = np.zeros(256, np.float32); K = np.zeros((256, 3), np.float32); A[250] = 1 - smooth((t - RT[0] - DM[0]) / .5)   # areas outside the 195 go with round 1
    for j, i in enumerate(ALL):
        k = DIED.get(i)
        if k is None: A[j + 1] = 1; continue
        q = t - RT[k] - DM[k] - JIT[i]; A[j + 1] = 1 - smooth(q / .35); F[j + 1] = clamp((q + .42) / .14) * .85
        rc = COL[k] or ((.98, .80, .05) if has(i, 'yellow') else (.05, .05, .05)); K[j + 1] = [v * 255 for v in rc[::-1]]
    a, f, kk = A[idm][..., None], F[idm][..., None], K[idm]; land = col * (1 - f) + kk * f; land = land * (1 - ed[..., None] * .75) + 255 * ed[..., None] * .75
    sea = OCEAN[None, None] * (1 + .10 * z[..., None]) * np.where((idm > 0)[..., None], .80, 1.0); im = sea * (1 - a) + land * a
    Z = np.sqrt(np.clip(1 - rr, 0, 1)); sh = np.clip(.58 + .5 * (Z * .8 - X * .3 + Y * .35), .45, 1.08)[..., None]; im = np.clip(im * sh, 0, 255)
    al = np.clip((1 - np.sqrt(rr)) * R * SS, 0, 1)[..., None]; out = np.dstack([im * al, al * 255]).astype(np.uint8); m = int(2 * R) + 3; out = cv2.resize(out, (m, m), interpolation=cv2.INTER_AREA)
    return out, m, l0, p0
FL = {}
def flag(i, w):
    q = max(8, int(math.ceil(w / 6) * 6))
    if (i, q) not in FL: s = cv2.resize(cv2.imread(f'png/{i}.png')[..., :3], (q, int(q * .75)), interpolation=cv2.INTER_AREA); FL[i, q] = cairo.ImageSurface.create_for_data(bytearray(np.dstack([s, np.full(s.shape[:2], 255, np.uint8)]).tobytes()), cairo.FORMAT_ARGB32, q, int(q * .75), q * 4)
    return FL[i, q], q
bg = cairo.ImageSurface(cairo.FORMAT_RGB24, W, H); cr = cairo.Context(bg); g = cairo.LinearGradient(0, 0, 0, H); g.add_color_stop_rgb(0, .80, .90, .97); g.add_color_stop_rgb(.5, .92, .96, .99); g.add_color_stop_rgb(1, .70, .83, .93); cr.set_source(g); cr.paint()
r = random.Random(5)
for _ in range(200): cr.arc(r.uniform(0, W), r.uniform(0, H), r.choice([2, 3, 4, 5]), 0, 7); cr.set_source_rgba(1, 1, 1, r.uniform(.35, .9)); cr.fill()
def text(cr, s, x, y, size, font='Anton', rgb=NAVY, bold=False, mx=1010, a=1):
    cr.select_font_face(font, 0, 1 if bold else 0); cr.set_font_size(size); w = cr.text_extents(s)[4]
    if w > mx: size *= mx / w; cr.set_font_size(size); w = mx
    cr.move_to(x - w / 2, y); cr.set_source_rgba(*rgb, a); cr.show_text(s); return w, size
def ribbon(cr, s, y, size, k=1, mx=960, rgb=RED, half=None):
    cr.save(); cr.translate(W / 2, y - size * .38); cr.scale(k, k); cr.translate(-W / 2, -(y - size * .38)); cr.select_font_face('Anton', 0, 0); cr.set_font_size(size); w = min(mx, cr.text_extents(s)[4]) / 2 + 34
    cr.rectangle(W / 2 - w, y - size * .98, 2 * w, size * 1.2); cr.set_source_rgb(*rgb); cr.fill()
    if half:   # yellow | black
        cr.set_font_size(size); wy = cr.text_extents('YELLOW ')[4]; cr.rectangle(W / 2 - w, y - size * .98, 34 + wy, size * 1.2); cr.set_source_rgb(.99, .82, .08); cr.fill()
        cr.move_to(W / 2 - w + 34, y); cr.set_source_rgb(*NAVY); cr.show_text('YELLOW'); cr.move_to(W / 2 - w + 34 + wy, y); cr.set_source_rgb(1, 1, 1); cr.show_text('OR BLACK')
    else: text(cr, s, W / 2, y, size, rgb=(1, 1, 1), mx=mx)
    cr.restore()
def star(cr, x, y, r): cr.new_path(); [cr.line_to(x + r * (1 if j % 2 == 0 else .40) * math.sin(j * math.pi / 5), y - r * (1 if j % 2 == 0 else .40) * math.cos(j * math.pi / 5)) for j in range(10)]; cr.close_path(); cr.fill()
def icon(cr, k, x, y, s):
    cr.save(); cr.translate(x, y); cr.scale(s, s)
    def disc(px, rgb, R=66): cr.new_path(); cr.arc(px, 0, R, 0, 7); cr.set_source_rgb(*rgb); cr.fill_preserve(); cr.set_source_rgb(1, 1, 1); cr.set_line_width(7); cr.stroke()
    if k in (0, 2): disc(0, COL[k])
    if k == 1: disc(-58, (.99, .82, .08), 56); disc(58, (.04, .04, .05), 56)
    if k == 3: cr.set_source_rgb(*RED); star(cr, -70, 0, 66); cr.rectangle(52, -58, 34, 116); cr.fill(); cr.rectangle(11, -17, 116, 34); cr.fill()
    if k == 4:
        cr.rectangle(-84, -60, 168, 120); cr.set_source_rgb(1, 1, 1); cr.fill(); cr.rectangle(-84, -60, 168, 60); cr.set_source_rgb(.62, .68, .76); cr.fill(); cr.rectangle(-84, -60, 168, 120); cr.set_source_rgb(*NAVY); cr.set_line_width(6); cr.stroke()
    if k == 5: disc(0, RED)
    cr.restore()
def put(cr, i, x, y, w, rot=0, a=1, name=False):
    s, q = flag(i, w); cr.save(); cr.translate(x, y); cr.rotate(rot); h = w * .75; cr.rectangle(-w / 2 - 2, -h / 2 - 2, w + 4, h + 4); cr.set_source_rgba(*NAVY, .6 * a); cr.fill(); cr.scale(w / q, w / q); cr.set_source_surface(s, -q / 2, -int(q * .75) / 2); cr.paint_with_alpha(a); cr.restore()
    if name: n = SHORT.get(C[i]['name'], C[i]['name']); text(cr, n, x, y + h / 2 + (40 if w > 150 else 23), 36 if w > 150 else 20, 'Overpass', bold=True, mx=w * 1.15, a=a)
def row(k):   # the last flags, named, under the globe
    L = sorted(LIVE[k], key=lambda i: C[i]['name'])
    if k == 5: L = ['jp', 'ca']
    n = len(L); rows = 2 if n > 10 else 1; per = math.ceil(n / rows); w = {18: 86, 10: 90, 2: 170}.get(n, 90); gap = {18: 112, 10: 102, 2: 330}.get(n, 100); y0 = {18: 1383, 10: 1440, 2: 1425}.get(n, 1440)
    return {i: (W / 2 + (j % per - (min(per, n - j // per * per) - 1) / 2) * gap, y0 + (j // per) * 104, w) for j, i in enumerate(L)}
ROW = {k: row(k) for k in (3, 4, 5)}
def frame(t):
    s = cairo.ImageSurface(cairo.FORMAT_RGB24, W, H); cr = cairo.Context(s); cr.set_source_surface(bg, 0, 0); cr.paint()
    k = max([i for i, r in enumerate(RT) if t >= r], default=-1); q = t - RT[k] if k >= 0 else 0; D = DM[max(k, 0)]; end = k == 5 and q > D + .75
    cnt = len(LIVE[k + 1]) if k >= 0 and q > D + .22 else len(LIVE[max(k, 0)])
    m = smooth((t - RT[2] - D - .45) / .5) * (1 - smooth((t - RT[5] - D - .5) / .5)); e = smooth((t - RT[5] - D - .5) / .9)
    R = 428 + (322 - 428) * m; R -= 26 * e; cy = 1118 + (1004 - 1118) * m - 30 * e
    cr.save(); cr.new_path(); rg = cairo.RadialGradient(W / 2, cy, R * .96, W / 2, cy, R * 1.12); rg.add_color_stop_rgba(0, .25, .55, .9, .55); rg.add_color_stop_rgba(1, .25, .55, .9, 0); cr.set_source(rg); cr.arc(W / 2, cy, R * 1.12, 0, 7); cr.fill(); cr.restore()
    im, n, l0, p0 = globe(t, R, 1 + .55 * e); cr.set_source_surface(cairo.ImageSurface.create_for_data(bytearray(im.tobytes()), cairo.FORMAT_ARGB32, n, n, n * 4), W / 2 - n / 2, cy - n / 2); cr.paint()
    if k >= 0:   # flags of the vanished fall off the globe
        for i in DIED:
            if DIED[i] != k: continue
            f = (q - D - JIT[i]) / .75
            if not 0 < f < 1: continue
            if k >= 3: x, y, w = ROW[k][i]
            else:
                x, y, z = proj(*CEN[i], l0, p0); w = 92
                if z < .12: continue
                x, y = W / 2 + x * R, cy - y * R
            put(cr, i, x + FALL[i][0] * f, y - 120 * f + 1250 * f * f, w * (.7 + .3 * clamp(f * 6)), FALL[i][1] * f)
    kk = 3 if k == 2 and q > D + .55 else k if k >= 3 else None
    if kk is not None and not end:
        a0 = clamp((q - D - .55) / .3) if k == 2 else 1; nx = ROW.get(kk + 1); mv = smooth((q - D - .5) / .4) if k >= 3 else 0
        for i, (x, y, w) in ROW[kk].items():
            if k >= 3 and DIED.get(i) == k and q > D + JIT[i]: continue
            if k >= 3 and nx and i in nx: x, y, w = [u + (v - u) * mv for u, v in zip((x, y, w), nx[i])]
            put(cr, i, x, y, w, a=a0 * (1 - clamp((q - D - .5) / .2) if k == 5 else 1), name=True)
            if k >= 3 and DIED.get(i) == k and q > D - .35: cr.rectangle(x - w / 2, y - w * .375, w, w * .75); cr.set_source_rgba(*RED, .55 * clamp((q - D + .35) / .15)); cr.fill()
    if not end: text(cr, 'YOUR COUNTRY VANISHES', W / 2, 210, 112); text(cr, 'IF ITS FLAG HAS' + ('…' if k < 0 else ''), W / 2, 312, 76)
    else: text(cr, 'THE LAST COUNTRY', W / 2, 210, 112); text(cr, 'ON EARTH IS', W / 2, 312, 76)
    if end: ribbon(cr, 'CANADA', 440, 112, .6 + .4 * back((q - D - .75) / .25))
    elif k >= 0: ribbon(cr, NAME[k], 440, 104, .6 + .4 * back(q / .22), rgb=COL[k] or (.05, .05, .06), half=k == 1)
    else: ribbon(cr, 'WHO’S LAST?', 440, 104)
    if not end:
        x, y, rr = (770 if k >= 0 else W / 2), 582, 72
        if k >= 0: icon(cr, k, 330, 582, .7 + .3 * back(q / .25))
        cr.new_path(); cr.arc(x, y, rr + 14, 0, 7); cr.set_source_rgb(*NAVY); cr.fill(); cr.arc(x, y, rr, 0, 7); cr.set_line_width(13); cr.set_source_rgba(1, 1, 1, .2); cr.stroke()
        cr.arc(x, y, rr, -math.pi / 2, -math.pi / 2 + 2 * math.pi * cnt / 195); cr.set_source_rgb(*RED); cr.stroke(); text(cr, str(cnt), x, y + 20, 64, rgb=(1, 1, 1)); text(cr, 'left', x, y + 48, 25, 'Overpass', rgb=(1, 1, 1), bold=True)
    else:
        a = clamp((q - D - 1.05) / .3); text(cr, 'Sorry, eh.', W / 2, 610, 110, rgb=NAVY, a=a); text(cr, 'Which round got yours?', W / 2, 1548, 56, 'Overpass', bold=True, a=a)
    text(cr, '193 UN members + Vatican City and Palestine. Any amount of a colour counts, even in a crest. Flags: flag-icons. Map: Natural Earth.', W / 2, 1850, 20, 'Overpass', mx=1000)
    return s
if __name__ == '__main__':
    if len(sys.argv) > 1:
        for v in sys.argv[1:]: frame(float(v)).write_to_png(f'g_{v}.png')
        sys.exit()
    from scipy.io import wavfile
    sr = 48000; a = np.zeros(int(sr * DUR)); T = lambda d: np.arange(int(d * sr)) / sr
    def add(t0, s): j = int(t0 * sr); s = s[:len(a) - j]; a[j:j + len(s)] += s
    for n, r0 in enumerate(RT):
        z = T(.3); add(r0, np.sin(2 * np.pi * (62 * z + 3 * (1 - np.exp(-30 * z)))) * np.exp(-z * 13) * .9); o = min(26, len(LIVE[n]) - len(LIVE[n + 1]))
        for j in range(o): z = T(.07); f = 980 * 2 ** (-j / 14); add(r0 + DM[n] + .4 * j / o, np.sin(2 * np.pi * f * z) * np.exp(-z * 60) * .28)
    z = T(.5); [add(RT[5] + DM[5] + .8, np.sin(2 * np.pi * f * z) * np.exp(-z * 7) * .25) for f in (523, 659, 784)]
    wavfile.write('fx_globe.wav', sr, (np.tanh(a) * 26000).astype(np.int16))
    p = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'bgra', '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-', '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '18', '-pix_fmt', 'yuv420p', 'video_globe.mp4'], stdin=subprocess.PIPE)
    for i in range(int(DUR * FPS)): s = frame(i / FPS); s.flush(); p.stdin.write(bytes(s.get_data()))
    p.stdin.close(); p.wait()
