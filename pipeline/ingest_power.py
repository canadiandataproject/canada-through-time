"""Power: where each place's electricity comes from, what it is made from, and what it costs.

Kept as given: monthly generation by type and province (StatCan 25-10-0015), receipts and deliveries across provincial
and national borders (25-10-0016), power plants and their capacity and energy source (NRCan, North American Cooperation
on Energy Information, 2017), points where power lines cross into the United States (same), and Hydro-Québec's average
residential prices for 1,000 kWh a month in 22 cities (2025 edition).
Computed: whole-year sums 2008-2025; electricity from burning fuel split into coal, natural gas, oil and biomass using
each fuel's share in 25-10-0019 / 25-10-0084; locations in StatCan Lambert (EPSG:3347); the official municipalities
(CGNDB) a visitor can pick, each with its province.
Changes since the 2017 plant list are listed in CHANGES below, each with its public source.

Outputs: web/data/power/index.json (mix, trade, prices, plants, border crossings) and web/data/power/towns.json
"""
import csv
import io
import json
import re
import sys
import zipfile
from collections import defaultdict
from pathlib import Path

import pdfplumber
from pyproj import Transformer

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import ROOT, load_registry, verify_raw  # noqa: E402

LCC = Transformer.from_crs("EPSG:4326", "EPSG:3347", always_xy=True)
OUT = ROOT / "web/data/power"
PT = ["NL", "PE", "NS", "NB", "QC", "ON", "MB", "SK", "AB", "BC", "YT", "NT", "NU"]
GEO = {"Newfoundland and Labrador": "NL", "Prince Edward Island": "PE", "Nova Scotia": "NS", "New Brunswick": "NB", "Quebec": "QC", "Québec": "QC",
       "Ontario": "ON", "Manitoba": "MB", "Saskatchewan": "SK", "Alberta": "AB", "British Columbia": "BC", "Yukon": "YT",
       "Northwest Territories": "NT", "Nunavut": "NU", "Canada": "CA"}
SGC = {"10": "NL", "11": "PE", "12": "NS", "13": "NB", "24": "QC", "35": "ON", "46": "MB", "47": "SK", "48": "AB", "59": "BC", "60": "YT", "61": "NT", "62": "NU"}
Y0, Y1 = 2008, 2025
# fuel key, English, French
FUELS = [("hydro", "Hydro", "Hydroélectricité"), ("nuclear", "Nuclear", "Nucléaire"), ("wind", "Wind", "Éolien"), ("solar", "Solar", "Solaire"),
         ("gas", "Natural gas", "Gaz naturel"), ("coal", "Coal", "Charbon"), ("oil", "Oil and diesel", "Pétrole et diesel"),
         ("bio", "Biomass", "Biomasse"), ("other", "Other", "Autre")]
FK = [f[0] for f in FUELS]
# which fuel-table rows make each burned-fuel group (leaf rows only, so nothing is counted twice)
GROUP = {"coal": ["Total coal", "Petroleum coke"], "gas": ["Natural gas", "Other gaseous fuels", "Coke oven gas"],
         "oil": ["Total petroleum products", "Other liquid fuels"], "bio": ["Wood", "Spent pulping liquor", "Biogas", "Methane"]}
PLANT_FUEL = {"Hydroelectric": "hydro", "Pumped Storage": "hydro", "Nuclear": "nuclear", "Wind": "wind", "Solar": "solar", "Natural Gas": "gas",
              "Coal": "coal", "Petroleum": "oil", "Biomass": "bio", "Tidal": "other", "Other": "other"}
# Changes since the 2017 plant list. flag 1: changed; flag 2: added (location approximate). Each with its public source.
ALBERTA_COAL = "Alberta's last coal unit (Genesee 2) stopped burning coal in June 2024 (Capital Power; CTV News, 2024)"
CHANGES = {
    "Sundance": dict(fuel="gas", mw=401, note="Units 1 to 5 retired; unit 6 converted from coal to natural gas in 2021 (TransAlta, 2021)."),
    "Keephills": dict(fuel="gas", mw=858, note="Units 2 and 3 converted from coal to natural gas in 2021 (395 MW and 463 MW; TransAlta, 2021)."),
    "Sheerness": dict(fuel="gas", note="Units 1 and 2 converted from coal to natural gas in 2021 (TransAlta, 2021). Capacity as listed in 2017."),
    "Genesee": dict(fuel="gas", note="Converted to natural gas; units 1 and 2 repowered (Capital Power, 2024). Capacity as listed in 2017."),
    "Battle River": dict(fuel="gas", note=f"Coal in the 2017 list; now natural gas or closed. {ALBERTA_COAL}. Capacity as listed in 2017."),
    "H R Milner": dict(fuel="gas", note=f"Coal in the 2017 list; now natural gas or closed. {ALBERTA_COAL}. Capacity as listed in 2017."),
}
ADDED = [  # name, province, lat, lon, MW, fuel, owner, note
    ("Site C", "BC", 56.195, -120.912, 1100, "hydro", "BC Hydro", "In full service 2025 (BC Hydro)."),
    ("Muskrat Falls", "NL", 53.246, -60.772, 824, "hydro", "Newfoundland and Labrador Hydro", "In full service 2021 (Newfoundland and Labrador Hydro)."),
    ("Keeyask", "MB", 56.350, -95.202, 695, "hydro", "Manitoba Hydro / Keeyask Hydropower LP", "All seven units in service 2022 (Manitoba Hydro)."),
    ("Romaine-3", "QC", 51.114, -63.400, 395, "hydro", "Hydro-Québec", "In service 2017 (Hydro-Québec)."),
    ("Napanee", "ON", 44.150, -76.857, 900, "gas", "Atura Power", "In service 2020 (Ontario Power Generation)."),
    ("Cascade", "AB", 53.470, -116.450, 900, "gas", "Cascade Power Project", "In service 2023, south of Edson (Kineticor)."),
    ("Travers Solar", "AB", 50.300, -112.750, 465, "solar", "Greengate / Concord Green Energy", "In service 2022, Vulcan County (Greengate)."),
]


def xy(lon, lat):
    x, y = LCC.transform(lon, lat)
    return round(x / 1e3, 1), round(y / 1e3, 1)


def statcan_rows(path):
    with zipfile.ZipFile(path) as z:
        name = next(n for n in z.namelist() if n.endswith(".csv") and "MetaData" not in n)
        yield from csv.DictReader(io.TextIOWrapper(z.open(name), encoding="utf-8-sig"))


def num(r):
    return float(r["VALUE"]) if r["VALUE"] not in ("", None) else None


def build_mix(p15, p19, p84):
    """GWh by fuel, province and year."""
    mon = defaultdict(lambda: defaultdict(float)); cnt = defaultdict(lambda: defaultdict(int)); miss = defaultdict(set)
    for r in statcan_rows(p15):
        if r["Class of electricity producer"] != "Total all classes of electricity producer":
            continue
        y = int(r["REF_DATE"][:4])
        if not Y0 <= y <= Y1:
            continue
        g = GEO[r["GEO"]]; t = r["Type of electricity generation"]; v = num(r)
        if v is None:
            miss[(g, y)].add(t); continue
        mon[(g, y)][t] += v; cnt[(g, y)][t] += 1
    fuel = defaultdict(dict)        # (g, y) -> leaf row -> MWh
    for path, col, cls in ((p19, "Electricity generated from fuels", None), (p84, "Fuel type", "Total all classes of electricity")):
        for r in statcan_rows(path):
            y = int(r["REF_DATE"][:4])
            if path == p19 and y >= 2020 or not Y0 <= y <= Y1:
                continue
            if cls and r["North American Industry Classification System (NAICS)"] != cls:
                continue
            k = r[col].replace(", electricity generated", "")
            if col == "Fuel type" and not r[col].endswith("electricity generated"):
                continue
            v = num(r)
            if v is not None:
                fuel[(GEO[r["GEO"]], y)][k] = v
    mix, notes = {}, {}
    for g in ["CA"] + PT:
        rows = []
        for y in range(Y0, Y1 + 1):
            m = mon[(g, y)]; full = lambda t: cnt[(g, y)].get(t) == 12   # noqa: E731
            tot = m.get("Total all types of electricity generation") if full("Total all types of electricity generation") else None
            if tot is None:
                rows.append(None); continue
            o = dict.fromkeys(FK, 0.0)
            for t, k in (("Hydraulic turbine", "hydro"), ("Nuclear steam turbine", "nuclear"), ("Wind power turbine", "wind"), ("Solar", "solar"), ("Tidal power turbine", "other")):
                if full(t):
                    o[k] += m[t]
            comb = m.get("Total electricity production from combustible fuels") if full("Total electricity production from combustible fuels") else None
            if comb is None:     # some territories: fuel total suppressed; work it out from the published types
                comb = max(0.0, tot - sum(o.values()) - (m.get("Other types of electricity generation", 0) if full("Other types of electricity generation") else 0))
            bio = m.get("Total electricity production from biomass") if full("Total electricity production from biomass") else None
            f = fuel.get((g, y), {})
            grp = {k: sum(f.get(r, 0) for r in rows_) for k, rows_ in GROUP.items()}
            fos = grp["coal"] + grp["gas"] + grp["oil"]
            if bio is None:
                bio = comb * grp["bio"] / (fos + grp["bio"]) if fos + grp["bio"] else 0.0
            bio = min(bio, comb); o["bio"] += bio; fossil = comb - bio
            if fos > 0:
                for k in ("coal", "gas", "oil"):
                    o[k] += fossil * grp[k] / fos
            elif fossil > 0:
                o["other"] += fossil; notes.setdefault(g, []).append(y)
            o["other"] += max(0.0, tot - sum(o.values()))      # 'other' types and anything suppressed
            rows.append([round(o[k] / 1e3, 1) for k in FK])   # GWh
        mix[g] = rows
    return mix, notes


def build_trade(p16):
    want = {"Total generation": "gen", "Receipts from other provinces": "rp", "Deliveries to other provinces": "dp",
            "Purchased receipts from the United States": "ru", "Other receipts from the United States": "ru2", "Deliveries to the United States": "du",
            "Total electricity available for use within specific geographic border": "use"}
    acc = defaultdict(float); n = defaultdict(int)
    for r in statcan_rows(p16):
        y = int(r["REF_DATE"][:4]); k = want.get(r["Electric power, components"])
        if not k or not Y0 <= y <= Y1:
            continue
        v = num(r)
        if v is not None:
            acc[(GEO[r["GEO"]], y, k)] += v; n[(GEO[r["GEO"]], y, k)] += 1
    out = {}
    for g in ["CA"] + PT:
        rows = []
        for y in range(Y0, Y1 + 1):
            val = lambda k: round(acc[(g, y, k)] / 1e3, 1) if n[(g, y, k)] == 12 else None   # noqa: E731
            ru = val("ru"); ru2 = val("ru2")
            rows.append([val("gen"), val("use"), val("rp"), val("dp"), None if ru is None else round(ru + (ru2 or 0), 1), val("du")])
        out[g] = rows
    return out


def build_prices(pdf_path):
    with pdfplumber.open(pdf_path) as pdf:
        txt = "\n".join((p.extract_text() or "") for p in pdf.pages[:8])
    fix = lambda s: re.sub(r"\b([A-Z]) ([A-Z])\b", r"\1\2", s)   # noqa: E731  "N L" -> "NL"
    can = {}
    for m in re.finditer(r"^([A-Z][A-Za-zé’'. ]+), ([A-Z] [A-Z]) ([\d.]+) ([\d.]+) ([\d.]+) ([\d.]+) ([\d.]+)\s*$", txt, re.M):
        can.setdefault(m.group(1).strip(), [fix(m.group(2)), [float(m.group(i)) for i in range(3, 8)]])   # residential table comes first
    us = {}
    for m in re.finditer(r"([A-Z][A-Za-zé’'. ]+?), ([A-Z] [A-Z]): ([\d.]+)", txt[:txt.find("Abbreviations Used") + 600]):
        name, st = m.group(1).strip(), fix(m.group(2))
        if st not in PT and name not in us:
            us[name] = [st, float(m.group(3))]
    assert len(can) == 12 and len(us) == 10, (len(can), len(us))
    # city points (official CGNDB names are not needed here: twelve well-known downtowns)
    pts = {"Montréal": (45.5017, -73.5673), "Calgary": (51.0447, -114.0719), "Charlottetown": (46.2382, -63.1311), "Edmonton": (53.5461, -113.4938),
           "Halifax": (44.6488, -63.5752), "Moncton": (46.0878, -64.7782), "Ottawa": (45.4215, -75.6972), "Regina": (50.4452, -104.6189),
           "St. John’s": (47.5615, -52.7126), "Toronto": (43.6532, -79.3832), "Vancouver": (49.2827, -123.1207), "Winnipeg": (49.8951, -97.1384)}
    cities = [[n, PT.index(p), *xy(pts[n][1], pts[n][0]), v] for n, (p, v) in sorted(can.items(), key=lambda kv: kv[1][1][-1])]
    return dict(years=[2021, 2022, 2023, 2024, 2025], cities=cities, us=sorted([[n, s, v] for n, (s, v) in us.items()], key=lambda r: r[2]))


def build_plants(p15, p28, add=True):
    big = [f["attributes"] for f in json.loads(p15.read_text())["features"]]
    ren = [f["attributes"] for f in json.loads(p28.read_text())["features"]]
    seen = {(a["Facility"].strip(), a["StateProv"]) for a in big}
    rows = []
    for a in big + [a for a in ren if (a["Facility"].strip(), a["StateProv"]) not in seen]:
        p = GEO.get(a["StateProv"]); name = a["Facility"].strip()
        if not p or a["Latitude"] is None:
            continue
        ch = CHANGES.get(name) if p == "AB" else None
        fuel = ch["fuel"] if ch else PLANT_FUEL.get(a["PrimSource"], "other")
        mw = ch.get("mw", a["Total_MW"]) if ch else a["Total_MW"]
        rows.append([*xy(a["Longitude"], a["Latitude"]), name, FK.index(fuel), round(mw, 1), PT.index(p), (a["Owner"] or "").strip(), 1 if ch else 0, ch["note"] if ch else ""])
    for name, p, lat, lon, mw, fuel, owner, note in (ADDED if add else []):
        rows.append([*xy(lon, lat), name, FK.index(fuel), mw, PT.index(p), owner, 2, note])
    rows.sort(key=lambda r: -r[4])
    return rows


def build_border(p1):
    out = []
    for f in json.loads(p1.read_text())["features"]:
        a = f["attributes"]
        if a["Latitude"] is None:
            continue
        out.append([*xy(a["Longitude"], a["Latitude"]), (a["LineName"] or "").strip(), (a["Owner"] or "").strip(), GEO.get(a["FrmState"], a["FrmState"]) if a["FrmCountry"] == "Canada" else GEO.get(a["ToState"], a["ToState"]),
                    a["ToState"] if a["FrmCountry"] == "Canada" else a["FrmState"], str(a["Voltage_kV"] or "")])
    return out


def build_towns(paths):
    """Every official city, town, village, municipality, hamlet and unincorporated area, plus named communities inside
    the 50 tracted cities (such as Sherwood Park). rank 1 city, 2 town, municipality or hamlet, 3 village or area, 4 community."""
    items = [i for p in paths for i in json.loads(p.read_text())["items"]]
    rank = {"CITY": 1, "TOWN": 2, "MUN2": 2, "HAM": 2, "VILG": 3, "UNP": 3}
    keep, seen = [], set()
    for i in sorted(items, key=lambda i: (rank.get(i["concise"]["code"], 9), i["name"])):
        c = i["concise"]["code"]
        if i["status"]["code"] != "official" or c not in rank or i["name"].endswith((" County", " District", " Region")):
            continue
        if c == "UNP" and i["generic"]["code"] not in ("100", "200"):
            continue
        p = SGC.get(str(i.get("province", {}).get("code", "")))
        if not p:
            continue
        k = (i["name"], p)
        if k in seen:
            continue
        seen.add(k)
        keep.append([i["name"], PT.index(p), *xy(i["longitude"], i["latitude"]), 4 if c == "UNP" and i["generic"]["code"] == "200" else rank[c]])
    return keep


def build():
    reg = load_registry()["sources"]
    v = lambda sid: verify_raw(reg[sid]["raw_file"], reg[sid]["sha256"])   # noqa: E731
    mix, unsplit = build_mix(v("statcan_25100015"), v("statcan_25100019"), v("statcan_25100084"))
    out = dict(sources=["statcan_25100015", "statcan_25100016", "statcan_25100019", "statcan_25100084", "nrcan_nacei_power_plants",
                        "nrcan_nacei_renewable_plants", "nrcan_nacei_border_electric", "hydroquebec_prices_2025", "nrcan_cgndb_municipalities",
                        "nrcan_cgndb_hamlets_unincorporated", "nrcan_cgndb_urban_communities"],
               years=list(range(Y0, Y1 + 1)), provinces=PT, fuels=[list(f) for f in FUELS], mix=mix, unsplit=unsplit,
               trade_cols=["generated", "available for use", "from other provinces", "to other provinces", "from the United States", "to the United States"],
               trade=build_trade(v("statcan_25100016")), prices=build_prices(v("hydroquebec_prices_2025")),
               plants=build_plants(v("nrcan_nacei_power_plants"), v("nrcan_nacei_renewable_plants")), border=build_border(v("nrcan_nacei_border_electric")))
    towns = build_towns([v("nrcan_cgndb_municipalities"), v("nrcan_cgndb_hamlets_unincorporated"), v("nrcan_cgndb_urban_communities")])
    return out, towns


def main():
    out, towns = build()
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "index.json").write_text(json.dumps(out, ensure_ascii=False, separators=(",", ":")))
    (OUT / "towns.json").write_text(json.dumps(dict(sources=["nrcan_cgndb_municipalities", "nrcan_cgndb_hamlets_unincorporated", "nrcan_cgndb_urban_communities"], towns=towns), ensure_ascii=False, separators=(",", ":")))
    ca = dict(zip(FK, out["mix"]["CA"][-1])); tot = sum(ca.values())
    print(f"index.json {round((OUT / 'index.json').stat().st_size / 1e3)} KB; towns.json {round((OUT / 'towns.json').stat().st_size / 1e3)} KB, {len(towns)} towns; "
          f"{len(out['plants'])} plants; Canada {Y1}: {round(tot / 1e3)} TWh, " + ", ".join(f"{k} {ca[k] / tot:.1%}" for k in FK))
    if out["unsplit"]:
        print("fuel not split:", out["unsplit"])


if __name__ == "__main__":
    main()
