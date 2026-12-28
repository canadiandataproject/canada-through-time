"""TikTok X32: Edmonton vs Vancouver, who ADDED more land since 1975. X04/X26 battle format with one change from the X26
day-after review: the winner is hidden behind "?" at the start, and the score is land added, so the lead changes late.
Same 56 km square around each city, 100 m cells (JRC GHS-BUILT-S via web/data/sprawl on world-cities).
Run in a folder holding edmonton*.png, vancouver*.png, sprawl.json (as s.json) and ov800.ttf (Overpass 800, npm @fontsource/overpass).
    python3 vs_edm_van.py stills   # contact sheet
    python3 vs_edm_van.py          # video.mp4 (no audio; mux beat.wav from beat.py with D=14.5)
"""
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
N, PH = 560, 399        # 56 km square counted for both; the panel shows its middle 40 km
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
E_, V_ = load("edmonton", 600), load("vancouver", 840)
assert E_["full"] == [17235, 19044, 20219, 25422, 31765, 37617] and V_["full"] == [33528, 35636, 36790, 44950, 49397, 52896]
assert round((37617 - 17235) / 100) == 204 and round((52896 - 33528) / 100) == 194
def added(c, y): return float((c["ap"] <= y).sum() - c["full"][0]) / 100
def panel(c, y):
    on = c["ap"] <= y + 1e-4; im = c["land"].copy(); im[on] = COL[c["ep"][on]]
    return cv2.resize(im[c["rows"]].astype(np.uint8), (1080, 770), interpolation=cv2.INTER_AREA)
T0, T1, T2 = 2.0, 7.2, 10.4      # 1975 -> 2010 -> 2020; the last decade runs slower because the lead changes there
def yr(t):
    if t < .5: return 2020.
    if t < 1.7: x = (t - .5) / 1.2; return 2020 - 45 * (x * x * (3 - 2 * x))
    if t < T0: return 1975.
    if t < T1: return 1975 + 35 * (t - T0) / (T1 - T0)
    if t < T2: return 2010 + 10 * (t - T1) / (T2 - T1)
    return 2020.
def ease(x): x = min(1, max(0, x)); return x * x * (3 - 2 * x)
FLIP = next(i / FPS for i in range(int(T1 * FPS), int(T2 * FPS)) if added(E_, yr(i / FPS)) > added(V_, yr(i / FPS)))
TOPS = (300, 1110)
def tx(d, xy, s, f, fill, anchor="mm"): d.text(xy, s, font=f, fill=fill, anchor=anchor)
def frame(i):
    t = i / FPS; y = yr(t)
    can = np.full((H, W, 3), CREAM, np.uint8)
    for c, top in zip((E_, V_), TOPS): can[top:top + 770] = panel(c, y)
    im = Image.fromarray(can); d = ImageDraw.Draw(im, "RGBA")
    tx(d, (W / 2, 150), "EDMONTON vs VANCOUVER", an(104), INK)
    tx(d, (W / 2, 250), "Who added more city since 1975?", ov(54), ORG)
    ea, va = added(E_, y), added(V_, y); live = t >= T0
    lead = "" if not live or y < 1976 else "E" if ea > va else "V"
    for key, name, a, top in (("E", "EDMONTON", ea, TOPS[0]), ("V", "VANCOUVER", va, TOPS[1])):
        on = lead == key; pop = 8 * max(0, 1 - abs(t - FLIP - .15) / .2) if key == "E" else 0
        d.rounded_rectangle([24 - pop, top + 20 - pop, 480 + pop, top + 176 + pop], 22, fill=(*CREAM, 240), outline=ORG if on else None, width=7)
        tx(d, (46, top + 60), name, an(60), INK, "lm")
        tx(d, (46, top + 132), f"+{a:,.0f} km²" if live else "+ ?", an(72), ORG if live else INK, "lm")
        if on: d.rounded_rectangle([346, top + 106, 462, top + 158], 16, fill=ORG); tx(d, (404, top + 133), "LEADS", ov(31), CREAM)
    cy = (TOPS[0] + 770 + TOPS[1]) // 2
    d.rounded_rectangle([W / 2 - 150, cy - 62, W / 2 + 150, cy + 62], 40, fill=(*INK, 255)); tx(d, (W / 2, cy), str(int(y + 1e-3)), an(96), CREAM)
    def cap(s, f, fill, yy, a=1):
        w = d.textlength(s, font=f) / 2 + 26; d.rounded_rectangle([W / 2 - w, yy - 44, W / 2 + w, yy + 44], 24, fill=(*CREAM, int(240 * a))); tx(d, (W / 2, yy), s, f, (*fill, int(255 * a)))
    if t < 1.7: cap("Pick a side.", ov(56), INK, 1500)
    elif t < 4.2: cap("Black = there in 1975", ov(52), INK, 1500)
    elif t < 7.2: cap("Orange = built since", ov(52), ORG, 1500)
    elif t < FLIP: cap("It’s getting close...", ov(56), INK, 1500)
    elif t < T2: cap("Edmonton takes the lead!", ov(56), ORG, 1500)
    else:
        k2 = ease((t - 11.3) / .3); k3 = ease((t - 12.3) / .25)
        cap("Edmonton added more. Barely.", ov(52), ORG, 1400)
        if k2 > 0: cap("Vancouver is still bigger.", ov(52), INK, 1500, k2)
        if k3 > 0:
            d.rounded_rectangle([60, 640, W - 60, 800], 30, fill=(*INK, int(240 * k3))); tx(d, (W / 2, 720), "SO WHO WINS?", an(124), (*CREAM, int(255 * k3)))
    for yy, s in ((1838, "Built-up = 100 m squares at least 20% covered by buildings, same 56 km square"), (1866, "EU JRC GHS-BUILT-S satellite data (R2023A), 1975 to 2020")):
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
