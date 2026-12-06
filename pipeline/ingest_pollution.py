"""Pollution: what industrial facilities report releasing to the air, from the National Pollutant Release Inventory (ECCC).

Kept as given: each facility's reported release to air of five pollutants, by year, 2002-2025, and the facility's
name, company, city, province and key industrial sector. Computed: units made the same per substance, the air
categories summed per facility and year, the location in StatCan Lambert (EPSG:3347), national and provincial totals,
and sector groups (this project's, from ECCC's key industrial sectors).

Outputs: web/data/pollution/index.json (facilities, totals) and web/data/pollution/<key>.json (one per pollutant)
"""
import csv
import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

from pyproj import Transformer

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import ROOT, load_registry, verify_raw  # noqa: E402

LCC = Transformer.from_crs("EPSG:4326", "EPSG:3347", always_xy=True)
OUT = ROOT / "web/data/pollution"
PT = ["NL", "PE", "NS", "NB", "QC", "ON", "MB", "SK", "AB", "BC", "YT", "NT", "NU"]
Y0 = 2002
# key, substance name in the file (lower case), unit shown, English and French names
SUBS = [("so2", "sulphur dioxide", "t", "Sulphur dioxide", "Dioxyde de soufre"),
        ("nox", "nitrogen oxides (expressed as nitrogen dioxide)", "t", "Nitrogen oxides", "Oxydes d’azote"),
        ("pm25", "pm2.5 - particulate matter <= 2.5 micrometers", "t", "Fine particles (PM2.5)", "Particules fines (PM2,5)"),
        ("hg", "mercury (and its compounds)", "kg", "Mercury", "Mercure"),
        ("pb", "lead (and its compounds)", "kg", "Lead", "Plomb")]
TO = {"t": {"tonnes": 1.0, "kg": 1e-3, "grams": 1e-6}, "kg": {"tonnes": 1e3, "kg": 1.0, "grams": 1e-3}}
# sector groups: (key, English, French, ECCC key industrial sectors)
SECTORS = [("oil", "Oil and gas", "Pétrole et gaz", ["Conventional Oil and Gas extraction", "Oil and Gas Pipelines and Storage", "Non-Conventional Oil Extraction (including Oilsands and Heavy Oil)"]),
           ("power", "Electricity", "Électricité", ["Electricity"]),
           ("metal", "Mining, smelting and metals", "Mines, fonderies et métaux", ["Mining and Quarrying", "Metals (Except Aluminum and Iron and Steel)", "Aluminum", "Iron and Steel"]),
           ("refine", "Refining and chemicals", "Raffinage et chimie", ["Petroleum and Coal Product Refining and Mfg.", "Chemicals", "Plastics and Rubber"]),
           ("pulp", "Pulp, paper and wood", "Pâtes, papier et bois", ["Pulp and Paper", "Wood Products"]),
           ("cement", "Cement, lime and minerals", "Ciment, chaux et minéraux", ["Cement, Lime and Other Non-Metallic Minerals"]),
           ("waste", "Waste and water", "Déchets et eau", ["Waste Treatment and Disposal", "Water and Wastewater Systems"]),
           ("other", "Other industry", "Autres industries", [])]
SEC_OF = {s: i for i, (_, _, _, l) in enumerate(SECTORS) for s in l}


def build():
    reg = load_registry()["sources"]
    rel = verify_raw(reg["eccc_npri_releases_1993_2025"]["raw_file"], reg["eccc_npri_releases_1993_2025"]["sha256"])
    geo = verify_raw(reg["eccc_npri_geolocations"]["raw_file"], reg["eccc_npri_geolocations"]["sha256"])
    fac = {}
    with open(geo, encoding="latin1", newline="") as f:
        r = csv.reader(f); next(r)
        for row in r:
            if not row or not row[11].strip():
                continue
            x, y = LCC.transform(float(row[12]), float(row[11]))
            fac[int(row[1])] = dict(x=round(x / 1e3, 1), y=round(y / 1e3, 1), name=row[3].strip(), co=row[2].strip(), city=row[6].strip().title(),
                                    prov=row[7].strip(), sec=SEC_OF.get(row[18].strip(), len(SECTORS) - 1))
    key_of = {s[1]: s[0] for s in SUBS}; unit = {s[0]: s[2] for s in SUBS}
    val = defaultdict(float)            # (key, year, npri id) -> amount
    prov_of = {}
    with open(rel, encoding="latin1", newline="") as f:
        r = csv.reader(f); next(r)
        for row in r:
            if not row or row[11] != "Releases to Air":
                continue
            k = key_of.get(row[9].strip().lower())
            if not k or int(row[0]) < Y0:
                continue
            q = float(row[15] or 0) * TO[unit[k]][row[16]]
            fid = int(row[1]); val[(k, int(row[0]), fid)] += q; prov_of[fid] = row[7].strip()
    years = list(range(Y0, max(y for _, y, _ in val) + 1))
    used = sorted({fid for _, _, fid in val})
    idx = {fid: i for i, fid in enumerate(used)}
    facilities = [[fac[f]["x"], fac[f]["y"], fac[f]["name"], fac[f]["co"], fac[f]["city"], PT.index(fac[f]["prov"]) if fac[f]["prov"] in PT else -1, fac[f]["sec"], f]
                  if f in fac else [None, None, "", "", "", PT.index(prov_of[f]) if prov_of.get(f) in PT else -1, len(SECTORS) - 1, f] for f in used]
    subs, files = [], {}
    for k, name, u, en, fr in SUBS:
        rows = {y: sorted(([idx[f], round(v, 3)] for (kk, yy, f), v in val.items() if kk == k and yy == y and v > 0), key=lambda p: -p[1]) for y in years}
        tot = [round(sum(v for _, v in rows[y]), 1) for y in years]
        last = rows[years[-1]]
        by_prov = Counter(); by_sec = Counter(); unmapped = 0
        for i, v in last:
            p = facilities[i][5]; by_prov[PT[p] if p >= 0 else "?"] += v; by_sec[SECTORS[facilities[i][6]][0]] += v
            if facilities[i][0] is None: unmapped += v
        subs.append({"key": k, "unit": u, "en": en, "fr": fr, "total": tot, "n": [len(rows[y]) for y in years],
                     "by_prov": {p: round(v, 1) for p, v in by_prov.most_common()}, "by_sector": {s: round(v, 1) for s, v in by_sec.most_common()},
                     "unmapped_last": round(unmapped, 1)})
        files[k] = {"key": k, "years": years, "rows": [rows[y] for y in years]}
    out = {"source_ids": ["eccc_npri_releases_1993_2025", "eccc_npri_geolocations"], "years": years, "provinces": PT,
           "sectors": [[k, en, fr] for k, en, fr, _ in SECTORS], "substances": subs, "facilities": facilities,
           "no_location": sum(1 for f in facilities if f[0] is None)}
    return out, files


def main():
    out, files = build()
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "index.json").write_text(json.dumps(out, ensure_ascii=False, separators=(",", ":")))
    for k, d in files.items():
        (OUT / f"{k}.json").write_text(json.dumps(d, separators=(",", ":")))
    size = sum(p.stat().st_size for p in OUT.glob("*.json"))
    print(f"{len(out['facilities'])} facilities ({out['no_location']} without a location), {size / 1e6:.1f} MB")
    for s in out["substances"]:
        print(s["key"], s["unit"], "2002", s["total"][0], "2025", s["total"][-1], "n", s["n"][0], s["n"][-1], list(s["by_prov"].items())[:3], list(s["by_sector"].items())[:3])


if __name__ == "__main__":
    main()
