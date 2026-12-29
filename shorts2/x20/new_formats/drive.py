"""TikTok X37: "Can you drive from Edmonton to Iqaluit?" Navigation-app look (our own, no real app copied). Route = shortest path on Natural Earth
1:10m roads (route.py); distances scaled per leg to OSRM / OpenStreetMap driving distances read Dec 29 2026: 1,355 + 1,429 + 426 + 544 + 665
= 4,419 km. End of the Trans-Taiga Road 54.8278 N 69.8580 W, straight line to Iqaluit 996 km. "Farthest you can get from a town on a road in
North America" = jamesbayroad.com (745 km). No road into Nunavut = CanNor. Run with route.json, ne_10m_land/lakes.geojson, SR_50M.tif, ov800.ttf.
    python3 drive.py stills | python3 drive.py"""
import json, os, subprocess, sys, math, cv2, numpy as np
from PIL import Image, ImageDraw, ImageFont
from pyproj import Transformer
Image.MAX_IMAGE_PIXELS = None
W, H, FPS, DUR = 1080, 1920, 30, 17.0
AN = "/usr/share/fonts/truetype/google-fonts/ofl/anton/Anton-Regular.ttf"; _c = {}
an = lambda s: _c.setdefault(("a", s), ImageFont.truetype(AN, s)); ov = lambda s: _c.setdefault(("o", s), ImageFont.truetype("ov800.ttf", s))
CRS = "+proj=laea +lat_0=58 +lon_0=-90 +units=km"; F = Transformer.from_crs(4326, CRS, always_xy=True); B = Transformer.from_crs(CRS, 4326, always_xy=True)
X0, X1, Y0, Y1, R = -2150, 1950, -2750, 2950, .85
MW, MH = int((X1 - X0) / R), int((Y1 - Y0) / R); px = lambda x, y: ((np.asarray(x) - X0) / R, (Y1 - np.asarray(y)) / R)
def polys(f):
    for ft in json.load(open(f))["features"]:
        g = ft["geometry"]
        for p in ([g["coordinates"]] if g["type"] == "Polygon" else g["coordinates"]): yield p, ft["properties"]
def build():
    if os.path.exists("base.png"): return cv2.imread("base.png")
    def mask(fs, big=0):
        m = np.zeros((MH, MW), np.uint8)
        for f in fs:
            for p, pr in polys(f):
                a = np.array(p[0])[:, :2]
                if a[:, 0].min() > -20 or a[:, 0].max() < -175 or a[:, 1].max() < 15: continue
                rings = []
                for r in p:
                    r = np.array(r)[:, :2]; seg = np.hypot(*np.diff(r, axis=0).T)
                    if seg.max(initial=0) > 2: t = np.concatenate([[0], np.cumsum(seg)]); u = np.unique(np.concatenate([t, np.arange(0, t[-1], 1)])); r = np.column_stack([np.interp(u, t, r[:, 0]), np.interp(u, t, r[:, 1])])
                    x, y = px(*F.transform(np.clip(r[:, 0], -179.9, 40), np.maximum(r[:, 1], 5))); rings.append(np.round(np.column_stack([x, y]) * 16).astype(np.int32))
                cv2.fillPoly(m, rings, 255, cv2.LINE_AA, 4)
        return m.astype(np.float32)[..., None] / 255
    land = mask(["ne_10m_land.geojson", "ne_10m_minor_islands.geojson"]); lake = mask(["ne_10m_lakes.geojson"])
    sr = np.array(Image.open("SR_50M.tif").convert("L")); sh, sw = sr.shape; k = 3
    gx, gy = np.meshgrid(np.arange(0, MW, k), np.arange(0, MH, k)); lo, la = B.transform(X0 + gx * R, Y1 - gy * R)
    rel = cv2.remap(sr, ((lo + 180) / 360 * sw).astype(np.float32), ((90 - la) / 180 * sh).astype(np.float32), cv2.INTER_LINEAR).astype(np.float32) / 255; rel = cv2.resize(rel, (MW, MH), interpolation=cv2.INTER_CUBIC)[..., None]
    la = cv2.resize(la.astype(np.float32), (MW, MH))[..., None]; north = np.clip((la - 52) / 14, 0, 1)
    c = np.array((206, 226, 190), np.float32) * (1 - north) + np.array((236, 240, 242), np.float32) * north; l = c * (.52 + .62 * rel); sea = np.array((128, 190, 226), np.float32)
    im = sea * (1 - land) + l * land; im = im * (1 - lake) + sea * lake; im = np.clip(im, 0, 255).astype(np.uint8)
    adm = json.load(open("/home/claude/canada-through-time/data/raw/naturalearth/ne_10m_admin_1_states_provinces.geojson"))
    ln = im.copy()
    for ft in adm["features"]:
        if ft["properties"].get("adm0_a3") not in ("CAN", "USA"): continue
        g = ft["geometry"]
        for p in ([g["coordinates"]] if g["type"] == "Polygon" else g["coordinates"]):
            r = np.array(p[0]); 
            if r[:, 0].max() > 0: continue
            x, y = px(*F.transform(r[:, 0], r[:, 1])); cv2.polylines(ln, [np.round(np.column_stack([x, y]) * 16).astype(np.int32)], True, (150, 160, 165), 2, cv2.LINE_AA, 4)
    keep = (land * (1 - lake)); im = (im * (1 - keep * .75) + ln * keep * .75).astype(np.uint8)[..., ::-1]; cv2.imwrite("base.png", im); return im
BASE = build()[..., ::-1]
R_ = json.load(open("route.json")); xy, km = [], []; acc = 0
# legs in route.json: Edm-Wpg, Wpg-Hearst, Hearst-Matagami, Matagami-TTR, TTR-end; OSRM's middle two waypoints were Cochrane and Matagami, so scale legs 2+3 together
def leglen(L): return np.concatenate([[0], np.cumsum(np.hypot(*np.diff(np.column_stack(F.transform(*np.array(L).T)), axis=0).T))])
raw = [leglen(L) for L in R_]; mid = (1429.0 + 426.0) / (raw[1][-1] + raw[2][-1]); SC = [1354.8 / raw[0][-1], mid, mid, 544.4 / raw[3][-1], 665.0 / raw[4][-1]]; MARK = [0]
for L, r, s in zip(R_, raw, SC): xy.append(np.column_stack(F.transform(*np.array(L).T))); km.append(acc + r * s); acc += r[-1] * s; MARK.append(acc)
XY, KM = np.vstack(xy), np.concatenate(km); print("marks", [round(m) for m in MARK])
IQ = np.array(F.transform(-68.517, 63.7467)); ED, EN = XY[0], XY[-1]
at = lambda k: np.array([np.interp(k, KM, XY[:, 0]), np.interp(k, KM, XY[:, 1])])
SMx, SMy = [np.convolve(np.pad(np.interp(np.arange(0, acc, 5), KM, XY[:, i]), 40, "edge"), np.ones(81) / 81, "valid") for i in (0, 1)]
clamp = lambda x: max(0., min(1., x)); ease = lambda x: clamp(x) ** 2 * (3 - 2 * clamp(x))
def back(x): x = clamp(x) - 1; return x * x * (2.7 * x + 1.7) + 1
T0, T1 = 2.3, 9.4
TK = [(T0, 0), (3.9, MARK[1]), (5.7, MARK[2]), (6.7, MARK[3]), (7.6, MARK[4]), (T1, MARK[5])]
def drv(t): return float(np.interp(t, *zip(*TK)))
OV = (np.array([-190., -190.]), 3300.)   # overview centre and width in km
def cam(t):
    d = drv(t); j = min(len(SMx) - 1, int(d / 5)); f = (np.array([SMx[j], SMy[j]]) + (0, -60), 1150.)
    mix = lambda a, b, u: (a[0] + (b[0] - a[0]) * u, a[1] * (b[1] / a[1]) ** u)
    if t < T1: return mix(OV, f, ease((t - 1.4) / 1.1))
    end = (EN + (0, -60), 850.); c = mix(f, end, ease((t - T1) / .7)); up = ((EN + IQ) / 2 + (0, -170), 1500.); c = mix(c, up, ease((t - 11.6) / 1.2)); return mix(c, OV, ease((t - 14.2) / 1.1))
def tx(d, p, s, f, fill, anchor="mm"): d.text(p, s, font=f, fill=fill, anchor=anchor)
INK, BLUE, RED, GRN = (18, 26, 40), (28, 98, 235), (222, 40, 52), (18, 140, 92)
PL = [("Edmonton", 0), ("Winnipeg", 1), ("Hearst", 2), ("Matagami", 3)]
def frame(i):
    t = i / FPS; c, w = cam(t); s = W / w; CY = 1000
    M = np.array([[R * s, 0, W / 2 - (c[0] - X0) * s], [0, R * s, CY - (Y1 - c[1]) * s]]); im = cv2.warpAffine(BASE, M, (W, H), flags=cv2.INTER_AREA if R * s < 1 else cv2.INTER_LINEAR, borderValue=(128, 190, 226))
    P = lambda q: ((q[..., 0] - c[0]) * s + W / 2, CY - (q[..., 1] - c[1]) * s); d_ = drv(t); im = im.copy()
    if t >= T0:
        n = int(np.searchsorted(KM, d_)); L = np.vstack([XY[:n], at(d_)]); a = np.column_stack(P(L)); a = np.round(a * 16).astype(np.int32)
        for col, wd in (((255, 255, 255), 20), (BLUE, 12)): cv2.polylines(im, [a], False, col, wd, cv2.LINE_AA, 4)
    im = Image.fromarray(im); d = ImageDraw.Draw(im, "RGBA")
    if t > 11.4:
        u = ease((t - 11.6) / 1.5); n = 34
        for j in range(n):
            if (j + .5) / n < u: p, q = [P(EN + (IQ - EN) * v) for v in ((j + .15) / n, (j + .75) / n)]; d.line([p, q], fill=RED, width=10)
    def pin(q, col, name, z=1, side=0):
        x, y = P(q); r = 30 * z
        if not (-20 < x < W + 20 and 380 < y < 1300): return
        d.ellipse([x - 9, y - 5, x + 9, y + 5], fill=(0, 0, 0, 90)); d.polygon([(x - r * .72, y - r * 1.55), (x + r * .72, y - r * 1.55), (x, y)], fill=col); d.ellipse([x - r, y - r * 3.1, x + r, y - r * 1.1], fill=col); d.ellipse([x - r * .42, y - r * 2.52, x + r * .42, y - r * 1.68], fill=(255, 255, 255))
        f = ov(44); hw = d.textlength(name, font=f) / 2 + 18; yy = y + 42; x = min(max(x, hw + 14), W - hw - 14); d.rounded_rectangle([x - hw, yy - 30, x + hw, yy + 30], 14, fill=(255, 255, 255, 238)); tx(d, (x, yy), name, f, INK)
    for n, k in PL[1:]:
        if MARK[k] <= d_ and t < 11.4:
            x, y = P(at(MARK[k])); d.ellipse([x - 12, y - 12, x + 12, y + 12], fill=(255, 255, 255), outline=INK, width=5); tx(d, (x, y - 40), n, ov(40), INK)
    pin(ED, GRN, "Edmonton"); pin(IQ, RED, "Iqaluit", 1 + .12 * math.sin(t * 6))
    if T0 <= t < 14.2:
        x, y = P(at(d_)); d.ellipse([x - 32, y - 32, x + 32, y + 32], fill=(255, 255, 255)); d.ellipse([x - 23, y - 23, x + 23, y + 23], fill=BLUE if t < T1 else RED)
    # title
    d.rounded_rectangle([30, 120, W - 30, 372], 34, fill=(255, 255, 255, 244)); tx(d, (W / 2, 186), "CAN YOU DRIVE FROM", an(88), INK); tx(d, (W / 2, 300), "EDMONTON TO IQALUIT?", an(108), BLUE)
    # navigation card
    def card(a, b, col, z=1.):
        y = 1420; h = 118 * z; d.rounded_rectangle([40, y - h, W - 40, y + h], 34, fill=col); tx(d, (W / 2, y - 42), a, an(92), (255, 255, 255)) if d.textlength(a, font=an(92)) < W - 130 else tx(d, (W / 2, y - 42), a, an(int(92 * (W - 130) / d.textlength(a, font=an(92)))), (255, 255, 255)); tx(d, (W / 2, y + 58), b, ov(46), (255, 255, 255))
    if t < T0: card("FINDING A ROUTE…", "2,774 km in a straight line", INK)
    elif t < T1:
        step = ("Heading east" if d_ < MARK[1] - 60 else "Through Winnipeg" if d_ < MARK[1] + 220 else "Across northern Ontario" if d_ < MARK[2] else "Into Quebec" if d_ < MARK[3] else "North on the James Bay Road" if d_ < MARK[4] else "Right turn: 666 km of gravel"); card(f"{d_:,.0f} KM DRIVEN", step, GRN)
    elif t < 11.6: card("THE ROAD ENDS HERE", "745 km by road from the nearest town", RED, .9 + .1 * back((t - T1) / .25))
    elif t < 14.2: card("1,000 KM TO GO. NO ROAD.", "Northern Quebec, then the sea", RED)
    else: card("NOPE.", "No road reaches any Nunavut community", RED, .8 + .2 * back((t - 14.2) / .25))
    if t > 14.9: f = ov(50); q = "Would you drive to the end anyway?"; hw = d.textlength(q, font=f) / 2 + 28; d.rounded_rectangle([W / 2 - hw, 1194, W / 2 + hw, 1276], 24, fill=(255, 255, 255, 244)); tx(d, (W / 2, 1235), q, f, INK)
    f = ov(21); q = "Driving distance: OpenStreetMap / OSRM. Road end: jamesbayroad.com. Map: Natural Earth."; hw = d.textlength(q, font=f) / 2 + 14; d.rounded_rectangle([W / 2 - hw, 1834, W / 2 + hw, 1868], 8, fill=(255, 255, 255, 200)); tx(d, (W / 2, 1851), q, f, (60, 70, 85))
    return np.asarray(im.convert("RGB")).tobytes()
if __name__ == "__main__":
    if sys.argv[1:] == ["stills"]:
        o = Image.new("RGB", (450 * 5, 1600)); [o.paste(Image.frombytes("RGB", (W, H), frame(int(t * FPS))).resize((450, 800)), (j % 5 * 450, j // 5 * 800)) for j, t in enumerate((0, 2.6, 3.95, 5.5, 6.8, 8.6, 10.5, 12.5, 13.8, 16.5))]; o.save("drive.jpg")
    else:
        p = subprocess.Popen(["ffmpeg", "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-crf", "18", "-preset", "veryfast", "-pix_fmt", "yuv420p", "drive_raw.mp4"], stdin=subprocess.PIPE)
        for i in range(int(DUR * FPS)): p.stdin.write(frame(i))
        p.stdin.close(); p.wait()
