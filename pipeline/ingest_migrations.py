"""Animals on the move, more stories (2026-12-04): published GPS/Argos/geolocator tracking studies -> one JSON per story for the
explorer (web/data/wildlife/<id>.json) plus an index (web/data/wildlife/stories.json).

Per story: one position per animal per day (median of that day's accepted fixes; see migrations_daily.py), inside a chosen
window, on the story's own equal-area projection (Lambert azimuthal centred on the story; Equal Earth for ocean-spanning ones),
rounded to the story's grid (`round_km`, coarser for at-risk species) so maps never pin an animal more precisely than that.
Each story carries its own land basemap (Natural Earth 10 m states/provinces + 50 m lakes), clipped and projected the same way.
Every raw file is verified against registry/sources.yaml (sha256) before use.

  python3 pipeline/ingest_migrations.py
"""
from __future__ import annotations
import json, sys, datetime as dt
from pathlib import Path
import numpy as np, pandas as pd
from pyproj import Transformer
from shapely.geometry import shape, mapping, box
from shapely.ops import transform as stransform

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import ROOT, load_registry, verify_raw  # noqa: E402
import migrations_daily as MD  # noqa: E402

OUT = ROOT / "web/data/wildlife"
NE = ROOT / "data/raw/naturalearth"

# id: source_id, window start, days, round_km, projection ("laea" or "eqearth"), lon_0 for eqearth, max animals, texts
STORIES = {
    "elk_banff": dict(src="movebank_elk_yahatinda", start="2016-03-01", days=365, round_km=1, proj="laea", n=46,
                      en=("Banff elk", "Elk of the Ya Ha Tinda herd, Banff National Park, Alberta"), fr=("Wapitis de Banff", "Wapitis du troupeau de Ya Ha Tinda, parc national Banff (Alberta)"),
                      latin="Cervus elaphus", region="canada"),
    "caribou_bc": dict(src="movebank_caribou_southpeace", start="2008-04-01", days=365, round_km=2, proj="laea", n=62,
                       en=("Mountain caribou", "South Peace northern mountain caribou, British Columbia"), fr=("Caribous des montagnes", "Caribous des montagnes du nord, région de South Peace (C.-B.)"),
                       latin="Rangifer tarandus caribou", region="canada", at_risk=True),
    "wolves_abbc": dict(src="movebank_wolves_abbc", start="2003-12-01", days=365, round_km=2, proj="laea", n=20,
                        en=("Rocky Mountain wolves", "Wolf packs of the Alberta–BC Rockies"), fr=("Loups des Rocheuses", "Meutes de loups des Rocheuses de l’Alberta et de la C.-B."),
                        latin="Canis lupus", region="canada"),
    "golden_eagle": dict(src="movebank_golden_eagles_hawkwatch", start="2002-11-01", days=365, round_km=10, proj="laea", n=13,
                         en=("Golden eagles", "Golden eagles tagged on migration in the US West; some summer as far north as Canada’s Arctic"), fr=("Aigles royaux", "Aigles royaux marqués en migration dans l’Ouest américain; certains passent l’été jusque dans l’Arctique canadien"),
                         latin="Aquila chrysaetos", region="americas"),
    "osprey": dict(src="movebank_osprey_martell", start="2000-04-01", days=365, round_km=10, proj="laea", n=38,
                   en=("Ospreys", "Ospreys from the upper Midwest and Great Lakes to South America and back"), fr=("Balbuzards", "Balbuzards du Midwest et des Grands Lacs jusqu’en Amérique du Sud, aller-retour"),
                   latin="Pandion haliaetus", region="americas"),
    "blue_whale": dict(src="movebank_blue_whales_enp", start="2007-10-01", days=365, round_km=10, proj="laea", n=26,
                       en=("Blue whales", "Blue whales of the eastern North Pacific, California to Central America"), fr=("Rorquals bleus", "Rorquals bleus du Pacifique Nord-Est, de la Californie à l’Amérique centrale"),
                       latin="Balaenoptera musculus", region="americas"),
    "hudsonian_godwit": dict(src="movebank_hudsonian_godwits", start="2019-03-01", days=120, round_km=10, proj="laea", n=25,
                             en=("Hudsonian godwits", "Hudsonian godwits flying north from Chile, over the Pacific to the Gulf of Mexico"), fr=("Barges hudsoniennes", "Barges hudsoniennes en route vers le nord depuis le Chili, par le Pacifique jusqu’au golfe du Mexique"),
                             latin="Limosa haemastica", region="americas"),
    "zebra": dict(src="movebank_zebra_botswana", start="2007-10-01", days=500, round_km=1, proj="laea", n=7,
                  en=("Botswana zebras", "Zebras of northern Botswana, between the Chobe River wetlands and the Makgadikgadi pans"), fr=("Zèbres du Botswana", "Zèbres du nord du Botswana, entre les zones humides du Chobe et les pans de Makgadikgadi"),
                  latin="Equus quagga (Burchell's)", region="world"),
    "wildebeest": dict(src="movebank_wildebeest_kenya", start="2010-10-01", days=365, round_km=1, proj="laea", n=34,
                       en=("Kenya wildebeest", "White-bearded wildebeest of the Mara, Loita and Athi-Kaputiei plains, Kenya"), fr=("Gnous du Kenya", "Gnous à barbe blanche des plaines du Mara, de Loita et d’Athi-Kaputiei (Kenya)"),
                       latin="Connochaetes taurinus", region="world"),
    "white_stork": dict(src="movebank_white_stork_bavaria", start="2022-07-01", days=365, round_km=10, proj="laea", n=40,
                        en=("White storks", "White storks from Bavaria, Germany, to Africa and back"), fr=("Cigognes blanches", "Cigognes blanches de Bavière jusqu’en Afrique, aller-retour"),
                        latin="Ciconia ciconia", region="world"),
    "humpback_aus": dict(src="movebank_humpbacks_eastaus", start="2008-10-01", days=365, round_km=10, proj="eqearth", lon_0=160, n=29,
                         en=("Humpback whales", "Humpback whales from eastern Australia to the Antarctic"), fr=("Baleines à bosse", "Baleines à bosse de l’est de l’Australie jusqu’à l’Antarctique"),
                         latin="Megaptera novaeangliae", region="world"),
    "arctic_tern": dict(src="zenodo_arctic_tern_alerstam", start="2008-06-01", days=400, relative=True, round_km=50, proj="eqearth", lon_0=10, n=8,
                        en=("Arctic terns", "Arctic terns from the Baltic Sea to Antarctica and back, the longest migration of any animal"), fr=("Sternes arctiques", "Sternes arctiques de la mer Baltique à l’Antarctique, aller-retour : la plus longue migration animale"),
                        latin="Sterna paradisaea", region="world"),
}
RAWFILES = {   # source_id -> files under data/raw (all verified)
    "movebank_elk_yahatinda": MD.STUDIES["elk_banff"][0], "movebank_caribou_southpeace": MD.STUDIES["caribou_bc"][0],
    "movebank_wolves_abbc": MD.STUDIES["wolves_abbc"][0], "movebank_golden_eagles_hawkwatch": MD.STUDIES["golden_eagle"][0],
    "movebank_osprey_martell": MD.STUDIES["osprey"][0], "movebank_blue_whales_enp": MD.STUDIES["blue_whale"][0],
    "movebank_hudsonian_godwits": MD.STUDIES["hudsonian_godwit"][0], "movebank_zebra_botswana": MD.STUDIES["zebra"][0],
    "movebank_wildebeest_kenya": MD.STUDIES["wildebeest"][0], "movebank_white_stork_bavaria": MD.STUDIES["white_stork"][0],
    "movebank_humpbacks_eastaus": MD.STUDIES["humpback_aus"][0], "zenodo_arctic_tern_alerstam": ["zenodo_tern/Arctic_Tern_locations.xlsx"],
}
EQUINOX = [(3, 6, 4, 3), (9, 9, 10, 7)]   # (m0, d0, m1, d1): geolocator latitude is unreliable around the equinoxes; those days are dropped


def tern_daily(path):
    xl = pd.ExcelFile(path); rows = []
    for sh in xl.sheet_names:
        d = xl.parse(sh)[["Mean", "Latitude", "Longitude"]]
        for c in ("Latitude", "Longitude"): d[c] = pd.to_numeric(d[c], errors="coerce")   # a few cells in one sheet hold dates, not numbers: dropped
        d = d.dropna()
        d["id"] = sh.split(" (")[0].replace(" ", ""); rows.append(d)
    d = pd.concat(rows); d["date"] = pd.to_datetime(d["Mean"]).dt.floor("D")
    md = d["date"].dt.month * 100 + d["date"].dt.day
    eq = np.zeros(len(d), bool)
    for m0, d0, m1, d1 in EQUINOX: eq |= (md >= m0 * 100 + d0) & (md <= m1 * 100 + d1)
    d = d[~eq]
    return d.groupby(["id", "date"]).agg(lon=("Longitude", "median"), lat=("Latitude", "median"), n=("Latitude", "size")).reset_index()


def daily(sid, cfg):
    if sid == "arctic_tern": return tern_daily(ROOT / "data/raw" / RAWFILES[cfg["src"]][0])
    MD.OUT = Path("/tmp/mig_daily"); MD.OUT.mkdir(exist_ok=True); cache = MD.OUT / f"{sid}.parquet"
    if not cache.exists(): run_daily(sid)
    return pd.read_parquet(cache)


def run_daily(sid):
    files, unwrap = MD.STUDIES[sid]
    df = pd.concat([MD.read(f) for f in files])
    if "visible" in df: df = df[MD.tf(df["visible"])]
    for c in ("manually-marked-outlier", "algorithm-marked-outlier", "import-marked-outlier"):
        if c in df: df = df[~MD.tf(df[c])]
    if "modelled" in df: df = df[~MD.tf(df["modelled"])]
    df = df.dropna(subset=["location-long", "location-lat"])
    if "argos:lc" in df:
        lc = df["argos:lc"].fillna("G").astype(str).str.strip('"'); df = df[lc.isin(["3", "2", "1", "G", "nan", ""])]
    df["date"] = pd.to_datetime(df["timestamp"]).dt.floor("D")
    lon = df["location-long"].astype(float); df["lonu"] = np.where(lon < 0, lon + 360, lon) if unwrap else lon
    g = df.groupby(["individual-local-identifier", "date"]).agg(lon=("lonu", "median"), lat=("location-lat", "median"), n=("lonu", "size")).reset_index()
    if unwrap: g["lon"] = np.where(g["lon"] > 180, g["lon"] - 360, g["lon"])
    g.rename(columns={"individual-local-identifier": "id"}).to_parquet(MD.OUT / f"{sid}.parquet")


def crs_for(cfg, lon, lat):
    if cfg["proj"] == "eqearth": return f"+proj=eqearth +lon_0={cfg['lon_0']} +datum=WGS84 +units=m +no_defs"
    return f"+proj=laea +lat_0={lat:.3f} +lon_0={lon:.3f} +datum=WGS84 +units=m +no_defs"


def basemap(fwd, inv_box, cfg):
    """Natural Earth states/provinces (10 m) + lakes (50 m) inside the story's box, in story km."""
    lon0, lat0, lon1, lat1 = inv_box; clip = box(lon0, lat0, lon1, lat1)
    tol = max((lat1 - lat0), (lon1 - lon0)) / 900     # simplify to roughly a pixel on a phone
    out = {"land": [], "lakes": [], "rivers": []}
    for key, fn in (("land", "ne_10m_admin_1_states_provinces.geojson"), ("lakes", "ne_50m_lakes.geojson"), ("rivers", "ne_50m_rivers_lake_centerlines.geojson")):
        for f in json.loads((NE / fn).read_text())["features"]:
            g = shape(f["geometry"])
            if not g.intersects(clip): continue
            g = g.intersection(clip).simplify(tol, preserve_topology=True)
            if g.is_empty: continue
            g = stransform(lambda x, y, z=None: tuple(np.array(fwd(x, y)) / 1000), g)
            out[key].append({"type": "Feature", "properties": {"n": f["properties"].get("name") or f["properties"].get("name_en") or ""}, "geometry": json.loads(json.dumps(mapping(g)))})
    rnd = lambda c: [rnd(x) for x in c] if isinstance(c[0], (list, tuple)) else [round(c[0], 1), round(c[1], 1)]
    for k in out:
        for f in out[k]: f["geometry"]["coordinates"] = rnd(f["geometry"]["coordinates"])
    return {k: {"type": "FeatureCollection", "features": v} for k, v in out.items()}


def main():
    reg = load_registry()["sources"]
    only = sys.argv[1:]; index = []
    for sid, cfg in STORIES.items():
        if only and sid not in only: continue
        for f in RAWFILES[cfg["src"]]: verify_raw(next(r["raw_file"] for k, r in reg.items() if r.get("raw_file") == f"data/raw/{f}"), next(r["sha256"] for r in reg.values() if r.get("raw_file") == f"data/raw/{f}"))
        g = daily(sid, cfg)
        t0 = pd.Timestamp(cfg["start"]); t1 = t0 + pd.Timedelta(days=cfg["days"])
        if cfg.get("relative"):   # birds tracked in different years: line every journey up by days since its first position
            g = g.copy(); g["date"] = t0 + (g["date"] - g.groupby("id")["date"].transform("min"))
        w = g[(g["date"] >= t0) & (g["date"] < t1)].copy()
        keep = w.groupby("id").size().sort_values(ascending=False).head(cfg["n"]).index; w = w[w["id"].isin(keep)]
        # story centre: median position; projection on it; window box from the data with 25% margin
        if cfg["proj"] == "eqearth":
            lonw = np.where(w["lon"] < cfg["lon_0"] - 180, w["lon"] + 360, w["lon"])
        else: lonw = w["lon"].to_numpy()
        clon, clat = float(np.median(lonw)), float(np.median(w["lat"]))
        crs = crs_for(cfg, ((clon + 180) % 360) - 180, clat); fwd = Transformer.from_crs("EPSG:4326", crs, always_xy=True).transform
        inv = Transformer.from_crs(crs, "EPSG:4326", always_xy=True).transform
        x, y = fwd(w["lon"].to_numpy(), w["lat"].to_numpy())
        R = cfg["round_km"] * 1000; w["x"] = np.round(np.asarray(x) / R) * R / 1000; w["y"] = np.round(np.asarray(y) / R) * R / 1000
        lo, la = inv(w["x"].to_numpy() * 1000, w["y"].to_numpy() * 1000); w["lo"] = np.round(lo, 3); w["la"] = np.round(la, 3)
        w["d"] = (w["date"] - t0).dt.days
        xr, yr = (w["x"].min(), w["x"].max()), (w["y"].min(), w["y"].max()); span = max(xr[1] - xr[0], yr[1] - yr[0])
        pad = max(span * 0.25, 20 * cfg["round_km"], 15)
        bounds = [round(xr[0] - pad, 1), round(yr[0] - pad, 1), round(xr[1] + pad, 1), round(yr[1] + pad, 1)]
        # geographic box for the basemap clip (sample the projected box edge)
        ex = np.linspace(bounds[0], bounds[2], 60); ey = np.linspace(bounds[1], bounds[3], 60)
        bx = np.concatenate([ex, ex, np.full(60, bounds[0]), np.full(60, bounds[2])]) * 1000; by = np.concatenate([np.full(60, bounds[1]), np.full(60, bounds[3]), ey, ey]) * 1000
        blo, bla = inv(bx, by); blo, bla = np.asarray(blo), np.asarray(bla)
        ok = np.isfinite(blo) & np.isfinite(bla); blo, bla = blo[ok], bla[ok]
        if cfg["proj"] == "eqearth": gbox = (-180, max(-90, bla.min() - 2), 180, min(90, bla.max() + 2))
        else: gbox = (blo.min() - 1, max(-90, bla.min() - 1), blo.max() + 1, min(90, bla.max() + 1))
        base = basemap(fwd, gbox, cfg)
        animals = []
        for aid, a in w.sort_values(["id", "d"]).groupby("id", sort=False):
            days = [[int(r.d), round(float(r.x), 1), round(float(r.y), 1), float(r.la), float(r.lo)] for r in a.itertuples()]
            animals.append(dict(id=str(aid), first=days[0][0], last=days[-1][0], n=len(days), days=days))
        animals.sort(key=lambda a: -a["n"])
        doc = dict(id=sid, source=cfg["src"], species={"en": cfg["en"][0], "fr": cfg["fr"][0], "latin": cfg["latin"]}, title={"en": cfg["en"][1], "fr": cfg["fr"][1]},
                   region=cfg["region"], at_risk=bool(cfg.get("at_risk")), relative=bool(cfg.get("relative")), start=cfg["start"], days=cfg["days"], round_km=cfg["round_km"], crs=crs, bounds=bounds,
                   centre=[round(clon, 3), round(clat, 3)], animals=animals, land=base["land"], lakes=base["lakes"], rivers=base["rivers"],
                   notes=[f"One position per animal per day: the median of that day's accepted fixes, rounded to a {cfg['round_km']} km grid.",
                          "Days with no accepted fix are left empty; lines join the days that have positions."] +
                         (["Light-level geolocators: positions are accurate to roughly 200 km, and latitude cannot be measured around the equinoxes, so those weeks are left out.", "Birds were tracked in different years (2008–2015); each journey is counted from the bird’s first position, so the date shown is days into the journey."] if sid == "arctic_tern" else []) +
                         (["This herd is listed as at risk; positions are rounded to protect it."] if cfg.get("at_risk") else []))
        p = OUT / f"{sid}.json"; p.write_text(json.dumps(doc, separators=(",", ":"), ensure_ascii=False))
        index.append(dict(id=sid, file=f"{sid}.json", species=doc["species"], title=doc["title"], region=cfg["region"], start=cfg["start"], animals=len(animals), source=cfg["src"]))
        print(f"{sid}: {len(animals)} animals, {len(w):,} animal-days, {p.stat().st_size / 1e3:.0f} kB, bounds {bounds}")
    if not only:
        (OUT / "stories.json").write_text(json.dumps(dict(stories=[dict(id="ivory_gull", file="ivory_gulls.json", legacy=True, species={"en": "Ivory gulls", "fr": "Mouettes blanches", "latin": "Pagophila eburnea"},
            title={"en": "Ivory gulls from Seymour Island, Nunavut", "fr": "Mouettes blanches de l’île Seymour (Nunavut)"}, region="canada")] + index), indent=1, ensure_ascii=False))


if __name__ == "__main__":
    main()
