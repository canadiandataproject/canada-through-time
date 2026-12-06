"""Drought: the Canadian Drought Monitor (AAFC), monthly areas of drought since November 2002.

Kept as given: each month's drought areas for D0 (abnormally dry) to D4 (exceptional drought). The categories are
nested: every D2 area is also inside D1 and D0, so "D1" below means "D1 or worse". Computed: the area of each
category in Canada and in each province and territory (polygons moved from each layer's own projection to StatCan Lambert,
EPSG:3347, and cut by the StatCan boundaries); a simplified outline of each month for the map.

The monitor covers "Canada except for Nunavut and the Arctic Archipelago" (AAFC data product specification). Shares
are of that area: the provinces, Yukon and the mainland of the Northwest Territories (its largest polygon; its Arctic
islands are left out), which is also how AAFC's own monthly percentages come out.

Outputs: web/data/drought/cdm.json (areas) and web/data/drought/m/YYYY-MM.json (one map per month)
"""
import io
import json
import sys
import zipfile
from multiprocessing import Pool
from pathlib import Path

import shapefile
import shapely
import numpy as np
from pyproj import CRS, Transformer
from shapely.geometry import shape, mapping
from shapely.ops import unary_union
from shapely.strtree import STRtree

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import ROOT, load_registry, verify_raw, sha256  # noqa: E402

MERC = Transformer.from_crs("EPSG:3857", "EPSG:3347", always_xy=True)
_TR = {}


def to_lcc(wkt):
    """Each layer's own projection, from its .prj (most months are Web Mercator; some 2015-2016 months are an Albers)."""
    if wkt not in _TR:
        _TR[wkt] = Transformer.from_crs(CRS.from_wkt(wkt), "EPSG:3347", always_xy=True)
    return _TR[wkt]
OUT = ROOT / "web/data/drought/cdm.json"
OUT_M = ROOT / "web/data/drought/m"
PT = ["NL", "PE", "NS", "NB", "QC", "ON", "MB", "SK", "AB", "BC", "YT", "NT"]   # Nunavut is not assessed
AREA_TOL, MAP_TOL = 500.0, 4000.0      # metres: simplify before measuring (0.5 km), and for the map (4 km)
_PROV = None


def provinces():
    global _PROV
    if _PROV is None:
        feats = json.loads((ROOT / "web/data/provinces.geojson").read_text())["features"]
        polys, abbr = [], []
        for f in feats:
            a, g = f["properties"]["abbr"], shapely.make_valid(shape(f["geometry"]))
            if a == "NU":
                continue
            if a == "NT":   # mainland only: the Arctic Archipelago is outside the monitor
                g = max(getattr(g, "geoms", [g]), key=lambda q: q.area)
            polys.append(g); abbr.append(a)
        _PROV = (polys, abbr, unary_union(polys), STRtree(polys))
    return _PROV


def read_month(zpath):
    """Return {k: geometry in EPSG:3347} for the categories present in one monthly zip."""
    z = zipfile.ZipFile(zpath)
    out = {}
    for k in range(5):
        base = next((n[:-4] for n in z.namelist() if n.upper().endswith(f"_D{k}_LR.SHP")), None)
        if not base:
            continue
        r = shapefile.Reader(shp=io.BytesIO(z.read(base + ".shp")), shx=io.BytesIO(z.read(base + ".shx")), dbf=io.BytesIO(z.read(base + ".dbf")))
        geoms = [shapely.make_valid(shape(s.__geo_interface__)) for s in r.shapes() if s.points]
        if not geoms:
            continue
        g = shapely.make_valid(unary_union(geoms))
        tr = to_lcc(z.read(base + ".prj").decode("latin1")) if base + ".prj" in z.namelist() else MERC
        g = shapely.transform(g, lambda xy: np.column_stack(tr.transform(xy[:, 0], xy[:, 1])))
        out[k] = shapely.make_valid(g)
    return out


def one(item):
    ym, zpath = item
    polys, abbr, canada, tree = provinces()
    cats = read_month(zpath)
    areas, prov = [], {p: [0] * 5 for p in PT}
    shapes = {}
    for k in range(5):
        g = cats.get(k)
        if g is None or g.is_empty:
            areas.append(0)
            continue
        g = shapely.make_valid(g.simplify(AREA_TOL)).intersection(canada)
        areas.append(round(g.area / 1e6))
        for i in tree.query(g, predicate="intersects"):
            prov[abbr[i]][k] = round(g.intersection(polys[i]).area / 1e6)
        m = shapely.make_valid(g.simplify(MAP_TOL))
        polys_k = [p for p in getattr(m, "geoms", [m]) if p.geom_type == "Polygon" and p.area > 4e7]   # drop slivers under 40 km²
        if polys_k:
            gj = mapping(shapely.MultiPolygon(polys_k))
            shapes[k] = [[[[round(x / 1e3, 1), round(y / 1e3, 1)] for x, y in ring] for ring in poly] for poly in gj["coordinates"]]
    return ym, areas, prov, shapes


def months():
    src = load_registry()["sources"]["aafc_cdm_areas_200211_202610"]
    man = json.loads(verify_raw(src["raw_file"], src["sha256"]).read_text())
    items = []
    for f in man["files"]:
        p = ROOT / f["file"]
        if sha256(p) != f["sha256"]:
            raise RuntimeError(f"{p.name}: SHA-256 differs from the manifest")
        yymm = p.name.split("_")[1]
        items.append((f"20{yymm[:2]}-{yymm[2:]}", p))
    return sorted(items)


def build(write_maps=False):
    items = months()
    with Pool() as pool:
        res = pool.map(one, items, chunksize=2)
    polys, abbr, canada, _ = provinces()
    ms = [r[0] for r in res]
    y0, m0 = map(int, ms[0].split("-")); y1, m1 = map(int, ms[-1].split("-"))
    expect = [f"{y}-{m:02d}" for y in range(y0, y1 + 1) for m in range(1, 13) if (y, m) >= (y0, m0) and (y, m) <= (y1, m1)]
    out = {"source_id": "aafc_cdm_areas_200211_202610", "months": ms, "missing_months": [m for m in expect if m not in ms],
           "assessed_km2": round(canada.area / 1e6), "prov_km2": {abbr[i]: round(p.area / 1e6) for i, p in enumerate(polys)},
           "areas": [r[1] for r in res], "prov": {p: [r[2][p] for r in res] for p in PT}}
    if write_maps:
        OUT_M.mkdir(parents=True, exist_ok=True)
        for ym, _, _, shapes in res:
            (OUT_M / f"{ym}.json").write_text(json.dumps({"m": ym, "d": {str(k): v for k, v in shapes.items()}}, separators=(",", ":")))
    return out


def main():
    d = build(write_maps=True)
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(d, separators=(",", ":")))
    top = sorted(zip(d["months"], d["areas"]), key=lambda t: -t[1][1])[:6]
    size = sum(p.stat().st_size for p in OUT_M.glob("*.json"))
    print(f"{OUT.name}: {OUT.stat().st_size / 1e3:.0f} kB, {len(d['months'])} months, missing {d['missing_months']}; maps {size / 1e6:.1f} MB")
    print("largest D1+ months", [(m, a[1]) for m, a in top])


if __name__ == "__main__":
    main()
