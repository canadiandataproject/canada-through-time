"""Collage theme (2026-12-07, Tyson: "I want some of the shorts to have this vibe"): a Vox-style map story.

Engraved paper map of Canada (ink coastlines, ripple lines in the water, dashed borders and graticule, spaced serif
labels), a mustard highlight wiped onto the place in the story (losses get ink hatching), torn-paper caption cards
with a mustard date tab, "ransom note" numbers cut from mixed paper scraps, yellow pill tags, marker notes, and a
slow camera that pushes in from place to place. Original code; reference look only (no assets copied).
Breaks the route rules (no paper, no serif) on purpose for this theme only, as Expedition does.

  python3 shorts2/collage.py <cues.json> <out.mp4> [--stills t1,t2,...] [--silent]

Cues (all times in seconds; map positions in EPSG:3347 metres, the projection of web/data/*.geojson):
  cams        [[t, cx, cy, width_m], ...]                   camera keyframes (eased); width_m = metres across 1080 px
  highlights  [{p, kind: gain|loss, t0, t1?}]                 province fill, wiped in over 0.6 s
  arrows      [{from:[x,y], to:[x,y], t0, t1, bend}]         dashed ink arc drawn over 0.9 s
  cards       [{t0, t1, tab, text, small?}]                  torn-paper caption card, top left
  ransom      [{t0, t1, text, at:[sx,sy] | at_m:[x,y], size}] cut-out number, one scrap every 2 frames
  pills       [{t0, t1, text, at_m}]                          mustard tag on the map
  marker      [{t0, t1, text, at_m | at, rot}]               hand-lettered note, written left to right
  source      text for the bottom line from `source_from` on
"""
import json, math, subprocess, sys, hashlib
from functools import lru_cache
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont, ImageChops
from scipy import ndimage

ROOT = Path(__file__).resolve().parents[1]
FONTS = ROOT / "shorts2/fonts"
W, H, FPS, S2 = 1080, 1920, 30, 2            # S2: overlays drawn at 2x, then reduced (crisp edges)
MPP = 1800.0                                 # metres per base pixel (level 0)
X0, X1, Y0, Y1 = 2.6e6, 10.2e6, -2.9e6, 7.9e6
BW, BH = int((X1 - X0) / MPP), int((Y1 - Y0) / MPP)

PAPER = np.array([236, 231, 218], np.float32)      # sea / sheet
LANDC = np.array([245, 242, 234], np.float32)      # land, a shade lighter
INK = (32, 30, 27)
MUSTARD = (216, 165, 42)
SCRAP_COLS = [((250, 248, 241), INK), ((28, 27, 25), (246, 243, 235)), (MUSTARD, INK), ((217, 212, 199), INK), ((250, 248, 241), INK)]


def fnt(kind, size, wght=None):
    if kind == "caslon":
        f = ImageFont.truetype(str(FONTS / "LibreCaslonText-Variable.ttf"), size); f.set_variation_by_axes([wght or 500]); return f
    if kind == "caslon-i":
        f = ImageFont.truetype(str(FONTS / "LibreCaslonText-Italic-Variable.ttf"), size); f.set_variation_by_axes([wght or 400]); return f
    return ImageFont.truetype(str(FONTS / {"type": "SpecialElite-Regular.ttf", "marker": "PermanentMarker-Regular.ttf",
                                            "fell": "IMFeENrm28P.ttf", "hind": "Hind-Bold.ttf"}[kind]), size)


def ease(x): x = min(1.0, max(0.0, x)); return x * x * (3 - 2 * x)
def eout(x): x = min(1.0, max(0.0, x)); return 1 - (1 - x) ** 3
def seed(*a): return int(hashlib.md5(repr(a).encode()).hexdigest()[:8], 16)
def B(x, y): return ((x - X0) / MPP, (Y1 - y) / MPP)


def polys(g):
    return [g["coordinates"]] if g["type"] == "Polygon" else g["coordinates"] if g["type"] == "MultiPolygon" else []


# ---------------------------------------------------------------- base map (built once, cached on disk)
def build_base():
    cache = Path("/tmp/collage_base.npz")
    prov = json.loads((ROOT / "web/data/provinces.geojson").read_text())
    ctx = json.loads((ROOT / "web/data/context_countries.geojson").read_text())
    lakes = json.loads((ROOT / "web/data/lakes.geojson").read_text())
    masks = {}
    for f in prov["features"]:
        m = Image.new("L", (BW, BH), 0); d = ImageDraw.Draw(m)
        for p in polys(f["geometry"]):
            d.polygon([B(*q) for q in p[0]], fill=255)
            for h in p[1:]: d.polygon([B(*q) for q in h], fill=0)
        masks[f["properties"]["abbr"]] = m
    if cache.exists():
        z = np.load(cache); return Image.fromarray(z["base"]), masks, prov
    land = Image.new("L", (BW, BH), 0); dl = ImageDraw.Draw(land)
    for fc in (prov, ctx):
        for f in fc["features"]:
            for p in polys(f["geometry"]):
                dl.polygon([B(*q) for q in p[0]], fill=255)
                for h in p[1:]: dl.polygon([B(*q) for q in h], fill=0)
    land = land.filter(ImageFilter.MaxFilter(3)).filter(ImageFilter.MinFilter(3))
    lk = Image.new("L", (BW, BH), 0); dk = ImageDraw.Draw(lk)
    for f in lakes["features"]:
        for p in polys(f["geometry"]): dk.polygon([B(*q) for q in p[0]], fill=255)
    L = np.asarray(land) > 127; LK = (np.asarray(lk) > 127) & L
    a = np.where(L[..., None], LANDC, PAPER).astype(np.float32)
    a[LK] = PAPER
    # ripple lines in the sea only (lakes stay plain paper with a thin shore): d_k = 7 + 12k + 0.9k^2 px, fading by ~290 px
    D = ndimage.distance_transform_edt(~L)
    A_, Bq, Cq = 7.0, 12.0, 0.9
    u = (-Bq + np.sqrt(Bq * Bq + 4 * Cq * np.maximum(D - A_, 0))) / (2 * Cq)
    du = Bq + 2 * Cq * u                                      # px per line step here
    off = np.abs(u - np.round(u)) * du
    ink = np.clip(1.6 - off / 0.9, 0, 1) * np.clip(1 - D / 290, 0, 1) ** 0.7 * (D > 3.5)
    hair = ((np.arange(BH)[:, None] % 9) < 2) * 0.13 * np.clip((D - 120) / 200, 0, 1)   # engraved open-sea hatching
    ink = np.maximum(ink * 0.72, hair) * (~L)
    a = a * (1 - ink[..., None]) + np.array(INK, np.float32) * ink[..., None]
    img = Image.fromarray(np.clip(a, 0, 255).astype(np.uint8)); d = ImageDraw.Draw(img)
    # graticule, dashed, every 10 degrees
    from pyproj import Transformer
    tr = Transformer.from_crs("EPSG:4326", "EPSG:3347", always_xy=True).transform
    gcol = (150, 145, 132)
    for lon in range(-180, -9, 10):
        dash(d, [B(*tr(lon, la)) for la in np.linspace(25, 85, 240)], gcol, 2, 16, 12)
    for lat in range(30, 86, 10):
        dash(d, [B(*tr(lo, lat)) for lo in np.linspace(-170, -20, 600)], gcol, 2, 16, 12)
    # province borders dashed, then one solid ink coastline over everything
    for f in prov["features"]:
        for p in polys(f["geometry"]):
            dash(d, [B(*q) for q in p[0]], (70, 66, 60), 3, 12, 9)
    edge = land.filter(ImageFilter.FIND_EDGES).point(lambda v: 255 if v > 60 else 0).filter(ImageFilter.MaxFilter(5))
    img.paste(Image.new("RGB", img.size, INK), mask=edge)
    ledge = lk.filter(ImageFilter.FIND_EDGES).point(lambda v: 200 if v > 60 else 0)
    img.paste(Image.new("RGB", img.size, INK), mask=Image.fromarray((np.asarray(ledge) * L).astype(np.uint8)))
    # labels: spaced serif capitals on land, italics on water
    for f in prov["features"]:
        pr = f["properties"]; name = {"NU": "NUNAVUT", "NT": "NORTHWEST\nTERRITORIES", "BC": "BRITISH\nCOLUMBIA", "NL": "N.L."}.get(pr["abbr"], pr["name_en"].upper())
        if pr["abbr"] in ("PE", "NS", "NB"): name = pr["abbr"].replace("PE", "P.E.I.").replace("NS", "N.S.").replace("NB", "N.B.")
        spaced(d, B(pr["lx"], pr["ly"]), name, fnt("caslon", 33 if pr["abbr"] in ("SK", "MB") else 40, 600), (55, 51, 45), 0.2)
    for txt, lo, la in [("Pacific Ocean", -138, 49), ("Hudson Bay", -86, 59.5), ("Atlantic Ocean", -52, 42.5), ("Arctic Ocean", -135, 73.5)]:
        spaced(d, B(*tr(lo, la)), txt, fnt("caslon-i", 44), (60, 56, 50), 0.12)
    spaced(d, B(*tr(-100, 42)), "UNITED  STATES", fnt("caslon", 52, 560), (95, 90, 82), 0.42)
    base = np.asarray(img)
    np.savez(cache, base=base)
    return img, masks, prov


def dash(d, pts, col, w, on, off):
    acc, draw = 0.0, True
    for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
        seg = math.hypot(x1 - x0, y1 - y0); pos = 0.0
        while pos < seg - 1e-9:
            left = (on if draw else off) - acc; step = min(left, seg - pos)
            if draw:
                a0, a1 = pos / seg, (pos + step) / seg
                d.line([(x0 + (x1 - x0) * a0, y0 + (y1 - y0) * a0), (x0 + (x1 - x0) * a1, y0 + (y1 - y0) * a1)], fill=col, width=w)
            pos += step; acc += step
            if acc >= (on if draw else off) - 1e-6: acc, draw = 0.0, not draw


def spaced(d, c, text, f, col, track):
    lines = text.split("\n"); lh = f.size * 1.15
    for i, ln in enumerate(lines):
        ws = [f.getlength(ch) for ch in ln]; tot = sum(ws) + track * f.size * (len(ln) - 1)
        x = c[0] - tot / 2; y = c[1] - lh * len(lines) / 2 + i * lh
        for ch, w in zip(ln, ws):
            d.text((x, y), ch, font=f, fill=col); x += w + track * f.size


# ---------------------------------------------------------------- sprites (cached)
def torn(w, h, sd, jag=5, step=14):
    r = np.random.default_rng(sd); pts = []
    for x in np.arange(0, w, step): pts.append((x, r.uniform(0, jag)))
    for y in np.arange(0, h, step): pts.append((w - r.uniform(0, jag * 0.6), y))
    for x in np.arange(w, 0, -step): pts.append((x, h - r.uniform(0, jag)))
    for y in np.arange(h, 0, -step): pts.append((r.uniform(0, jag * 0.6), y))
    return pts


def shadowed(img, poly_mask, blur=9, off=(7, 11), alpha=90):
    pad = blur * 3; Wd, Hd = img.size[0] + pad * 2, img.size[1] + pad * 2
    out = Image.new("RGBA", (Wd, Hd), (0, 0, 0, 0))
    sh = Image.new("L", (Wd, Hd), 0); sh.paste(poly_mask.point(lambda v: v * alpha // 255), (pad + off[0], pad + off[1]))
    sh = sh.filter(ImageFilter.GaussianBlur(blur))
    out.paste(Image.new("RGBA", (Wd, Hd), (20, 16, 10, 255)), mask=sh)
    out.alpha_composite(img, (pad, pad)); return out, pad


def paper_tex(img, sd, amt=10):
    a = np.asarray(img).astype(np.int16); r = np.random.default_rng(sd)
    n = r.normal(0, amt, a.shape[:2]).astype(np.int16)
    a[..., :3] = np.clip(a[..., :3] + n[..., None], 0, 255); return Image.fromarray(a.astype(np.uint8))


@lru_cache(maxsize=64)
def card_sprite(tab, text, small):
    k = S2; maxw = 820 * k; f = fnt("caslon", 66 * k, 520); fs = fnt("caslon-i", 34 * k)
    lines = wrap(text, f, maxw); slines = wrap(small, fs, maxw) if small else []
    lh, slh = 80 * k, 44 * k
    tw = max([f.getlength(l) for l in lines] + [fs.getlength(l) for l in slines] + [300 * k])
    w = int(tw + 2 * 46 * k); h = int(54 * k + len(lines) * lh + (16 * k + len(slines) * slh if slines else 0) + 40 * k)
    sd = seed(tab, text)
    m = Image.new("L", (w, h), 0); ImageDraw.Draw(m).polygon(torn(w, h, sd, 5 * k, 12 * k), fill=255)
    card = Image.new("RGBA", (w, h), (0, 0, 0, 0)); card.paste(Image.new("RGBA", (w, h), (251, 249, 243, 255)), mask=m)
    card = paper_tex(card, sd, 6); card.putalpha(m)
    d = ImageDraw.Draw(card); y = 54 * k
    for l in lines: d.text((46 * k, y), l, font=f, fill=INK); y += lh
    y += 16 * k
    for l in slines: d.text((46 * k, y), l, font=fs, fill=(70, 64, 56)); y += slh
    out, pad = shadowed(card, m)
    if tab:   # mustard tab stuck over the top-left corner
        ft = fnt("type", 24 * k); tw2 = int(ft.getlength(tab) + 30 * k); th = int(40 * k)
        t = Image.new("RGBA", (tw2, th), MUSTARD + (255,)); ImageDraw.Draw(t).text((15 * k, 7 * k), tab, font=ft, fill=INK)
        t = paper_tex(t, sd + 1, 8).rotate(-2.5, expand=True, resample=Image.BICUBIC)
        out.alpha_composite(t, (pad + 22 * k, max(0, pad - 18 * k)))
    return out


def wrap(text, f, maxw):
    out, cur = [], ""
    for wd in text.split(" "):
        t = (cur + " " + wd).strip()
        if f.getlength(t) <= maxw or not cur: cur = t
        else: out.append(cur); cur = wd
    if cur: out.append(cur)
    return out


@lru_cache(maxsize=512)
def scrap(ch, sd, size, boil):
    """One cut-out character on its own paper scrap; boil 0..2 picks a slightly different tilt (stop-motion wobble)."""
    k = S2; r = np.random.default_rng(sd)
    bg, fg = SCRAP_COLS[sd % len(SCRAP_COLS)]
    face = [("caslon", 700), ("type", None), ("hind", None), ("caslon", 450), ("caslon-i", 400)][(sd // 7) % 5]
    sz = int(size * k * r.uniform(0.88, 1.08)); f = fnt(face[0], sz, face[1]) if face[1] else fnt(face[0], sz)
    bb = f.getbbox(ch); cw, chh = bb[2] - bb[0], bb[3] - bb[1]
    px, py = int(sz * r.uniform(0.14, 0.24)), int(sz * r.uniform(0.12, 0.2))
    w, h = int(cw + 2 * px), int(chh + 2 * py)
    q = [(r.uniform(0, 6) * k, r.uniform(0, 6) * k), (w - r.uniform(0, 6) * k, r.uniform(0, 6) * k),
         (w - r.uniform(0, 6) * k, h - r.uniform(0, 6) * k), (r.uniform(0, 6) * k, h - r.uniform(0, 6) * k)]
    m = Image.new("L", (w, h), 0); ImageDraw.Draw(m).polygon(q, fill=255)
    s = Image.new("RGBA", (w, h), bg + (255,)); ImageDraw.Draw(s).text((px - bb[0], py - bb[1]), ch, font=f, fill=fg)
    s = paper_tex(s, sd, 7); s.putalpha(m)
    out, _ = shadowed(s, m, blur=6, off=(4, 7), alpha=110)
    ang = r.uniform(-7, 7) + [0, 1.1, -0.9][boil]
    return out.rotate(ang, expand=True, resample=Image.BICUBIC)


@lru_cache(maxsize=64)
def pill_sprite(text):
    k = S2; f = fnt("type", 26 * k); w = int(f.getlength(text) + 30 * k); h = int(44 * k)
    s = Image.new("RGBA", (w, h), (0, 0, 0, 0)); d = ImageDraw.Draw(s)
    d.rounded_rectangle([0, 0, w - 1, h - 1], radius=8 * k, fill=MUSTARD + (255,), outline=INK, width=2 * k)
    d.text((15 * k, 8 * k), text, font=f, fill=INK)
    return s


# ---------------------------------------------------------------- frame
class Map:
    def __init__(self):
        img, masks, prov = build_base()
        self.lv = [img, img.resize((BW // 2, BH // 2), Image.LANCZOS), img.resize((BW // 4, BH // 4), Image.LANCZOS)]
        self.masks = masks; self.prov = {f["properties"]["abbr"]: f for f in prov["features"]}
        hatch = Image.new("L", (BW, BH), 0); dh = ImageDraw.Draw(hatch)
        for c in range(-BH, BW, 9): dh.line([(c, 0), (c + BH, BH)], fill=255, width=3)
        self.hatch = hatch
        self.hl = {}

    def layers(self, p, kind):
        key = (p, kind)
        if key not in self.hl:
            m = self.masks[p]
            fill = ImageChops.multiply(m, self.hatch) if kind == "loss" else m
            fill = fill.point(lambda v: v * (200 if kind == "loss" else 255) // 255)
            edge = m.filter(ImageFilter.FIND_EDGES).point(lambda v: 255 if v > 60 else 0).filter(ImageFilter.MaxFilter(5))
            bb = m.getbbox()
            self.hl[key] = [(fill.crop(bb), edge.crop(bb), bb)]
            for s in (2, 4):
                fb = (bb[0] // s, bb[1] // s, -(-bb[2] // s), -(-bb[3] // s))
                self.hl[key].append((fill.resize((BW // s, BH // s), Image.BILINEAR).crop(fb), edge.resize((BW // s, BH // s), Image.BILINEAR).crop(fb), fb))
        return self.hl[key]

    def view(self, cam):
        cx, cy, wm = cam; s = wm / W / MPP                 # base px per output px
        lvl = 0 if s < 1.6 else 1 if s < 3.2 else 2; sc = 2 ** lvl
        bx, by = B(cx, cy); bx, by = bx / sc, by / sc; ss = s / sc
        data = (ss, 0, bx - ss * W / 2, 0, ss, by - ss * H / 2)
        img = self.lv[lvl].transform((W, H), Image.AFFINE, data, resample=Image.BILINEAR, fillcolor=tuple(int(v) for v in PAPER))
        return img, lvl, data

    def to_screen(self, cam, x, y):
        cx, cy, wm = cam; s = wm / W / MPP; bx, by = B(x, y); ox, oy = B(cx, cy)
        return ((bx - ox) / s + W / 2, (by - oy) / s + H / 2)


def cam_at(t, cams):
    if t <= cams[0][0]: return tuple(cams[0][1:])
    for a, b in zip(cams, cams[1:]):
        if a[0] <= t <= b[0]:
            u = ease((t - a[0]) / max(1e-6, b[0] - a[0]))
            # zoom in log space so the push feels even
            w = math.exp(math.log(a[3]) * (1 - u) + math.log(b[3]) * u)
            return (a[1] + (b[1] - a[1]) * u, a[2] + (b[2] - a[2]) * u, w)
    return tuple(cams[-1][1:])


def vis(t, it, fade=0.25):
    t1 = it.get("t1") or 1e9
    if t < it["t0"] or t > t1: return 0.0
    return min(1.0, (t - it["t0"]) / fade, (t1 - t) / fade)


def frame(t, cues, M, grain):
    cam = cam_at(t, cues["cams"])
    img, lvl, data = M.view(cam)
    a = np.asarray(img).astype(np.float32)
    # highlights: crop each province layer straight into the frame with the same affine
    for hl in cues.get("highlights", []):
        if t < hl["t0"] or t > (hl.get("t1") or 1e9): continue
        fill, edge, fb = M.layers(hl["p"], hl["kind"])[lvl]
        ss, _, ox, _, _, oy = data
        d2 = (ss, 0, ox - fb[0], 0, ss, oy - fb[1])
        fm = np.asarray(fill.transform((W, H), Image.AFFINE, d2, resample=Image.BILINEAR), np.float32) / 255
        em = np.asarray(edge.transform((W, H), Image.AFFINE, d2, resample=Image.BILINEAR), np.float32) / 255
        p = eout((t - hl["t0"]) / 0.6); fo = min(1.0, ((hl.get("t1") or 1e9) - t) / 0.3)
        xs = np.arange(W, dtype=np.float32)[None, :]; ys = np.arange(H, dtype=np.float32)[:, None]
        sweep = np.clip((p * 1.25 * (W + H) - (xs + 0.5 * ys)) / 160, 0, 1) * fo        # diagonal brush wipe
        if hl["kind"] == "gain":
            k = (fm * sweep * 0.92)[..., None]
            a = a * (1 - k) + a * (np.array(MUSTARD, np.float32) / 255) * k
        else:
            k = (fm * sweep)[..., None]; a = a * (1 - k) + np.array(INK, np.float32) * k
        k = (em * sweep * 0.9)[..., None]; a = a * (1 - k) + np.array(INK, np.float32) * k
    a *= grain[..., None]
    img = Image.fromarray(np.clip(a, 0, 255).astype(np.uint8)).convert("RGBA")

    ov = Image.new("RGBA", (W * S2, H * S2), (0, 0, 0, 0)); d = ImageDraw.Draw(ov)
    sc = lambda xy: (xy[0] * S2, xy[1] * S2)
    for ar in cues.get("arrows", []):
        v = vis(t, ar)
        if not v: continue
        p = eout((t - ar["t0"]) / 0.9)
        A = M.to_screen(cam, *ar["from"]); Bp = M.to_screen(cam, *ar["to"])
        mx, my = (A[0] + Bp[0]) / 2, (A[1] + Bp[1]) / 2; dx, dy = Bp[0] - A[0], Bp[1] - A[1]
        C = (mx - dy * ar.get("bend", 0.25), my + dx * ar.get("bend", 0.25))
        n = 80; pts = [((1 - u) ** 2 * A[0] + 2 * (1 - u) * u * C[0] + u * u * Bp[0], (1 - u) ** 2 * A[1] + 2 * (1 - u) * u * C[1] + u * u * Bp[1]) for u in np.linspace(0, p, n)]
        col = INK + (int(255 * v),)
        dash(d, [sc(q) for q in pts], col, 7 * S2, 22 * S2, 12 * S2)
        if p > 0.97:
            (x1, y1), (x2, y2) = pts[-6], pts[-1]; ang = math.atan2(y2 - y1, x2 - x1); L = 30
            head = [(x2 + 6 * math.cos(ang), y2 + 6 * math.sin(ang)), (x2 - L * math.cos(ang - 0.45), y2 - L * math.sin(ang - 0.45)), (x2 - L * math.cos(ang + 0.45), y2 - L * math.sin(ang + 0.45))]
            d.polygon([sc(q) for q in head], fill=col)
    for pl in cues.get("pills", []):
        v = vis(t, pl, 0.15)
        if not v: continue
        s = pill_sprite(pl["text"]); x, y = M.to_screen(cam, *pl["at_m"]) if "at_m" in pl else pl["at"]
        pop = 1 + 0.25 * (1 - eout((t - pl["t0"]) / 0.2))
        s2 = s.resize((int(s.width * pop), int(s.height * pop)), Image.BICUBIC) if pop > 1.001 else s
        if v < 1: s2 = s2.copy(); s2.putalpha(s2.getchannel("A").point(lambda q: int(q * v)))
        ov.alpha_composite(s2, (int(x * S2 - s2.width / 2), int(y * S2 - s2.height / 2)))
    for mk in cues.get("marker", []):
        v = vis(t, mk, 0.2)
        if not v: continue
        f = fnt("marker", int(mk.get("size", 64) * S2)); txt = mk["text"]
        tw = int(f.getlength(txt) + 40 * S2); th = int(f.size * 1.6)
        s = Image.new("RGBA", (tw, th), (0, 0, 0, 0)); ImageDraw.Draw(s).text((20 * S2, 0), txt, font=f, fill=INK + (255,))
        reveal = eout((t - mk["t0"]) / 0.5); s = s.crop((0, 0, max(1, int(tw * reveal)), th))
        s = s.rotate(mk.get("rot", -6), expand=True, resample=Image.BICUBIC)
        if v < 1: s.putalpha(s.getchannel("A").point(lambda q: int(q * v)))
        x, y = M.to_screen(cam, *mk["at_m"]) if "at_m" in mk else mk["at"]
        ov.alpha_composite(s, (int(x * S2), int(y * S2 - th / 2)))
    boil = int(t * 8) % 3                                       # stop-motion wobble on the paper pieces, 8 steps/s
    for rn in cues.get("ransom", []):
        if t < rn["t0"] or t > rn["t1"]: continue
        size = rn.get("size", 130); chars = list(rn["text"])
        sprites = [None if c == " " else scrap(c, seed(rn["text"], i, c), size, (boil + i) % 3) for i, c in enumerate(chars)]
        adv = [int(size * 0.42 * S2) if s is None else int(s.width * 0.80) for s in sprites]
        x = (M.to_screen(cam, *rn["at_m"]) if "at_m" in rn else rn["at"])
        x0 = x[0] * S2 - sum(adv) / 2 if rn.get("align", "center") == "center" else x[0] * S2
        y0 = x[1] * S2
        out = t > rn["t1"] - 0.25
        for i, s in enumerate(sprites):
            ti = rn["t0"] + i * 2 / FPS
            if s is not None and t >= ti:
                pop = 1 + 0.35 * (1 - eout((t - ti) / 0.12))
                s2 = s.resize((int(s.width * pop), int(s.height * pop)), Image.BICUBIC) if pop > 1.001 else s
                if out: s2 = s2.copy(); s2.putalpha(s2.getchannel("A").point(lambda q: int(q * max(0, (rn["t1"] - t) / 0.25))))
                ov.alpha_composite(s2, (int(x0 + sum(adv[:i]) + adv[i] / 2 - s2.width / 2), int(y0 - s2.height / 2)))
    for c in cues.get("cards", []):
        v = vis(t, c, 0.18)
        if not v: continue
        s = card_sprite(c.get("tab", ""), c["text"], c.get("small"))
        slap = 1 + 0.08 * (1 - eout((t - c["t0"]) / 0.18))
        rot = c.get("rot", -1.2) + [0, 0.25, -0.2][boil]
        s2 = s.rotate(rot, expand=True, resample=Image.BICUBIC)
        if slap > 1.001: s2 = s2.resize((int(s2.width * slap), int(s2.height * slap)), Image.BICUBIC)
        if v < 1: s2.putalpha(s2.getchannel("A").point(lambda q: int(q * v)))
        x, y = c.get("at", (46, 150))
        ov.alpha_composite(s2, (int(x * S2), int(y * S2)))
    if t >= cues.get("source_from", 1e9):
        f = fnt("type", 21 * S2); y = cues.get("source_y", 1470) * S2
        lines = wrap(cues["source"], f, 900 * S2)
        d.rectangle([44 * S2, y - 12 * S2, 44 * S2 + max(f.getlength(l) for l in lines) + 32 * S2, y + len(lines) * 30 * S2 + 8 * S2], fill=(248, 245, 237, 235))
        for ln in lines:
            d.text((60 * S2, y), ln, font=f, fill=(70, 64, 56, 255)); y += 30 * S2
    ov = ov.resize((W, H), Image.LANCZOS)
    img.alpha_composite(ov)
    return img.convert("RGB")


def grains(n=3):
    r = np.random.default_rng(11); yy, xx = np.mgrid[0:H, 0:W]
    vig = 1 - 0.16 * (((xx / W - 0.5) * 1.6) ** 2 + ((yy / H - 0.5) * 1.1) ** 2)
    out = []
    for i in range(n):
        g = ndimage.gaussian_filter(r.normal(0, 1, (H, W)), 0.7) * 0.035 + 1
        blot = ndimage.gaussian_filter(r.normal(0, 1, (H // 8, W // 8)), 6)
        g *= 1 + np.kron(blot, np.ones((8, 8)))[:H, :W] * 0.25
        out.append((g * vig).astype(np.float32))
    return out


# ---------------------------------------------------------------- audio: paper slaps, scrap ticks, marker scribble, calm bed
def audio(cues, out):
    SR = 48000; dur = cues["duration"]; N = int(dur * SR); r = np.random.default_rng(3)
    fx = np.zeros(N, np.float32)
    def put(s, t, g):
        i = int(t * SR); n = min(len(s), N - i)
        if n > 0: fx[i:i + n] += s[:n] * g
    from scipy.signal import butter, sosfilt
    def burst(ms, lo, hi, dec):
        n = int(SR * ms / 1000); s = r.normal(0, 1, n).astype(np.float32)
        s = sosfilt(butter(2, [lo, hi], "band", fs=SR, output="sos"), s); return (s * np.exp(-np.arange(n) / (SR * dec))).astype(np.float32)
    for c in cues.get("cards", []): put(burst(120, 300, 4000, 0.025), c["t0"], 0.9)
    for rn in cues.get("ransom", []):
        for i, ch in enumerate(rn["text"]):
            if ch != " ": put(burst(40, 1500, 7000, 0.006), rn["t0"] + i * 2 / FPS, 0.45)
    for hl in cues.get("highlights", []): put(burst(600, 200, 2500, 0.25), hl["t0"], 0.18)
    for mk in cues.get("marker", []):
        s = burst(500, 800, 5000, 0.3) * (0.6 + 0.4 * np.sin(np.arange(int(SR * 0.5)) / SR * 2 * np.pi * 14)).astype(np.float32); put(s, mk["t0"], 0.3)
    for ar in cues.get("arrows", []): put(burst(900, 400, 3000, 0.5), ar["t0"], 0.10)
    fx = fx / max(1e-9, np.abs(fx).max()) * 0.55
    bedf = Path("/tmp/collage_bed.wav")
    subprocess.run(["python3", str(ROOT / "tools/make_bed_calm.py"), f"{dur:.3f}", str(bedf), "steady"], check=True, capture_output=True)
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", str(bedf), "-f", "f32le", "-ac", "1", "-ar", str(SR), "-"], capture_output=True, check=True).stdout
    bed = np.zeros(N, np.float32); b = np.frombuffer(raw, np.float32)[:N]; bed[:len(b)] = b
    bed = bed / max(1e-9, np.abs(bed).max()) * 0.32
    fade = np.minimum(1, (N - np.arange(N)) / (SR * 1.2)); mix = (bed + fx) * fade
    from scipy.io import wavfile
    wavfile.write(out, SR, np.stack([mix, mix], 1).astype(np.float32))


def main():
    cp, out = sys.argv[1], sys.argv[2]
    cues = json.loads(Path(cp).read_text()); M = Map(); G = grains()
    if "--stills" in sys.argv:
        ts = [float(x) for x in sys.argv[sys.argv.index("--stills") + 1].split(",")]
        for t in ts:
            frame(t, cues, M, G[int(t * FPS) // 3 % 3]).save(f"{out}_{t:05.2f}.png")
        return
    n = int(cues["duration"] * FPS); silent = "--silent" in sys.argv
    tmpv = out + ".video.mp4"
    p = subprocess.Popen(["ffmpeg", "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
                          "-c:v", "libx264", "-preset", "veryfast", "-crf", "18", "-pix_fmt", "yuv420p", tmpv], stdin=subprocess.PIPE)
    for i in range(n):
        p.stdin.write(frame(i / FPS, cues, M, G[i // 3 % 3]).tobytes())
        if i % 150 == 0: print(f"frame {i}/{n}", flush=True)
    p.stdin.close(); p.wait()
    if silent: Path(tmpv).rename(out); return
    wav = out + ".wav"; audio(cues, wav)
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", tmpv, "-i", wav, "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-shortest", "-movflags", "+faststart", out], check=True)
    Path(tmpv).unlink(); Path(wav).unlink()


if __name__ == "__main__":
    main()
