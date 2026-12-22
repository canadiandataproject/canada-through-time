"""X25 render: how many countries fit inside Canada? 13.6 s, YouTube. Needs packed_106.json (world_pack.py), flag-icons in /tmp/flags,
Anton + Overpass. Opens on the full map, bursts empty, refills, answer last, and the last map = the first map so it loops.
    python3 world_render.py 0 2 6     # stills;   python3 world_render.py   # video.mp4 + pops.wav"""
import json, io, math, random, subprocess, sys, numpy as np, cairocffi as cairo, cairosvg
from shapely.geometry import shape
from shapely import transform as stf
from pyproj import Transformer
W, H, FPS, DUR = 1080, 1920, 30, 13.6
P = json.load(open('packed_106.json')); can = shape(P['canada']); C = P['pieces']; N = len(C)
assert N == 106 and P['total'] == 194 and N / P['total'] > .5
NICE = {'Dem. Rep. Korea': 'North Korea', 'Republic of Korea': 'South Korea', 'The Gambia': 'Gambia', 'Czech Republic': 'Czechia', 'Kingdom of eSwatini': 'Eswatini', 'Macedonia': 'North Macedonia'}
for c in C: c['name'] = NICE.get(c['name'], c['name'])
NE = json.load(open('/home/claude/canada-through-time/data/raw/naturalearth/ne_50m_admin_0_countries.geojson'))
t = Transformer.from_crs(4326, "+proj=laea +lat_0=62 +lon_0=-96 +units=km", always_xy=True)
nb = [stf(shape(f['geometry']).segmentize(.25), lambda c: np.column_stack(t.transform(c[:, 0], c[:, 1]))) for f in NE['features'] if f['properties']['NAME'] in ('United States of America', 'Greenland')]
x0, y0, x1, y1 = can.bounds; S = 1060 / (x1 - x0); MX = (W - (x1 - x0) * S) / 2; MY = 392
def px(x, y): return MX + (x - x0) * S, MY + (y1 - y) * S
def path(cr, g):
    for q in (g.geoms if g.geom_type == 'MultiPolygon' else [g]):
        for r in [q.exterior, *q.interiors]:
            p = np.array(r.coords); cr.move_to(*px(*p[0])); [cr.line_to(*px(*a)) for a in p[1:]]; cr.close_path()
A = ['Greece', 'South Korea', 'Portugal', 'Iceland', 'Austria', 'North Korea', 'Guatemala', 'Denmark', 'Hungary']
Z = ['Bulgaria', 'Nepal', 'Ireland', 'Cuba', 'Bangladesh']
by = {c['name']: c for c in C}; assert all(n in by for n in A + Z), [n for n in A + Z if n not in by]
mid = [c for c in C if c['name'] not in A + Z]; random.Random(5).shuffle(mid)
T = list(np.linspace(.85, 2.2, len(A))) + list(2.35 + 5.95 * np.linspace(0, 1, len(mid)) ** .8) + list(np.linspace(8.75, 10.75, len(Z)))
C = [by[n] for n in A] + mid + [by[n] for n in Z]
rnd = random.Random(2); cc = px(-150, 100)
for c, tt in zip(C, T):
    g = shape(c['geom']); b = g.bounds; (l, bo), (r, to) = px(b[0], b[1]), px(b[2], b[3]); w, h = max(r - l, 2), max(bo - to, 2); fw = max(w, h * 4 / 3); fh = fw * .75
    pad = 6; k = 2; s = cairo.ImageSurface(cairo.FORMAT_ARGB32, int((w + 2 * pad) * k) + 1, int((h + 2 * pad) * k) + 1); cr = cairo.Context(s); cr.scale(k, k); cr.translate(pad - l, pad - to)
    fl = cairo.ImageSurface.create_from_png(io.BytesIO(cairosvg.svg2png(url=f"/tmp/flags/package/flags/4x3/{c['iso']}.svg", output_width=int(fw * k) + 2, output_height=int(fh * k) + 2)))
    path(cr, g); cr.save(); cr.clip(); cr.translate((l + r) / 2 - fw / 2, (to + bo) / 2 - fh / 2); cr.scale(1 / k, 1 / k); cr.set_source_surface(fl, 0, 0); cr.paint(); cr.restore()
    path(cr, g); cr.set_source_rgb(.04, .13, .24); cr.set_line_width(1.5 if w > 14 else .7); cr.stroke()
    c.update(t=float(tt), spr=s, k=k, pos=(l - pad, to - pad), cen=((l + r) / 2, (to + bo) / 2), w=w)
    a = math.atan2(c['cen'][1] - cc[1], c['cen'][0] - cc[0]) + rnd.uniform(-.3, .3); c['out'] = (math.cos(a) * 1700, math.sin(a) * 1900, rnd.uniform(-3, 3), rnd.uniform(0, .12))
def clamp(x): return min(max(x, 0), 1)
def ease(x): return 1 - (1 - clamp(x)) ** 3
def back(x): x = clamp(x) - 1; return x * x * (2.7 * x + 1.7) + 1
bg = cairo.ImageSurface(cairo.FORMAT_RGB24, W, H); cr = cairo.Context(bg)
g = cairo.LinearGradient(0, 0, 0, H); g.add_color_stop_rgb(0, .03, .24, .45); g.add_color_stop_rgb(1, .02, .13, .27); cr.set_source(g); cr.paint()
for q in nb: path(cr, q)
cr.set_source_rgb(.10, .29, .46); cr.fill(); path(cr, can); cr.set_source_rgb(.90, .93, .94); cr.fill_preserve(); cr.set_source_rgb(1, 1, 1); cr.set_line_width(1.2); cr.stroke()
YEL = (1., .84, .18)
def text(cr, s, x, y, size, font='Anton', rgb=(1, 1, 1), bold=False, alpha=1):
    cr.select_font_face(font, 0, 1 if bold else 0); cr.set_font_size(size); e = cr.text_extents(s); assert e[4] < 1030, (s, e[4])
    cr.move_to(x - e[4] / 2, y); cr.text_path(s); cr.set_line_join(cairo.LINE_JOIN_ROUND); cr.set_source_rgba(.01, .07, .15, .85 * alpha); cr.set_line_width(size * .12); cr.stroke_preserve(); cr.set_source_rgba(*rgb, alpha); cr.fill()
def sprite(cr, c, dx=0, dy=0, sc=1, rot=0, a=1):
    x, y = c['cen']; cr.save(); cr.translate(x + dx, y + dy); cr.rotate(rot); cr.scale(sc, sc); cr.translate(c['pos'][0] - x, c['pos'][1] - y); cr.scale(1 / c['k'], 1 / c['k']); cr.set_source_surface(c['spr'], 0, 0); cr.paint_with_alpha(a); cr.restore()
CX, CY = 262, 1352
def frame(tt):
    s = cairo.ImageSurface(cairo.FORMAT_RGB24, W, H); cr = cairo.Context(s); cr.set_source_surface(bg, 0, 0); cr.paint(); cnt = 0; last = None
    if tt < 1.05:
        for c in C:
            k = clamp((tt - .3 - c['out'][3]) / .6)
            if k < 1: sprite(cr, c, c['out'][0] * k ** 2, c['out'][1] * k ** 2, 1 + .6 * k, c['out'][2] * k ** 2)
    if tt >= .9:
        for c in C:
            k = (tt - c['t']) / .3
            if k <= 0: continue
            cnt += 1; last = c; sprite(cr, c, 0, -70 * (1 - ease(k)), 1 + 1.1 * (1 - back(k)), 0, ease(k * 2))
            if k < 1.6: cr.new_path(); cr.arc(*c['cen'], c['w'] / 2 + 10 + 22 * k, 0, 7); cr.set_source_rgba(*YEL, .85 * (1 - k / 1.6)); cr.set_line_width(4); cr.stroke()
    text(cr, 'HOW MANY COUNTRIES', W / 2, 225, 112); text(cr, 'FIT INSIDE CANADA?', W / 2, 345, 112, rgb=YEL)
    if tt < .95: text(cr, '?', CX, CY, 180, rgb=YEL)
    elif tt < 11.3:
        pop = 1 + .12 * (1 - clamp((tt - last['t']) / .15)) if last else 1; text(cr, str(cnt), CX, CY, 170 * pop, rgb=YEL)
        if last and (tt < 2.5 or tt > 8.7): text(cr, last['name'], CX, CY + 62, 46, 'Overpass', bold=True)
        if tt > 8.7: text(cr, 'Room for one more?', W / 2, 1500, 60, 'Overpass', bold=True, alpha=ease((tt - 8.7) / .3))
    else:
        k = (tt - 11.3) / .35; text(cr, str(N), CX, CY, 170 + 20 * back(k), rgb=YEL)
        text(cr, 'OVER HALF THE COUNTRIES', W / 2, 1465, 86, alpha=ease((tt - 11.45) / .25)); text(cr, f"{N} of {P['total']}. Is yours in there?", W / 2, 1535, 46, 'Overpass', bold=True, alpha=ease((tt - 11.9) / .25))
    text(cr, 'True size, no rotating. 194 others = UN members + Vatican, Palestine. Far-off islands left out.', W / 2, 1835, 20, 'Overpass', rgb=(.72, .8, .88)); text(cr, 'Natural Earth 1:50m, equal-area, 8 km grid. Most we could fit; a better packing may exist.', W / 2, 1865, 20, 'Overpass', rgb=(.72, .8, .88))
    return s
if __name__ == '__main__':
    if len(sys.argv) > 1:
        for v in sys.argv[1:]: frame(float(v)).write_to_png(f'still_{v}.png')
        sys.exit()
    from scipy.io import wavfile
    sr = 48000; a = np.zeros(int(sr * DUR)); sc = [0, 2, 4, 7, 9]
    for i, c in enumerate(C):   # one soft pluck per landing, climbing a pentatonic scale
        f = 330 * 2 ** ((12 * ((i * 15 // N) // 5) + sc[(i * 15 // N) % 5]) / 12); n = int(.16 * sr); q = np.arange(n) / sr; j = int((c['t'] + .12) * sr); a[j:j + n] += (np.sin(2 * np.pi * f * q) + .3 * np.sin(4 * np.pi * f * q)) * np.exp(-q * 28) * np.minimum(1, q * 400) * (.5 if A.__len__() <= i < N - len(Z) else .9)
    q = np.arange(int(.6 * sr)) / sr; j = int(.3 * sr); a[j:j + len(q)] += np.random.default_rng(1).normal(0, .25, len(q)) * np.sin(np.pi * q / .6) ** 2   # whoosh
    q = np.arange(int(1.4 * sr)) / sr; j = int(11.3 * sr); a[j:j + len(q)] += sum(np.sin(2 * np.pi * f * q) for f in (440, 554.4, 659.3, 880)) * .4 * np.exp(-q * 3)
    wavfile.write('pops.wav', sr, (np.tanh(a) * 26000).astype(np.int16))
    p = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'bgra', '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-', '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '18', '-pix_fmt', 'yuv420p', 'video.mp4'], stdin=subprocess.PIPE)
    for i in range(int(DUR * FPS)): s = frame(i / FPS); s.flush(); p.stdin.write(bytes(s.get_data()))
    p.stdin.close(); p.wait()
