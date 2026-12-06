"""Cost of living by city: rent, rent in hours of work, gasoline, and the share of renters in unaffordable housing.

Kept as given: CMHC average two-bedroom rent (34-10-0133, via web/data/gaps/hours.json, which also holds rent in hours
of the province's median wage); gasoline prices (18-10-0001, regular self-serve); the census share of households
spending 30%+ of income on shelter (98-10-0258, 2016 and 2021). Computed: a year's gasoline price as the average of
its twelve months (years with a month missing are left out), the latest month on its own, and city locations
(housing/cities.json, else Natural Earth populated places; a city with neither is listed, not mapped).

Output: web/data/costliving/cities.json
"""
import csv
import io
import json
import sys
import unicodedata
import zipfile
from collections import defaultdict
from pathlib import Path

from pyproj import Transformer

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import ROOT, load_registry, verify_raw  # noqa: E402

LCC = Transformer.from_crs("EPSG:4326", "EPSG:3347", always_xy=True)
OUT = ROOT / "web/data/costliving/cities.json"
PROV = {"N.L.": "NL", "P.E.I.": "PE", "N.S.": "NS", "N.B.": "NB", "Que.": "QC", "Ont.": "ON", "Man.": "MB", "Sask.": "SK", "Alta.": "AB", "B.C.": "BC",
        "Y.T.": "YT", "N.W.T.": "NT", "Nvt.": "NU", "Ont./Que.": "ON"}
FULL = {"Newfoundland and Labrador": "NL", "Prince Edward Island": "PE", "Nova Scotia": "NS", "New Brunswick": "NB", "Quebec": "QC", "Ontario": "ON", "Manitoba": "MB",
        "Saskatchewan": "SK", "Alberta": "AB", "British Columbia": "BC", "Yukon": "YT", "Northwest Territories": "NT", "Ontario/Quebec": "ON"}


def key(s):
    s = unicodedata.normalize("NFKD", s).encode("ascii", "ignore").decode().lower()
    return s.replace(" - ", "-").replace(" ", "")


def table(src_id):
    src = load_registry()["sources"][src_id]
    z = zipfile.ZipFile(verify_raw(src["raw_file"], src["sha256"]))
    name = next(n for n in z.namelist() if n[0].isdigit() and "MetaData" not in n)
    return list(csv.DictReader(io.StringIO(z.read(name).decode("utf-8-sig"))))


def build():
    hours = json.loads((ROOT / "web/data/gaps/hours.json").read_text())
    hc = {c["name"]: c for c in json.loads((ROOT / "web/data/housing/cities.json").read_text())["cities"]}
    cities = {}
    for name, r in hours["rent"].items():
        cities[key(name)] = {"name": name, "prov": r["prov"], "rent": {y: v[0] for y, v in r["y"].items() if v[0] is not None},
                             "renth": {y: v[1] for y, v in r["y"].items() if v[1] is not None}, "xy": hc.get(name, {}).get("xy")}
    # census: share in unaffordable housing, renters and all households
    for row in table("statcan_98100258"):
        g = row["GEO"]
        if "(CMA)" not in g and "(CA)" not in g:
            continue
        if row["Housing indicators (9)"] != "Percent of households in unaffordable housing":
            continue
        name, pv = g.split(" (C")[0], g.rsplit(", ", 1)[1]
        if "(CA)" in g and name not in ("Whitehorse", "Yellowknife", "Charlottetown"):   # the census agglomerations kept: territorial capitals and PEI's capital
            continue
        c = cities.setdefault(key(name), {"name": name.replace(" - ", "-"), "prov": PROV[pv], "xy": None})
        yr = row["Census year (2)"]
        for col, k in (("Tenure (4):Renter[3]", "unaff_rent"), ("Tenure (4):Total - Tenure[1]", "unaff_all")):
            v = row[col].strip()
            if v not in ("", "..", "x", "F"):
                c.setdefault(k, {})[yr] = float(v)
    # gasoline: annual average of twelve months; the latest month on its own
    months, gprov = defaultdict(dict), {}
    for row in table("statcan_18100001"):
        if row["Type of fuel"] != "Regular unleaded gasoline at self service filling stations" or row["VALUE"] in ("", None):
            continue
        g = row["GEO"]
        if g == "Canada":
            continue
        name = g.split(",")[0].replace(" and Summerside", "")
        months[name][row["REF_DATE"]] = float(row["VALUE"]); gprov[name] = FULL[g.rsplit(", ", 1)[1]]
    last_month = max(m for d in months.values() for m in d)
    for name, d in months.items():
        c = cities.setdefault(key(name), {"name": name, "prov": gprov[name], "xy": None})
        yrs = defaultdict(list)
        for m, v in d.items():
            yrs[m[:4]].append(v)
        c["gas"] = {y: round(sum(v) / 12, 1) for y, v in sorted(yrs.items()) if len(v) == 12}
        c["gas_last"] = [last_month, d.get(last_month)]
    # places for cities missing a location: Natural Earth populated places, matched on name and province
    ne = json.loads((ROOT / "data/raw/naturalearth/ne_10m_populated_places_simple.geojson").read_text())["features"]
    nep = {key(f["properties"]["name"]): f["geometry"]["coordinates"] for f in ne if f["properties"].get("adm0name") == "Canada"}
    for c in cities.values():
        if c["xy"] is None:
            ll = nep.get(key(c["name"].split("-")[0]))
            if ll:
                x, y = LCC.transform(*ll); c["xy"] = [round(x / 1e3, 1), round(y / 1e3, 1)]
    out = sorted(cities.values(), key=lambda c: (c["prov"], c["name"]))
    return {"source_ids": ["statcan_34100133", "statcan_14100064", "statcan_18100001", "statcan_98100258"], "gas_last_month": last_month,
            "rent_years": [int(y) for y in sorted({y for c in out for y in c.get("rent", {})})],
            "gas_years": [int(y) for y in sorted({y for c in out for y in c.get("gas", {})})], "cities": out,
            "unplaced": [c["name"] for c in out if not c["xy"]]}


def main():
    d = build()
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(d, ensure_ascii=False, separators=(",", ":")))
    print(f"{len(d['cities'])} cities, unplaced {d['unplaced']}, gas to {d['gas_last_month']}, {OUT.stat().st_size / 1e3:.0f} kB")
    for c in d["cities"]:
        print(c["name"], c["prov"], c.get("rent", {}).get("2025"), c.get("renth", {}).get("2025"), c.get("gas", {}).get("2025"), c.get("unaff_rent"))


if __name__ == "__main__":
    main()
