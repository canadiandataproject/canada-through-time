"""How Canada moves: rail (NRCan National Railway Network), main highways and ferry routes (Natural Earth), ports (Natural Earth).

Rail: operational main and connecting track is drawn, simplified to 150 m for the screen. Lengths are measured on the
full-resolution lines in EPSG:3347 (km). Operators, owners and track users (VIA Rail, Rocky Mountaineer…) are the
file's own fields as revised in 2016. Nothing is added or reclassified except grouping operators into CN, CP and
"other railways" for colour.
Roads and ferries: Natural Earth 1:10m, Canada only. Ports: Natural Earth points within 15 km of Canada's land.

Output: web/data/transport/canada.json
"""
import io
import json
import sys
import zipfile
from collections import Counter, defaultdict
from pathlib import Path

import shapefile   # pyshp
from pyproj import Transformer
from shapely.geometry import LineString, MultiLineString, Point, shape
from shapely.ops import linemerge, transform, unary_union

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import ROOT, load_registry, sha256, verify_raw  # noqa: E402

LCC = Transformer.from_crs("EPSG:4326", "EPSG:3347", always_xy=True)
km = lambda x, y, z=None: tuple(v / 1e3 for v in LCC.transform(x, y))
OUT = ROOT / "web/data/transport/canada.json"
SIMPLIFY_KM = 0.15
PAX = {"VIA Rail": "VIA", "Rocky Mountaineer Railtours": "RMR", "GO Transit – Metrolinx": "GO", "Agence métropolitaine de transport": "exo",
       "West Coast Express Ltd.": "WCE", "SkyTrain": "SKY", "British Columbia Rapid Transit Company Ltd": "SKY", "Tshiuetin Rail Transportation Inc": "TSH",
       "National Railroad Passenger Corp. (AmTrak)": "AMTK", "Algoma Central Railway": "ACR", "Orford Express": "TOUR", "Alberni Pacific Railway": "TOUR",
       "Kamloops Heritage Railway": "TOUR", "York-Durham Heritage Railway": "TOUR", "Ontario Northland Railway": "ONR"}
# Natural Earth spells some Canadian port names without accents or with a stray hyphen; the usual Canadian spelling is shown
PORT_NAME = {"Saint-John": "Saint John", "Saint-John's": "St. John's", "Saint-Anthony": "St. Anthony", "Gaspe": "Gaspé", "Sept-Iles": "Sept-Îles",
             "Riviere-du-Loup": "Rivière-du-Loup", "Trois-Rivieres (Three Rivers)": "Trois-Rivières", "Quebec": "Québec City", "Chicoutimi": "Saguenay (Chicoutimi)"}
PAX_OPERATORS = {"VIA Rail", "GO Transit – Metrolinx", "Agence métropolitaine de transport", "British Columbia Rapid Transit Company Ltd", "Ontario Northland Railway"}


def opgroup(mk):
    return "CN" if mk == "CN" else "CP" if mk in ("CPR", "CP") else "other"


def coords(geom):
    return [[round(x, 2), round(y, 2)] for x, y in geom.coords]


def lines_of(g):
    return [g] if isinstance(g, LineString) else list(g.geoms) if hasattr(g, "geoms") else []


def rail():
    reg = load_registry()["sources"]["nrcan_nrwn_2016"]
    man = json.loads(verify_raw(reg["raw_file"], reg["sha256"]).read_text())
    groups = defaultdict(list)          # (op, opname, pax, sub, prov) -> [LineString km]
    km_main = Counter(); km_class = Counter(); km_prov = Counter(); km_pax = Counter(); paxusers = Counter(); n = 0
    for f in man["files"]:
        p = ROOT / f["file"]
        if sha256(p) != f["sha256"]:
            raise RuntimeError(f"{p}: SHA-256 differs from the manifest")
        z = zipfile.ZipFile(p)
        stem = next(x[:-4] for x in z.namelist() if x.upper().endswith("_TRACK.SHP"))
        r = shapefile.Reader(shp=io.BytesIO(z.read(stem + ".shp")), shx=io.BytesIO(z.read(stem + ".shx")), dbf=io.BytesIO(z.read(stem + ".dbf")), encoding="cp1252")
        fields = [x[0] for x in r.fields[1:]]
        for sr in r.iterShapeRecords():
            a = dict(zip(fields, sr.record))
            if a["STATUS"] != "Operational":
                continue
            g = transform(km, shape(sr.shape.__geo_interface__))
            L = g.length
            km_class[a["TRACKCLASS"]] += L
            n += 1
            if a["TRACKCLASS"] not in ("Main", "Connecting"):
                continue
            prov = a["ADMINAREAC"]
            op = opgroup(a["OPERATORMK"])
            users = [a[k] for k in ("TRKUSR1ENA", "TRKUSR2ENA", "TRKUSR3ENA", "TRKUSR4ENA") if a[k] not in ("None", "Unknown", a["OPERATOENA"])]
            pax = sorted({PAX[u] for u in users if u in PAX} | ({PAX[a["OPERATOENA"]]} if a["OPERATOENA"] in PAX_OPERATORS else set()))
            if a["TRACKCLASS"] == "Main":
                km_main[op if op != "other" else a["OPERATOENA"]] += L
                km_prov[prov, op] += L
                if pax:
                    km_pax["any"] += L
                    for u in pax:
                        km_pax[u] += L
            for u in pax:
                paxusers[u] += 1
            sub = a["SUBDI1NAME"] if a["SUBDI1NAME"] not in ("None", "Unknown") else ""
            groups[(op, a["OPERATOENA"], ",".join(pax), sub, prov)].append(g)
    out = []
    for (op, opname, pax, sub, prov), gs in groups.items():
        merged = linemerge(unary_union(gs)) if len(gs) > 1 else gs[0]
        for ln in lines_of(merged):
            s = ln.simplify(SIMPLIFY_KM, preserve_topology=False)
            if s.length < 0.2:
                continue
            out.append({"op": op, "n": opname, "px": pax, "s": sub, "g": prov, "p": coords(s)})
    stats = {"segments_operational": n,
             "km_by_class": {k: round(v) for k, v in km_class.most_common()},
             "km_main_by_operator": {k: round(v) for k, v in km_main.most_common()},
             "km_main_by_province": {f"{g}|{o}": round(v) for (g, o), v in sorted(km_prov.items())},
             "km_main_with_passenger_service": {k: round(v) for k, v in km_pax.most_common()}}
    return out, stats


def roads(provs):
    reg = load_registry()["sources"]["naturalearth_roads_10m"]
    F = json.loads(verify_raw(reg["raw_file"], reg["sha256"]).read_text())["features"]
    rd, fy = [], []
    for f in F:
        p = f["properties"]
        if p.get("sov_a3") != "CAN":
            continue
        g = transform(km, shape(f["geometry"]))
        for ln in lines_of(g):
            s = ln.simplify(0.3, preserve_topology=False)
            item = {"t": p["type"], "num": p.get("name") if p.get("name") not in (None, "None") else "", "x": int(p.get("expressway") or 0), "p": coords(s)}
            (fy if p["featurecla"] == "Ferry" or p["type"] == "Ferry Route" else rd).append(item)
    return rd, fy


def ports(provs):
    reg = load_registry()["sources"]["naturalearth_ports_10m"]
    F = json.loads(verify_raw(reg["raw_file"], reg["sha256"]).read_text())["features"]
    land = unary_union([g.buffer(15) for g in provs.values()])
    cc = json.loads((ROOT / "web/data/context_countries.geojson").read_text())["features"]
    usa = unary_union([transform(lambda x, y, z=None: (x / 1e3, y / 1e3), shape(f["geometry"])).buffer(0) for f in cc if f["properties"]["NAME"] == "United States of America"])
    out = []
    for f in F:
        x, y = km(*f["geometry"]["coordinates"][:2])
        pt = Point(x, y)
        # near Canada's land, and nearer Canada than the United States (Detroit and Buffalo sit across a river)
        if land.contains(pt) and min(g.distance(pt) for g in provs.values()) < usa.distance(pt):
            out.append({"name": PORT_NAME.get(f["properties"]["name"], f["properties"]["name"]), "xy": [round(x, 2), round(y, 2)], "rank": f["properties"].get("natlscale") or 0})
    out.sort(key=lambda d: -d["rank"])
    return out


def main():
    pg = json.loads((ROOT / "web/data/provinces.geojson").read_text())["features"]
    provs = {p["properties"]["abbr"]: transform(lambda x, y, z=None: (x / 1e3, y / 1e3), shape(p["geometry"])) for p in pg}
    r, st = rail()
    rd, fy = roads(provs)
    po = ports(provs)
    d = {"sources": ["nrcan_nrwn_2016", "naturalearth_roads_10m", "naturalearth_ports_10m"], "rail": r, "roads": rd, "ferries": fy, "ports": po, "stats": st,
         "roads_km": {t: round(sum(LineString(x["p"]).length for x in rd if x["t"] == t)) for t in sorted({x["t"] for x in rd})},
         "ferries_n": len(fy), "ports_n": len(po)}
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(d, ensure_ascii=False, separators=(",", ":")))
    print(f"{OUT.name}: {OUT.stat().st_size / 1e6:.1f} MB; rail lines {len(r)}, roads {len(rd)}, ferries {len(fy)}, ports {len(po)}")
    print(json.dumps(st, indent=1)[:1600])


if __name__ == "__main__":
    main()
