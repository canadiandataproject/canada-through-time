"""X45: how many people live farther north than Edmonton? (TikTok, 14.6 s; CUT=yt for the YouTube cut). Globe engine from globe.py.
People: Kontur Population 2023-11-01 (r6 hexagons), pop.npz = ll (lat, lon) and p. 162.4M of 8.03B (2.0%) live north of 53.546 N.
Needs SR_50M.tif and pop.npz here.   python3 north.py 0 4 8  = stills,   python3 north.py = video_north.mp4 + fx_north.wav"""
import os, sys, json, math, subprocess, numpy as np, cv2, cairocffi as cairo
from PIL import Image
W, H, FPS, DUR = 1080, 1920, 30, 16.0
NE = '/home/claude/canada-through-time/data/raw/naturalearth/'
Image.MAX_IMAGE_PIXELS = None
CITY = os.environ.get('CITY', 'edmonton'); TOK = CITY == 'tokyo'; YT = os.environ.get('CUT') == 'yt'
LAT, LON0 = (35.687, 139.749) if TOK else (53.546, -113.49)
TW, TH = 5400, 2700
sr = cv2.resize(np.asarray(Image.open('SR_50M.tif').convert('L')), (TW, TH), interpolation=cv2.INTER_AREA).astype(np.float32) / 255
land = np.zeros((TH, TW), np.uint8); own = np.zeros((TH, TW), np.uint8)
def fill(m, geo, v, hole=0):
    for q in (geo['coordinates'] if geo['type'] == 'MultiPolygon' else [geo['coordinates']]):
        for k, r in enumerate(q): a = np.array(r)[:, :2]; cv2.fillPoly(m, [np.round(np.column_stack([(a[:, 0] + 180) / 360 * TW, (90 - a[:, 1]) / 180 * TH])).astype(np.int32)], hole if k else v)
bord = np.zeros((TH, TW), np.uint8)
for f in json.load(open(NE + 'ne_50m_admin_0_countries.geojson'))['features']:
    g = f['geometry']; fill(land, g, 1)
    if f['properties']['NAME'] == 'Canada': fill(own, g, 1)
    for q in (g['coordinates'] if g['type'] == 'MultiPolygon' else [g['coordinates']]):
        for r in q: a = np.array(r)[:, :2]; cv2.polylines(bord, [np.round(np.column_stack([(a[:, 0] + 180) / 360 * TW, (90 - a[:, 1]) / 180 * TH])).astype(np.int32)], True, 255, 1, cv2.LINE_AA)
for f in json.load(open(NE + 'ne_50m_lakes.geojson'))['features']: fill(land, f['geometry'], 0)
L = land[..., None].astype(np.float32); O = own[..., None].astype(np.float32); rel = (.4 + .95 * sr)[..., None]
lc = np.array((112, 158, 104), np.float32) * (1 - O) + np.array((196, 214, 232), np.float32) * O   # BGR: green world, icy Canada
tex = lc * rel * L + np.array((104, 54, 16), np.float32) * (1 - L); tex = tex * (1 - .45 * (bord / 255.)[..., None]) + 255 * .45 * (bord / 255.)[..., None] * L
tex = np.clip(tex, 0, 255).astype(np.uint8)
CX, CY, R = 540, 960, 505
yy, xx = np.mgrid[0:H, 0:W].astype(np.float32); X, Y = (xx - CX) / R, (CY - yy) / R; rr = X * X + Y * Y; vis = rr < 1; Z = np.sqrt(np.clip(1 - rr, 0, 1))
TILT = math.radians(50); st, ct = math.sin(TILT), math.cos(TILT)
lat = np.arcsin(np.clip(Y * ct + Z * st, -1, 1)); lonr = np.arctan2(X, Z * ct - Y * st); MY = ((90 - np.degrees(lat)) / 180 * TH).astype(np.float32); LR = np.degrees(lonr)
edge = np.clip((1 - np.sqrt(rr)) * R, 0, 1)[..., None]; shade = np.clip(.42 + .75 * (Z * .8 + X * -.22 + Y * .35), .25, 1.12)[..., None]
rng = np.random.default_rng(6); BG = np.zeros((H, W, 3), np.float32); BG[:] = (40, 20, 9)
for _ in range(330): cv2.circle(BG, (int(rng.integers(W)), int(rng.integers(H))), int(rng.choice([1, 1, 2])), [float(rng.uniform(80, 235))] * 3, -1, cv2.LINE_AA)
glow = np.exp(-np.clip(np.sqrt(rr) - 1, 0, None) * 9)[..., None] * (~vis)[..., None]; BG += glow * np.array((150, 95, 40), np.float32)
def pt(la, lo, c):
    a, b = math.radians(la), math.radians(lo - c); x = math.cos(a) * math.sin(b); z0 = math.cos(a) * math.cos(b); y0 = math.sin(a); y = y0 * ct - z0 * st; z = y0 * st + z0 * ct; return CX + x * R, CY - y * R, z
DUR = 14.6
Z_ = np.load('pop.npz'); PL, PP = Z_['ll'], Z_['p']; N_ = PL[:, 0] > LAT; TOT = PP.sum()
def grid(m):   # people as light: sum per cell, log brightness, small glow
    g = np.zeros((TH, TW), np.float32); np.add.at(g, (np.clip(((90 - PL[m, 0]) / 180 * TH).astype(int), 0, TH - 1), np.clip(((PL[m, 1] + 180) / 360 * TW).astype(int), 0, TW - 1)), PP[m].astype(np.float32))
    v = np.clip(np.log10(1 + g / 250) / 3.1, 0, 1); return np.clip(v + 1.5 * cv2.GaussianBlur(v, (0, 0), 2.2), 0, 1.4)
GN, GS = grid(N_), grid(~N_); tex = np.clip(tex.astype(np.float32) * .62, 0, 255).astype(np.uint8)
REL = (PL[N_, 1] + 169.0) % 360; o_ = np.argsort(REL); REL = REL[o_]; CUM = np.cumsum(PP[N_][o_]); cum = lambda a: 0 if a <= 0 else CUM[min(len(CUM) - 1, np.searchsorted(REL, a))]
W0, S1 = -169.0, 7.9   # the count sweeps east from the Bering Strait, so all of Canada is in before Europe
KEY = [(-.4, 0), (1.9, 74), (2.5, 117), (3.7, 171), (5.0, 201), (S1, 360), (20, 360)]
CEN = [(0, -114), (1.7, -104), (3.7, -12), (5.0, 24), (6.5, 110), (8.3, 246), (20, 262)]   # globe centre
CALL = [(1.9, 3.1, 'CANADA', 'just 1.8 million'), (3.3, 4.3, 'U.K.', '17 million'), (4.45, 5.4, 'THE NORDICS', '28 million'), (5.6, 7.4, 'RUSSIA', '90 million')]
def cen(t):
    xs, ys = zip(*CEN); h = [(ys[i + 1] - ys[i]) / (xs[i + 1] - xs[i]) for i in range(len(xs) - 1)]; m = [h[0]] + [0 if p * q <= 0 else 2 * p * q / (p + q) for p, q in zip(h, h[1:])] + [h[-1]]
    i = max(0, min(len(h) - 1, np.searchsorted(xs, t, 'right') - 1)); d = xs[i + 1] - xs[i]; u = (t - xs[i]) / d
    return (2*u**3-3*u*u+1)*ys[i] + (u**3-2*u*u+u)*d*m[i] + (3*u*u-2*u**3)*ys[i+1] + (u**3-u*u)*d*m[i+1]
def ang(t):
    for (a, x), (b, y) in zip(KEY, KEY[1:]):
        if t <= b: u = (t - a) / (b - a); return x + (y - x) * u
    return 360
RED = (.90, .08, .18); clamp = lambda x: min(max(x, 0), 1)
def back(x): x = clamp(x) - 1; return x * x * (2.7 * x + 1.7) + 1
def text(cr, s, x, y, size, font='Anton', rgb=(1, 1, 1), bold=False, a=1, mx=1000):
    cr.select_font_face(font, 0, 1 if bold else 0); cr.set_font_size(size); w = cr.text_extents(s)[4]
    if w > mx: size *= mx / w; cr.set_font_size(size); w = mx
    cr.move_to(x - w / 2, y); cr.text_path(s); cr.set_line_join(cairo.LINE_JOIN_ROUND); cr.set_source_rgba(.02, .06, .13, .9 * a); cr.set_line_width(size * .13); cr.stroke_preserve(); cr.set_source_rgba(*rgb, a); cr.fill()
def ribbon(cr, s, y, size, k=1):
    cr.save(); cr.translate(W / 2, y - size * .4); cr.scale(k, k); cr.translate(-W / 2, -(y - size * .4)); cr.select_font_face('Anton', 0, 0); cr.set_font_size(size); w = cr.text_extents(s)[4] / 2 + 32; cr.rectangle(W / 2 - w, y - size * .98, 2 * w, size * 1.2); cr.set_source_rgb(*RED); cr.fill(); cr.move_to(W / 2 - w + 32, y); cr.set_source_rgb(1, 1, 1); cr.show_text(s); cr.restore()
def dot(cr, la, lo, c, r, name=None):
    x, y, z = pt(la, lo, c)
    if z < .05: return
    cr.new_path(); cr.arc(x, y, r + 6, 0, 7); cr.set_source_rgb(1, 1, 1); cr.fill(); cr.arc(x, y, r, 0, 7); cr.set_source_rgb(*RED); cr.fill()
def frame(t):
    a = ang(t); c = cen(t)
    lon = (c + LR + 180) % 360; mx = (lon / 360 * TW).astype(np.float32); g = cv2.remap(tex, mx, MY, cv2.INTER_LINEAR, borderMode=cv2.BORDER_WRAP).astype(np.float32) * shade
    rel_ = (lon - 180 - W0) % 360; k = np.clip((a - rel_) / 2.5, 0, 1) if a < 360 else np.ones_like(rel_)
    n = cv2.remap(GN, mx, MY, cv2.INTER_LINEAR, borderMode=cv2.BORDER_WRAP); so = cv2.remap(GS, mx, MY, cv2.INTER_LINEAR, borderMode=cv2.BORDER_WRAP); w = clamp((t - 10.0) / .5)
    north = (np.degrees(lat) > LAT) & vis; g *= np.where(north, 1 + .55 * k, 1 - .30 * (1 - w))[..., None]
    g += (n * (.22 + 1.1 * k) * edge[..., 0])[..., None] * np.array((70, 205, 255), np.float32) + (so * (.16 + .95 * w))[..., None] * np.array((255, 225, 190), np.float32)
    im = np.clip(g * edge * vis[..., None] + BG * (1 - edge * vis[..., None]), 0, 255); sh = np.ones(H, np.float32); sh[:520] = np.linspace(.35, 1, 520); im = (im * sh[:, None, None]).astype(np.uint8)
    s = cairo.ImageSurface.create_for_data(bytearray(np.dstack([im, np.full((H, W), 255, np.uint8)]).tobytes()), cairo.FORMAT_RGB24, W, H, W * 4); cr = cairo.Context(s)
    for wd, col in ((18, (1, 1, 1, .30)), (8, (*RED, 1))):
        pen = False
        for lo in np.arange(-180, 180.1, .5):
            x, y, z = pt(LAT, c + lo, c)
            if z < .02: pen = False; continue
            (cr.line_to if pen else cr.move_to)(x, y); pen = True
        cr.set_source_rgba(*col); cr.set_line_width(wd); cr.stroke()
    dot(cr, LAT, LON0, c, 14); x, y, z = pt(LAT, LON0, c)
    if t < 1.7 and z > .1: text(cr, 'EDMONTON, CANADA' if YT else 'EDMONTON', min(max(x, 260), 820), y + 74, 54, a=clamp((1.7 - t) / .25))
    if t < 8.3:
        text(cr, 'HOW MANY PEOPLE LIVE', W / 2, 225, 110); ribbon(cr, 'NORTH OF THIS LINE?' if YT else 'NORTH OF EDMONTON?', 362, 110)
    elif t < 10.0: text(cr, 'THAT’S JUST', W / 2, 225, 104); ribbon(cr, '2% OF HUMANITY', 362, 116, .7 + .3 * back((t - 8.3) / .25))
    else: text(cr, 'THE OTHER 98%', W / 2, 225, 116); ribbon(cr, 'LIVE SOUTH OF EDMONTON', 362, 100, .7 + .3 * back((t - 10.0) / .25))
    if t < 10.0: text(cr, f'{cum(a) / 1e6:.{1 if cum(a) < 9.95e6 else 0}f} MILLION' if a < 360 else '162 MILLION', W / 2, 1420, 150, rgb=(1, .84, .25), mx=820)
    else: text(cr, '7.9 BILLION', W / 2, 1420, 150, mx=900, a=clamp((t - 10) / .2))
    for t0, t1, n_, v in CALL:
        if t0 <= t < t1: k_ = .8 + .2 * back((t - t0) / .2); al = clamp((t - t0) / .12) * clamp((t1 - t) / .12); text(cr, n_, W / 2, 1180, 120 * k_, a=al); text(cr, v, W / 2, 1258, 62, 'Overpass', bold=True, a=al)
    if t >= 11.7: text(cr, 'Which side are you on?' if YT else 'Which city should we do next?', W / 2, 1250, 62, 'Overpass', bold=True, a=clamp((t - 11.7) / .2), mx=940)
    text(cr, 'Line: 53.5° N. People: Kontur Population 2023.', W / 2, 1520, 27, 'Overpass', rgb=(.8, .87, .93)); return s
if __name__ == '__main__':
    if len(sys.argv) > 1:
        for v in sys.argv[1:]: frame(float(v)).write_to_png(f'north_{v}.png')
        sys.exit()
    from scipy.io import wavfile
    q = 48000; a = np.zeros(int(q * DUR)); T = lambda d: np.arange(int(d * q)) / q
    for i, (t0, _, _) in enumerate([(x[0], 0, 0) for x in CALL] + [(8.3, 0, 0), (10.0, 0, 0)]):
        for f, g in ((523 * 2 ** (i * 2 / 12), .35), (784 * 2 ** (i * 2 / 12), .25)): z = T(.4); j = int(t0 * q); a[j:j + len(z)] += np.sin(2 * np.pi * f * z) * np.exp(-z * 10) * np.minimum(1, z * 400) * g
    wavfile.write('fx_north.wav', q, (np.tanh(a) * 26000).astype(np.int16))
    p = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'bgra', '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-', '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '19', '-pix_fmt', 'yuv420p', 'video_north.mp4'], stdin=subprocess.PIPE)
    for i in range(int(DUR * FPS)): s = frame(i / FPS); s.flush(); p.stdin.write(bytes(s.get_data()))
    p.stdin.close(); p.wait()
