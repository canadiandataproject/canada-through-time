"""Storms: Atlantic tropical cyclones (NOAA HURDAT2) whose centre came within 100 km of Canada's land.

Kept as given: every six-hourly position, status, maximum wind (kt) and pressure (mb). Computed: each position's
distance to Canada's land (StatCan boundaries, EPSG:3347), the closest approach, the strength there, and counts by
year. Tracks are trimmed to the map window (20–75° N, 105–20° W).

Output: web/data/storms/hurdat2.json
"""
import json
import sys
from collections import Counter
from pathlib import Path

from pyproj import Transformer
from shapely.geometry import Point, shape
from shapely.ops import unary_union
from shapely.prepared import prep

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import ROOT, load_registry, verify_raw  # noqa: E402

LCC = Transformer.from_crs("EPSG:4326", "EPSG:3347", always_xy=True)
OUT = ROOT / "web/data/storms/hurdat2.json"
NEAR_KM = 100.0
PT = ["NL", "PE", "NS", "NB", "QC", "ON", "MB", "SK", "AB", "BC", "YT", "NT", "NU"]
STATUS = ["HU", "TS", "TD", "EX", "SS", "SD", "LO", "WV", "DB"]


def parse(text):
    lines, i, out = text.splitlines(), 0, []
    while i < len(lines):
        h = [x.strip() for x in lines[i].split(",")]
        sid, name, n = h[0], h[1], int(h[2])
        pts = []
        for ln in lines[i + 1:i + 1 + n]:
            f = [x.strip() for x in ln.split(",")]
            lat = float(f[4][:-1]) * (1 if f[4][-1] == "N" else -1)
            lon = float(f[5][:-1]) * (-1 if f[5][-1] == "W" else 1)
            pts.append({"d": f[0], "t": f[1], "rec": f[2], "st": f[3], "lat": lat, "lon": lon, "w": int(f[6]), "p": int(f[7])})
        out.append((sid, name, pts))
        i += 1 + n
    return out


def build():
    src = load_registry()["sources"]["noaa_hurdat2_atl_20260923"]
    storms = parse(verify_raw(src["raw_file"], src["sha256"]).read_text())
    pg = json.loads((ROOT / "web/data/provinces.geojson").read_text())["features"]
    provs = {p["properties"]["abbr"]: shape(p["geometry"]).buffer(0) for p in pg}
    canada = unary_union(list(provs.values()))
    near = prep(canada.buffer(NEAR_KM * 1000))
    out, per_year = [], Counter()
    for sid, name, pts in storms:
        hits = []
        for k, p in enumerate(pts):
            x, y = LCC.transform(p["lon"], p["lat"])
            p["x"], p["y"] = x, y
            if 35 <= p["lat"] <= 75 and -110 <= p["lon"] <= -45 and near.contains(Point(x, y)):
                hits.append(k)
        if not hits:
            continue
        dist = {k: canada.distance(Point(pts[k]["x"], pts[k]["y"])) / 1000 for k in hits}
        kc = max(hits, key=lambda k: (pts[k]["w"], -dist[k]))   # the storm at its strongest within 100 km of Canada
        lf = [k for k in hits if pts[k]["rec"] == "L"]            # NOAA's own landfall records (coast crossings) near Canada
        c = pts[kc]
        prov = min(provs, key=lambda g: provs[g].distance(Point(c["x"], c["y"])))
        year = int(pts[0]["d"][:4])
        per_year[year] += 1
        near_pts = [pts[k] for k in hits]
        track = [[round(p["x"] / 1e3, 1), round(p["y"] / 1e3, 1), STATUS.index(p["st"]) if p["st"] in STATUS else 8, p["w"]] for p in pts
                 if 20 <= p["lat"] <= 75 and -105 <= p["lon"] <= -20]
        out.append({
            "id": sid, "name": name.title() if name != "UNNAMED" else "", "year": year,
            "start": pts[0]["d"], "end": pts[-1]["d"],
            "peak_kt": max(p["w"] for p in pts), "peak_st": max(pts, key=lambda p: p["w"])["st"],
            "near": {"date": c["d"], "time": c["t"], "st": c["st"], "kt": c["w"], "mb": c["p"] if c["p"] > 0 else None,
                     "km": round(dist[kc]), "g": prov},
            "landfall": [{"date": pts[k]["d"], "time": pts[k]["t"], "st": pts[k]["st"], "kt": pts[k]["w"], "mb": pts[k]["p"] if pts[k]["p"] > 0 else None,
                          "g": min(provs, key=lambda g: provs[g].distance(Point(pts[k]["x"], pts[k]["y"])))} for k in lf],
            "near_max_kt": max(p["w"] for p in near_pts),
            "near_min_mb": min((p["p"] for p in near_pts if p["p"] > 0), default=None),
            "track": track,
        })
    last = max(int(pts[0]["d"][:4]) for _, _, pts in storms)   # the last season in the file, even if no storm came near
    years = list(range(1851, last + 1))
    zone = canada.buffer(NEAR_KM * 1000).simplify(5000)
    rings = [list(g.exterior.coords) for g in (zone.geoms if hasattr(zone, "geoms") else [zone])]
    return {"source_id": "noaa_hurdat2_atl_20260923", "near_km": NEAR_KM, "years": years, "n_by_year": [per_year[y] for y in years],
            "storms": sorted(out, key=lambda s: s["start"]), "status_codes": STATUS,
            "zone": [[[round(x / 1e3, 1), round(y / 1e3, 1)] for x, y in r] for r in rings if len(r) > 20]}


def main():
    d = build()
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(d, ensure_ascii=False, separators=(",", ":")))
    S = d["storms"]
    hu = [s for s in S if s["near"]["st"] == "HU"]
    low = min((s for s in S if s["near_min_mb"]), key=lambda s: s["near_min_mb"])
    windy = max(S, key=lambda s: s["near_max_kt"])
    print(f"{OUT.name}: {OUT.stat().st_size / 1e6:.1f} MB; {len(S)} storms reached within {NEAR_KM:.0f} km; {len(hu)} as hurricanes at closest approach")
    print("lowest pressure near Canada:", low["name"], low["year"], low["near_min_mb"], "| strongest wind near Canada:", windy["name"], windy["year"], windy["near_max_kt"])
    print("by decade:", {dd: sum(n for y, n in zip(d["years"], d["n_by_year"]) if dd <= y < dd + 10) for dd in range(1950, 2030, 10)})
    print("NOAA landfalls in Canada:", sum(1 for s in S if s["landfall"]), "| hurricane at strongest near Canada since 1950:", sum(1 for s in S if s["near"]["st"] == "HU" and s["year"] >= 1950))
    for nm in ["Hazel", "Juan", "Igor", "Fiona", "Dorian", "Larry", "Teddy", "Melissa", "Erin"]:
        m = [s for s in S if s["name"] == nm]
        for s in m[-1:]:
            print(" ", nm, s["year"], s["near"], s["landfall"])


if __name__ == "__main__":
    main()
