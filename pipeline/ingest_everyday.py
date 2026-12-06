"""Everyday places: where a chain's locations are, as listed by the chain's own store finder (AllThePlaces snapshot).

Built to take any brand and, later, any country: one registry entry per snapshot, one BRANDS row per brand.
First brand: Tim Hortons in Canada (AllThePlaces run 2026-11-28).

What is computed (nothing else is changed or invented):
  - the province or territory each location falls in, from its coordinates and StatCan's boundaries
    (the store finder's own province field is kept as a check; disagreements are counted and printed);
  - counts per province, and people per location using StatCan's July 1 population estimate (17-10-0009-01);
  - a hexagon grid (25 km across flats) with the number of locations in each cell, for the 3D towers;
  - each location's distance to its nearest neighbour (straight line), for "most isolated";
  - the most locations within 1 km of any one location, for "busiest corner".

Output: web/data/everyday/<brand>.json
"""
import json
import math
import sys
from collections import Counter
from pathlib import Path

import numpy as np
from pyproj import Transformer
from shapely.geometry import Point, shape
from shapely.strtree import STRtree

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import ROOT, load_registry, verify_raw  # noqa: E402

LCC = Transformer.from_crs("EPSG:4326", "EPSG:3347", always_xy=True)
PT = ["NL", "PE", "NS", "NB", "QC", "ON", "MB", "SK", "AB", "BC", "YT", "NT", "NU"]
FULL = {"newfoundland and labrador": "NL", "prince edward island": "PE", "nova scotia": "NS", "new brunswick": "NB", "quebec": "QC", "québec": "QC", "ontario": "ON",
        "manitoba": "MB", "saskatchewan": "SK", "alberta": "AB", "british columbia": "BC", "yukon": "YT", "northwest territories": "NT", "nunavut": "NU", "nl": "NL", "pei": "PE"}
HEX_KM = 25.0   # distance across flats
# Left out after checking against the companies' own totals (2026-12-05): Starbucks (snapshot missed most of Toronto:
# 34 there vs 88 in Calgary) and Canadian Tire (741 distinct addresses vs about 500 stores reported). Add them back
# when a snapshot passes the same check.
BRANDS = {   # keep: only features whose property matches (e.g. McDonald's restaurants, not the McCafé counters listed separately)
    "tim_hortons": {"source": "atp_tim_hortons_20261128", "country": "CA", "name": "Tim Hortons", "wikidata": "Q175106", "group": "coffee"},
    "mcdonalds": {"source": "atp_mcdonalds_20261128", "country": "CA", "name": "McDonald's", "wikidata": "Q38076", "group": "food", "dedupe": True, "keep": ("amenity", "fast_food")},
    "subway": {"source": "atp_subway_20261128", "country": "CA", "name": "Subway", "wikidata": "Q244457", "group": "food", "dedupe": True},
    "dairy_queen": {"source": "atp_dairy_queen_20261128", "country": "CA", "name": "Dairy Queen", "wikidata": "Q1141226", "group": "food", "dedupe": True},
    "mary_browns": {"source": "atp_mary_browns_20261128", "country": "CA", "name": "Mary Brown's", "wikidata": "Q6779125", "group": "food", "dedupe": True},
    "dollarama": {"source": "atp_dollarama_20261128", "country": "CA", "name": "Dollarama", "wikidata": "Q3033947", "group": "shops", "dedupe": True},
    "shoppers": {"source": "atp_shoppers_20261128", "country": "CA", "name": "Shoppers Drug Mart", "wikidata": "Q7501183", "group": "shops", "dedupe": True},
    "walmart": {"source": "atp_walmart_20261128", "country": "CA", "name": "Walmart", "wikidata": "Q483551", "group": "shops", "dedupe": True},
    "costco": {"source": "atp_costco_20261128", "country": "CA", "name": "Costco", "wikidata": "Q715583", "group": "shops", "dedupe": True},
    "home_depot": {"source": "atp_home_depot_20261128", "country": "CA", "name": "The Home Depot", "wikidata": "Q864407", "group": "shops", "dedupe": True},
    "ikea": {"source": "atp_ikea_20261128", "country": "CA", "name": "IKEA", "wikidata": "Q54078", "group": "shops", "dedupe": True, "keep": ("shop", "furniture")},
    "canada_post": {"source": "atp_canada_post_20261128", "country": "CA", "name": "Canada Post", "wikidata": "Q1032001", "group": "services", "dedupe": True},
}


def pop_at(date):
    d = json.loads((ROOT / "web/data/population.json").read_text())
    i = d["dates"].index(date)
    return {g: d["series"][g][i] for g in ["CAN", *PT]}, (d["status"].get("CAN") or [""] * len(d["dates"]))[i]


def hexbin(xy, size):
    """Pointy-side-up hex grid (flat-to-flat = size). Returns {(q, r): [cx, cy, n]} in km."""
    R = size / math.sqrt(3)   # centre to corner
    out = {}
    for x, y in xy:
        q = (math.sqrt(3) / 3 * x - y / 3) / R
        r = (2 / 3 * y) / R
        # cube rounding
        cx, cz = q, r
        cy = -cx - cz
        rx, ry, rz = round(cx), round(cy), round(cz)
        dx, dy, dz = abs(rx - cx), abs(ry - cy), abs(rz - cz)
        if dx > dy and dx > dz:
            rx = -ry - rz
        elif dy > dz:
            ry = -rx - rz
        else:
            rz = -rx - ry
        k = (rx, rz)
        if k not in out:
            hx = R * math.sqrt(3) * (rx + rz / 2)
            hy = R * 1.5 * rz
            out[k] = [round(hx, 2), round(hy, 2), 0]
        out[k][2] += 1
    return out, R


def build(brand):
    cfg = BRANDS[brand]
    src = load_registry()["sources"][cfg["source"]]
    raw = json.loads(verify_raw(src["raw_file"], src["sha256"]).read_text())
    feats = [f for f in raw["features"] if f["properties"].get("addr:country") == cfg["country"] and f.get("geometry")]
    if cfg.get("keep"):
        k, v = cfg["keep"]
        feats = [f for f in feats if f["properties"].get(k) == v]
    seen, spots, rows, dupes = set(), set(), [], 0
    for f in feats:
        ref = f["properties"].get("ref") or f["id"]
        if ref in seen:
            continue
        seen.add(ref)
        lon, lat = f["geometry"]["coordinates"][:2]
        if cfg.get("dedupe"):   # the same point listed twice (two services at one store) counts once
            spot = (round(lon, 4), round(lat, 4))
            if spot in spots:
                dupes += 1
                continue
            spots.add(spot)
        x, y = LCC.transform(lon, lat)
        rows.append({"x": x, "y": y, "state": f["properties"].get("addr:state"), "city": f["properties"].get("addr:city") or "",
                     "dt": f["properties"].get("drive_through") == "yes"})

    prov = json.loads((ROOT / "web/data/provinces.geojson").read_text())["features"]
    polys = [shape(p["geometry"]) for p in prov]
    abbr = [p["properties"]["abbr"] for p in prov]
    tree = STRtree(polys)
    moved, offshore, far = 0, 0, 0
    for r in rows:
        pt = Point(r["x"], r["y"])
        hit = [abbr[i] for i in tree.query(pt, predicate="intersects")]
        if hit:
            r["g"] = hit[0]
        else:   # on the coast, outside the simplified boundary: nearest province within 5 km
            i = tree.nearest(pt)
            if polys[i].distance(pt) <= 5000:
                r["g"] = abbr[i]
                offshore += 1
            else:   # islands left out of the simplified boundary (Laval, the West Island…): the store finder's province stands
                st = FULL.get((r["state"] or "").strip().lower(), (r["state"] or "").strip().upper())
                r["g"] = st if st in PT else abbr[i]
                far += 1
        if r["state"] and r["g"] != r["state"]:
            moved += 1
            pass   # counted in checks.province_disagreements

    xy = np.array([[r["x"] / 1e3, r["y"] / 1e3] for r in rows])
    d2 = ((xy[:, None, :] - xy[None, :, :]) ** 2).sum(-1)
    np.fill_diagonal(d2, np.inf)
    nn = np.sqrt(d2.min(1))
    within1 = (d2 <= 1.0).sum(1) + 1   # itself included

    counts = Counter(r["g"] for r in rows)
    date = "2026-07-01"
    pop, status = pop_at(date)
    per = {g: {"n": counts.get(g, 0), "pop": pop[g], "per": (round(pop[g] / counts[g]) if counts.get(g) else None)} for g in PT}
    n = len(rows)
    canada = {"n": n, "pop": pop["CAN"], "per": round(pop["CAN"] / n)}
    assert sum(v["n"] for v in per.values()) == n

    iso = sorted(range(n), key=lambda i: -nn[i])[:5]
    busy = int(np.argmax(within1))
    hexes, R = hexbin([(r["x"] / 1e3, r["y"] / 1e3) for r in rows], HEX_KM)
    out = {
        "brand": cfg["name"], "brand_wikidata": cfg["wikidata"], "source_id": cfg["source"], "snapshot": src["retrieved_run"],
        "attribution": src["attribution"], "pop_date": date, "pop_status": status, "pop_source": "statcan_17100009",
        "n": n, "canada": canada, "prov": per,
        "pts": [[round(r["x"] / 1e3, 2), round(r["y"] / 1e3, 2), PT.index(r["g"]), 1 if r["dt"] else 0] for r in rows],
        "city": [r["city"] for r in rows],
        "hex": {"across_km": HEX_KM, "radius_km": round(R, 4), "cells": sorted(hexes.values(), key=lambda c: -c[2])},
        "isolated": [{"i": int(i), "km": round(float(nn[i]), 1), "city": rows[i]["city"], "g": rows[i]["g"]} for i in iso],
        "busiest": {"i": busy, "n": int(within1[busy]), "city": rows[busy]["city"], "g": rows[busy]["g"]},
        "nn_median_km": round(float(np.median(nn)), 2),
        "drive_through": sum(r["dt"] for r in rows),
        "checks": {"province_disagreements": moved, "snapped_from_coast": offshore, **({"duplicate_points": dupes} if cfg.get("dedupe") else {})},
        "group": cfg.get("group", ""),
    }
    return out


def main():
    index = {}
    for b in BRANDS:
        d = build(b)
        p = ROOT / f"web/data/everyday/{b}.json"
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(json.dumps(d, ensure_ascii=False, separators=(",", ":")))
        index[b] = {"name": d["brand"], "group": d["group"], "n": d["n"], "per": d["canada"]["per"], "prov": {g: v["n"] for g, v in d["prov"].items()}, "snapshot": d["snapshot"], "file": f"{b}.json"}
        print(f"{p.relative_to(ROOT)}: {d['n']} locations, {len(d['hex']['cells'])} hex cells, Canada {d['canada']['per']:,} people per location; "
              f"busiest {d['busiest']}; most isolated {d['isolated'][0]}; checks {d['checks']}")

    (ROOT / "web/data/everyday/index.json").write_text(json.dumps(index, ensure_ascii=False, separators=(",", ":")))


if __name__ == "__main__":
    main()
