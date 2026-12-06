"""Wildfires: the Canadian National Fire Database (agency fire points).

Kept as given: each fire's point, year, start month and day, final size (ha) and cause. Computed: the province from
the point and StatCan boundaries; yearly totals of area and fires (every size, prescribed burns out); the share of
area by cause; the fires of 200 ha or more from 1959 on, for the map.

Output: web/data/fires/nfdb.json
"""
import csv
import io
import json
import sys
import zipfile
from collections import Counter, defaultdict
from pathlib import Path

from pyproj import Transformer
from shapely import transform as _t  # noqa: F401  (shapely 2)
from shapely.geometry import Point, shape
from shapely.strtree import STRtree

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import ROOT, load_registry, verify_raw  # noqa: E402

LCC = Transformer.from_crs("EPSG:4326", "EPSG:3347", always_xy=True)
OUT = ROOT / "web/data/fires/nfdb.json"
PT = ["NL", "PE", "NS", "NB", "QC", "ON", "MB", "SK", "AB", "BC", "YT", "NT", "NU"]
CAUSE = {"N": 0, "H": 1, "U": 2}   # lightning (natural), human, unknown
FIRST_MAP_YEAR, BIG_HA = 1959, 200.0


def num(v):
    try:
        return float(v)
    except (TypeError, ValueError):
        return None


def build():
    src = load_registry()["sources"]["cwfis_nfdb_point_20260811"]
    z = zipfile.ZipFile(verify_raw(src["raw_file"], src["sha256"]))
    name = next(n for n in z.namelist() if n.lower().endswith(".txt") and n.startswith("NFDB_point_"))
    rows = list(csv.DictReader(io.TextIOWrapper(z.open(name), encoding="utf-8-sig")))
    prov = json.loads((ROOT / "web/data/provinces.geojson").read_text())["features"]
    polys = [shape(p["geometry"]) for p in prov]
    abbr = [p["properties"]["abbr"] for p in prov]
    tree = STRtree(polys)

    year_ha, year_n, year_cause, year_ncause = Counter(), Counter(), defaultdict(Counter), defaultdict(Counter)
    prov_year = defaultdict(Counter)
    fires, names = [], []
    skipped_pb = skipped_xy = 0
    for r in rows:
        if r["PRESCRIBED"].strip() in ("PB", "1"):
            skipped_pb += 1
            continue
        y = int(r["YEAR"]) if r["YEAR"].lstrip("-").isdigit() else None
        if not y or y < 1900:
            continue
        ha = num(r["SIZE_HA"]) or 0.0
        cause = CAUSE.get(r["CAUSE"].strip(), 2)
        year_ha[y] += ha
        year_n[y] += 1
        year_cause[y][cause] += ha
        year_ncause[y][cause] += 1
        lat, lon = num(r["LATITUDE"]), num(r["LONGITUDE"])
        if lat is None or lon is None or not (41 < lat < 84 and -142 < lon < -52):
            skipped_xy += 1
            g = r["SRC_AGENCY"] if r["SRC_AGENCY"] in PT else None
            if g:
                prov_year[g][y] += ha
            continue
        x, yy = LCC.transform(lon, lat)
        pt = Point(x, yy)
        hit = [abbr[i] for i in tree.query(pt, predicate="intersects")]
        if hit:
            g = hit[0]
        else:
            i = tree.nearest(pt)
            g = abbr[i] if polys[i].distance(pt) < 50000 else (r["SRC_AGENCY"] if r["SRC_AGENCY"] in PT else abbr[i])
        prov_year[g][y] += ha
        if y >= FIRST_MAP_YEAR and ha >= BIG_HA:
            nm = r["FIRENAME"].strip()
            fires.append([round(x / 1e3, 1), round(yy / 1e3, 1), y, int(num(r["MONTH"]) or 0), int(num(r["DAY"]) or 0), round(ha), cause, PT.index(g), nm])
    fires.sort(key=lambda f: (f[2], -f[5]))
    years = list(range(FIRST_MAP_YEAR, max(year_ha) + 1))
    out = {
        "source_id": "cwfis_nfdb_point_20260811", "first_year": years[0], "last_year": years[-1], "big_ha": BIG_HA,
        "years": years,
        "area_ha": [round(year_ha[y]) for y in years],
        "fires_n": [year_n[y] for y in years],
        "area_by_cause": [[round(year_cause[y][c]) for c in (0, 1, 2)] for y in years],
        "n_by_cause": [[year_ncause[y][c] for c in (0, 1, 2)] for y in years],
        "prov_area_ha": {g: [round(prov_year[g][y]) for y in years] for g in PT},
        "fires": fires,
        "checks": {"records": len(rows), "prescribed_left_out": skipped_pb, "off_map_bad_coordinates": skipped_xy, "mapped_large_fires": len(fires)},
    }
    return out


def main():
    d = build()
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(d, ensure_ascii=False, separators=(",", ":")))
    top = sorted(zip(d["years"], d["area_ha"]), key=lambda t: -t[1])[:5]
    print(f"{OUT.name}: {OUT.stat().st_size / 1e6:.1f} MB; {d['checks']}; top years {[(y, round(a / 1e6, 2)) for y, a in top]}")


if __name__ == "__main__":
    main()
