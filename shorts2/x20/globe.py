"""X31: "What's straight east of Edmonton?" (TikTok, 16 s). A globe spins once along Edmonton's latitude.
Coordinates: Natural Earth 1:10m populated places. Relief: Natural Earth SR_50M. Run in a folder with SR_50M.tif.
X42 (Dec 30 2026): the same trip from Tokyo, asked for in X31's comments: CITY=tokyo python3 globe.py
X43 (Dec 30 2026): faster YouTube cut of X31, CUT=yt: spins from the first frame, first landing 1 s sooner, 13.6 s.
    python3 globe.py 0 4 8   # stills      python3 globe.py   # video_globe.mp4 + fx_globe.wav"""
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
CX, CY, R = 540, 1010, 500
yy, xx = np.mgrid[0:H, 0:W].astype(np.float32); X, Y = (xx - CX) / R, (CY - yy) / R; rr = X * X + Y * Y; vis = rr < 1; Z = np.sqrt(np.clip(1 - rr, 0, 1))
TILT = math.radians(33); st, ct = math.sin(TILT), math.cos(TILT)
lat = np.arcsin(np.clip(Y * ct + Z * st, -1, 1)); lonr = np.arctan2(X, Z * ct - Y * st); MY = ((90 - np.degrees(lat)) / 180 * TH).astype(np.float32); LR = np.degrees(lonr)
edge = np.clip((1 - np.sqrt(rr)) * R, 0, 1)[..., None]; shade = np.clip(.42 + .75 * (Z * .8 + X * -.22 + Y * .35), .25, 1.12)[..., None]
rng = np.random.default_rng(6); BG = np.zeros((H, W, 3), np.float32); BG[:] = (40, 20, 9)
for _ in range(330): cv2.circle(BG, (int(rng.integers(W)), int(rng.integers(H))), int(rng.choice([1, 1, 2])), [float(rng.uniform(80, 235))] * 3, -1, cv2.LINE_AA)
glow = np.exp(-np.clip(np.sqrt(rr) - 1, 0, None) * 9)[..., None] * (~vis)[..., None]; BG += glow * np.array((150, 95, 40), np.float32)
def pt(la, lo, c):
    a, b = math.radians(la), math.radians(lo - c); x = math.cos(a) * math.sin(b); z0 = math.cos(a) * math.cos(b); y0 = math.sin(a); y = y0 * ct - z0 * st; z = y0 * st + z0 * ct; return CX + x * R, CY - y * R, z
km = lambda la: round(abs(LAT - la) * 111.2)
STOPS = [(2.0, 0, None), (4.0, -6.251 - LON0, ('DUBLIN', 53.335, 'Ireland')), (6.1, -2.250 - LON0, ('MANCHESTER', 53.502, 'England')), (8.2, 9.998 - LON0, ('HAMBURG', 53.552, 'Germany'))]
HOLD = 1.25; KEY = [(0, 0), (.7, 0), (3.6, STOPS[1][1]), (4.9, STOPS[1][1]), (5.35, STOPS[2][1]), (6.6, STOPS[2][1]), (7.2, STOPS[3][1]), (8.7, STOPS[3][1]), (12.9, 360), (16, 360)]
SHOW = [(3.5, 5.05, STOPS[1][2]), (5.3, 6.75, STOPS[2][2]), (7.1, 8.95, STOPS[3][2])]
LONS = {'DUBLIN': -6.251, 'MANCHESTER': -2.25, 'HAMBURG': 9.998}
LAP, NOTE, GUESS, DEG = '23,800 KM', (9.4, 11.3, 'THEN RUSSIA… FOR A WHILE'), 'Guess before it lands', '53.5'
if TOK:   # Las Vegas 53 km north, Valletta 24 km north, Tehran 1.5 km south. Southernmost Canada is 41.7 N, so all of it is north of the line
    LONS = {'LAS VEGAS': -115.151 + 360, 'MALTA': 14.515 + 360, 'TEHRAN': 51.422 + 360}
    v, m, h = (x - LON0 for x in LONS.values())
    KEY = [(0, 0), (.7, 0), (3.6, v), (4.8, v), (7.2, m), (8.4, m), (9.0, h), (10.5, h), (12.9, 360), (16, 360)]
    SHOW = [(3.5, 5.0, ('LAS VEGAS', 36.165, 'United States')), (7.1, 8.55, ('MALTA', 35.900, 'Malta')), (8.95, 10.75, ('TEHRAN', 35.674, 'Iran'))]
    LAP, NOTE, GUESS, DEG = '32,600 KM', (5.15, 6.85, 'ALL OF CANADA IS NORTH OF THIS LINE'), 'You asked for Tokyo', '35.7'
END, ASK = 12.7, 13.3
if YT:   # Edmonton only
    D, M, H_ = (STOPS[i][1] for i in (1, 2, 3)); DUR, END, ASK = 13.6, 10.7, 11.4
    KEY = [(-.5, 0), (2.5, D), (3.7, D), (4.15, M), (5.3, M), (5.85, H_), (7.1, H_), (10.9, 360), (14, 360)]
    SHOW = [(2.4, 3.85, STOPS[1][2]), (4.1, 5.45, STOPS[2][2]), (5.8, 7.3, STOPS[3][2])]; NOTE = (7.8, 9.6, NOTE[2])
def ang(t):
    for (a, x), (b, y) in zip(KEY, KEY[1:]):
        if t <= b: u = (t - a) / (b - a); u = u * u * (3 - 2 * u); return x + (y - x) * u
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
    a = ang(t); c = LON0 + a; mx = (((c + LR + 180) % 360) / 360 * TW).astype(np.float32); g = cv2.remap(tex, mx, MY, cv2.INTER_LINEAR, borderMode=cv2.BORDER_WRAP).astype(np.float32) * shade
    im = np.clip(g * edge * vis[..., None] + BG * (1 - edge * vis[..., None]), 0, 255); sh = np.ones(H, np.float32); sh[:560] = np.linspace(.35, 1, 560); im = (im * sh[:, None, None]).astype(np.uint8)
    s = cairo.ImageSurface.create_for_data(bytearray(np.dstack([im, np.full((H, W), 255, np.uint8)]).tobytes()), cairo.FORMAT_RGB24, W, H, W * 4); cr = cairo.Context(s)
    for wd, col in ((20, (1, 1, 1, .28)), (9, (*RED, 1))):   # trail along the latitude
        pen = False
        for lo in np.arange(max(0, a - 180), a + .01, .5):
            x, y, z = pt(LAT, LON0 + lo, c)
            if z < .02: pen = False; continue
            (cr.line_to if pen else cr.move_to)(x, y); pen = True
        cr.set_line_cap(cairo.LINE_CAP_ROUND); cr.set_source_rgba(*col); cr.set_line_width(wd); cr.stroke()
    dot(cr, LAT, LON0, c, 13)
    for _, _, q in SHOW:
        lo = LONS[q[0]]
        if lo - LON0 <= a + .3: dot(cr, q[1], lo, c, 10)
    if YT and t < 2.1:
        x, y, z = pt(LAT, LON0, c); text(cr, 'EDMONTON, CANADA', max(x, 260), y - 42, 44, a=clamp((2.1 - t) / .3))
    if 0 < a < 360: dot(cr, LAT, LON0 + a, c, 15)
    if t < END:
        text(cr, 'WHAT’S STRAIGHT EAST', W / 2, 235, 104); ribbon(cr, f'OF {CITY.upper()}?', 368, 104)
    else: text(cr, 'ONE LAP OF THE PLANET', W / 2, 235, 104); ribbon(cr, LAP, 368, 104, .7 + .3 * back((t - END) / .25))
    for t0, t1, (n, la, ctry) in SHOW:
        if t0 <= t < t1:
            k = .7 + .3 * back((t - t0) / .22); d = km(la); ribbon(cr, n, 1330, 120, k); text(cr, f'SAME LINE AS {CITY.upper()}!' if d <= 1 else f'{d} KM {"NORTH" if la > LAT else "SOUTH"} OF {CITY.upper()}', W / 2, 1450, 70, a=clamp((t - t0 - .1) / .15))
    if NOTE[0] <= t < NOTE[1]: text(cr, NOTE[2], W / 2, 1450, 70, mx=840, a=clamp((t - NOTE[0]) / .2))
    if 1.5 > t: text(cr, GUESS, W / 2, 1450, 58, 'Overpass', bold=True)
    if t >= ASK: text(cr, 'Which city next?', W / 2, 1450, 84, a=clamp((t - ASK) / .2))
    text(cr, f'Same latitude, {DEG}° N. City centres: Natural Earth.', W / 2, 1530, 26, 'Overpass', rgb=(.8, .87, .93)); return s
if __name__ == '__main__':
    if len(sys.argv) > 1:
        for v in sys.argv[1:]: frame(float(v)).write_to_png(f'globe_{v}.png')
        sys.exit()
    from scipy.io import wavfile
    q = 48000; a = np.zeros(int(q * DUR)); T = lambda d: np.arange(int(d * q)) / q
    for i, (t0, _, _) in enumerate(SHOW + [(END, 0, 0)]):
        for f, g in ((523 * 2 ** (i * 2 / 12), .35), (784 * 2 ** (i * 2 / 12), .25)): z = T(.4); j = int(t0 * q); a[j:j + len(z)] += np.sin(2 * np.pi * f * z) * np.exp(-z * 10) * np.minimum(1, z * 400) * g
    wavfile.write('fx_globe.wav', q, (np.tanh(a) * 26000).astype(np.int16))
    p = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'bgra', '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-', '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '19', '-pix_fmt', 'yuv420p', 'video_globe.mp4'], stdin=subprocess.PIPE)
    for i in range(int(DUR * FPS)): s = frame(i / FPS); s.flush(); p.stdin.write(bytes(s.get_data()))
    p.stdin.close(); p.wait()
