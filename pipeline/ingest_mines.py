"""Mines: NRCan map 900A (producing mines and metal works, 2018-2025 editions) and the National Inventory of
Orphaned and Abandoned Mines (2024).

Kept as given: each point, its name, owner, facility and product as the edition writes them; each abandoned site's
feature class (A-D, O) and whether it is a compiler's estimate (*). Computed: the province from the point and StatCan
boundaries; one of four mine groups every edition supports (metal, non-metal, coal, oil sands); counts.

Outputs: web/data/mines/mines.json (producing) and web/data/mines/oam.json (abandoned)
"""
import csv
import io
import json
import sys
import zipfile
from collections import Counter, defaultdict
from pathlib import Path

import shapefile
from pyproj import Transformer
from shapely.geometry import Point, shape
from shapely.strtree import STRtree

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import ROOT, load_registry, verify_raw, sha256  # noqa: E402

LCC = Transformer.from_crs("EPSG:4326", "EPSG:3347", always_xy=True)
OUT = ROOT / "web/data/mines/mines.json"
OUT_OAM = ROOT / "web/data/mines/oam.json"
PT = ["NL", "PE", "NS", "NB", "QC", "ON", "MB", "SK", "AB", "BC", "YT", "NT", "NU"]
GROUPS = ["metal", "nonmetal", "coal", "oilsands"]
CLASSES = ["A", "B", "C", "D", "O"]
# product groups as the 2021+ editions name them; the two spellings of "base and precious" are one group
KIND_FR = {"Precious metals": "Métaux précieux", "Base metals": "Métaux communs", "Base metals and precious metals": "Métaux communs et précieux",
           "Iron ore": "Minerai de fer", "Uranium": "Uranium", "Other metals": "Autres métaux", "Industrial minerals": "Minéraux industriels",
           "Diamonds": "Diamants", "Coal": "Charbon", "Oil": "Pétrole (sables bitumineux)"}


class Prov:
    def __init__(self):
        feats = json.loads((ROOT / "web/data/provinces.geojson").read_text())["features"]
        self.polys = [shape(f["geometry"]) for f in feats]
        self.abbr = [f["properties"]["abbr"] for f in feats]
        self.tree = STRtree(self.polys)

    def __call__(self, x, y):
        pt = Point(x, y)
        hit = [self.abbr[i] for i in self.tree.query(pt, predicate="intersects")]
        return hit[0] if hit else self.abbr[self.tree.nearest(pt)]


def recs(z, suffix):
    name = next(n for n in z.namelist() if n.endswith(suffix + ".shp"))
    base = name[:-4]
    cpg = base + ".cpg"
    enc = z.read(cpg).decode().strip().lower().replace("utf-8", "utf8") if cpg in z.namelist() else "latin1"
    r = shapefile.Reader(shp=io.BytesIO(z.read(base + ".shp")), shx=io.BytesIO(z.read(base + ".shx")), dbf=io.BytesIO(z.read(base + ".dbf")),
                         encoding="utf-8" if enc.startswith("utf") else "latin1")
    return [rec.as_dict() for rec in r.records()]


def g(r, *keys):
    for k in keys:
        v = r.get(k)
        if v not in (None, ""):
            return str(v).strip()
    return ""


def kind_of(r):
    k = g(r, "PRODUCT_E", "COM_GROU_E")
    return "Base metals and precious metals" if k == "Precious metals and Base metals" else k


def group_of(r):
    if "TYPE_" in r:                                     # 2018-2020
        return {"Metal mines and mills": 0, "Non-metal": 1, "Coal": 2, "Oil Sands": 3}[r["TYPE_"]]
    if "COM_GROU_E" in r:                                # 2021-2023
        k = kind_of(r)
        return 1 if k in ("Industrial minerals", "Diamonds") else 2 if k == "Coal" else 3 if k == "Oil" else 0
    return {"Metal mines": 0, "Nonmetal mines": 1, "Coal mines": 2, "Oil sands mine": 3}[r["OPERATIO_E"]]   # 2024-2025


def build_mines():
    src = load_registry()["sources"]["nrcan_900a_2018_2025"]
    man = json.loads(verify_raw(src["raw_file"], src["sha256"]).read_text())
    prov = Prov()
    eds = []
    for f in man["files"]:
        p = ROOT / f["file"]
        if sha256(p) != f["sha256"]:
            raise RuntimeError(f"{p.name}: SHA-256 differs from the manifest")
        year = int(p.name.split("_")[2])
        z = zipfile.ZipFile(p)
        mines, works = [], []
        for r in recs(z, "ProducingMines"):
            x, y = LCC.transform(float(r["LONGITUDE"]), float(r["LATITUDE"]))
            new_schema = "NAME_E" in r
            name = g(r, "NAME_E") if new_schema else g(r, "OPERATIO_E", "OPERATION_")
            prod_e = g(r, "PRD_DESC_E", "COM_DESC_E", "COMMODITY_")
            prod_f = g(r, "PRD_DESC_F", "COM_DESC_F", "COMMODITY1")
            fac_e = g(r, "FACILITY_E") if new_schema else g(r, "FAC_DESC_E")
            fac_f = g(r, "FACILITY_F") if new_schema else g(r, "FAC_DESC_F")
            mines.append([round(x / 1e3, 1), round(y / 1e3, 1), group_of(r), name, g(r, "OWNER_E"), prod_e, prod_f, fac_e, fac_f,
                          PT.index(prov(x, y)), kind_of(r)])
        if p == ROOT / man["files"][-1]["file"]:          # metal works: latest edition only (older editions use other fields)
            for r in recs(z, "MetalWorks"):
                x, y = LCC.transform(float(r["LONGITUDE"]), float(r["LATITUDE"]))
                works.append([round(x / 1e3, 1), round(y / 1e3, 1), g(r, "NAME_E"), g(r, "OWNER_E"), g(r, "FAC_TYPE_E"), g(r, "FAC_TYPE_F"),
                              g(r, "PRODUCT_E"), g(r, "PRODUCT_F"), PT.index(prov(x, y)), g(r, "OPERATIO_E"), g(r, "OPERATIO_F")])
        mines.sort(key=lambda m: (m[2], m[9], m[3]))
        eds.append({"year": year, "edition": p.name.split("_")[1], "mines": mines, **({"works": works} if works else {}),
                    "by_group": [sum(m[2] == k for m in mines) for k in range(4)],
                    "by_prov": {pt: sum(PT[m[9]] == pt for m in mines) for pt in PT}})
    eds.sort(key=lambda e: e["year"])
    # sites on the latest edition with no match on the first edition: "not on the 2018 map", and the reverse
    first, last = eds[0]["mines"], eds[-1]["mines"]
    key = lambda m: m[3].lower().split("(")[0].strip()  # noqa: E731
    def near(m, pool, km=3.0):   # the same site: within 3 km, or the same name in the same province (points get moved)
        return any((m[0] - q[0]) ** 2 + (m[1] - q[1]) ** 2 <= km * km or (m[9] == q[9] and key(m) and key(q) and (key(m).startswith(key(q)) or key(q).startswith(key(m))))
                   for q in pool)
    newer = [i for i, m in enumerate(last) if not near(m, first)]
    gone = [i for i, m in enumerate(first) if not near(m, last)]
    kinds = Counter(m[10] for m in last if m[10])
    return {"source_id": "nrcan_900a_2018_2025", "groups": GROUPS, "provinces": PT, "years": [e["year"] for e in eds], "editions": eds,
            "kind_fr": KIND_FR, "latest_kinds": dict(kinds.most_common()),
            "change": {"from": eds[0]["year"], "to": eds[-1]["year"], "new_on_map": newer, "off_map": gone, "radius_km": 3}}


def build_oam():
    src = load_registry()["sources"]["nrcan_oam_2024"]
    p = verify_raw(src["raw_file"], src["sha256"])
    rows = list(csv.DictReader(io.StringIO(p.read_text(encoding="utf-8-sig"))))
    prov = Prov()
    sites = []
    by_jur, by_class, est = defaultdict(Counter), Counter(), Counter()
    for r in rows:
        x, y = LCC.transform(float(r["Long_DD"]), float(r["Lat_DD"]))
        fc = r["Feature_Class"].strip()
        c = CLASSES.index(fc.rstrip("*")) if fc.rstrip("*") in CLASSES else 4
        e = 1 if fc.endswith("*") else 0
        nul = lambda v: "" if v.strip() in ("", "NULL") else v.strip()  # noqa: E731
        jur = r["Jurisdiction"].strip()
        sites.append([round(x / 1e3, 1), round(y / 1e3, 1), c, e, nul(r["Name"]), PT.index(jur) if jur in PT else PT.index(prov(x, y)),
                      nul(r["Status"]), nul(r["Commodity_Code"]), nul(r["Mine_Type"]), int(r["Last_Updated"]) if r["Last_Updated"].strip().isdigit() else 0])
        by_jur[jur][CLASSES[c]] += 1
        by_class[CLASSES[c]] += 1
        est[CLASSES[c]] += e
    sites.sort(key=lambda s: (-s[2], s[5]))   # draw O and D first, A last (on top)
    return {"source_id": "nrcan_oam_2024", "classes": CLASSES, "provinces": PT, "sites": sites,
            "by_jur": {j: dict(by_jur[j]) for j in sorted(by_jur, key=lambda j: -sum(by_jur[j].values()))},
            "by_class": {k: by_class[k] for k in CLASSES}, "estimated": {k: est[k] for k in CLASSES},
            "reporting": sorted(by_jur), "not_reporting": [j for j in PT if j not in by_jur],
            "updated": {str(k): v for k, v in sorted(Counter(s[9] for s in sites).items())}, "total": len(sites)}


def build():
    return build_mines(), build_oam()


def main():
    m, o = build()
    OUT.parent.mkdir(parents=True, exist_ok=True)
    for path, d in ((OUT, m), (OUT_OAM, o)):
        path.write_text(json.dumps(d, ensure_ascii=False, separators=(",", ":")))
        print(f"{path.name}: {path.stat().st_size / 1e3:.0f} kB")
    print([(e["year"], len(e["mines"]), e["by_group"], len(e.get("works", []))) for e in m["editions"]])
    print("new on map", len(m["change"]["new_on_map"]), "off map", len(m["change"]["off_map"]), m["latest_kinds"])
    print(o["total"], o["by_class"], o["estimated"], o["by_jur"], o["not_reporting"])


if __name__ == "__main__":
    main()
