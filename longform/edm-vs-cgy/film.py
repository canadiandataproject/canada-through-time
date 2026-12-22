"""Edmonton vs Calgary, long-form rough cut (1920x1080, 30 fps). Captions stand in for Tyson's narration.
    python3 film.py list | stills | part K OF"""
import json, math, os, subprocess, sys
import cv2, numpy as np
from PIL import Image, ImageDraw, ImageFont
W, H, FPS = 1920, 1080, 30
FT = "/usr/share/fonts/truetype/google-fonts/ofl/opensans/OpenSans[wdth,wght].ttf"
_f = {}
def font(s, wght=700, wdth=100):
    if (s, wght, wdth) not in _f:
        f = ImageFont.truetype(FT, s); ax = [a['name'] for a in f.get_variation_axes()]
        f.set_variation_by_axes([wdth if b'idth' in (n if isinstance(n, bytes) else n.encode()) else wght for n in ax]); _f[(s, wght, wdth)] = f
    return _f[(s, wght, wdth)]
EDM, CAL, INK, WHITE = (52, 130, 246), (226, 48, 56), (12, 17, 27), (255, 255, 255)
NAME = {'E': ('EDMONTON', EDM), 'C': ('CALGARY', CAL)}
META = json.load(open('meta.json'))
POP = {'C': {1901: 4091, 1906: 11967, 1911: 43704, 1916: 56514, 1921: 63305, 1926: 65291, 1931: 83761, 1936: 83407, 1941: 88904, 1946: 100044, 1951: 129060, 1956: 181780, 1961: 249641, 1966: 330575, 1971: 403319, 1976: 469917, 1981: 592743, 1986: 636107, 1991: 710795, 1996: 768082, 2001: 878866, 2006: 988193, 2011: 1096833, 2016: 1239220, 2021: 1306784},
       'E': {1901: 2626, 1906: 11167, 1911: 24900, 1916: 53846, 1921: 58821, 1926: 65163, 1931: 79197, 1936: 85774, 1941: 93817, 1946: 113116, 1951: 159631, 1956: 226002, 1961: 281027, 1966: 376925, 1971: 438152, 1976: 461361, 1981: 532246, 1986: 573982, 1991: 616741, 1996: 616306, 2001: 666104, 2006: 730372, 2011: 812201, 2016: 932546, 2021: 1010899}}
YR = sorted(POP['C'])
lead = ['C' if POP['C'][y] > POP['E'][y] else 'E' for y in YR]
assert [YR[i] for i in range(1, len(YR)) if lead[i] != lead[i - 1]] == [1936, 1976] and lead[0] == 'C'   # the lead changes hands twice
assert 2.7 < POP['E'][1971] / POP['E'][1951] < 2.8
# ---------- the script: (kind, dict). cap = narration line; every shot lasts as long as its line takes to say
S = []
def ph(img, cap, who=None, year=None, **k): S.append(dict(kind='photo', img=img, cap=cap, who=who, year=year, **k))
def ch(a, b, cap, **k): S.append(dict(kind='chart', a=a, b=b, cap=cap, **k))
def sec(n, t, img): S.append(dict(kind='sec', img=img, title=t, n=n, dur=2.6, cap=''))
ph('cal23', 'This is Calgary.', 'C', 'NOW', dur=2.6); ph('edmnight', 'This is Edmonton.', 'E', 'NOW', dur=2.6)
ph('fc78', 'In 1878, Calgary was this.', 'C', 1878); ph('fe70', 'And around 1870, Edmonton was this.', 'E', 1870)
S.append(dict(kind='map', mode='dots', cap='Two cities, one province, about 280 kilometres apart.'))
ph('aer21', "They've been racing each other for more than a century.", 'C', None); ph('edmdusk', 'And the lead has changed hands twice.', 'E', None)
S.append(dict(kind='title', dur=4.0, cap=''))
sec(1, 'Two rivers', 'edmval')
ph('kane', 'Edmonton came first. Fur traders set up here in 1795, on the North Saskatchewan River.', 'E', 1795, note='Painting by Paul Kane, 1849–56')
ph('cal89', 'Calgary started eighty years later, in 1875, as a police fort where the Bow meets the Elbow.', 'C', 1875, note='Photo: Calgary from the Elbow River, 1889')
ph('daw', 'But people had been living and gathering along both rivers for thousands of years before either fort.', None, None)
S.append(dict(kind='map', mode='cpr', cap='Then the railway showed up. In 1883, the Canadian Pacific took the southern route, straight to Calgary.'))
S.append(dict(kind='map', mode='ce', cap="Edmonton's line came in 1891, and it stopped on the wrong side of the river."))
ph('bar89', 'That gave Calgary an eight-year head start.', 'C', 1889)
sec(2, 'The boom', 'av8')
ch(1901, 1906, "In 1901, Calgary had about 4,100 people. Edmonton had 2,600.")
ph('leg06', 'Then Edmonton won something bigger. In 1905, it became the capital of a brand new province.', 'E', 1906, note="Alberta's first legislature, 1906")
ph('legfort', "This is the new Legislature in 1914, with the old fur trade fort still sitting below it.", 'E', 1914)
ph('av8', 'Calgary was booming too. This is Eighth Avenue around 1908.', 'C', 1908)
ph('jas10', 'And this is Jasper Avenue in Edmonton in 1910.', 'E', 1910)
ph('hlbtrain', 'In 1913, the High Level Bridge finally carried the trains across the river, right into downtown.', 'E', 1913, note='Photo taken decades later')
ph('stam12', "Calgary's big idea? A rodeo. The first Stampede was in 1912.", 'C', 1912)
ch(1906, 1931, 'By 1931, Calgary was still ahead. But only just.')
sec(3, 'Edmonton takes the lead', 'jas62')
ch(1931, 1946, 'By the 1936 census, Edmonton was in front.')
ph('led1', 'Then came February 13, 1947. Imperial Oil had drilled 133 dry holes. This one, near Leduc, was not dry.', 'E', 1947, note='The day Leduc No. 1 came in')
ph('led2', "It set off Alberta's oil boom, just south of Edmonton.", 'E', 1947)
ph('jello', 'Edmonton took off. This crowd turned out in 1951 for a trainload of Jell-O.', 'E', 1951)
ph('jas62', 'By 1962, Jasper Avenue looked like this.', 'E', 1962)
ch(1946, 1971, 'In twenty years, Edmonton grew to more than two and a half times its size.')
ph('petro', 'But there was a catch. The oil was near Edmonton. A lot of the head offices were already in Calgary, and they stayed there.', 'C', 1955, note='Petroleum technician class, Calgary, 1955')
sec(4, 'Calgary takes it back', 'cal78')
ph('tow70', 'In 1968, Calgary put up its tower: 191 metres, the tallest structure in Canada outside Toronto.', 'C', 1970)
ph('cal78', 'Then came the office towers. This is 1978.', 'C', 1978)
ch(1966, 1981, 'By 1976, Calgary had the lead back. It has kept it ever since.')
ph('lrt78', "Edmonton wasn't sitting still. In 1978 it opened a light rail line, three years before Calgary.", 'E', 1978)
ph('wem', 'In 1981 came West Edmonton Mall. It was the biggest mall in the world until 2004.', 'E', 1981, note='Photo: 2008')
ph('wem2', 'With an indoor pirate ship. Obviously.', 'E', None, note='Photo: 2008')
ph('saddle', 'Calgary built the Saddledome in 1983, shaped like a saddle. Also obviously.', 'C', 1983, note='Photo: 2017')
ph('cop', 'And in 1988, the whole world came to Calgary for the Winter Olympics.', 'C', 1988, note='Canada Olympic Park, photo: 2017')
sec(5, 'From space', 'aer21')
S.append(dict(kind='sat', y0=1975, y1=1975.01, cap="Here's both cities from space, at the same scale. Black is everything built by 1975."))
S.append(dict(kind='sat', y0=1975, y1=2020, dur=11, cap='And this is everything they added since.'))
S.append(dict(kind='sat', y0=2020, y1=2020, big=True, cap='Both cities more than doubled. And on the ground, Edmonton is the bigger one.'))
sec(6, 'Then and now', 'legfort')
S.append(dict(kind='wipe', a='cal78', b='cal23', ya=1978, yb=2023, who='C', dur=6.5, cap='Downtown Calgary, forty-five years apart.'))
S.append(dict(kind='wipe', a='jas10', b='jasnow', ya=1910, yb=2016, who='E', dur=6.5, cap='Jasper Avenue, a century apart.'))
S.append(dict(kind='wipe', a='legfort', b='legnow', ya=1914, yb=2024, who='E', dur=6.5, cap='And the Legislature. The fort is gone, but the dome has barely changed.'))
sec(7, 'What they built, and what they kept', 'peace')
ph('stan', "Edmonton's Stantec Tower: 251 metres, the tallest building in Canada outside Toronto.", 'E', 'completed 2019')
ph('peace', "Calgary's Peace Bridge, over the Bow River.", 'C', 'opened 2012')
ph('mutt', "Edmonton's glass pyramids, the Muttart Conservatory.", 'E', 'opened 1976')
ph('lib', "Calgary's Central Library, built right over a train line.", 'C', 'opened 2018')
ph('edmval', "And the best part of Edmonton isn't a building. It's the river valley, the largest stretch of urban parkland in the country.", 'E', None)
ph('nose', 'Calgary kept its prairie. This is Nose Hill, surrounded by the city.', 'C', None)
sec(8, 'So who won?', 'edmnight')
ch(1901, 2021, 'By people, Calgary: 1.31 million to 1.01 million.', slow=True)
ph('princes', 'Count the whole metro areas and it gets close: 1.48 million to 1.42 million.', 'C', None)
ph('edmdusk', 'But Edmonton covers more ground, has the taller tower, and got the capital.', 'E', None)
S.append(dict(kind='end', dur=7.0, cap=''))
for s in S:
    if 'dur' not in s: s['dur'] = max(3.0, len(s['cap'].split()) / 2.45 + .9)
    s['n_f'] = round(s['dur'] * FPS)
t = 0
for s in S: s['t0'] = t; t += s['n_f']
TOTAL = t
# ---------- drawing helpers
def ease(x): x = min(1, max(0, x)); return x * x * (3 - 2 * x)
def layer(): return Image.new('RGBA', (W, H), (0, 0, 0, 0))
def prep(im):
    a = np.asarray(im).astype(np.float32); al = a[..., 3:] / 255; ys, xs = np.nonzero(a[..., 3]);
    if len(ys) == 0: return None
    y0, y1, x0, x1 = ys.min(), ys.max() + 1, xs.min(), xs.max() + 1
    return (y0, y1, x0, x1, (a[y0:y1, x0:x1, 2::-1] * al[y0:y1, x0:x1]).astype(np.uint8), (255 - a[y0:y1, x0:x1, 3]).astype(np.uint8))
def over(fr, L, k=1.):
    if L is None or k <= 0: return
    y0, y1, x0, x1, c, ia = L; r = fr[y0:y1, x0:x1]
    m = cv2.add(cv2.multiply(r, cv2.merge([ia] * 3), scale=1 / 255), c)
    fr[y0:y1, x0:x1] = m if k >= 1 else cv2.addWeighted(r, 1 - k, m, k, 0)
def wrap(d, s, f, w):
    L, c = [], ''
    for x in s.split():
        if d.textlength((c + ' ' + x).strip(), font=f) > w: L.append(c); c = x
        else: c = (c + ' ' + x).strip()
    return L + [c]
def caption(im, s):
    if not s: return
    d = ImageDraw.Draw(im); f = font(46, 650); L = wrap(d, s, f, 1300); assert len(L) <= 3, s
    if len(L) > 1: L = wrap(d, s, f, max(d.textlength(s, font=f) / len(L) * 1.12, 500)) if len(wrap(d, s, f, d.textlength(s, font=f) / len(L) * 1.12)) == len(L) else L
    w = max(d.textlength(x, font=f) for x in L); h = 62 * len(L) + 34; y = H - 62 - h
    d.rounded_rectangle([W / 2 - w / 2 - 34, y, W / 2 + w / 2 + 34, y + h], 18, fill=(*INK, 214))
    for i, x in enumerate(L): d.text((W / 2, y + 17 + 62 * i + 31), x, font=f, fill=WHITE, anchor='mm')
def tag(im, who, year, note=None, credit=None):
    d = ImageDraw.Draw(im); x = 60
    if who:
        n, c = NAME[who]; f = font(54, 800, 78); w = d.textlength(n, font=f); d.rounded_rectangle([x, 56, x + w + 48, 132], 12, fill=(*c, 255)); d.text((x + 24, 94), n, font=f, fill=WHITE, anchor='lm'); x += w + 72
    if year: d.text((x, 94), str(year), font=font(92 if not isinstance(year, str) or year == 'NOW' else 60, 800, 78), fill=WHITE, anchor='lm', stroke_width=5, stroke_fill=(*INK, 230))
    if note: d.text((62, 168), note, font=font(30, 600), fill=WHITE, anchor='lm', stroke_width=3, stroke_fill=(*INK, 220))
    if credit: d.text((W - 24, H - 22), credit, font=font(20, 500), fill=(255, 255, 255, 235), anchor='rm', stroke_width=2, stroke_fill=(*INK, 200))
def rough(im): d = ImageDraw.Draw(im); d.text((W - 36, 40), 'ROUGH CUT · captions = your narration', font=font(24, 600), fill=(255, 255, 255, 215), anchor='rm', stroke_width=2, stroke_fill=(*INK, 200))
def credit(k):
    m = META[k]; by = m['by'] or 'Unknown'; by = by[:46]; lic = {'No restrictions': 'no known restrictions'}.get(m['lic'], m['lic']); return f"{by} · {lic} · Wikimedia Commons"
CROP = {'kane': (0, 0, 1, 1), 'stam12': (.02, .02, .98, .9), 'av8': (.02, .09, .98, .97), 'cal89': (0, 0, 1, .9), 'fc78': (.01, .02, .99, .93)}   # trim borders and print edges
FOC = {'led2': (.5, .62), 'tow70': (.5, .5), 'jas62': (.5, .55), 'mutt': (.5, .6), 'princes': (.5, .45), 'stan': (.5, .3), 'fc78': (.5, .55), 'fe70': (.5, .45), 'edmnight': (.5, .45), 'petro': (.5, .4), 'legnow': (.5, .5), 'cop': (.5, .5), 'wem': (.5, .4)}
_i = {}
def img(k):
    if k not in _i:
        a = cv2.imread(f'img/{k}.jpg'); h, w = a.shape[:2]; c = CROP.get(k, (0, 0, 1, 1)); a = a[int(c[1] * h):int(c[3] * h), int(c[0] * w):int(c[2] * w)]
        h, w = a.shape[:2]; z = max(W / w, H / h) * 1.14; a = cv2.resize(a, (math.ceil(w * z), math.ceil(h * z)), interpolation=cv2.INTER_AREA if z < 1 else cv2.INTER_CUBIC)
        if len(_i) > 6: _i.pop(next(iter(_i)))
        _i[k] = a
    return _i[k]
def pan(k, u, seed=0):
    """Slow push or pull with a small drift; always covers the frame."""
    a = img(k); h, w = a.shape[:2]; fx, fy = FOC.get(k, (.5, .5)); q = u if seed % 2 == 0 else 1 - u; z = (1 + .12 * q) * max(W / w, H / h)
    vw, vh = W / z, H / z; cx = vw / 2 + (w - vw) * min(1, max(0, fx + (.18 if seed % 3 else -.18) * (u - .5))); cy = vh / 2 + (h - vh) * fy
    return cv2.warpAffine(a, np.float32([[z, 0, W / 2 - z * cx], [0, z, H / 2 - z * cy]]), (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
SH = np.ones((H, 1, 1), np.float32); yy = np.arange(H); SH[:, 0, 0] = 1 - .42 * np.clip((220 - yy) / 220, 0, 1) - .30 * np.clip((yy - 820) / 260, 0, 1)
SH8 = np.repeat(np.repeat((SH * 255).astype(np.uint8), W, 1), 3, 2)
def shade(fr): return cv2.multiply(fr, SH8, scale=1 / 255)
# ---------- chart
def chart(s, u):
    fr = np.empty((H, W, 3), np.uint8); fr[:] = (34, 24, 16); full = s['a'] == 1901 and s['b'] == 2021
    y = s['a'] + (s['b'] - s['a']) * ease(min(1, u / (.8 if full else .62))); X0, X1, Y0, Y1 = 190, 1500, 790, 200
    a0 = 1901 if full else min(s['a'], max(1901, s['b'] - 30)); f = lambda c, t: float(np.interp(t, YR, [POP[c][q] for q in YR]))
    span = max(8, y - a0) if not full else max(8, y - a0); top = max(f('C', y), f('E', y)) * 1.18; px = lambda t: X0 + (t - a0) / span * (X1 - X0); py = lambda v: Y0 - v / top * (Y0 - Y1)
    im = Image.new('RGB', (W, H)); st = next(q for q in (1000, 2000, 5000, 10000, 20000, 50000, 100000, 200000, 500000) if top / q <= 5.5)
    for v in np.arange(0, top, st): cv2.line(fr, (X0, int(py(v))), (X1, int(py(v))), (66, 52, 40), 2)
    for c, col in (('E', EDM), ('C', CAL)):
        ts = np.append(np.arange(a0, y, .25), y); pts = np.int32([[px(t) * 16, py(f(c, t)) * 16] for t in ts]); cv2.polylines(fr, [pts], False, col[::-1], 12, cv2.LINE_AA, 4); cv2.circle(fr, (int(px(y)), int(py(f(c, y)))), 15, col[::-1], -1, cv2.LINE_AA)
    im = Image.fromarray(fr[..., ::-1]); d = ImageDraw.Draw(im)
    for v in np.arange(st, top, st): d.text((X0 - 18, py(v)), f"{v / 1e6:g}M" if v >= 1e6 else f"{v / 1000:g}K", font=font(30, 600), fill=(170, 182, 198), anchor='rm')
    d.text((X0, 96), 'City population', font=font(54, 800, 85), fill=WHITE, anchor='lm'); d.text((X1 + 300, 150), str(int(y + 1e-3)), font=font(130, 800, 78), fill=WHITE, anchor='rm')
    vals = sorted(((py(f(c, y)), c) for c in 'CE')); ys = [vals[0][0], vals[1][0]]; g = 118 - (ys[1] - ys[0])
    if g > 0: ys = [ys[0] - g / 2, ys[1] + g / 2]
    for (_, c), yy_ in zip(vals, ys):
        d.text((X1 + 34, yy_ - 28), NAME[c][0].title(), font=font(40, 800, 85), fill=NAME[c][1], anchor='lm'); d.text((X1 + 34, yy_ + 22), f"{round(f(c, y)):,}" if y >= s['b'] - 1e-3 else f"{round(f(c, y), -2 if y < 1945 else -3):,.0f}", font=font(50, 800, 85), fill=WHITE, anchor='lm')
    d.text((X0, 838), 'Census of Canada, city limits. Straight lines between censuses.', font=font(22, 500), fill=(150, 162, 178), anchor='lm')
    return np.asarray(im)[..., ::-1].copy()
# ---------- map
_m = {}
def mapbase():
    if _m: return _m
    from pyproj import Transformer
    from shapely.geometry import shape, box
    NE = '/home/claude/canada-through-time/data/raw/naturalearth/'; T = Transformer.from_crs(4326, "+proj=laea +lat_0=52.3 +lon_0=-113.6 +units=km", always_xy=True); z = 1.55
    P = lambda lo, la: (lambda q: (W / 2 + 120 + q[0] * z, H / 2 - 70 - q[1] * z))(T.transform(lo, la)); im = Image.new('RGB', (W * 2, H * 2), (30, 42, 58)); d = ImageDraw.Draw(im); bb = box(-130, 44, -96, 60)
    def polys(g): g = g.intersection(bb).segmentize(.3) if not g.is_empty else g; return [q for q in getattr(g, 'geoms', [g]) if q.geom_type == 'Polygon' and len(q.exterior.coords) > 3]
    for f in json.load(open(NE + 'ne_10m_admin_1_states_provinces.geojson'))['features']:
        p = f['properties']
        if p['admin'] not in ('Canada', 'United States of America'): continue
        ab = p['name'] == 'Alberta'
        for q in polys(shape(f['geometry']).simplify(.01)): d.polygon([tuple(2 * v for v in P(*c[:2])) for c in q.exterior.coords], fill=(70, 92, 112) if ab else (42, 57, 74), outline=(120, 142, 162) if ab else (58, 74, 92), width=6 if ab else 3)
    for n, w, c in (('ne_50m_rivers_lake_centerlines', 5, (110, 170, 210)),):
        for f in json.load(open(NE + n + '.geojson'))['features']:
            if not f['geometry']: continue
            g = shape(f['geometry']).intersection(bb)
            for q in getattr(g, 'geoms', [g]):
                if q.geom_type == 'LineString' and len(q.coords) > 1: d.line([tuple(2 * v for v in P(*x[:2])) for x in q.coords], fill=c, width=w, joint='curve')
    dist = math.dist(T.transform(-113.4938, 53.5461), T.transform(-114.0719, 51.0447)); assert 275 < dist < 285, dist
    _m.update(bg=np.asarray(im.resize((W, H), Image.LANCZOS))[..., ::-1].copy(), P=P); return _m
CPR = [(-97.1, 49.9), (-101.3, 49.85), (-104.6, 50.45), (-107.8, 50.29), (-110.68, 50.04), (-112.4, 50.75), (-114.07, 51.045), (-115.57, 51.18), (-116.3, 51.45), (-117.2, 51.3), (-118.2, 50.99)]; CE = [(-114.07, 51.045), (-113.95, 51.8), (-113.81, 52.27), (-113.6, 52.67), (-113.37, 52.97), (-113.497, 53.515)]
def mapf(s, u):
    M = mapbase(); fr = M['bg'].copy(); P = M['P']
    def rail(pts, k, col):
        q = np.array([P(*c) for c in pts]); L = np.r_[0, np.cumsum(np.hypot(*np.diff(q, axis=0).T))]; t_ = np.linspace(0, L[-1] * k, 200); r = np.int32(np.c_[np.interp(t_, L, q[:, 0]), np.interp(t_, L, q[:, 1])] * 16)
        cv2.polylines(fr, [r], False, (20, 14, 10), 16, cv2.LINE_AA, 4); cv2.polylines(fr, [r], False, col, 9, cv2.LINE_AA, 4)
    if s['mode'] != 'dots': rail(CPR, ease(u / .7) if s['mode'] == 'cpr' else 1, (90, 220, 250))
    if s['mode'] == 'ce': rail(CE, ease(u / .6), (240, 240, 245))
    im = Image.fromarray(fr[..., ::-1]); d = ImageDraw.Draw(im)
    for c, lo, la in (('E', -113.4938, 53.5461), ('C', -114.0719, 51.0447)):
        x, y = P(lo, la); d.ellipse([x - 17, y - 17, x + 17, y + 17], fill=NAME[c][1], outline=WHITE, width=5); d.text((x - 36, y - 6), NAME[c][0], font=font(60, 800, 78), fill=WHITE, anchor='rm', stroke_width=6, stroke_fill=NAME[c][1])
    if s['mode'] == 'dots':
        a, b = P(-113.4938, 53.5461), P(-114.0719, 51.0447); d.text(((a[0] + b[0]) / 2 + 40, (a[1] + b[1]) / 2), '280 km', font=font(54, 800, 85), fill=WHITE, anchor='lm')
    if s['mode'] == 'cpr': d.text((1230, 640), 'Canadian Pacific, 1883', font=font(44, 750, 85), fill=(250, 220, 90), anchor='lm', stroke_width=4, stroke_fill=INK)
    if s['mode'] == 'ce': d.text((1120, 480), 'Calgary & Edmonton Railway, 1891', font=font(44, 750, 85), fill=WHITE, anchor='lm', stroke_width=4, stroke_fill=INK)
    d.text((W - 24, H - 22), 'Natural Earth. Rail routes simplified.', font=font(20, 500), fill=(190, 200, 212), anchor='rm'); return np.asarray(im)[..., ::-1].copy()
# ---------- satellite growth
_s = {}
def sat():
    if _s: return _s
    from scipy.ndimage import distance_transform_edt
    Ep = json.load(open('s.json'))['epochs']
    for c, slug in (('E', 'edmonton'), ('C', 'calgary')):
        ep = np.array(Image.open(slug + '.png')); n = ep.shape[0]; ap = np.full(ep.shape, np.inf, np.float32); ap[ep == 1] = 1975
        for k in range(2, 7):
            m = ep == k; dd = distance_transform_edt(~((ep >= 1) & (ep < k))); r = dd[m].argsort().argsort() / max(1, m.sum() - 1); ap[m] = Ep[k - 2] + (Ep[k - 1] - Ep[k - 2]) * (.04 + .96 * r)
        rel = np.array(Image.open(slug + '_relief.png').convert('L').resize((n, n), Image.LANCZOS), np.float32) / 255; wat = np.array(Image.open(slug + '_water.png').convert('L').resize((n, n))) > 100
        land = np.array((226, 233, 238), np.float32) * (.74 + .3 * rel[..., None]); land[wat] = (118, 176, 214); o = (n - 560) // 2; w_ = np.s_[o:o + 560, o:o + 560]; ep, ap, land = ep[w_], ap[w_], land[w_]; n = 560   # same 56 km square for both cities
        full = [int(((ep >= 1) & (ep <= k)).sum()) for k in range(1, 7)]
        _s[c] = dict(ep=ep, ap=ap, land=np.clip(land, 0, 255).astype(np.uint8), full=full, n=n)
    assert _s['E']['n'] == _s['C']['n'] and [round(_s[c]['full'][i] / 100) for c in 'EC' for i in (0, 5)] == [172, 376, 149, 321], [_s[c]['full'] for c in 'EC']
    return _s
def satf(s, u):
    Q = sat(); y = s['y0'] + (s['y1'] - s['y0']) * min(1, u / .86); fr = np.empty((H, W, 3), np.uint8); z = 2.0
    for j, (c, a, b) in enumerate((('E', (150, 195, 255), (24, 84, 214)), ('C', (255, 170, 160), (200, 22, 34)))):
        q = Q[c]; im = q['land'].copy(); on = q['ap'] <= y + 1e-4; k = np.clip((q['ap'][on] - 1975) / 45, 0, 1)[:, None]; im[on] = np.where(k <= 0, np.float32((16, 18, 24)), np.float32(b) + (np.float32(a) - np.float32(b)) * (1 - k) * .55).astype(np.uint8)
        n = q['n']; w, h = 480, 540; o = im[n // 2 - h // 2:n // 2 + h // 2, n // 2 - w // 2:n // 2 + w // 2]; fr[:, j * 960:(j + 1) * 960] = cv2.resize(o, (960, 1080), interpolation=cv2.INTER_NEAREST)[..., ::-1]
    fr[:, 957:963] = 255; im = Image.fromarray(fr[..., ::-1]); d = ImageDraw.Draw(im, 'RGBA')
    for j, c in enumerate('EC'):
        X = j * 960 + 40; ar = float((Q[c]['ap'] <= y + 1e-4).sum()) / 100; d.rounded_rectangle([X, 40, X + 400, 220], 18, fill=(*INK, 225)); d.text((X + 26, 84), NAME[c][0], font=font(50, 800, 78), fill=NAME[c][1] if c == 'C' else (110, 170, 255), anchor='lm'); d.text((X + 26, 160), f"{ar:.0f} km²", font=font(84, 800, 78), fill=WHITE, anchor='lm')
        if s.get('big'): d.text((X + 420, 160), f"×{Q[c]['full'][5] / Q[c]['full'][0]:.1f} since 1975", font=font(48, 800, 85), fill=WHITE, anchor='lm', stroke_width=5, stroke_fill=INK)
    d.rounded_rectangle([W / 2 - 120, 236, W / 2 + 120, 346], 30, fill=(*INK, 255)); d.text((W / 2, 291), str(int(y + 1e-3)), font=font(80, 800, 78), fill=WHITE, anchor='mm')
    d.text((W - 24, H - 22), 'EU JRC GHS-BUILT-S. Built-up = 100 m squares at least 20% buildings, counted in a 56 km square. Years between 5–15-year steps are filled in.', font=font(20, 600), fill=INK, anchor='rm', stroke_width=3, stroke_fill=(255, 255, 255, 220)); return np.asarray(im.convert('RGB'))[..., ::-1].copy()
# ---------- one frame of one scene
_t = {}
def txt(i):
    if i not in _t:
        s = S[i]; im = layer(); k = s['kind']
        if k == 'photo': tag(im, s['who'], s['year'], s.get('note'), credit(s['img']))
        if k == 'wipe': tag(im, s['who'], None, None, credit(s['a']) + '   |   ' + credit(s['b']))
        if k == 'sec':
            d = ImageDraw.Draw(im); d.rectangle([0, 0, W, H], fill=(*INK, 165)); d.text((W / 2, 440), str(s['n']), font=font(150, 800, 78), fill=WHITE, anchor='mm'); d.text((W / 2, 600), s['title'], font=font(112, 800, 82), fill=WHITE, anchor='mm')
        caption(im, s['cap']); rough(im)
        if len(_t) > 3: _t.clear()
        _t[i] = prep(im)
    return _t[i]
def scene(i, f):
    s = S[i]; u = f / max(1, s['n_f'] - 1); k = s['kind']
    if k == 'photo': fr = shade(pan(s['img'], u, i))
    elif k == 'sec': fr = pan(s['img'], u, i)
    elif k == 'chart': fr = chart(s, u)
    elif k == 'map': fr = mapf(s, u)
    elif k == 'sat': fr = satf(s, u)
    elif k == 'wipe':
        a, b = shade(pan(s['a'], .5 * u, 0)), shade(pan(s['b'], .5 * u, 0)); x = int(W * (1 - ease((u - .28) / .42))); fr = a; fr[:, x:] = b[:, x:];
        if 0 < x < W: fr[:, max(0, x - 4):x + 4] = 255
        im = Image.fromarray(fr[..., ::-1]); d = ImageDraw.Draw(im); q = lambda v: dict(font=font(110, 800, 78), fill=WHITE, stroke_width=6, stroke_fill=INK, anchor=v)
        if x > 760: d.text((430, 98), str(s['ya']), **q('lm'))
        if x < W - 560: d.text((W - 60, 150), str(s['yb']), **q('rm'))
        fr = np.asarray(im)[..., ::-1].copy()
    elif k in ('title', 'end'):
        a, b = pan('edmnight', u, 0), pan('cal23', u, 1); fr = np.empty_like(a); fr[:, :960] = a[:, 480:1440]; fr[:, 960:] = b[:, 480:1440]; fr = cv2.convertScaleAbs(fr, alpha=.62); fr[:, 956:964] = 255; im = Image.fromarray(fr[..., ::-1]); d = ImageDraw.Draw(im); o = 90 * (1 - ease(u * 6))
        d.text((480 - o, 470), 'EDMONTON', font=font(150, 800, 78), fill=WHITE, anchor='mm', stroke_width=8, stroke_fill=EDM); d.text((1440 + o, 470), 'CALGARY', font=font(150, 800, 78), fill=WHITE, anchor='mm', stroke_width=8, stroke_fill=CAL)
        d.ellipse([W / 2 - 78, 392, W / 2 + 78, 548], fill=WHITE); d.text((W / 2, 468), 'vs', font=font(84, 800), fill=INK, anchor='mm')
        if k == 'title': d.text((W / 2, 690), 'How they got here', font=font(76, 750, 90), fill=WHITE, anchor='mm', stroke_width=5, stroke_fill=INK)
        else:
            d.text((W / 2, 690), 'Which one would you pick?', font=font(84, 800, 85), fill=WHITE, anchor='mm', stroke_width=6, stroke_fill=INK); d.text((W / 2, 800), 'The Canadian Data Project', font=font(46, 650), fill=WHITE, anchor='mm', stroke_width=4, stroke_fill=INK)
            d.text((W / 2, 1000), 'Photos: Wikimedia Commons contributors, credited on screen and in the description. Data: Census of Canada, EU JRC, Natural Earth.', font=font(24, 550), fill=WHITE, anchor='mm', stroke_width=2, stroke_fill=INK)
        fr = np.asarray(im)[..., ::-1].copy()
    same = i and S[i - 1]['kind'] == k == 'sat' or i and S[i - 1]['kind'] == k == 'map'
    over(fr, txt(i), 1 if same else min(1, (f + 1) / 8)); return fr
def frame(n):
    i = next(j for j in range(len(S) - 1, -1, -1) if S[j]['t0'] <= n); f = n - S[i]['t0']; fr = scene(i, f); D = 9
    if i and f < D and not (S[i - 1]['kind'] == S[i]['kind'] in ('sat', 'map')): fr = cv2.addWeighted(LAST(i - 1), 1 - (f + 1) / (D + 1), fr, (f + 1) / (D + 1), 0)
    return fr
_l = {}
def LAST(i):
    if i not in _l: _l.clear(); _l[i] = scene(i, S[i]['n_f'] - 1)
    return _l[i]
if __name__ == '__main__':
    m = sys.argv[1]
    if m == 'list':
        for i, s in enumerate(S): print(i, f"{s['t0'] // 1800}:{s['t0'] / 30 % 60:04.1f}", s['kind'], s.get('img', ''), '|', s['cap'] or s.get('title', ''))
        print('TOTAL', TOTAL / FPS, 's')
    elif m == 'stills':
        os.makedirs('st', exist_ok=True); im = []
        for i, s in enumerate(S): cv2.imwrite(f'st/{i:02d}.jpg', scene(i, int(s['n_f'] * .8)))
    else:
        K, N = int(sys.argv[2]), int(sys.argv[3]); cut = [min((s['t0'] for s in S), key=lambda q: abs(q - TOTAL * j / N)) for j in range(N)] + [TOTAL]; a, b = cut[K], cut[K + 1]; out = f'part{K}.mp4'
        p = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'bgr24', '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-', '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '21', '-pix_fmt', 'yuv420p', '-video_track_timescale', '30000', 'tmp_' + out], stdin=subprocess.PIPE)
        for n in range(a, b): p.stdin.write(frame(n).tobytes())
        p.stdin.close(); assert p.wait() == 0; os.rename('tmp_' + out, out); print(out, b - a)
