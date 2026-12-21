"""TikTok X04B: Saskatoon vs Regina, who spread more since 1975. Follow-up to X04 (Edmonton vs Calgary), city pair changed.
Same 32 km square around each downtown, 100 m cells (JRC GHS-BUILT-S via web/data/sprawl on world-cities).
Run in a folder holding saskatoon*.png, regina*.png and sprawl.json (as s.json). Fonts: Anton, Overpass 800 in ~/.fonts.
    python3 vs_ssk_rgn.py stills   # contact sheet
    python3 vs_ssk_rgn.py          # video.mp4 (no audio; mux beat.wav from beat.py)
"""
import json, subprocess, sys
import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from scipy.ndimage import distance_transform_edt
W, H, FPS, DUR = 1080, 1920, 30, 18.0
AN = "/root/.fonts/Anton-Regular.ttf"; OV = "/root/.fonts/Overpass_800ExtraBold.ttf"
_c = {}
def an(s): return _c.setdefault(("a", s), ImageFont.truetype(AN, s))
def ov(s): return _c.setdefault(("o", s), ImageFont.truetype(OV, s))
meta = json.load(open("s.json")); Ep = meta["epochs"]
INK = (27, 26, 24); CREAM = (250, 245, 234); ORG = (226, 76, 28)
COL = np.array([INK, INK, (240, 150, 40), (238, 124, 34), (232, 98, 30), ORG, (214, 48, 24)], np.float32)
N = 320                 # 32 km square for both (Regina's file is 32 km; Saskatoon's 36 km is cropped to the centre)
PH = 228                # rows shown per panel (22.8 km), drawn 3.375 px per cell -> 1080 x 770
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
S_, R_ = load("saskatoon", 360), load("regina", 320)
# checked by hand Dec 21 2026: squares >= 20% built, same 32 km square
assert S_["full"][0] == 4209 and S_["full"][-1] == 8140 and R_["full"][0] == 4527 and R_["full"][-1] == 7692
assert S_["full"][3] < R_["full"][3] and S_["full"][4] > R_["full"][4]   # Regina ahead in 2000, Saskatoon ahead by 2010
def area(c, y): return float((c["ap"] <= y).sum()) / 100
def panel(c, y):
    on = c["ap"] <= y + 1e-4; im = c["land"].copy(); im[on] = COL[c["ep"][on]]
    return cv2.resize(im[c["rows"]].astype(np.uint8), (1080, 770), interpolation=cv2.INTER_NEAREST)
def yr(t):
    if t < 1.2: return 2020.
    if t < 3.4: x = (t - 1.2) / 2.2; return 2020 - 45 * (x * x * (3 - 2 * x))
    if t < 4.2: return 1975.
    if t < 12.0: return 1975 + 45 * (t - 4.2) / 7.8
    return 2020.
def ease(x): x = min(1, max(0, x)); return x * x * (3 - 2 * x)
TOPS = (300, 1110)
def tx(d, xy, s, f, fill, anchor="mm"): d.text(xy, s, font=f, fill=fill, anchor=anchor)
def frame(i):
    t = i / FPS; y = yr(t)
    can = np.full((H, W, 3), CREAM, np.uint8)
    for c, top in zip((S_, R_), TOPS): can[top:top + 770] = panel(c, y)
    im = Image.fromarray(can); d = ImageDraw.Draw(im, "RGBA")
    tx(d, (W / 2, 118), "SASKATOON vs REGINA", an(108), INK)
    tx(d, (W / 2, 232), "Who spread more since 1975?", ov(56), ORG)
    sa, ra = area(S_, y), area(R_, y); lead = "S" if sa > ra + .05 else "R" if ra > sa + .05 else ""
    for key, name, a, top in (("S", "SASKATOON", sa, TOPS[0]), ("R", "REGINA", ra, TOPS[1])):
        on = lead == key
        d.rounded_rectangle([24, top + 20, 450, top + 170], 22, fill=(*CREAM, 235), outline=ORG if on else None, width=6)
        tx(d, (46, top + 58), name, an(60), INK, "lm"); tx(d, (46, top + 128), f"{a:.0f} km²", an(70), ORG if y > 1975.5 else INK, "lm")
        if on:
            d.rounded_rectangle([330, top + 104, 436, top + 152], 16, fill=ORG); tx(d, (383, top + 129), "LEADS", ov(28), CREAM)
    Y = str(int(y + 1e-3)); cy = (TOPS[0] + 770 + TOPS[1]) // 2
    d.rounded_rectangle([W / 2 - 150, cy - 62, W / 2 + 150, cy + 62], 40, fill=(*INK, 255)); tx(d, (W / 2, cy), Y, an(96), CREAM)
    def cap(s, f, fill, yy, a=1):
        w = d.textlength(s, font=f) / 2 + 26; d.rounded_rectangle([W / 2 - w, yy - 44, W / 2 + w, yy + 44], 24, fill=(*CREAM, int(235 * a))); tx(d, (W / 2, yy), s, f, (*fill, int(255 * a)))
    if t < 1.2: cap("2020. Now rewind.", ov(52), INK, 1730)
    elif t < 4.2: cap("Black = built by 1975", ov(52), INK, 1730)
    elif t < 12.0: cap("Orange = built since", ov(52), ORG, 1730)
    else:
        k1 = ease((t - 12.0) / 0.4); k2 = ease((t - 13.6) / 0.4); k3 = ease((t - 15.4) / 0.4)
        ds, dr = (S_["full"][-1] - S_["full"][0]) / 100, (R_["full"][-1] - R_["full"][0]) / 100
        cap(f"Saskatoon +{ds:.0f} km²  ·  Regina +{dr:.0f} km²", ov(44), INK, 1600, k1)
        if k2 > 0: cap("1975: Regina was bigger.", ov(50), INK, 1700, k2); cap("By 2010, Saskatoon passed it.", ov(50), ORG, 1790, k2)
        if k3 > 0:
            d.rounded_rectangle([60, 640, W - 60, 800], 30, fill=(*INK, int(240 * k3))); tx(d, (W / 2, 720), "WHICH SIDE ARE YOU ON?", an(92), (*CREAM, int(255 * k3)))
    tx(d, (W / 2, H - 40), "Built-up = 100 m squares at least 20% covered by buildings, same 32 km square", ov(21), (95, 90, 82), "ms")
    tx(d, (W / 2, H - 12), "EU JRC GHS-BUILT-S satellite data (R2023A)", ov(21), (95, 90, 82), "ms")
    return np.asarray(im.convert("RGB")).tobytes()
if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "stills":
        ts = (0, 2.4, 4.0, 8, 10, 12.5, 14.2, 16.5)
        ims = [Image.frombytes("RGB", (W, H), frame(int(t * FPS))).resize((360, 640)) for t in ts]
        o = Image.new("RGB", (360 * len(ts), 640)); [o.paste(m, (i * 360, 0)) for i, m in enumerate(ims)]; o.save("stills.jpg")
    else:
        p = subprocess.Popen(["ffmpeg", "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
                              "-c:v", "libx264", "-crf", "18", "-preset", "veryfast", "-pix_fmt", "yuv420p", "video.mp4"], stdin=subprocess.PIPE)
        for i in range(int(DUR * FPS)): p.stdin.write(frame(i))
        p.stdin.close(); p.wait()
