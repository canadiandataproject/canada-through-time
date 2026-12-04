"""Step 1 of the migrations ingest: each registered Movebank/Zenodo tracking file -> one position per animal per day.
Rules: keep rows marked visible (and not flagged as outliers); Argos fixes only of location class 3, 2, 1 (or G = GPS);
the day's position is the median of that day's fixes (longitude unwrapped for Pacific-crossing studies). Output parquet per study."""
import sys, json, zipfile, io
from pathlib import Path
import numpy as np, pandas as pd

RAW = Path(__file__).resolve().parents[1] / "data/raw"
OUT = Path(sys.argv[1]) if len(sys.argv) > 1 else Path("/tmp/daily")
STUDIES = {   # id: (files, unwrap_pacific)
    "elk_banff": (["movebank/move_1129/Ya Ha Tinda elk project Banff National Park 2001-2020 (females).csv"], False),
    "caribou_bc": (["movebank/move_955/Mountain caribou in British Columbia-gps.csv"], False),
    "wolves_abbc": (["movebank/move_3469/Hebblewhite Alberta-BC Wolves.csv"], False),
    "osprey": (["movebank/move_736/Osprey in North and South America 1995-2002 (Martell).csv"], False),
    "golden_eagle": (["movebank/move_951/HawkWatch International Golden Eagles-argos.csv", "movebank/move_951/HawkWatch International Golden Eagles-gps.csv"], False),
    "whooping_crane": (["movebank/move_1379/Eastern Whooping Crane Population Migration Timing-argos.csv", "movebank/move_1379/Eastern Whooping Crane Population Migration Timing-gps.csv"], False),
    "hudsonian_godwit": (["movebank/move_1412/Migration of Hudsonian godwits-argos.csv", "movebank/move_1412/Migration of Hudsonian godwits-gps.csv"], False),
    "blue_whale": (["movebank/move_837/Blue whales Eastern North Pacific 1993-2008 - Argos Data.csv"], False),
    "wildebeest": (["movebank/move_1095/White-bearded wildebeest in Kenya-gps.csv"], False),
    "zebra": (["movebank/move_342/Migratory Burchell's zebra (Equus burchellii) in northern Botswana.csv"], False),
    "white_stork": (["movebank/move_1686/LifeTrack White Stork Bavaria_2014-2023-gps.csv.zip"], False),
    "bartailed_godwit": (["movebank/move_3100/Bar-tailed Godwit geolocator tracking New Zealand 2013-2014-tracks.csv"], True),
    "humpback_aus": (["movebank/move_1660/Movements of Australia's east coast humpback whales.csv"], True),
}
COLS = ["visible", "timestamp", "location-long", "location-lat", "individual-local-identifier", "argos:lc", "manually-marked-outlier", "algorithm-marked-outlier", "import-marked-outlier", "modelled"]

def read(rel):
    p = RAW / rel
    if p.suffix == ".zip":
        z = zipfile.ZipFile(p); n = [x for x in z.namelist() if x.endswith(".csv")][0]; src = z.open(n)
    else: src = p
    head = pd.read_csv(src if p.suffix != ".zip" else z.open(n), nrows=0, encoding="utf-8-sig").columns
    use = [c for c in COLS if c in head]
    parts = []
    for ch in pd.read_csv(p if p.suffix != ".zip" else z.open(n), usecols=use, chunksize=2_000_000, encoding="utf-8-sig", low_memory=False, dtype={"argos:lc": str, "individual-local-identifier": str}):
        parts.append(ch)
    return pd.concat(parts)

def tf(s): return s.astype(str).str.lower().isin(["true", "1", "1.0"])

def main():
    for sid, (files, unwrap) in STUDIES.items():
        if len(sys.argv) > 2 and sid not in sys.argv[2:]: continue
        df = pd.concat([read(f) for f in files])
        n0 = len(df)
        if "visible" in df: df = df[tf(df["visible"])]
        for c in ("manually-marked-outlier", "algorithm-marked-outlier", "import-marked-outlier"):
            if c in df: df = df[~tf(df[c])]
        if "modelled" in df: df = df[~tf(df["modelled"])]          # raw positions only (humpback file also carries model estimates)
        df = df.dropna(subset=["location-long", "location-lat"])
        if "argos:lc" in df:
            lc = df["argos:lc"].fillna("G").astype(str).str.strip('"')
            df = df[lc.isin(["3", "2", "1", "G", "nan", ""])]
        df["t"] = pd.to_datetime(df["timestamp"]); df["date"] = df["t"].dt.floor("D")
        lon = df["location-long"].astype(float); df["lonu"] = np.where(lon < 0, lon + 360, lon) if unwrap else lon
        g = df.groupby(["individual-local-identifier", "date"]).agg(lon=("lonu", "median"), lat=("location-lat", "median"), n=("lonu", "size")).reset_index()
        if unwrap: g["lon"] = np.where(g["lon"] > 180, g["lon"] - 360, g["lon"])
        g = g.rename(columns={"individual-local-identifier": "id"})
        OUT.mkdir(parents=True, exist_ok=True); g.to_parquet(OUT / f"{sid}.parquet")
        print(f"{sid}: rows {n0:,} -> kept fixes {len(df):,} -> {len(g):,} animal-days, {g['id'].nunique()} animals, {g['date'].min().date()}..{g['date'].max().date()}, "
              f"lon {g['lon'].min():.1f}..{g['lon'].max():.1f}, lat {g['lat'].min():.1f}..{g['lat'].max():.1f}", flush=True)


if __name__ == "__main__":
    main()
