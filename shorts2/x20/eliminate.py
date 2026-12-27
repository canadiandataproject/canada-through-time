"""X30: "Your country is OUT if it's smaller than..." (YouTube, 15 s). 194 flags; Canadian places are the ruler; survivors regroup and grow.
Areas = published total areas: countries from the npm package world-countries (mledoze), provinces from Statistics Canada
(land + fresh water). Every cut was cross-checked with Natural Earth outlines.
Run in a folder with wc/package/countries.json (npm pack world-countries) and /tmp/flags (npm pack flag-icons).
    python3 eliminate.py 0 3 8   # stills      python3 eliminate.py   # video_elim.mp4 + fx_elim.wav"""
import sys, json, math, random, subprocess, numpy as np, cv2, cairocffi as cairo, cairosvg
from shapely.geometry import shape
from shapely import transform as stf
from pyproj import Transformer
W, H, FPS, DUR = 1080, 1920, 30, 15.0
ROOT = '/home/claude/canada-through-time/'; NE = ROOT + 'data/raw/naturalearth/'
exec(open(ROOT + 'shorts2/x20/world_pack.py').read().split("R = 8.0")[0])
W, H = 1080, 1920
wc = {c['cca2'].lower(): c for c in json.load(open('wc/package/countries.json'))}
P = sorted([dict(iso=c['iso'], name=wc[c['iso']]['name']['common'], area=wc[c['iso']]['area']) for c in cs], key=lambda e: e['name'])
SHORT = {'DR Congo': 'DR Congo', 'Papua New Guinea': 'P. N. Guinea', 'Central African Republic': 'C. African Rep.', 'United Arab Emirates': 'UAE', 'Saudi Arabia': 'Saudi Arabia'}
R_ = [('P.E.I.', 5660, 'Prince Edward Island', 1.3), ('NOVA SCOTIA', 55284, 'Nova Scotia', 3.3), ('NEWFOUNDLAND & LABRADOR', 405212, 'Newfoundland and Labrador', 5.3),
      ('ALBERTA', 661848, 'Alberta', 7.3), ('QUEBEC', 1542056, 'Québec', 9.2), ('ALL OF CANADA', 9984670, None, 11.1)]
LIVE = [P]
for r in R_: LIVE.append([c for c in LIVE[-1] if c['area'] > r[1]])
print([len(x) for x in LIVE], [c['name'] for c in LIVE[-2]])
assert [len(x) for x in LIVE] == [194, 163, 123, 58, 38, 17, 1] and LIVE[-1][0]['name'] == 'Russia'
DM = [(.55, .95)] * 5 + [(1.25, 1.65)]   # last round holds the suspense
#                      # after the ruler lands: small ones fall, then survivors regroup
GX0, GX1, GY0, GY1 = 36, 1044, 700, 1545    # grid box, all above the YouTube title area
def layout(L):
    n = len(L); best = None; lab = n <= 60
    for c in range(1, 20):
        r = math.ceil(n / c); cw = (GX1 - GX0) / c; ch = (GY1 - GY0) / r; w = min(cw * .92, (ch * (.74 if lab else .92)) * 4 / 3)
        if best is None or w > best[0]: best = (w, c, r)
    w, c, r = best; w = min(w, 620); h = w * .75; ph = h * (1.32 if lab else 1.09); pw = max(w * 1.08, (GX1 - GX0) / c) if n > 1 else 0; top = (GY0 + GY1) / 2 - r * ph / 2; out = {}
    for i, e in enumerate(L):
        row = i // c; k = min(c, n - row * c); out[e['iso']] = ((GX0 + GX1) / 2 + (i % c - (k - 1) / 2) * pw, top + row * ph + h / 2, w)
    return out
LAY = [layout(L) for L in LIVE]
FL = {}
for c in P:
    im = cv2.imdecode(np.frombuffer(cairosvg.svg2png(url=f"/tmp/flags/package/flags/4x3/{c['iso']}.svg", output_width=640, output_height=480), np.uint8), cv2.IMREAD_COLOR); FL[c['iso']] = [im, {}]
def flag(iso, w):   # nearest pre-scaled size, so small flags stay sharp
    q = max(8, int(math.ceil(w / 6) * 6)); im, cache = FL[iso]
    if q not in cache: s = cv2.resize(im, (q, int(q * .75)), interpolation=cv2.INTER_AREA); cache[q] = cairo.ImageSurface.create_for_data(bytearray(np.dstack([s, np.full(s.shape[:2], 255, np.uint8)]).tobytes()), cairo.FORMAT_ARGB32, q, int(q * .75), q * 4)
    return cache[q], q
prov = {f['properties']['name']: shape(f['geometry']).buffer(0) for f in json.load(open(NE + 'ne_10m_admin_1_states_provinces.geojson'))['features'] if f['properties'].get('adm0_a3') == 'CAN'}
def sil(name):
    g = can if name is None else prov[name]
    if name: c = g.centroid; t = Transformer.from_crs(4326, f'+proj=laea +lat_0={c.y} +lon_0={c.x} +units=km', always_xy=True); g = stf(g, lambda a: np.column_stack(t.transform(a[:, 0], a[:, 1])))
    return g.simplify(1 if name and 'Edward' in name else 4)
SIL = [sil(r[2]) for r in R_]
RED, NAVY = (.84, .07, .16), (.03, .10, .22); clamp = lambda x: min(max(x, 0), 1); ease = lambda x: 1 - (1 - clamp(x)) ** 3; smooth = lambda x: clamp(x) ** 2 * (3 - 2 * clamp(x))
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
def shape_(cr, g, x, y, s, k):
    a, b, c, d_ = g.bounds; sc = min(s * 1.35 / (c - a), s / (d_ - b)) * k; mx, my = (a + c) / 2, (b + d_) / 2
    for q in (g.geoms if g.geom_type == 'MultiPolygon' else [g]):
        for rr in [q.exterior, *q.interiors]: z = np.array(rr.coords); cr.move_to(x + (z[0, 0] - mx) * sc, y - (z[0, 1] - my) * sc); [cr.line_to(x + (p[0] - mx) * sc, y - (p[1] - my) * sc) for p in z[1:]]; cr.close_path()
    cr.set_source_rgb(*RED); cr.fill_preserve(); cr.set_source_rgb(1, 1, 1); cr.set_line_width(3); cr.stroke()
rnd = random.Random(8); FALL = {c['iso']: (rnd.uniform(-160, 160), rnd.uniform(-1.6, 1.6), rnd.uniform(0, .18)) for c in P}
def put(cr, c, x, y, w, rot=0, a=1, name=False):
    s, q = flag(c['iso'], w); cr.save(); cr.translate(x, y); cr.rotate(rot); h = w * .75; cr.rectangle(-w / 2 - 1.5, -h / 2 - 1.5, w + 3, h + 3); cr.set_source_rgba(*NAVY, .55 * a); cr.fill(); cr.scale(w / q, w / q); cr.set_source_surface(s, -q / 2, -int(q * .75) / 2); cr.paint_with_alpha(a); cr.restore()
    if name: n = SHORT.get(c['name'], c['name']); text(cr, n, x, y + h / 2 + (95 if w > 500 else w * .19), 84 if w > 500 else max(17, min(30, w * .2)), 'Overpass', bold=True, mx=w * 1.02, a=a)
def frame(t):
    s = cairo.ImageSurface(cairo.FORMAT_RGB24, W, H); cr = cairo.Context(s); cr.set_source_surface(bg, 0, 0); cr.paint()
    k = max([i for i, r in enumerate(R_) if t >= r[3]], default=-1); q = t - R_[k][3] if k >= 0 else 0; DROP, MOVE = DM[max(k, 0)]; end = k == 5 and q > MOVE + .3
    cnt = len(LIVE[k + 1]) if k >= 0 and q > DROP + .2 else len(LIVE[max(k, 0)])
    if not end:
        text(cr, 'YOUR COUNTRY IS OUT', W / 2, 210, 112); text(cr, 'IF IT’S SMALLER THAN' + ('…' if k < 0 else ''), W / 2, 312, 76)
    else: text(cr, 'ONLY ONE COUNTRY IS', W / 2, 210, 112); text(cr, 'BIGGER THAN', W / 2, 312, 76)
    if k >= 0: ribbon(cr, 'CANADA' if end else R_[k][0], 440, 104, .6 + .4 * back(q / .22)); shape_(cr, SIL[k], 330, 588, 165, .7 + .3 * back(q / .25))
    else: ribbon(cr, 'WHO SURVIVES?', 440, 104)
    x, y, rr = (770 if k >= 0 else W / 2), 588, 74; cr.new_path(); cr.arc(x, y, rr + 14, 0, 7); cr.set_source_rgb(*NAVY); cr.fill(); cr.arc(x, y, rr, 0, 7); cr.set_line_width(13); cr.set_source_rgba(1, 1, 1, .2); cr.stroke()
    cr.arc(x, y, rr, -math.pi / 2, -math.pi / 2 + 2 * math.pi * cnt / 194); cr.set_source_rgb(*RED); cr.stroke(); text(cr, str(cnt), x, y + 20, 66, rgb=(1, 1, 1)); text(cr, 'left', x, y + 48, 25, 'Overpass', rgb=(1, 1, 1), bold=True)
    if k < 0:
        for c in P: put(cr, c, *LAY[0][c['iso']])
    else:
        A, B = LAY[k], LAY[k + 1]; m = smooth((q - MOVE) / .4); nm0, nm1 = len(LIVE[k]) <= 60, len(LIVE[k + 1]) <= 60
        for c in LIVE[k]:
            i = c['iso']; ax, ay, aw = A[i]
            if i in B: bx, by, bw = B[i]; put(cr, c, ax + (bx - ax) * m, ay + (by - ay) * m, aw + (bw - aw) * m, name=(nm0 if m < .5 else nm1))
        for c in LIVE[k]:
            i = c['iso']
            if i in B: continue
            ax, ay, aw = A[i]; f = (q - DROP - FALL[i][2]) / .5
            if f < 1: f = clamp(f); put(cr, c, ax + FALL[i][0] * f, ay + 1500 * f * f, aw, FALL[i][1] * f, 1, name=nm0 and f == 0)
            if q > DROP - .35 and f <= 0: h = aw * .75; cr.rectangle(ax - aw / 2, ay - h / 2, aw, h); cr.set_source_rgba(*RED, .6 * clamp((q - DROP + .35) / .15)); cr.fill()
    if end: text(cr, 'Did yours make it?', W / 2, 1535, 60, 'Overpass', bold=True)
    text(cr, 'Total area, land and fresh water. 193 UN members + Vatican City and Palestine, minus Canada. Statistics Canada; world-countries.', W / 2, 1850, 20, 'Overpass', mx=1000)
    return s
if __name__ == '__main__':
    if len(sys.argv) > 1:
        for v in sys.argv[1:]: frame(float(v)).write_to_png(f'elim_{v}.png')
        sys.exit()
    from scipy.io import wavfile
    sr = 48000; a = np.zeros(int(sr * DUR)); T = lambda d: np.arange(int(d * sr)) / sr
    def add(t0, s): j = int(t0 * sr); s = s[:len(a) - j]; a[j:j + len(s)] += s
    for n, r in enumerate(R_):
        DROP, MOVE = DM[n]
        z = T(.3); add(r[3], np.sin(2 * np.pi * (62 * z + 3 * (1 - np.exp(-30 * z)))) * np.exp(-z * 13) * .9)
        out = [c for c in LIVE[n] if c not in LIVE[n + 1]]
        for j, c in enumerate(out[:26]): z = T(.07); f = 980 * 2 ** (-j / 14); add(r[3] + DROP + .4 * j / min(26, len(out)), np.sin(2 * np.pi * f * z) * np.exp(-z * 60) * .28)
        z = T(.22); [add(r[3] + MOVE + .3, np.sin(2 * np.pi * f * z) * np.exp(-z * 16) * .3) for f in (440 * 2 ** (n / 6), 660 * 2 ** (n / 6))]
    wavfile.write('fx_elim.wav', sr, (np.tanh(a) * 26000).astype(np.int16))
    p = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'bgra', '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-', '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '18', '-pix_fmt', 'yuv420p', 'video_elim.mp4'], stdin=subprocess.PIPE)
    for i in range(int(DUR * FPS)): s = frame(i / FPS); s.flush(); p.stdin.write(bytes(s.get_data()))
    p.stdin.close(); p.wait()
