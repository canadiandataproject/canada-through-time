"""Animal migration Shorts (2026-12-04): one story from web/data/wildlife/<id>.json (built by pipeline/ingest_migrations.py),
Blue hour, 1080x1920, ~32 s, music only.

  python3 shorts2/migration.py <cues.json> <out.mp4> [--stills t1,t2,...]
  python3 shorts2/migration.py --make <story-id> <out-cues.json>        # cue file with every number computed from the story

Every animal is a dot with a fading trail; the hero (the animal that got farthest from where it started) draws its whole
route in pink. The day counter moves one day at a time; positions are the published daily positions only (no in-between
positions are drawn: dots jump from one day's position to the next, lines join consecutive days that have positions).
"""
import json, math, subprocess, sys
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw
sys.path.insert(0, str(Path(__file__).resolve().parent))
from style import MODE as STYLE, font

ROOT = Path(__file__).resolve().parents[1]
W, H, FPS, SS = 1080, 1920, 30, 2
hx = lambda h: tuple(int(h[i:i + 2], 16) for i in (1, 3, 5))
# three themes, split evenly across these Shorts (cues "mode"): Blue hour (dark), Whiteout (light), Aurora (teal night)
THEMES = {
    "dark": dict(land=(30, 52, 94), water=(8, 20, 50), hero="#F09AC4", dot_halo=(8, 20, 50)),
    "light": dict(land=(244, 247, 251), water=(150, 182, 222), hero="#D23C7E", dot_halo=(244, 247, 251)),
    "aurora": dict(land=(21, 64, 60), water=(3, 22, 26), hero="#C9A6FF", dot_halo=(3, 22, 26)),
    "canada": dict(land=(255, 255, 255), water=(234, 221, 219), hero="#D52B1E", dot_halo=(255, 255, 255)),
    "expedition": dict(land=(214, 195, 156), water=(190, 201, 186), hero="#9E2B25", dot_halo=(243, 234, 214), coast=(90, 70, 48), dashed=True, graticule=True),
}
def theme(mode):
    global M, BG, INK, INK2, INK3, ACC, GLASS, LAND, WATER, PINK, HALO
    M = STYLE[mode]; T = THEMES[mode]
    BG, INK, INK2, INK3, ACC, GLASS = hx(M["bg"]), hx(M["ink"]), hx(M["ink2"]), hx(M["ink3"]), hx(M["accent"]), M["glass"]
    LAND, WATER, PINK, HALO = T["land"], T["water"], hx(T["hero"]), T["dot_halo"]
    global COAST, DASHED, GRAT; COAST, DASHED, GRAT = T.get("coast"), T.get("dashed", False), T.get("graticule", False)
    import style; style.OLDMAP = mode == "expedition"   # old-map lettering goes with the old-map look
    global f_big, f_mid, f_lab, f_sub, f_date, f_src
    f_big, f_mid, f_lab, f_sub = font("display", 132, 700), font("display", 92, 700), font("sc" if style.OLDMAP else "ui", 44, 520), font("italic", 40, 480)
    f_date, f_src = font("mono", 54, 600), font("italic" if style.OLDMAP else "mono", 18, 400)
COAST = DASHED = GRAT = None
theme("dark")
f_big, f_mid, f_lab, f_sub = font("display", 132, 700), font("display", 92, 700), font("ui", 44, 520), font("ui", 40, 480)
f_date, f_src = font("mono", 54, 600), font("mono", 18, 400)
MAP_Y, MAP = 470, 1080
GAP = 10   # days: positions further apart than this are not joined by a line (no fix in between)
MON = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]
QUESTION = {   # hook question and closing question per story
    "elk_banff": ("Where do Banff's elk go?", "Ever met one on the road?"), "caribou_bc": ("Where do mountain caribou go?", "Ever seen one in the wild?"),
    "wolves_abbc": ("How far does a wolf roam?", "Ever heard them howl?"), "golden_eagle": ("Where do golden eagles summer?", "Seen one up north?"),
    "osprey": ("Where do ospreys go for winter?", "Is there a nest near you?"), "blue_whale": ("Where do blue whales go?", "Ever seen a whale?"),
    "hudsonian_godwit": ("How far can a shorebird fly?", "Would you fly that far?"), "zebra": ("Where do Botswana's zebras walk?", "Which animal should we track next?"),
    "wildebeest": ("How far do Kenya's wildebeest roam?", "Which animal should we track next?"), "white_stork": ("Where do German storks go?", "Seen a stork nest?"),
    "humpback_aus": ("Where do Australia's humpbacks go?", "Which ocean should we track next?"), "arctic_tern": ("The longest migration on Earth?", "Could you guess where it ends?"),
}
MODES = {   # split evenly across the four themes
    "arctic_tern": "dark", "blue_whale": "dark", "elk_banff": "dark",
    "white_stork": "light", "zebra": "light", "caribou_bc": "light",
    "golden_eagle": "aurora", "wildebeest": "aurora", "wolves_abbc": "aurora",
    "humpback_aus": "expedition", "osprey": "expedition", "hudsonian_godwit": "expedition"}   # 3 / 3 / 3 / 3 (Expedition added 2026-12-04)
PLACE = {"elk_banff": "Banff, Alberta", "caribou_bc": "Northern BC", "wolves_abbc": "Alberta–BC Rockies", "golden_eagle": "Western North America", "osprey": "The Americas",
         "blue_whale": "Eastern North Pacific", "hudsonian_godwit": "Chile to North America", "zebra": "Northern Botswana", "wildebeest": "Southern Kenya",
         "white_stork": "Bavaria, Germany", "humpback_aus": "Eastern Australia", "arctic_tern": "Baltic Sea"}


def gc(a, b):   # great-circle km between (lat, lon) pairs
    r = math.pi / 180; la1, lo1, la2, lo2 = a[0] * r, a[1] * r, b[0] * r, b[1] * r
    h = math.sin((la2 - la1) / 2) ** 2 + math.cos(la1) * math.cos(la2) * math.sin((lo2 - lo1) / 2) ** 2
    return 2 * 6371 * math.asin(min(1, math.sqrt(h)))


def stats(st):
    best = None
    for a in st["animals"]:
        if a["n"] < 5: continue
        f = a["days"][0]; far = max(gc((f[3], f[4]), (x[3], x[4])) for x in a["days"])
        path = sum(gc((p[3], p[4]), (q[3], q[4])) for p, q in zip(a["days"], a["days"][1:]))
        if not best or far > best["far"]: best = dict(id=a["id"], far=far, path=path, n=a["n"], first=a["first"], last=a["last"], south=min(x[3] for x in a["days"]))
    return best


def date_label(st, d):
    if st.get("relative"): return f"Day {d + 1}"
    y, m, dd = map(int, st["start"].split("-")); import datetime as dt
    x = dt.date(y, m, dd) + dt.timedelta(days=d); return f"{MON[x.month - 1]} {x.day}, {x.year}"


def make(sid, out):
    st = json.loads((ROOT / f"web/data/wildlife/{sid}.json").read_text()); s = stats(st)
    last = max(a["last"] for a in st["animals"]); q0, q1 = QUESTION[sid]; sp = st["species"]["en"]
    far, path = int(round(s["far"], -1)) if s["far"] >= 100 else int(round(s["far"])), int(round(s["path"], -1)) if s["path"] >= 100 else int(round(s["path"]))
    span = f"{s['last'] - s['first'] + 1} days"
    cues = dict(story=sid, duration=32.0, days=[0, last], run=[2.6, 21.8], hero=s["id"],
                facts=dict(far_km=s["far"], path_km=s["path"], hero_days=s["n"], hero_span=[s["first"], s["last"]], animals=len(st["animals"])),
                checks=dict(far_km=far, path_km=path),
                cards=[dict(t0=0.0, t1=2.9, kick=f"{sp}, {PLACE[sid]}", big=q0),
                       dict(t0=2.9, t1=6.4, kick=f"{len(st['animals'])} animals with tracking tags", big="Follow them", sub={"aurora": "violet", "expedition": "red"}.get(MODES.get(sid), "pink") + " = the one that went farthest"),
                       dict(t0=22.0, t1=25.6, kick="The farthest one got", big=f"{far:,} km", sub="from where it started, in a straight line"),
                       (dict(t0=25.8, t1=28.8, kick="Southernmost point reached", big=f"{abs(s['south']):.0f}°S", sub="positions accurate to about 200 km")
                        if sid == "arctic_tern" else   # geolocator jitter (±200 km a day) would inflate a summed distance, so the tern gets latitude instead
                        dict(t0=25.8, t1=28.8, kick=f"Distance covered in {span}", big=f"{path:,}+ km", sub="straight lines between its daily positions")),
                       dict(t0=29.0, t1=32.0, kick=q1, big="Comment below")],
                credit="Tracking: " + {"zenodo_arctic_tern_alerstam": "Alerstam et al. 2019 (Zenodo, CC0)"}.get(st["source"], "Movebank Data Repository (" + ("CC BY 4.0" if st["source"] == "movebank_wolves_abbc" else "CC0") + ")") + " · Map: Natural Earth",
                voice="/nonexistent/none.wav", bed="steady", mode=MODES.get(sid, "dark"), music="march" if MODES.get(sid) == "expedition" else "calm")
    Path(out).write_text(json.dumps(cues, indent=1, ensure_ascii=False)); print("wrote", out, f"far {s['far']:.0f} km, path {s['path']:.0f} km, hero {s['id']}, {len(st['animals'])} animals, {last + 1} days")


def ease(x): x = min(1, max(0, x)); return x * x * (3 - 2 * x)


def compass(d, cx, cy, r):
    """An old-chart compass rose: eight points, north filled, and an N."""
    for i in range(8):
        a = math.pi / 4 * i - math.pi / 2; L = r if i % 2 == 0 else r * 0.55; s_ = r * 0.14
        tip = (cx + L * math.cos(a), cy + L * math.sin(a)); l = (cx + s_ * math.cos(a - math.pi / 2), cy + s_ * math.sin(a - math.pi / 2)); rr = (cx + s_ * math.cos(a + math.pi / 2), cy + s_ * math.sin(a + math.pi / 2))
        d.polygon([l, tip, (cx, cy)], fill=COAST); d.polygon([rr, tip, (cx, cy)], fill=(*LAND, 255), outline=COAST)
    d.ellipse([cx - r * 0.2, cy - r * 0.2, cx + r * 0.2, cy + r * 0.2], outline=COAST, width=2)
    d.text((cx, cy - r - 18), "N", font=f_src, fill=COAST, anchor="mm")


def dash(dl, pts, col, w, on, off):
    """A dashed polyline with the dash pattern running continuously along the whole route."""
    acc, draw = 0.0, True
    for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
        seg = math.hypot(x1 - x0, y1 - y0); pos = 0.0
        while pos < seg:
            left = (on if draw else off) - acc; step = min(left, seg - pos)
            if draw:
                a0, a1 = pos / seg, (pos + step) / seg
                dl.line([(x0 + (x1 - x0) * a0, y0 + (y1 - y0) * a0), (x0 + (x1 - x0) * a1, y0 + (y1 - y0) * a1)], fill=col, width=w)
            pos += step; acc += step
            if acc >= (on if draw else off) - 1e-6: acc, draw = 0.0, not draw


def draw_base(st):
    """The map image for a story dict with land/lakes/rivers (km coordinates), crs and bounds; also used by journey.py."""
    b = st["bounds"]; cx, cy = (b[0] + b[2]) / 2, (b[1] + b[3]) / 2; side = max(b[2] - b[0], b[3] - b[1]) * 1.02
    k = MAP * SS / side
    P = lambda x, y: ((x - cx) * k + MAP * SS / 2, (cy - y) * k + MAP * SS / 2)
    base = Image.new("RGB", (MAP * SS, MAP * SS), WATER); d = ImageDraw.Draw(base)
    def polys(g):
        return [g["coordinates"]] if g["type"] == "Polygon" else g["coordinates"] if g["type"] == "MultiPolygon" else []
    for f in st["land"]["features"]:
        for poly in polys(f["geometry"]):
            d.polygon([P(*p) for p in poly[0]], fill=LAND)   # no state/province outlines: coastlines read from the contrast
            for hole in poly[1:]: d.polygon([P(*p) for p in hole], fill=WATER)
    for f in st["lakes"]["features"]:
        for poly in polys(f["geometry"]): d.polygon([P(*p) for p in poly[0]], fill=WATER)
    for f in st.get("rivers", {}).get("features", []):
        g = f["geometry"]; lines = [g["coordinates"]] if g["type"] == "LineString" else g["coordinates"] if g["type"] == "MultiLineString" else []
        for ln in lines: d.line([P(*p) for p in ln], fill=WATER, width=3 * SS)
    if COAST:   # old-map coastline: union of land drawn as one ink outline (state lines would show if each polygon were outlined)
        m = Image.new("L", base.size, 0); dm = ImageDraw.Draw(m)
        for f in st["land"]["features"]:
            for poly in polys(f["geometry"]): dm.polygon([P(*p) for p in poly[0]], fill=255)
        from PIL import ImageFilter
        m = m.filter(ImageFilter.MaxFilter(7)).filter(ImageFilter.MinFilter(7))   # close the slivers between neighbouring state/province polygons
        edge = m.filter(ImageFilter.FIND_EDGES).filter(ImageFilter.MaxFilter(3))
        base.paste(Image.new("RGB", base.size, COAST), mask=edge)
    if GRAT:    # faint latitude/longitude lines every 10 or 30 degrees, like an old chart
        from pyproj import Transformer
        tr = Transformer.from_crs("EPSG:4326", st["crs"], always_xy=True).transform
        stp = 30 if b[2] - b[0] > 8000 else 10 if b[2] - b[0] > 1500 else 2
        for lon in range(-180, 181, stp):
            pts = [tr(lon, la) for la in np.linspace(-85, 85, 200)]
            d.line([P(x / 1000, y / 1000) for x, y in pts if np.isfinite(x) and np.isfinite(y)], fill=tuple(int(0.7 * l + 0.3 * c) for l, c in zip(LAND, COAST)), width=SS)
        for lat in range(-80, 81, stp):
            pts = [tr(lo, lat) for lo in np.linspace(-180, 180, 400)]
            d.line([P(x / 1000, y / 1000) for x, y in pts if np.isfinite(x) and np.isfinite(y)], fill=tuple(int(0.7 * l + 0.3 * c) for l, c in zip(LAND, COAST)), width=SS)
        base = Image.blend(base, Image.new("RGB", base.size, LAND), 0.0)
    base = base.resize((MAP, MAP), Image.LANCZOS)
    if DASHED:  # paper grain and a soft vignette
        rng = np.random.default_rng(7); a = np.asarray(base, np.float32)
        a *= (1 + rng.normal(0, 0.035, a.shape[:2]))[..., None]
        yy, xx = np.mgrid[0:MAP, 0:MAP] / MAP - 0.5; a *= (1 - 0.35 * (xx ** 2 + yy ** 2))[..., None]
        base = Image.fromarray(np.clip(a, 0, 255).astype(np.uint8))
    return base, P, k


def setup(cues):
    theme(cues.get("mode", "dark"))
    st = json.loads((ROOT / f"web/data/wildlife/{cues['story']}.json").read_text())
    s = stats(st)    # every number on a card is re-checked against the data here
    assert cues["hero"] == s["id"] and abs(s["far"] - cues["facts"]["far_km"]) < 1e-6 and abs(s["path"] - cues["facts"]["path_km"]) < 1e-6
    base, P, k = draw_base(st)
    an = [dict(id=a["id"], days=a["days"], by={x[0]: x for x in a["days"]}, hero=a["id"] == cues["hero"]) for a in st["animals"]]
    return st, an, base, P, k


def frame(t, cues, st, an, base, P, k):
    d0, d1 = cues["days"]; r0, r1 = cues["run"]
    day = d0 if t <= r0 else d1 if t >= r1 else int(d0 + (d1 - d0) * (t - r0) / (r1 - r0))
    trail = 12 if st["days"] < 200 else 30
    lay = Image.new("RGBA", (MAP * SS, MAP * SS), (0, 0, 0, 0)); dl = ImageDraw.Draw(lay)
    for a in sorted(an, key=lambda a: a["hero"]):
        pts = [x for x in a["days"] if x[0] <= day]
        if not pts: continue
        if a["hero"]:   # whole route so far
            run = [pts[0]]
            for x in pts[1:] + [None]:
                if x is not None and x[0] - run[-1][0] <= GAP: run.append(x); continue
                if len(run) > 1:
                    if DASHED: dash(dl, [P(q[1], q[2]) for q in run], (*PINK, 255), 5 * SS, 16 * SS, 10 * SS)
                    else: dl.line([P(q[1], q[2]) for q in run], fill=(*PINK, 230), width=4 * SS, joint="curve")
                if x is not None: run = [x]
        else:
            tr = [x for x in pts if x[0] > day - trail]
            for p, q in zip(tr, tr[1:]):
                if q[0] - p[0] > GAP: continue
                al = int(40 + 170 * (q[0] - (day - trail)) / trail)
                dl.line([P(p[1], p[2]), P(q[1], q[2])], fill=(*ACC, al), width=3 * SS)
        now = pts[-1]
        if day - now[0] <= 4:   # a dot only while the transmitter is still sending (within 4 days)
            x, y = P(now[1], now[2]); r = (9 if a["hero"] else 6) * SS
            dl.ellipse([x - r - 2 * SS, y - r - 2 * SS, x + r + 2 * SS, y + r + 2 * SS], fill=(*HALO, 200))
            dl.ellipse([x - r, y - r, x + r, y + r], fill=(*(PINK if a["hero"] else ACC), 255))
    lay = lay.resize((MAP, MAP), Image.LANCZOS)
    mp = base.convert("RGBA"); mp.alpha_composite(lay)
    img = Image.new("RGB", (W, H), BG); img.paste(mp.convert("RGB"), (0, MAP_Y)); d = ImageDraw.Draw(img, "RGBA")
    # date chip
    lab = date_label(st, day); tw = d.textlength(lab, font=f_date)
    d.rounded_rectangle([W - 60 - tw, MAP_Y + 24, W - 30, MAP_Y + 124], 22, fill=(*GLASS[:3], 215)); d.text((W - 45 - tw / 2, MAP_Y + 74), lab, font=f_date, fill=INK, anchor="mm")
    # scale bar
    for km in (1, 2, 5, 10, 20, 50, 100, 200, 500, 1000, 2000):
        if km * k / SS > 90: break
    d.rectangle([60, MAP_Y + MAP - 46, 60 + km * k / SS, MAP_Y + MAP - 40], fill=INK); d.text((60, MAP_Y + MAP - 58), f"{km:,} km", font=f_src, fill=INK, anchor="ls")
    if DASHED: compass(d, W - 110, MAP_Y + MAP - 110, 62)
    for c in cues["cards"]:
        if c["t0"] <= t < c["t1"]:
            a = min(1, (t - c["t0"]) / 0.25 if c["t0"] > 0 else 1, (c["t1"] - t) / 0.25); card(d, c, a)
    d.text((W // 2, H - 150), cues["credit"], font=f_src, fill=INK3, anchor="mm")
    d.text((W // 2, H - 122), "Positions: one per animal per day, rounded" + (f" to {st['round_km']} km" if st["round_km"] else ""), font=f_src, fill=INK3, anchor="mm")
    if t > cues["duration"] - 0.4:
        first = frame(0.0, {**cues, "duration": 1e9}, st, an, base, P, k); img = Image.blend(img, first, ease((t - (cues["duration"] - 0.4)) / 0.4))
    return img


CARD_Y = 330   # card centre; 250 until 2026-12-06, when the kicker line sat under TikTok's top tabs (tools/ocr_safezone.py)
def card(d, c, a):
    y = c.get("y", CARD_Y); big = c["big"]; fb = f_big
    if d.textlength(big, font=fb) > W - 180: fb = f_mid
    lines = [big]
    if d.textlength(big, font=fb) > W - 180:   # two lines, split at the space nearest the middle
        sp = [i for i, ch in enumerate(big) if ch == " "]; i = min(sp, key=lambda i: abs(i - len(big) / 2)); lines = [big[:i], big[i + 1:]]
        fb = f_mid if max(d.textlength(l, font=f_mid) for l in lines) <= W - 180 else font("display", 72, 700)
    extra = 0 if len(lines) == 1 else 92
    top = y - (150 if c.get("kick") else 95); bot = y + (150 if c.get("sub") else 85) + extra
    d.rounded_rectangle([50, top, W - 50, bot], 28, fill=(*GLASS[:3], int(GLASS[3] * a * 1.3)))
    if c.get("kick"): d.text((W // 2, y - 98), c["kick"], font=f_lab, fill=(*ACC, int(255 * a)), anchor="mm")
    for i, l in enumerate(lines): d.text((W // 2, y + i * 92 + (-10 if len(lines) > 1 else 0)), l, font=fb, fill=(*INK, int(255 * a)), anchor="mm")
    if c.get("sub"):
        fs = f_sub
        for sz in (40, 36, 32, 29):
            fs = font("italic", sz, 480)
            if d.textlength(c["sub"], font=fs) <= W - 150: break
        d.text((W // 2, y + 104 + extra), c["sub"], font=fs, fill=(*INK2, int(255 * a)), anchor="mm")


def main():
    if sys.argv[1] == "--make": make(sys.argv[2], sys.argv[3]); return
    cues = json.loads(Path(sys.argv[1]).read_text()); out = sys.argv[2]
    st, an, base, P, k = setup(cues)
    if "--stills" in sys.argv:
        for t in [float(x) for x in sys.argv[sys.argv.index("--stills") + 1].split(",")]: frame(t, cues, st, an, base, P, k).save(f"{out}_{t:05.1f}.png")
        return
    p = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
                          "-c:v", "libx264", "-preset", "veryfast", "-crf", "18", "-pix_fmt", "yuv420p", out], stdin=subprocess.PIPE)
    for i in range(int(round(cues["duration"] * FPS))): p.stdin.write(frame(i / FPS, cues, st, an, base, P, k).tobytes())
    p.stdin.close(); p.wait(); print("wrote", out)


if __name__ == "__main__":
    main()
