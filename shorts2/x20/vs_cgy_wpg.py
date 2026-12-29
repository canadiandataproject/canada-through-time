"""TikTok X35: Calgary vs Winnipeg. "Has Calgary added a whole Winnipeg since 1975?" Battle look (X04/X32) with a goal bar instead of a
score race: land Calgary added, measured against Winnipeg's built-up land. Passes 1975 Winnipeg, falls short of today's.
Same 48 km square around each city, 100 m cells (JRC GHS-BUILT-S via web/data/sprawl on world-cities).
Run in a folder holding calgary*.png, winnipeg*.png, sprawl.json (as s.json) and ov800.ttf (Overpass 800).
    python3 vs_cgy_wpg.py stills      python3 vs_cgy_wpg.py   # video.mp4 (no audio; mux beat.py with D=14.5)"""
import json, subprocess, sys
import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from scipy.ndimage import distance_transform_edt
W, H, FPS, DUR = 1080, 1920, 30, 14.5
AN = "/usr/share/fonts/truetype/google-fonts/ofl/anton/Anton-Regular.ttf"; OV = "ov800.ttf"
_c = {}
def an(s): return _c.setdefault(("a", s), ImageFont.truetype(AN, s))
def ov(s): return _c.setdefault(("o", s), ImageFont.truetype(OV, s))
Ep = json.load(open("s.json"))["epochs"]
INK = (27, 26, 24); CREAM = (250, 245, 234); ORG = (226, 76, 28)
COL = np.array([INK, INK, (240, 150, 40), (238, 124, 34), (232, 98, 30), ORG, (214, 48, 24)], np.float32)
N, PH = 480, 320        # 48 km square counted for both; the panel shows its middle 32 km
def load(slug, n):
    ep = np.array(Image.open(slug + ".png")); o = (n - N) // 2; ep = ep[o:o + N, o:o + N]
    ap = np.full(ep.shape, np.inf, np.float32); ap[ep == 1] = 1975
    for k in range(2, 7):   # spread each epoch's new squares through its years, nearest to older built-up first
        m = ep == k; d = distance_transform_edt(~((ep >= 1) & (ep < k))); r = d[m].argsort().argsort() / max(1, m.sum() - 1)
        ap[m] = Ep[k - 2] + (Ep[k - 1] - Ep[k - 2]) * (.04 + .96 * r)
    rel = np.array(Image.open(slug + "_relief.png").convert("L").resize((n, n), Image.LANCZOS), np.float32)[o:o + N, o:o + N] / 255
    wat = np.array(Image.open(slug + "_water.png").convert("L").resize((n, n)))[o:o + N, o:o + N] > 100
    land = np.array((243, 236, 221), np.float32) * (.80 + .24 * rel[..., None]); land[wat] = (120, 178, 210)
    full = [int(((ep >= 1) & (ep <= k)).sum()) for k in range(1, 7)]
    return dict(ep=ep, ap=ap, land=np.clip(land, 0, 255), rows=slice(N // 2 - PH // 2, N // 2 - PH // 2 + PH), full=full)
E_, V_ = load("calgary", 560), load("winnipeg", 480)
C0, C1, G0, G1 = E_["full"][0] / 100, E_["full"][-1] / 100, V_["full"][0] / 100, V_["full"][-1] / 100
ADD = C1 - C0; PCT = round(100 * ADD / G1); print("Calgary", C0, C1, "added", ADD, "Winnipeg", G0, G1, "pct", PCT)
assert G0 < ADD < G1
def added(c, y): return float((c["ap"] <= y).sum() - c["full"][0]) / 100
def panel(c, y):
    on = c["ap"] <= y + 1e-4; im = c["land"].copy(); im[on] = COL[c["ep"][on]]
    return cv2.resize(im[c["rows"]].astype(np.uint8), (1080, 720), interpolation=cv2.INTER_AREA)
T0, T1, T2 = 2.0, 7.2, 10.4      # 1975 -> 2010 -> 2020; the last decade runs slower because the lead changes there
def yr(t):
    if t < .5: return 2020.
    if t < 1.7: x = (t - .5) / 1.2; return 2020 - 45 * (x * x * (3 - 2 * x))
    if t < T0: return 1975.
    if t < T1: return 1975 + 35 * (t - T0) / (T1 - T0)
    if t < T2: return 2010 + 10 * (t - T1) / (T2 - T1)
    return 2020.
def ease(x): x = min(1, max(0, x)); return x * x * (3 - 2 * x)
FLIP = next(i / FPS for i in range(int(T0 * FPS), int(T2 * FPS)) if added(E_, yr(i / FPS)) >= G0)
TOPS = (290, 1180)
def tx(d, xy, s, f, fill, anchor="mm"): d.text(xy, s, font=f, fill=fill, anchor=anchor)
def frame(i):
    t = i / FPS; y = yr(t)
    can = np.full((H, W, 3), CREAM, np.uint8)
    for c, top in zip((E_, V_), TOPS): can[top:top + 720] = panel(c, y)
    im = Image.fromarray(can); d = ImageDraw.Draw(im, "RGBA")
    tx(d, (W / 2, 150), "CALGARY vs WINNIPEG", an(112), INK)
    tx(d, (W / 2, 245), "Has Calgary added a Winnipeg since 1975?", ov(48), ORG)
    ea = added(E_, y); live = t >= T0
    for name, c, top in (("CALGARY", E_, TOPS[0]), ("WINNIPEG", V_, TOPS[1])):
        d.rounded_rectangle([24, top + 20, 430, top + 176], 22, fill=(*CREAM, 240))
        tx(d, (46, top + 60), name, an(60), INK, "lm")
        tx(d, (46, top + 132), f"{(c['ap'] <= y).sum() / 100:,.0f} km²", an(72), ORG if live else INK, "lm")
    d.rounded_rectangle([W - 280, 312, W - 24, 424], 34, fill=(*INK, 255)); tx(d, (W - 152, 368), str(int(y + 1e-3)), an(92), CREAM)
    def cap(s, f, fill, yy, a=1):
        w = d.textlength(s, font=f) / 2 + 26; d.rounded_rectangle([W / 2 - w, yy - 44, W / 2 + w, yy + 44], 24, fill=(*CREAM, int(240 * a))); tx(d, (W / 2, yy), s, f, (*fill, int(255 * a)))
    def bar(p, s, mark):   # Calgary's added land against today's Winnipeg
        x0, x1, y0 = 40, W - 40, 1096; tx(d, (W / 2, y0 - 44), s, ov(48), INK)
        d.rounded_rectangle([x0, y0 - 6, x1, y0 + 54], 18, fill=(214, 206, 190)); d.rounded_rectangle([x0, y0 - 6, x0 + max(36, (x1 - x0) * p), y0 + 54], 18, fill=ORG)
        xm = x0 + (x1 - x0) * G0 / G1; d.rectangle([xm - 3, y0 - 6, xm + 3, y0 + 54], fill=INK); tx(d, (xm - 14, y0 + 25), "1975 Winnipeg", ov(30), CREAM if p > .55 else INK, "rm"); tx(d, (x1 - 12, y0 + 25), "today", ov(30), INK, "rm")
    if t < T0: cap("Guess: yes or no?" if t < 1.7 else "Black = there in 1975", ov(56), INK, 1096)
    else: bar(ea / G1, f"Calgary has added {ea:,.0f} km²", True)
    if FLIP <= t < FLIP + 1.6: cap("That’s all of 1975 Winnipeg!", ov(56), ORG, 940, ease((t - FLIP) / .2))
    if t >= T2 + .3:
        k2 = ease((t - T2 - .3) / .3); cap(f"But only {PCT}% of today’s Winnipeg", ov(52), INK, 940, k2)
    k3 = ease((t - 12.3) / .25)
    if k3 > 0:
        d.rounded_rectangle([60, 560, W - 60, 720], 30, fill=(*INK, int(240 * k3))); tx(d, (W / 2, 640), "WHICH ONE’S YOURS?", an(112), (*CREAM, int(255 * k3)))
    for yy, s in ((1846, "Built-up = 100 m squares at least 20% covered by buildings, same 48 km square"), (1874, "EU JRC GHS-BUILT-S satellite data (R2023A), 1975 to 2020")):
        w = d.textlength(s, font=ov(22)) / 2 + 12; d.rectangle([W / 2 - w, yy - 15, W / 2 + w, yy + 14], fill=(*CREAM, 215)); tx(d, (W / 2, yy), s, ov(22), (80, 75, 68))
    return np.asarray(im.convert("RGB")).tobytes()
if __name__ == "__main__":
    print("lead changes at", round(FLIP, 2), "s, year", int(yr(FLIP)))
    if len(sys.argv) > 1 and sys.argv[1] == "stills":
        ts = (0, 1.1, 2.5, 5, 8, 9.5, 11, 14)
        ims = [Image.frombytes("RGB", (W, H), frame(int(t * FPS))).resize((450, 800)) for t in ts]
        o = Image.new("RGB", (450 * 4, 1600)); [o.paste(m, (i % 4 * 450, i // 4 * 800)) for i, m in enumerate(ims)]; o.save("stills.jpg")
    else:
        p = subprocess.Popen(["ffmpeg", "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
                              "-c:v", "libx264", "-crf", "18", "-preset", "veryfast", "-pix_fmt", "yuv420p", "video.mp4"], stdin=subprocess.PIPE)
        for i in range(int(DUR * FPS)): p.stdin.write(frame(i))
        p.stdin.close(); p.wait()
