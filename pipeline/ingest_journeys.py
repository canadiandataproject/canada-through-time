"""History route stories (2026-12-04): shorts2/journeys.json -> web/data/journeys/<id>.json

Each route is the dated stops (and hand-placed shape points) joined by great-circle segments, densified to about 10 km,
projected with a per-story Lambert azimuthal equal-area (or Equal Earth for a world route), with the same Natural Earth
basemap as the animal stories. Cumulative distance along the drawn route is measured on the WGS84 ellipsoid.

  python3 pipeline/ingest_journeys.py [id ...]
"""
import json, sys
from pathlib import Path
import numpy as np
from pyproj import Geod, Transformer
sys.path.insert(0, str(Path(__file__).resolve().parent))
from ingest_migrations import basemap, NE   # same land / lakes / rivers clip
from shapely.geometry import shape, box, mapping
from shapely.ops import transform as stransform


def countries(fwd, gbox):
    """Natural Earth admin-0 (50 m) land inside the box: fills islands the admin-1 layer leaves out (South Georgia, Elephant Island)."""
    clip = box(*gbox); tol = max(gbox[3] - gbox[1], gbox[2] - gbox[0]) / 900; out = []
    for f in json.loads((NE / "ne_50m_admin_0_countries.geojson").read_text())["features"]:
        g = shape(f["geometry"])
        if not g.intersects(clip): continue
        g = g.intersection(clip).simplify(tol, preserve_topology=True)
        if g.is_empty: continue
        g = stransform(lambda x, y, z=None: tuple(np.array(fwd(x, y)) / 1000), g)
        geo = json.loads(json.dumps(mapping(g)))
        rnd = lambda c: [rnd(v) for v in c] if isinstance(c[0], (list, tuple)) else [round(c[0], 1), round(c[1], 1)]
        geo["coordinates"] = rnd(geo["coordinates"]); out.append({"type": "Feature", "properties": {"n": f["properties"].get("NAME", "")}, "geometry": geo})
    return out

ROOT = Path(__file__).resolve().parents[1]
CFG = json.loads((ROOT / "shorts2/journeys.json").read_text())
OUT = ROOT / "web/data/journeys"; OUT.mkdir(parents=True, exist_ok=True)
G = Geod(ellps="WGS84")


def route(cfg):
    """Densified (lat, lon) points, cumulative km, the point index of every stop, and a break flag before each point."""
    pts, km, idx, brk = [], [0.0], [], []
    for s in cfg["stops"]:
        chain = [tuple(v) for v in s.get("via", [])] + [tuple(s["ll"])]
        for j, (la, lo) in enumerate(chain):
            if not pts:
                pts.append((la, lo)); brk.append(False); continue
            la0, lo0 = pts[-1]
            if s.get("jump") and j == 0 and not s.get("via"):   # a new campaign: no line from the last stop
                pts.append((la, lo)); km.append(km[-1]); brk.append(True); continue
            _, _, d = G.inv(lo0, la0, lo, la); n = max(1, int(d / 10000))
            mid = G.npts(lo0, la0, lo, la, n - 1) if n > 1 else []
            for (mlo, mla) in list(mid) + [(lo, la)]:
                plo, pla = pts[-1][1], pts[-1][0]; _, _, dd = G.inv(plo, pla, mlo, mla)
                pts.append((mla, mlo)); km.append(km[-1] + dd / 1000); brk.append(False)
        idx.append(len(pts) - 1)
    return pts, km, idx, brk


def main():
    only = sys.argv[1:]
    for sid, cfg in CFG.items():
        if sid.startswith("_") or (only and sid not in only): continue
        pts, km, idx, brk = route(cfg)
        la, lo = np.array([p[0] for p in pts]), np.array([p[1] for p in pts])
        if cfg.get("proj") == "eqearth":
            crs = f"+proj=eqearth +lon_0={cfg['lon_0']} +datum=WGS84 +units=m +no_defs"
        else:
            clat = (la.min() + la.max()) / 2; clon = (lo.min() + lo.max()) / 2
            crs = f"+proj=laea +lat_0={clat:.3f} +lon_0={clon:.3f} +datum=WGS84 +units=m +no_defs"
        fwd = Transformer.from_crs("EPSG:4326", crs, always_xy=True).transform
        inv = Transformer.from_crs(crs, "EPSG:4326", always_xy=True).transform
        x, y = fwd(lo, la); x, y = np.asarray(x) / 1000, np.asarray(y) / 1000
        if cfg.get("proj") == "eqearth":   # whole world band, the seam crossed by the route is broken below
            ex, _ = fwd(np.array([cfg["lon_0"] + 179.99]), np.array([0.0])); half = float(ex[0]) / 1000
            for i in range(1, len(x)):
                if abs(x[i] - x[i - 1]) > half: brk[i] = True
            bounds = [-half, float(y.min()) - 1500, half, float(y.max()) + 1500]
            gbox = (-180, -75, 180, 80)
        else:
            span = max(x.max() - x.min(), y.max() - y.min()); pad = max(span * 0.14, 60)
            bounds = [float(x.min() - pad), float(y.min() - pad), float(x.max() + pad), float(y.max() + pad)]
            side = max(bounds[2] - bounds[0], bounds[3] - bounds[1])
            bounds[3] += side * 0.12   # keep the top strip (date and distance chips) clear of the route
            ex = np.linspace(bounds[0], bounds[2], 60); ey = np.linspace(bounds[1], bounds[3], 60)
            side = max(bounds[2] - bounds[0], bounds[3] - bounds[1]); cx, cy = (bounds[0] + bounds[2]) / 2, (bounds[1] + bounds[3]) / 2
            ex = np.linspace(cx - side / 2, cx + side / 2, 80); ey = np.linspace(cy - side / 2, cy + side / 2, 80)
            bx = np.concatenate([ex, ex, np.full(80, ex[0]), np.full(80, ex[-1])]) * 1000
            by = np.concatenate([np.full(80, ey[0]), np.full(80, ey[-1]), ey, ey]) * 1000
            blo, bla = inv(bx, by); blo, bla = np.asarray(blo), np.asarray(bla); ok = np.isfinite(blo) & np.isfinite(bla)
            gbox = (float(blo[ok].min()) - 2, max(-90, float(bla[ok].min()) - 2), float(blo[ok].max()) + 2, min(90, float(bla[ok].max()) + 2))
        if cfg.get("proj") == "eqearth":   # cut every layer at the seam so no polygon wraps across the map
            seam = ((cfg["lon_0"] + 180 + 180) % 360) - 180
            parts = [(-180, gbox[1], seam - 0.05, gbox[3]), (seam + 0.05, gbox[1], 180, gbox[3])]
            base = {"land": {"type": "FeatureCollection", "features": []}, "lakes": {"type": "FeatureCollection", "features": []}, "rivers": {"type": "FeatureCollection", "features": []}}
            for gb in parts:
                b_ = basemap(fwd, gb, {"proj": "eqearth"})
                for key in base: base[key]["features"] += b_[key]["features"]
                base["land"]["features"] += countries(fwd, gb)
        else:
            base = basemap(fwd, gbox, {"proj": cfg.get("proj", "laea")}); base["land"]["features"] += countries(fwd, gbox)
        st = dict(id=sid, crs=crs, bounds=[round(b, 1) for b in bounds], **base,
                  route=[[round(float(a), 2), round(float(b), 2), round(k, 2), int(f)] for a, b, k, f in zip(x, y, km, brk)],
                  stops=[dict(n=s["n"], d=s["d"], i=i, x=round(float(x[i]), 2), y=round(float(y[i]), 2)) for s, i in zip(cfg["stops"], idx)],
                  km_total=round(km[-1], 1))
        (OUT / f"{sid}.json").write_text(json.dumps(st, separators=(",", ":")))
        print(f"{sid}: {len(pts)} points, {km[-1]:,.0f} km drawn, {len(base['land']['features'])} land polygons")


if __name__ == "__main__":
    main()
