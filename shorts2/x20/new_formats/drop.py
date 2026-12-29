"""TikTok X38: "We dropped Edmonton on..." Edmonton's built-up shape (2020, JRC GHS-BUILT-S via web/data/sprawl) set down on other cities at the same
scale, north up, downtown on downtown. Landmarks are placed by their real distance and direction from downtown Edmonton; every line is computed or
asserted below. Run with <slug>.png/_relief/_water, s.json, ov800.ttf.   python3 drop.py stills | python3 drop.py"""
import json, math, subprocess, sys, cv2, numpy as np
from PIL import Image, ImageDraw, ImageFont
from scipy.io import wavfile
W, H, FPS, RD, DUR = 1080, 1920, 30, 3.7, 15.6
AN = "/usr/share/fonts/truetype/google-fonts/ofl/anton/Anton-Regular.ttf"; _c = {}
an = lambda s: _c.setdefault(("a", s), ImageFont.truetype(AN, s)); ov = lambda s: _c.setdefault(("o", s), ImageFont.truetype("ov800.ttf", s))
CT = {c["slug"]: c for c in json.load(open("s.json"))["cities"]}
def off(la, lo, o): return np.array([(lo - o[1]) * math.cos(math.radians((la + o[0]) / 2)) * 111.32, (la - o[0]) * 111.2])   # km east, km north
ED = (53.5461, -113.4938); PLACE = {"wem": off(53.5225, -113.6242, ED), "mw": off(53.456, -113.43, ED), "sa": off(53.6305, -113.6256, ED)}
VIEW, PW, PH, TOP = 45.0, 1080, 1130, 400; S = PW / VIEW   # px per km
def grid(slug, suf): im = Image.open(slug + suf); n = 20 * CT[slug]["half_km"]; return np.array(im.convert("L") if suf != ".png" else im).astype(np.float32) if im.size[0] == n else np.array(im.convert("L").resize((n, n), Image.LANCZOS)).astype(np.float32)
def warp(a, slug, down, flag=cv2.INTER_AREA):   # crop so "down" (lat, lon) sits in the middle of the panel
    n = a.shape[0]; e, no = off(*down, (CT[slug]["lat"], CT[slug]["lon"])); cx, cy = n / 2 + e * 10, n / 2 - no * 10; k = S / 10
    return cv2.warpAffine(a, np.array([[k, 0, PW / 2 - cx * k], [0, k, PH / 2 - cy * k]]), (PW, PH), flags=cv2.INTER_LINEAR if flag is None else flag, borderValue=0)
on = (grid("edmonton", ".png") >= 1).astype(np.uint8); cl = cv2.morphologyEx(on, cv2.MORPH_CLOSE, np.ones((9, 9), np.uint8)); n, l, st, _ = cv2.connectedComponentsWithStats(cl)
big = np.isin(l, [i for i in range(1, n) if st[i, 4] > 600]).astype(np.float32); riv = grid("edmonton", "_water.png") > 100; big[riv] = 0
SL = np.clip((cv2.GaussianBlur(warp(big, "edmonton", ED, None), (0, 0), 2.2) - .5) * 4 + .5, 0, 1); ST = warp(on.astype(np.float32), "edmonton", ED, cv2.INTER_NEAREST)
CITY = [("vancouver", "VANCOUVER", (49.2827, -123.1207)), ("toronto", "TORONTO", (43.6532, -79.3832)), ("montreal", "MONTRÉAL", (45.5017, -73.5673)), ("calgary", "CALGARY", (51.0447, -114.0719))]
D = []
for s, nm, dn in CITY:
    w = np.clip(warp((grid(s, "_water.png") > 100).astype(np.float32), s, dn, None), 0, 1)[..., None]; rel = warp(grid(s, "_relief.png") / 255, s, dn, None)[..., None]; b = warp((grid(s, ".png") >= 1).astype(np.float32), s, dn, cv2.INTER_NEAREST)[..., None]
    land = np.array((222, 232, 226), np.float32) * (.70 + .36 * rel); m = land * (1 - b) + np.array((112, 128, 134), np.float32) * b; m = m * (1 - w) + np.array((92, 176, 220), np.float32) * w; D.append(np.clip(m, 0, 255))
    D[-1] = (D[-1], round(100 * float((SL * w[..., 0]).sum() / SL.sum())), round(100 * float((SL * b[..., 0]).sum() / b.sum())), w[..., 0]); print(nm, "Edmonton on water %", D[-1][1], "built-up covered %", D[-1][2])
wat = lambda k, p: D[k][3][int(PH / 2 - p[1] * S), int(PW / 2 + p[0] * S)] > .5
ubc = off(49.2606, -123.2460, CITY[0][2]); gap = float(np.hypot(*(ubc - PLACE["wem"]))); print("West Ed to UBC", round(gap, 2), "km"); assert gap < .8 and wat(1, PLACE["mw"]) and not wat(2, PLACE["sa"])
LINE = [("West Edmonton Mall lands on UBC", "wem", "West Ed"), ("Mill Woods is in Lake Ontario", "mw", "Mill Woods"), ("St. Albert is now in Laval", "sa", "St. Albert"), (f"{D[3][2]}% of Calgary: gone", None, None)]
INK, PINK, DARK = (16, 24, 38), (228, 26, 110), (140, 8, 66); clamp = lambda x: max(0., min(1., x))
def back(x): x = clamp(x) - 1; return x * x * (2.7 * x + 1.7) + 1
def tx(d, p, s, f, fill, anchor="mm"): d.text(p, s, font=f, fill=fill, anchor=anchor)
FT = .62
def slab(m, u):
    z = 0 if u >= FT else 1 - (u / FT) ** 2.2; b = 0 if u < FT else max(0, math.sin((u - FT) / .22 * math.pi)) * .035 if u < FT + .22 else 0; h = z + b
    sc = 1 + .55 * h; lift = 330 * h
    def T(a, k, dy): return cv2.warpAffine(a, np.array([[k, 0, PW / 2 * (1 - k)], [0, k, PH / 2 * (1 - k) + dy]]), (PW, PH), flags=cv2.INTER_LINEAR)
    sh = cv2.GaussianBlur(T(SL, 1 + .1 * h, 26 + 60 * h), (0, 0), 10 + 40 * h)[..., None] * (.55 - .3 * min(1, h)); m = m * (1 - sh)
    side = np.zeros((PH, PW), np.float32)
    for j in range(0, 19, 3): side = np.maximum(side, T(SL, sc, -lift + j))
    m = m * (1 - side[..., None]) + np.array(DARK, np.float32) * side[..., None]; top = T(SL, sc, -lift - 4)[..., None]; tex = T(ST, sc, -lift - 4)[..., None]
    col = np.array(PINK, np.float32) * (1 - .0 * tex) + np.array((26, 60, 40), np.float32) * tex; al = .90 if u < FT else .90 - .24 * clamp((u - FT - .3) / .4)
    return m * (1 - top * al) + np.clip(col, 0, 255) * top * al
_cache = {}
def frame(i):
    t = i / FPS; k = min(3, int(t / RD)); u = t - k * RD; key = (k, u >= FT + .75)
    if key[1] and key in _cache: m = _cache[key]
    else:
        m = slab(D[k][0], u if k else u + .02)
        if key[1]: _cache[key] = m
    if FT < u < FT + .28: a = 14 * (1 - (u - FT) / .28); m = np.roll(m, (int(a * math.sin(u * 95)), int(a * math.cos(u * 80))), (0, 1))
    can = np.empty((H, W, 3), np.uint8); can[:] = INK; can[TOP:TOP + PH] = np.clip(m, 0, 255).astype(np.uint8); im = Image.fromarray(can); d = ImageDraw.Draw(im, "RGBA"); WH = (255, 255, 255)
    tx(d, (W / 2, 165), "WE DROPPED EDMONTON ON", an(100), WH); nm = CITY[k][1]; s = .7 + .3 * back(u / .25) if k else 1; f = an(int(128 * s)); w = d.textlength(nm, font=f) / 2 + 38; d.rectangle([W / 2 - w, 300 - 78 * s, W / 2 + w, 300 + 78 * s], fill=PINK); tx(d, (W / 2, 300), nm, f, WH)
    line, p, lab = LINE[k]
    if u > 1.15:
        z = back((u - 1.15) / .22)
        if p:
            x, y = PW / 2 + PLACE[p][0] * S, TOP + PH / 2 - PLACE[p][1] * S; r = 17 * z; d.ellipse([x - r, y - r, x + r, y + r], fill=WH, outline=INK, width=6); f = ov(44); hw = d.textlength(lab, font=f) / 2 + 20; ly = y - 66 if p != "mw" else y + 66; lx = max(hw + 12, x); d.rounded_rectangle([lx - hw, ly - 34, lx + hw, ly + 34], 14, fill=WH); tx(d, (lx, ly), lab, f, INK)
        f = ov(int(58 * (.75 + .25 * z))); hw = d.textlength(line, font=f) / 2 + 34; d.rounded_rectangle([W / 2 - hw, 1424, W / 2 + hw, 1518], 24, fill=(255, 255, 255, 250)); tx(d, (W / 2, 1471), line, f, INK)
    if k == 0 and u <= 1.15: tx(d, (W / 2, 1600), "Same scale. Downtown on downtown.", ov(46), (190, 202, 220))
    if t > 13.4: z = back((t - 13.4) / .25); d.rounded_rectangle([90, 860 - 100 * z, W - 90, 860 + 100 * z], 34, fill=(16, 24, 38, 240)); tx(d, (W / 2, 860), "WHERE NEXT?", an(int(150 * (.7 + .3 * z))), WH)
    tx(d, (W / 2, 1850), "Pink = Edmonton-area land with buildings, gaps closed, 2020 (EU JRC GHS-BUILT-S). North up.", ov(21), (150, 165, 190))
    return np.asarray(im.convert("RGB")).tobytes()
def audio():
    sr = 48000; a = np.zeros(int(sr * DUR)); z = np.arange(int(.45 * sr)) / sr; s = np.sin(2 * np.pi * (46 * z + 3.2 * (1 - np.exp(-28 * z)))) * np.exp(-z * 9) + .25 * np.random.default_rng(3).standard_normal(len(z)) * np.exp(-z * 45)
    for k in range(4): j = int((k * RD + FT) * sr); a[j:j + len(s)] += s
    z = np.arange(int(.12 * sr)) / sr
    for k in range(4): j = int((k * RD + 1.15) * sr); a[j:j + len(z)] += np.sin(2 * np.pi * 740 * z) * np.exp(-z * 35) * .4
    wavfile.write("fx.wav", sr, (np.tanh(a * 1.1) * 28000).astype(np.int16))
if __name__ == "__main__":
    if sys.argv[1:] == ["stills"]:
        o = Image.new("RGB", (450 * 5, 1600)); [o.paste(Image.frombytes("RGB", (W, H), frame(int(t * FPS))).resize((450, 800)), (j % 5 * 450, j // 5 * 800)) for j, t in enumerate((0, .4, .7, 2.5, 4.1, 6.2, 9.5, 11.5, 12.9, 15))]; o.save("drop.jpg")
    else:
        audio(); p = subprocess.Popen(["ffmpeg", "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-crf", "18", "-preset", "veryfast", "-pix_fmt", "yuv420p", "drop_raw.mp4"], stdin=subprocess.PIPE)
        for i in range(int(DUR * FPS)): p.stdin.write(frame(i))
        p.stdin.close(); p.wait()
