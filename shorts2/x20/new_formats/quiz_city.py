"""TikTok X36: "Name this city from space". Four rounds, 3-2-1 countdown, the last answer is left to the comments. Buildings (100 m squares at
least 20% built, 2020, JRC GHS-BUILT-S via web/data/sprawl on world-cities) drawn as night lights; it is a drawing, not a night photo.
Run in a folder with <slug>.png, _relief.png, _water.png, s.json and ov800.ttf.   python3 quiz_city.py stills | python3 quiz_city.py"""
import json, subprocess, sys, math, cv2, numpy as np
from PIL import Image, ImageDraw, ImageFont
from scipy.io import wavfile
W, H, FPS, RD = 1080, 1920, 30, 4.2
AN = "/usr/share/fonts/truetype/google-fonts/ofl/anton/Anton-Regular.ttf"; _c = {}
an = lambda s: _c.setdefault(("a", s), ImageFont.truetype(AN, s)); ov = lambda s: _c.setdefault(("o", s), ImageFont.truetype("ov800.ttf", s))
Q = [("montreal", "MONTRÉAL", "EASY", 30, 0, 0), ("edmonton", "EDMONTON", "MEDIUM", 26, 0, 0), ("halifax", "HALIFAX", "HARD", 17, 0, 0), ("saskatoon", None, "EXPERT", 13, 0, 0)]
DUR = RD * 4 + .4
LV = {"EASY": (60, 200, 120), "MEDIUM": (70, 170, 255), "HARD": (200, 110, 255), "EXPERT": (255, 70, 90)}
S = 1300   # rendered square, a bit larger than the frame for the slow push-in
meta = {c["slug"]: c for c in json.load(open("s.json"))["cities"]}
def load(slug, half, dx, dy):
    ep = np.array(Image.open(slug + ".png")); n = ep.shape[0]; c = n // 2; h = half * 10; sl = (slice(c + dy - h, c + dy + h), slice(c + dx - h, c + dx + h))
    big = lambda p: np.array(Image.open(slug + p).convert("L").resize((n, n), Image.LANCZOS))[sl]
    on = ((ep >= 1)[sl]).astype(np.float32); yy, xx = np.mgrid[0:2 * h, 0:2 * h]; r = np.hypot(yy - h, xx - h) / (h * 1.42)
    rng = np.random.default_rng(4); when = r * .55 + rng.random(on.shape) * .25; jit = .55 + .45 * rng.random(on.shape)
    rel = cv2.resize(big("_relief.png").astype(np.float32) / 255, (S, S), interpolation=cv2.INTER_CUBIC); wat = cv2.GaussianBlur(cv2.resize((big("_water.png") > 100).astype(np.float32), (S, S), interpolation=cv2.INTER_LINEAR), (0, 0), 1)[..., None]
    land = np.array((26, 36, 54), np.float32) * (.55 + .75 * rel[..., None]); base = land * (1 - wat) + np.array((10, 62, 104), np.float32) * wat
    return on * jit, when, base
D = [load(*[q[i] for i in (0, 3, 4, 5)]) for q in Q]
g = (np.arange(1080) - 540) / 540; gx, gy = np.meshgrid(g, g); FADE = np.clip((1.0 - np.maximum(np.abs(gx) * .97, np.abs(gy))) / .16, 0, 1)[..., None].astype(np.float32)
BG = np.array((7, 11, 22), np.float32); TOP = 400
_lit = {}
def city(k, u):
    on, when, base = D[k]; f = min(1, u / .75)
    if f < 1 or k not in _lit:
        m = cv2.resize(on * np.clip((f * 1.05 - when) / .12, 0, 1), (S, S), interpolation=cv2.INTER_NEAREST).astype(np.float32)
        im = base + m[..., None] * np.array((235, 190, 105), np.float32) + cv2.GaussianBlur(m, (0, 0), 6)[..., None] * np.array((255, 170, 70), np.float32) * .42 + cv2.GaussianBlur(m, (0, 0), 26)[..., None] * np.array((200, 115, 50), np.float32) * .34
        im = np.clip(im, 0, 255)
        if f >= 1: _lit[k] = im
    else: im = _lit[k]
    w = int(S - 220 * u / RD * .8); o = (S - w) // 2; return cv2.resize(im[o:o + w, o:o + w], (1080, 1080), interpolation=cv2.INTER_AREA)
def tx(d, xy, s, f, fill, anchor="mm"): d.text(xy, s, font=f, fill=fill, anchor=anchor)
clamp = lambda x: max(0, min(1, x))
def back(x): x = clamp(x) - 1; return x * x * (2.7 * x + 1.7) + 1
def frame(i):
    t = i / FPS; k = min(3, int(t / RD)); u = t - k * RD; slug, name, lev, half, *_ = Q[k]
    can = np.tile(BG, (H, W, 1)); can[TOP:TOP + 1080] = city(k, u + (.55 if k == 0 else 0)) * FADE + BG * (1 - FADE)
    im = Image.fromarray(can.astype(np.uint8)); d = ImageDraw.Draw(im, "RGBA"); white = (245, 248, 255)
    tx(d, (W / 2, 175), "NAME THIS CITY", an(150), white)
    c = LV[lev]; w = d.textlength(f"{k + 1} OF 4: {lev}", font=an(62)) / 2 + 34; s = .7 + .3 * back(u / .25) if k else 1
    d.rounded_rectangle([W / 2 - w * s, 318 - 46 * s, W / 2 + w * s, 318 + 46 * s], 20, fill=c); tx(d, (W / 2, 318), f"{k + 1} OF 4: {lev}", an(max(20, int(62 * s))), (8, 12, 24))
    q = (u - .15) / 2.85
    if u < 3:
        n = 3 - int(clamp(q) * 2.999); f = clamp(q) * 3 % 1; cx, cy = W / 2, 1440; d.ellipse([cx - 84, cy - 84, cx + 84, cy + 84], fill=(8, 12, 24, 235)); d.arc([cx - 78, cy - 78, cx + 78, cy + 78], -90, -90 + 360 * (1 - clamp(q)), fill=c, width=14); tx(d, (cx, cy + 2), str(n), an(int(92 + 22 * (1 - f) ** 3)), white)
    elif name:
        z = back((u - 3) / .22); f = an(max(20, int(150 * (.6 + .4 * z)))); w = d.textlength(name, font=f) / 2 + 44; d.rounded_rectangle([W / 2 - w, 1440 - 98, W / 2 + w, 1440 + 98], 30, fill=c); tx(d, (W / 2, 1440), name, f, (8, 12, 24))
    else:
        z = back((u - 3) / .22); w = 470 * (.7 + .3 * z); d.rounded_rectangle([W / 2 - w, 1440 - 98, W / 2 + w, 1440 + 98], 30, fill=c); tx(d, (W / 2, 1440), "COMMENT YOUR GUESS", an(int(100 * (.7 + .3 * z))), (8, 12, 24))
    tx(d, (W / 2, 1850), "Lights = 100 m squares at least 20% covered by buildings, 2020 (EU JRC GHS-BUILT-S). Not a night photo.", ov(21), (150, 165, 190))
    return np.asarray(im.convert("RGB")).tobytes()
def audio():
    sr = 48000; a = np.zeros(int(sr * DUR)); T = lambda d: np.arange(int(d * sr)) / sr
    def add(t0, s): j = int(t0 * sr); s = s[:len(a) - j]; a[j:j + len(s)] += s
    for k in range(4):
        for j in range(3): z = T(.09); add(k * RD + .15 + .95 * j, np.sin(2 * np.pi * (880 if j < 2 else 1100) * z) * np.exp(-z * 45) * .5)
        for f in ((523, 659, 784) if Q[k][1] else (392, 466)): z = T(.5); add(k * RD + 3, np.sin(2 * np.pi * f * z) * np.exp(-z * 7) * .25)
    wavfile.write("fx.wav", sr, (np.tanh(a) * 26000).astype(np.int16))
if __name__ == "__main__":
    if sys.argv[1:] == ["stills"]:
        o = Image.new("RGB", (450 * 4, 1600)); [o.paste(Image.frombytes("RGB", (W, H), frame(int(t * FPS))).resize((450, 800)), (j % 4 * 450, j // 4 * 800)) for j, t in enumerate((0, 1.5, 3.6, 4.6, 7.8, 12, 14.5, 16.8))]; o.save("quiz.jpg")
    else:
        audio(); p = subprocess.Popen(["ffmpeg", "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-crf", "18", "-preset", "veryfast", "-pix_fmt", "yuv420p", "quiz_raw.mp4"], stdin=subprocess.PIPE)
        for i in range(int(DUR * FPS)): p.stdin.write(frame(i))
        p.stdin.close(); p.wait()
