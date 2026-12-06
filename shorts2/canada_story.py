"""Map-story Shorts from the explorer's new worlds (2026-12-06): drought, abandoned mines, wildfires, Fiona.

  python3 shorts2/canada_story.py <cues.json> <out.mp4> [--stills t1,t2,...]

One vertical map of Canada (StatCan Lambert, the explorer's own files), drawn in a route theme (style.py), with a hook,
a moving counter, cards and a question ending. Every number on screen comes from web/data/... and is asserted here
against the value the cue file prints, so a typo in a cue file stops the render. Music only (mix.py, steady bed).
"""
import json, math, subprocess, sys
from functools import lru_cache
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw
from pyproj import Transformer
from shapely.geometry import box as sbox, shape

sys.path.insert(0, str(Path(__file__).resolve().parent))
from style import MODE, font  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]; DATA = ROOT / "web/data"
W, H, FPS, SS = 1080, 1920, 30, 2
hexrgb = lambda h: tuple(int(h[i:i + 2], 16) for i in (1, 3, 5))  # noqa: E731
mix = lambda a, b, t: tuple(int(round(a[i] + (b[i] - a[i]) * t)) for i in range(3))  # noqa: E731
def ease(x): x = min(1, max(0, x)); return x * x * (3 - 2 * x)


class Theme:
    def __init__(self, mode):
        M = MODE[mode]; self.mode = mode
        self.bg, self.land, self.nb, self.border = hexrgb(M["bg"]), hexrgb(M["land"]), hexrgb(M["neighbour"]), hexrgb(M["border"])
        self.ink, self.ink2, self.ink3, self.acc = hexrgb(M["ink"]), hexrgb(M["ink2"]), hexrgb(M["ink3"]), hexrgb(M["accent"])
        self.glass = M["glass"]; self.less, self.more = hexrgb(M["less"]), hexrgb(M["more"])
        self.sea = mix(self.bg, (0, 0, 0), 0.12) if mode != "light" else (196, 211, 229)


class Map:
    """Canada (and neighbours) in EPSG:3347 km, fitted into the frame width; drawn once, supersampled."""
    def __init__(self, th, box, top, pad=30, neighbours="context"):
        self.th, self.b, self.top, self.pad = th, box, top, pad
        x0, y0, x1, y1 = box; self.s = (W - 2 * pad) / (x1 - x0); self.h = int(round((y1 - y0) * self.s))
        self.base = self._draw(neighbours)

    def px(self, x, y, ss=1):
        return ((self.pad + (x - self.b[0]) * self.s) * ss, ((self.b[3] - y) * self.s) * ss)

    def poly(self, d, rings, fill, ss=SS, hole=None):
        for k, r in enumerate(rings):
            pts = [self.px(x, y, ss) for x, y in r]
            if len(pts) > 2: d.polygon(pts, fill=fill if k == 0 else (hole if hole is not None else fill))

    def _geoms(self, path, scale=1e-3):
        fc = json.loads(Path(path).read_text())
        for f in fc["features"]:
            g = f["geometry"]; polys = g["coordinates"] if g["type"] == "MultiPolygon" else [g["coordinates"]]
            yield f["properties"], [[[(x * scale, y * scale) for x, y in r] for r in p] for p in polys]

    def _draw(self, neighbours):
        th = self.th; im = Image.new("RGB", (W * SS, self.h * SS), th.sea); d = ImageDraw.Draw(im)
        if neighbours == "world":    # Natural Earth countries (lon/lat), clipped to a generous box and projected
            tr = Transformer.from_crs("EPSG:4326", "EPSG:3347", always_xy=True)
            fc = json.loads((ROOT / "data/raw/naturalearth/ne_50m_admin_0_countries.geojson").read_text())
            clip = sbox(-110, 0, -20, 75)
            for f in fc["features"]:
                if f["properties"].get("ADMIN") == "Canada": continue
                g = shape(f["geometry"]).intersection(clip)
                if g.is_empty: continue
                for p in getattr(g, "geoms", [g]):
                    if p.geom_type != "Polygon": continue
                    xs, ys = tr.transform(*np.array(p.exterior.coords).T)
                    d.polygon([self.px(x / 1e3, y / 1e3, SS) for x, y in zip(xs, ys)], fill=th.nb)
        else:
            for _, polys in self._geoms(DATA / "context_countries.geojson"):
                for p in polys: self.poly(d, p, th.nb, hole=th.sea)
        self.prov = list(self._geoms(DATA / "provinces.geojson"))
        for _, polys in self.prov:
            for p in polys: self.poly(d, p, th.land, hole=th.sea)
        for _, polys in self._geoms(DATA / "lakes.geojson"):
            for p in polys: self.poly(d, p, th.sea)
        return im

    def borders(self, img_ss):
        d = ImageDraw.Draw(img_ss, "RGBA")
        for _, polys in self.prov:
            for p in polys:
                pts = [self.px(x, y, SS) for x, y in p[0]]
                if len(pts) > 2: d.line(pts + [pts[0]], fill=(*self.th.border, 120), width=2)

    def finish(self, img_ss):
        return img_ss.resize((W, self.h), Image.LANCZOS)


# ---------------------------------------------------------------- shared overlays
BOXES, TS = [], 0   # BOXES: text drawn this frame (for the safe-zone check); TS: v2 layout moves the top block down by TS px
def text_c(d, y, s, f, fill, role="text"):
    d.text((W // 2, y), s, font=f, fill=fill, anchor="mm")
    if (fill[3] if len(fill) == 4 else 255) > 40: BOXES.append([role, s, *[round(v) for v in d.textbbox((W // 2, y), s, font=f, anchor="mm")]])
def YT(v): return v + TS

def wrap(d, s, f, width):
    out, cur = [], ""
    for w_ in s.split():
        if d.textlength((cur + " " + w_).strip(), font=f) > width: out.append(cur); cur = w_
        else: cur = (cur + " " + w_).strip()
    return out + [cur]

M0, M1 = 50, W - 50   # card and glass margins; the v2 layout narrows them to 120..960, clear of TikTok's button column
def card(d, th, c, a, y):
    fb = font("display", 128, 700); fk = font("ui", 46, 560); fs = font("ui", 44, 520)
    big = c["big"]; inner = M1 - M0 - 120
    while d.textlength(big, font=fb) > inner and fb.size > 60: fb = font("display", fb.size - 8, 700)
    subs = wrap(d, c.get("sub", ""), fs, inner - 20) if c.get("sub") else []
    top = y - (150 if c.get("kick") else 95); bot = y + 80 + 56 * len(subs) + (14 if subs else 0)
    g = th.glass; d.rounded_rectangle([M0, top, M1, bot], 30, fill=(g[0], g[1], g[2], int(min(255, g[3] * 1.35) * a)))
    if c.get("kick"): text_c(d, y - 96, c["kick"], fk, (*th.acc, int(255 * a)))
    text_c(d, y, big, fb, (*th.ink, int(255 * a)))
    for j, ln in enumerate(subs): text_c(d, y + 104 + 56 * j, ln, fs, (*th.ink2, int(255 * a)))

def chrome(img, d, th, cues, t):
    """Hook (first seconds), cards, the question ending and the credit; cards fade 0.25 s."""
    hk = cues["hook"]
    if t < hk["t1"]:
        a = 1 if t < hk["t1"] - 0.3 else (hk["t1"] - t) / 0.3; f = font("display", 84 if M0 > 50 else 96, 700); lines = wrap(d, hk["text"], f, (M1 - M0) if M0 > 50 else W - 140)
        y0 = YT(200) - 55 * (len(lines) - 1)
        if M0 > 50: y0 = max(y0, YT(145))   # v2: a three-line hook starts lower, so its first line stays below the top band
        for j, ln in enumerate(lines): text_c(d, y0 + 110 * j, ln, f, (*th.ink, int(255 * a)), "hook")
    if cues.get("stamp") and t >= hk["t1"] - 0.2:   # short source stamp in the safe area (v2); the full credit stays at the bottom
        text_c(d, cues.get("stamp_y", 1400), cues["stamp"], font("mono", 26, 520), (*th.ink2, 235), "stamp")
    for c in cues["cards"]:
        if c["t0"] <= t < c["t1"]:
            a = min(1, (t - c["t0"]) / 0.25, (c["t1"] - t) / 0.25); card(d, th, c, a, c.get("y", 1420))
            if a > 0.5: BOXES.append(["card", c["big"], M0, c.get("y", 1420) - (150 if c.get("kick") else 95), M1, c.get("y", 1420) + 80 + 56 * len(wrap(d, c.get("sub", ""), font("ui", 44, 520), M1 - M0 - 140) if c.get("sub") else [])])
    q = cues["question"]
    if t >= q["t0"]:
        a = min(1, (t - q["t0"]) / 0.3); f = font("display", 84, 700); lines = wrap(d, q["text"], f, (M1 - M0) - 80 if M0 > 50 else W - 160)
        if cues.get("layout") == "v2":   # over the map, the question sits on glass like the cards
            g = th.glass; y0 = q.get("y", 1430); d.rounded_rectangle([M0, y0 - 75, M1, y0 + 100 * (len(lines) - 1) + 75], 30, fill=(g[0], g[1], g[2], int(min(255, g[3] * 1.35) * a)))
        for j, ln in enumerate(lines): text_c(d, q.get("y", 1430) + 100 * j, ln, f, (*th.ink, int(255 * a)), "question")
    cta = cues.get("cta")
    if cta and t >= cta["t0"]:   # end card: one quiet line inviting a follow, and where to explore (v2)
        a = min(1, (t - cta["t0"]) / 0.3); f1 = font("ui", 40, 600); f2 = font("ui", 32, 500); y0 = cta.get("y", 1330)
        tw = d.textlength(cta["text"], font=f1); g = th.glass
        d.rounded_rectangle([W / 2 - tw / 2 - 34, y0 - 40, W / 2 + tw / 2 + 34, y0 + 40], 40, fill=(*th.acc, int(255 * a)))
        text_c(d, y0, cta["text"], f1, (*hexrgb(MODE[th.mode]["on_accent"]), int(255 * a)), "cta")
        if cta.get("sub"): text_c(d, y0 + 78, cta["sub"], f2, (*th.ink2, int(255 * a)), "cta")
    fc = font("mono", 24, 500)
    for j, ln in enumerate(wrap(d, cues["credit"], fc, W - 120)): text_c(d, H - 150 + 34 * j, ln, fc, (*th.ink3, 255), "credit")

def strip(d, th, vals, upto, x0, y0, w, h, hi=None, col=None, label_years=None, cols=None):
    """A bar per period up to index `upto`; bar height = value / max(vals). Bars after `upto` are ghosts."""
    n = len(vals); mx = max(vals) or 1; bw = w / n
    for i, v in enumerate(vals):
        hh = max(1.5, v / mx * h); x = x0 + i * bw
        c = (*(cols[i] if cols else (col or th.acc)), 255) if i <= upto else (*th.ink3, 46)
        if hi is not None and i == hi and i <= upto: c = (*th.ink, 255)
        d.rectangle([x, y0 + h - hh, x + max(1.2, bw - (1 if bw > 4 else 0)), y0 + h], fill=c)
    if label_years:
        f = font("mono", 24, 500)
        for i, lab in label_years: d.text((x0 + (i + 0.5) * bw, y0 + h + 22), lab, font=f, fill=th.ink3, anchor="mm")


# ---------------------------------------------------------------- stories
MON = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]
MON_FR = ["janv.", "févr.", "mars", "avr.", "mai", "juin", "juil.", "août", "sept.", "oct.", "nov.", "déc."]
LANG = "en"   # set from cues["lang"]; "fr" switches every engine string and the number format (2026-12-06)
def L(en, fr): return fr if LANG == "fr" else en
def num(v, d=0):
    s = f"{v:,.{d}f}"
    return s.replace(",", "\u202f").replace(".", ",") if LANG == "fr" else s   # French: narrow space for thousands, comma for decimals
def pct(v): return f"{v}\u202f%" if LANG == "fr" else f"{v}%"

class Drought:
    def __init__(self, cues):
        self.c = cues; self.th = th = Theme(cues["mode"]); D = json.loads((DATA / "drought/cdm.json").read_text()); self.D = D
        self.A = D["assessed_km2"]; self.sh = [a[1] / self.A for a in D["areas"]]
        f = cues["facts"]; self.end = D["months"].index(f["peak_month"])
        assert max(range(len(self.sh)), key=self.sh.__getitem__) == self.end and round(self.sh[self.end] * 100) == f["peak_pct"]
        pre = [self.sh[i] for i, m in enumerate(D["months"]) if m < f["pre_before"]]; assert round(max(pre) * 100) == f["pre_max_pct"]
        if "peak_d0_pct" in f: assert round(D["areas"][self.end][0] / self.A * 100) == f["peak_d0_pct"]
        self.m = Map(th, cues["box"], cues["map_y"])
        hot = th.less if th.mode != "light" else (205, 60, 125); deep = (110, 14, 66) if th.mode == "light" else (255, 220, 236)
        self.cols = [mix(th.land, hot, 0.25), mix(th.land, hot, 0.5), mix(th.land, hot, 0.78), hot, mix(hot, deep, 0.55)]

    @lru_cache(maxsize=4)
    def layer(self, i):
        mp = json.loads((DATA / f"drought/m/{self.D['months'][i]}.json").read_text())["d"]
        im = self.m.base.copy(); d = ImageDraw.Draw(im)
        for k in range(5):
            for p in mp.get(str(k), []):
                mask = Image.new("L", im.size, 0); md = ImageDraw.Draw(mask)
                self.m.poly(md, p, 255, hole=0); im.paste(self.cols[k], mask=mask)
        for _, polys in self.m._geoms(DATA / "lakes.geojson"):
            for p in polys: self.m.poly(d, p, self.th.sea)
        self.m.borders(im); return self.m.finish(im)

    def idx(self, t):
        a = self.c["anim"]; u = ease((t - a["t0"]) / (a["t1"] - a["t0"])) if a.get("ease") else min(1, max(0, (t - a["t0"]) / (a["t1"] - a["t0"])))
        return int(round(u * self.end))

    def frame(self, t):
        th, m = self.th, self.m; i = self.idx(t)
        img = Image.new("RGB", (W, H), th.bg); img.paste(self.layer(i), (0, m.top)); d = ImageDraw.Draw(img, "RGBA")
        y, mo = self.D["months"][i].split("-")
        if t >= self.c["hook"]["t1"] - 0.2:   # counter: month and the share in moderate drought or worse
            text_c(d, YT(150), f"{(MON_FR if LANG == 'fr' else MON)[int(mo) - 1]} {y}", font("mono", 60, 600), th.ink2)
            text_c(d, YT(290), pct(round(self.sh[i] * 100)), font("display", 200, 700), th.ink)
            text_c(d, YT(420), L("of the area monitored in drought", "de la zone surveillée en sécheresse"), font("ui", 42, 520), th.ink2)
        ky = m.top + m.h + 28; f = font("mono", 28, 560); x = 130
        for k in range(5):
            d.rounded_rectangle([x, ky, x + 34, ky + 24], 6, fill=self.cols[k]); d.text((x + 44, ky + 12), f"D{k}", font=f, fill=th.ink2, anchor="lm"); x += 170
        d.text((W // 2, ky + 62), L("abnormally dry  →  exceptional drought", "anormalement sec  →  sécheresse exceptionnelle"), font=font("ui", 30, 500), fill=th.ink3, anchor="mm")
        sy = ky + 110; yrs = [(j, mm[:4]) for j, mm in enumerate(self.D["months"]) if mm.endswith("-01") and int(mm[:4]) % 5 == 0]
        strip(d, th, self.sh, i, 60, sy, W - 120, 130, hi=i, col=self.cols[3], label_years=yrs)
        chrome(img, d, th, self.c, t); return img


class Mines:
    CLS = "ABCDO"
    def __init__(self, cues):
        self.c = cues; self.th = th = Theme(cues["mode"]); O = json.loads((DATA / "mines/oam.json").read_text()); self.O = O
        f = cues["facts"]; assert O["total"] == f["total"] and O["by_class"]["A"] == f["class_a"] and sorted(O["not_reporting"]) == sorted(f["none"])
        if "by_class" in f: assert O["by_class"] == f["by_class"]
        self.m = Map(th, cues["box"], cues["map_y"]); rng = np.random.default_rng(7)
        self.order = rng.permutation(len(O["sites"]))       # reveal order: random, so no province looks first
        self.rank = np.empty(len(O["sites"]), int); self.rank[self.order] = np.arange(len(O["sites"]))
        hot = th.less; self.cols = [hot, mix(th.land, hot, 0.72), mix(th.land, th.more, 0.75), mix(th.land, th.more, 0.45), mix(th.land, th.ink3, 0.55)]
        base = self.m.base.copy(); self.m.borders(base); self.base = self.m.finish(base)
        PT = O["provinces"]; self.none_polys = [p for pr, p in self.m.prov if pr["abbr"] in O["not_reporting"]]

    def frame(self, t):
        th, m, O = self.th, self.m, self.O; a = self.c["anim"]; u = min(1, max(0, (t - a["t0"]) / (a["t1"] - a["t0"])))
        n = int(round(ease(u) * O["total"])); only_a = t >= self.c["only_a"][0] and t < self.c["only_a"][1]; gap = self.c["gap"][0] <= t < self.c["gap"][1]
        img = Image.new("RGB", (W, H), th.bg); mp = self.base.copy(); d = ImageDraw.Draw(mp, "RGBA")
        if gap:   # the five that send nothing: outlined and lit
            ga = min(1, (t - self.c["gap"][0]) / 0.4, (self.c["gap"][1] - t) / 0.4)
            for polys in self.none_polys:
                for p in polys:
                    pts = [m.px(x, y) for x, y in p[0]]
                    if len(pts) > 2: d.polygon(pts, fill=(*th.more, int(70 * ga)), outline=(*th.more, int(255 * ga)))
        for k, s in enumerate(O["sites"]):
            if self.rank[k] >= n: continue
            if only_a and s[2] != 0: continue
            x, y = m.px(s[0], s[1]); r = (6 if only_a else 2.6 if s[2] <= 1 else 1.8)
            d.ellipse([x - r, y - r, x + r, y + r], fill=(*self.cols[s[2]], 235 if s[2] <= 1 or only_a else 190))
        img.paste(mp, (0, m.top)); d = ImageDraw.Draw(img, "RGBA")
        if t >= self.c["hook"]["t1"] - 0.2:
            shown = O["by_class"]["A"] if only_a else n
            text_c(d, YT(200), num(shown), font("display", 200, 700), th.ink)
            text_c(d, YT(330), L("sites rated highest concern (class A)", "sites de préoccupation la plus élevée (classe A)") if only_a else L("orphaned and abandoned mine sites", "sites miniers orphelins et abandonnés"), font("ui", 44, 520), th.ink2)
        ky = m.top + m.h + 40; f = font("ui", 32, 520); x = 70
        for k, lab in enumerate([L("A highest", "A élevée"), "B", "C", L("D lowest", "D faible"), L("no class", "sans classe")]):
            d.ellipse([x, ky - 11, x + 22, ky + 11], fill=self.cols[k]); d.text((x + 32, ky), lab, font=f, fill=th.ink2, anchor="lm"); x += 70 + d.textlength(lab, font=f) + 20
        chrome(img, d, th, self.c, t); return img


class Fires:
    def __init__(self, cues):
        self.c = cues; self.th = th = Theme(cues["mode"]); F = json.loads((DATA / "fires/nfdb.json").read_text()); self.F = F
        f = cues["facts"]; Y, A = F["years"], F["area_ha"]; i23 = Y.index(f["year"])
        assert round(A[i23] / 1e6, 1) == f["mha"] and sorted(A, reverse=True)[0] == A[i23] and A[i23] / sorted(A, reverse=True)[1] >= f["times"]
        nxt = sorted(zip(A, Y), reverse=True)[1]; assert nxt[1] == f.get("next_year", nxt[1]) and round(nxt[0] / 1e6, 1) == f.get("next_mha", round(nxt[0] / 1e6, 1))
        since = [k for k, y in enumerate(Y) if y >= 1990]; byc = [sum(F["area_by_cause"][k][c] for k in since) for c in range(3)]
        assert round(byc[0] / sum(byc) * 100) == f["lightning_pct"]
        self.m = Map(th, cues["box"], cues["map_y"]); base = self.m.base.copy(); self.m.borders(base); self.base = self.m.finish(base)
        self.hot = th.less; self.by = {}
        for r in F["fires"]: self.by.setdefault(r[2], []).append(r)
        self.cum = {}

    def year_at(self, t):
        Y = self.F["years"]; segs = self.c["years"]   # [[t0, t1, y0, y1], ...] years advance linearly inside each segment
        for t0, t1, y0, y1 in segs:
            if t < t0: return y0
            if t <= t1: return int(math.floor(y0 + (y1 - y0) * (t - t0) / (t1 - t0) + 1e-6))
        return segs[-1][3]

    def dots(self, im, yr, col, alpha):
        d = ImageDraw.Draw(im, "RGBA")
        for r in self.by.get(yr, []):
            x, y = self.m.px(r[0], r[1]); rr = max(1.2, math.sqrt(r[5] / 100 / math.pi) * self.m.s)
            d.ellipse([x - rr, y - rr, x + rr, y + rr], fill=(*col, alpha))

    def cumulative(self, yr):   # every earlier year, dim
        if yr in self.cum: return self.cum[yr]
        prev = self.cumulative(yr - 1) if yr - 1 >= self.F["years"][0] else self.base
        im = prev.copy(); self.dots(im, yr - 1, mix(self.th.land, self.th.ink3, 0.55), 150) if yr - 1 >= self.F["years"][0] else None
        self.cum[yr] = im; return im

    def frame(self, t):
        th, F = self.th, self.F; yr = self.year_at(t); Y = F["years"]
        mp = self.cumulative(yr).copy(); self.dots(mp, yr, self.hot, 225)
        img = Image.new("RGB", (W, H), th.bg); img.paste(mp, (0, self.m.top)); d = ImageDraw.Draw(img, "RGBA")
        if t >= self.c["hook"]["t1"] - 0.2:
            text_c(d, YT(150), str(yr), font("mono", 72, 600), th.ink2)
            text_c(d, YT(290), L(f"{F['area_ha'][Y.index(yr)] / 1e6:.1f} million ha", f"{num(F['area_ha'][Y.index(yr)] / 1e6, 1)} millions d’ha"), font("display", 128, 700), th.ink)
            text_c(d, YT(400), L("burned that year", "brûlés cette année-là"), font("ui", 44, 520), th.ink2)
        sy = self.m.top + self.m.h + 50; yrs = [(k, str(y)) for k, y in enumerate(Y) if y % 10 == 0]
        strip(d, th, F["area_ha"], Y.index(yr), 60, sy, W - 120, 170, hi=Y.index(yr), col=self.hot, label_years=yrs)
        chrome(img, d, th, self.c, t); return img


class Storm:
    KMH = 1.852
    def __init__(self, cues):
        self.c = cues; self.th = th = Theme(cues["mode"]); S = json.loads((DATA / "storms/hurdat2.json").read_text())
        st = next(s for s in S["storms"] if s["id"] == cues["storm"]); self.s = st; f = cues["facts"]
        low = sorted((s for s in S["storms"] if s.get("near_min_mb")), key=lambda s: s["near_min_mb"])
        assert low[0]["id"] == st["id"] and st["near_min_mb"] == f["mb"] and low[1]["near_min_mb"] == f["next_mb"] and len(low) == f["with_pressure"] and len(S["storms"]) == f["storms"]
        assert round(st["near_max_kt"] * self.KMH, -1) == f["kmh_here"]
        self.m = Map(th, cues["box"], cues["map_y"], neighbours="world"); base = self.m.base.copy(); self.m.borders(base); self.base = self.m.finish(base)
        tr = st["track"]; self.pts = [self.m.px(p[0], p[1]) for p in tr]; self.kt = [p[3] for p in tr]
        self.zone = S["zone"]

    def frame(self, t):
        th = self.th; n = len(self.pts); pos = 0.0
        for t0, t1, p0, p1 in self.c["anim"]:   # segments [t0, t1, from point, to point]; equal ends = a hold
            if t >= t0: pos = p0 + (p1 - p0) * min(1, (t - t0) / max(1e-9, t1 - t0))
        k = min(int(math.floor(pos)), n - 1); fr = pos - k
        mp = self.base.copy(); d = ImageDraw.Draw(mp, "RGBA")
        for ring in self.zone:   # the 100 km rule, dashed
            pts = [self.m.px(x, y) for x, y in ring]
            for j in range(0, len(pts) - 1, 2): d.line([pts[j], pts[j + 1]], fill=(*th.ink3, 150), width=2)
        for j in range(1, min(k + 1, n - 1) + 1):
            w_ = 5 + self.kt[j] / 16; d.line([self.pts[j - 1], self.pts[j]], fill=(*th.less, 255), width=int(w_))
        if k < n - 1:
            x = self.pts[k][0] + (self.pts[k + 1][0] - self.pts[k][0]) * fr; y = self.pts[k][1] + (self.pts[k + 1][1] - self.pts[k][1]) * fr
            d.line([self.pts[k], (x, y)], fill=(*th.less, 255), width=int(5 + self.kt[k] / 16))
        else: x, y = self.pts[-1]
        d.ellipse([x - 14, y - 14, x + 14, y + 14], fill=(*th.ink, 255)); d.ellipse([x - 7, y - 7, x + 7, y + 7], fill=(*th.less, 255))
        img = Image.new("RGB", (W, H), th.bg); img.paste(mp, (0, self.m.top)); dd = ImageDraw.Draw(img, "RGBA")
        if t >= self.c["hook"]["t1"] - 0.2:
            kt = self.kt[min(n - 1, int(round(pos)))]
            text_c(dd, YT(160), f"{round(kt * self.KMH, -1):.0f}\u00a0km/h", font("display", 150, 700), th.ink)
            text_c(dd, YT(280), L("winds at the centre", "vents au centre"), font("ui", 42, 520), th.ink2)
        chrome(img, dd, th, self.c, t); return img


def year_seg(segs, t):
    """[[t0, t1, y0, y1], ...]: years advance linearly inside each segment, hold between."""
    for t0, t1, y0, y1 in segs:
        if t < t0: return y0
        if t <= t1: return int(math.floor(y0 + (y1 - y0) * (t - t0) / (t1 - t0) + 1e-6))
    return segs[-1][3]


class Pollution:
    """NPRI releases to air, one substance: every reporting facility as a dot sized by its release, year by year,
    with the national total counting down; optionally one facility singled out at the end (cue "spot")."""
    def __init__(self, cues):
        self.c = cues; self.th = th = Theme(cues["mode"]); I = json.loads((DATA / "pollution/index.json").read_text())
        S = json.loads((DATA / f"pollution/{cues['substance']}.json").read_text()); self.I, self.S = I, S
        sub = next(s for s in I["substances"] if s["key"] == cues["substance"]); self.sub = sub; self.Y = S["years"]; T = sub["total"]
        f = cues["facts"]
        assert round(T[0]) == f["total_first"] and round(T[-1]) == f["total_last"] and round((1 - T[-1] / T[0]) * 100) == f["cut_pct"]
        if "top_first" in f:   # the biggest single source in the first and last years
            r0, r1 = S["rows"][0][0], S["rows"][-1][0]
            assert I["facilities"][r0[0]][2] == f["top_first"][0] and round(r0[1]) == f["top_first"][1]
            assert I["facilities"][r1[0]][2] == f["top_last"][0] and round(r1[1]) == f["top_last"][1]
            if "top_first_vs_total_last_pct" in f: assert round(r0[1] / T[-1] * 100) == f["top_first_vs_total_last_pct"]
        if cues.get("spot"):
            k, a = S["rows"][-1][0]; sp = cues["spot"]
            assert I["facilities"][k][2] == sp["name"] and round(a) == f["spot_amount"] and round(a / T[-1] * 100) == f["spot_pct"]
            self.spot = k
        self.m = Map(th, cues["box"], cues["map_y"]); base = self.m.base.copy(); self.m.borders(base); self.base = self.m.finish(base)
        self.amax = max(r[1] for rows in S["rows"] for r in rows); self.hot = th.less

    def frame(self, t):
        th, m, I = self.th, self.m, self.I; yr = year_seg(self.c["years"], t); yi = self.Y.index(yr)
        sp = self.c.get("spot"); on = sp and t >= sp["t0"]; sa = min(1, (t - sp["t0"]) / 0.5) if on else 0
        mp = self.base.copy(); d = ImageDraw.Draw(mp, "RGBA")
        for k, a in reversed(self.S["rows"][yi]):   # biggest last, so they sit on top
            if I["facilities"][k][0] is None: continue   # the few without a location (counted in the total, not drawn)
            x, y = m.px(*I["facilities"][k][:2]); r = max(1.6, math.sqrt(a / self.amax) * self.c.get("rmax", 60))
            al = int(200 * (1 - 0.75 * sa)) if (on and k != self.spot) else 210
            d.ellipse([x - r, y - r, x + r, y + r], fill=(*self.hot, al), outline=(*th.ink, min(al, 120)) if r > 6 else None)
        if on:
            x, y = m.px(*I["facilities"][self.spot][:2]); rr = 26 + 50 * (1 - sa)
            d.ellipse([x - rr, y - rr, x + rr, y + rr], outline=(*th.ink, int(255 * sa)), width=5)
            fl = font("ui", 36, 600); lab = sp["label"]; tx = x + sp.get("dx", 46)
            d.text((tx, y - 10), lab, font=fl, fill=(*th.ink, int(255 * sa)), anchor="lm" if sp.get("dx", 46) > 0 else "rm")
        img = Image.new("RGB", (W, H), th.bg); img.paste(mp, (0, m.top)); d = ImageDraw.Draw(img, "RGBA")
        if t >= self.c["hook"]["t1"] - 0.2:
            v = self.sub["total"][yi]; u = self.sub["unit"]
            text_c(d, YT(150), str(yr), font("mono", 64, 600), th.ink2)
            text_c(d, YT(285), f"{num(v)} {u}", font("display", 132, 700), th.ink)
            text_c(d, YT(400), self.c["counter_sub"], font("ui", 42, 520), th.ink2)
        sy = m.top + m.h + 60; yrs = [(k, str(y)) for k, y in enumerate(self.Y) if y % 5 == 0]
        strip(d, th, self.sub["total"], yi, 60, sy, W - 120, 150, hi=yi, col=self.hot, label_years=yrs)
        chrome(img, d, th, self.c, t); return img


class Rent:
    """Hours of work at the province's median hourly wage to pay a month of average two-bedroom rent, every measured
    city as a dot sized by those hours, October 1997 to 2025; the counter is the median city."""
    def __init__(self, cues):
        self.c = cues; self.th = th = Theme(cues["mode"]); D = json.loads((DATA / "costliving/cities.json").read_text())
        self.C = [c for c in D["cities"] if c.get("xy") and c.get("renth")]; self.Y = D["rent_years"]; f = cues["facts"]
        R = lambda c, y: c["renth"].get(str(y))  # noqa: E731
        self.med = []
        for y in self.Y:
            v = sorted(R(c, y) for c in self.C if R(c, y) is not None); n = len(v)
            self.med.append(round((v[n // 2] + v[(n - 1) // 2]) / 2, 2))
        assert len([c for c in self.C if R(c, self.Y[-1]) is not None]) == f["cities"]
        assert round(self.med[0], 1) == f["median_first"] and round(self.med[-1], 1) == f["median_last"]
        top = max((R(c, self.Y[-1]), c["name"]) for c in self.C if R(c, self.Y[-1]) is not None); assert list(top) == [f["top_last"][1], f["top_last"][0]]
        jump = max((R(c, self.Y[-1]) - R(c, self.Y[0]), c["name"], R(c, self.Y[0]), R(c, self.Y[-1])) for c in self.C if R(c, self.Y[0]) and R(c, self.Y[-1]))
        assert jump[1] == f["jump"][0] and [jump[2], jump[3]] == f["jump"][1:]
        lo = min((R(c, self.Y[-1]), c["name"]) for c in self.C if R(c, self.Y[-1]) is not None); assert list(lo) == [f["low_last"][1], f["low_last"][0]]
        self.R = R; self.m = Map(th, cues["box"], cues["map_y"]); base = self.m.base.copy(); self.m.borders(base); self.base = self.m.finish(base)

    def col(self, h):
        th = self.th; u = min(1, max(0, (h - 30) / 45)); return mix(mix(th.land, th.more, 0.85), th.less, u)

    def frame(self, t):
        th, m = self.th, self.m; yr = year_seg(self.c["years"], t); yi = self.Y.index(yr)
        mp = self.base.copy(); d = ImageDraw.Draw(mp, "RGBA"); lab = self.c.get("labels", {})
        pts = sorted(((self.R(c, yr), c) for c in self.C if self.R(c, yr) is not None), key=lambda p: p[0])
        for h, c in pts:
            x, y = m.px(*c["xy"]); r = 6 + max(0, h - 25) * 0.95
            d.ellipse([x - r, y - r, x + r, y + r], fill=(*self.col(h), 225), outline=(*th.ink, 150), width=2)
        fl = font("ui", 28, 600)
        for name, (dx, dy) in lab.items():   # a few city names, small, beside their dots
            c = next(c for c in self.C if c["name"] == name); h = self.R(c, yr)
            if h is None: continue
            x, y = m.px(*c["xy"]); d.text((x + dx, y + dy), f"{name.split('-')[0]} {num(h, 0)} h", font=fl, fill=th.ink, anchor="lm" if dx > 0 else "rm")
        img = Image.new("RGB", (W, H), th.bg); img.paste(mp, (0, m.top)); d = ImageDraw.Draw(img, "RGBA")
        if t >= self.c["hook"]["t1"] - 0.2:
            text_c(d, YT(150), L(f"October {yr}", f"Octobre {yr}"), font("mono", 60, 600), th.ink2)
            text_c(d, YT(290), f"{num(self.med[yi], 1)} h", font("display", 190, 700), th.ink)
            text_c(d, YT(420), self.c["counter_sub"], font("ui", 40, 520), th.ink2)
        sy = m.top + m.h + 60; yrs = [(k, str(y)) for k, y in enumerate(self.Y) if y % 5 == 0]
        strip(d, th, self.med, yi, 60, sy, W - 120, 150, hi=yi, col=th.less, label_years=yrs)
        chrome(img, d, th, self.c, t); return img


STORIES = {"drought": Drought, "mines": Mines, "fires": Fires, "storm": Storm, "pollution": Pollution, "rent": Rent}

def render(cues, out):
    global LANG
    LANG = cues.get("lang", "en")
    if LANG != "en": cues = {**cues, **cues[LANG]}   # a cue file carries its own translation block: hook, cards, question, credit
    global TS, M0, M1
    TS = cues.get("top_shift", 0)
    if cues.get("layout") == "v2": M0, M1 = 120, 960
    S = STORIES[cues["story"]](cues); dur = cues["duration"]
    full = (S.m, getattr(S, "base", None)); fb = S.m.b
    def remap(box):   # point the story at another map extent (vector redraw, so a zoomed map stays crisp)
        S.m = Map(S.th, box, cues["map_y"])
        if full[1] is not None:
            b = S.m.base.copy(); S.m.borders(b); S.base = S.m.finish(b)
        if hasattr(S, "cum"): S.cum = {}
        if hasattr(S, "none_polys"): S.none_polys = [p for pr, p in S.m.prov if pr["abbr"] in S.O["not_reporting"]]
        if hasattr(S, "layer"): S.layer.cache_clear()
    def restore():
        S.m = full[0]
        if full[1] is not None: S.base = full[1]
        if hasattr(S, "cum"): S.cum = {}
        if hasattr(S, "none_polys"): S.none_polys = [p for pr, p in S.m.prov if pr["abbr"] in S.O["not_reporting"]]
        if hasattr(S, "layer"): S.layer.cache_clear()
    op = cues.get("open")   # {"at": [x_km, y_km], "zoom": 4, "t1": 3.2, "label": "Vancouver"}: start close on a real place, pull out to Canada
    def raw(t):
        if op and t < op["t1"]:
            u = ease(t / op["t1"]); z = op["zoom"] ** (1 - u)
            cx0, cy0 = op["at"]; cx1, cy1 = (fb[0] + fb[2]) / 2, (fb[1] + fb[3]) / 2
            w, h = (fb[2] - fb[0]) / z, (fb[3] - fb[1]) / z; k = (1 - 1 / z) / (1 - 1 / op["zoom"]) if op["zoom"] > 1 else 0   # centre slides as the view widens
            cx, cy = cx1 + (cx0 - cx1) * k, cy1 + (cy0 - cy1) * k
            remap([cx - w / 2, cy - h / 2, cx + w / 2, cy + h / 2]); img = S.frame(t); restore()
            if op.get("label"):   # the place, named beside its spot while the camera is close
                a = max(0, min(1, (op["t1"] - 0.6 - t) / 0.5)); m = Map.__new__(Map); m.b, m.s, m.pad = [cx - w / 2, cy - h / 2, cx + w / 2, cy + h / 2], (W - 60) / w, 30
                x, y = m.px(*op["at"]); y += cues["map_y"]; d = ImageDraw.Draw(img, "RGBA"); th = S.th
                d.ellipse([x - 9, y - 9, x + 9, y + 9], outline=(*th.ink, int(255 * a)), width=4)
                fl = font("display", 52, 700); left = x + 22 + d.textlength(op["label"], font=fl) > 930   # flip left rather than run under the button column
                d.text((x - 22, y) if left else (x + 22, y), op["label"], font=fl, fill=(*th.ink, int(255 * a)), anchor="rm" if left else "lm", stroke_width=5, stroke_fill=(*th.bg, int(200 * a)))
                BOXES.append(["label", op["label"], *[round(v) for v in d.textbbox((x - 22, y) if left else (x + 22, y), op["label"], font=fl, anchor="rm" if left else "lm")]])
        else:
            img = S.frame(t)
        return img
    def fr(t):
        img = raw(t)
        if cues.get("loop") and t > dur - 0.4: img = Image.blend(img, raw(0.0), ease((t - (dur - 0.4)) / 0.4))
        return img
    if "--layout" in sys.argv:   # text boxes every 0.5 s, for tools/qc_short.py
        log = []
        for k in range(int(dur * 2)):
            BOXES.clear(); fr(k / 2); log.append({"t": k / 2, "boxes": list(BOXES)})
        Path(out + ".layout.json").write_text(json.dumps(log, ensure_ascii=False)); print("layout", out + ".layout.json"); return
    if "--stills" in sys.argv:
        for t in [float(x) for x in sys.argv[sys.argv.index("--stills") + 1].split(",")]: fr(t).save(f"{out}_{t:05.1f}.png")
        return
    p = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
                          "-c:v", "libx264", "-preset", "veryfast", "-crf", "18", "-pix_fmt", "yuv420p", out], stdin=subprocess.PIPE)
    n = int(round(dur * FPS))
    for i in range(n): p.stdin.write(fr(i / FPS).tobytes())
    p.stdin.close(); p.wait(); print("wrote", out, n, "frames")

if __name__ == "__main__":
    render(json.loads(Path(sys.argv[1]).read_text()), sys.argv[2])
