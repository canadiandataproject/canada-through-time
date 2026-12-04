"""Relief and rivers under the city pictures, on the same local equal-area square as web/data/sprawl/<slug>.png.

  web/data/sprawl/<slug>_relief.png   shaded relief, 1080 x 1080 (about 56 m a pixel), grey 0-255, light from the northwest,
                                      heights exaggerated 4x so a river valley 50-60 m deep reads at city scale
  web/data/sprawl/<slug>_water.png    water, same grid: 255 where ESA WorldCover 2021 maps permanent water (class 80) on most of the pixel

Sources: Copernicus DEM GLO-30 (30 m; a surface model, so it includes buildings and trees) and ESA WorldCover 10 m 2021 v200.
Only cities whose tiles are in data/raw/terrain are built. The relief is a backdrop for orientation: no number is read from it.
"""
from __future__ import annotations

import hashlib
import json
import sys
from pathlib import Path

import numpy as np
import rasterio
from PIL import Image
from rasterio.transform import from_origin
import rasterio.windows
from rasterio.warp import Resampling, reproject

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import ROOT, load_registry, verify_raw  # noqa: E402

N = 1080
CITIES = {   # tiles covering each city's square; elev = plausible median ground height (m) as a sanity check
    "edmonton": dict(dem=["copernicus_dem_glo30_n53w114"], water=["esa_worldcover_2021_n51w114"], elev=(550, 800)),
    "calgary": dict(dem=["copernicus_dem_glo30_n50w115", "copernicus_dem_glo30_n50w114", "copernicus_dem_glo30_n51w115", "copernicus_dem_glo30_n51w114"],
                    water=["esa_worldcover_2021_n48w117", "esa_worldcover_2021_n48w114", "esa_worldcover_2021_n51w117", "esa_worldcover_2021_n51w114"], elev=(950, 1300)),
    "athens": dict(dem=["copernicus_dem_glo30_n37e023", "copernicus_dem_glo30_n38e023", "copernicus_dem_glo30_n37e024", "copernicus_dem_glo30_n38e024"], water=["esa_worldcover_2021_n36e021", "esa_worldcover_2021_n36e024"], elev=(0, 600), wfrac=(0.05, 0.6)),   # world set (--world)
    # added 2026-12-04 (coastal and lake cities: much of the square can be water)
    "toronto": dict(dem=['copernicus_dem_glo30_n43w081', 'copernicus_dem_glo30_n43w080', 'copernicus_dem_glo30_n43w079', 'copernicus_dem_glo30_n44w081', 'copernicus_dem_glo30_n44w080', 'copernicus_dem_glo30_n44w079'], water=['esa_worldcover_2021_n42w081'], elev=(60, 250), wfrac=(0.0, 0.45)),
    "montreal": dict(dem=['copernicus_dem_glo30_n45w075', 'copernicus_dem_glo30_n45w074'], water=['esa_worldcover_2021_n45w075'], elev=(10, 120), wfrac=(0.02, 0.3)),
    "vancouver": dict(dem=['copernicus_dem_glo30_n48w124', 'copernicus_dem_glo30_n48w123', 'copernicus_dem_glo30_n49w124', 'copernicus_dem_glo30_n49w123'], water=['esa_worldcover_2021_n48w126', 'esa_worldcover_2021_n48w123'], elev=(-5, 250), wfrac=(0.05, 0.5)),
    "ottawa": dict(dem=['copernicus_dem_glo30_n45w077', 'copernicus_dem_glo30_n45w076'], water=['esa_worldcover_2021_n45w078'], elev=(40, 160), wfrac=(0.005, 0.15)),
    "winnipeg": dict(dem=['copernicus_dem_glo30_n49w098', 'copernicus_dem_glo30_n49w097', 'copernicus_dem_glo30_n50w098', 'copernicus_dem_glo30_n50w097'], water=['esa_worldcover_2021_n48w099'], elev=(200, 280), wfrac=(0.001, 0.05)),
    "quebec": dict(dem=['copernicus_dem_glo30_n46w072', 'copernicus_dem_glo30_n46w071', 'copernicus_dem_glo30_n47w072', 'copernicus_dem_glo30_n47w071'], water=['esa_worldcover_2021_n45w072'], elev=(-5, 220), wfrac=(0.02, 0.3)),
    "halifax": dict(dem=['copernicus_dem_glo30_n44w064'], water=['esa_worldcover_2021_n42w066'], elev=(-5, 150), wfrac=(0.05, 0.6)),
    "saskatoon": dict(dem=['copernicus_dem_glo30_n51w107', 'copernicus_dem_glo30_n52w107'], water=['esa_worldcover_2021_n51w108'], elev=(440, 560), wfrac=(0.002, 0.06)),
    "regina": dict(dem=['copernicus_dem_glo30_n50w105'], water=['esa_worldcover_2021_n48w105'], elev=(540, 620), wfrac=(0.0, 0.05)),
    "kelowna": dict(dem=['copernicus_dem_glo30_n49w120', 'copernicus_dem_glo30_n50w120'], water=['esa_worldcover_2021_n48w120'], elev=(300, 1300), wfrac=(0.03, 0.3)),
    "victoria": dict(dem=['copernicus_dem_glo30_n48w124'], water=['esa_worldcover_2021_n48w126'], elev=(-5, 200), wfrac=(0.1, 0.7)),
    "hamilton": dict(dem=['copernicus_dem_glo30_n43w081', 'copernicus_dem_glo30_n43w080'], water=['esa_worldcover_2021_n42w081'], elev=(40, 250), wfrac=(0.05, 0.45)),
}


def main():
    reg = load_registry()["sources"]
    world = "--world" in sys.argv; base = ROOT / "web/data/sprawl" / ("world" if world else "")
    meta = json.loads((base / "sprawl.json").read_text())
    only = [a for a in sys.argv[1:] if not a.startswith("--")]
    for slug, src in CITIES.items():
        if only and slug not in only: continue
        if not any(x["slug"] == slug for x in meta["cities"]): continue
        c = next(x for x in meta["cities"] if x["slug"] == slug); h = c["half_km"] * 1000; px = 2 * h / N
        crs = f"+proj=laea +lat_0={c['lat']} +lon_0={c['lon']} +datum=WGS84 +units=m +no_defs"; tf = from_origin(-h, h, px, px)
        z = np.full((N, N), np.nan, np.float32)
        for k in src["dem"]:                     # each tile fills the part of the square it covers
            part = np.full((N, N), np.nan, np.float32)
            with rasterio.open(verify_raw(reg[k]["raw_file"], reg[k]["sha256"])) as d:
                reproject(rasterio.band(d, 1), part, dst_transform=tf, dst_crs=crs, resampling=Resampling.bilinear, dst_nodata=np.nan)
            z = np.where(np.isfinite(part) & ~np.isfinite(z), part, z)
        lo, hi = src["elev"]
        assert np.isfinite(z).mean() > 0.999 and lo < np.nanmedian(z) < hi, (slug, np.nanmedian(z))
        # hillshade: light from 315° azimuth, 40° altitude; 4x vertical exaggeration
        gy, gx = np.gradient(z * 4.0, px)
        slope = np.arctan(np.hypot(gx, gy)); aspect = np.arctan2(-gx, gy)
        az, alt = np.radians(315), np.radians(40)
        hs = np.sin(alt) * np.cos(slope) + np.cos(alt) * np.sin(slope) * np.cos(az - aspect)
        hs = np.clip((hs - hs.min()) / (np.percentile(hs, 99.5) - hs.min()), 0, 1)
        Image.fromarray((hs * 255).astype(np.uint8), "L").save(base / f"{slug}_relief.png", optimize=True)
        w = np.zeros((N, N), np.float32)
        for k in src["water"]:
            with rasterio.open(verify_raw(reg[k]["raw_file"], reg[k]["sha256"])) as d:
                win = d.window(*rasterio.warp.transform_bounds(crs, d.crs, -h, -h, h, h)).intersection(rasterio.windows.Window(0, 0, d.width, d.height))
                if win.width < 1 or win.height < 1: continue
                src_a = (d.read(1, window=win) == 80).astype(np.float32)
                part = np.full((N, N), np.nan, np.float32)
                reproject(src_a, part, src_transform=d.window_transform(win), src_crs=d.crs, dst_transform=tf, dst_crs=crs, resampling=Resampling.average, dst_nodata=np.nan)
            w = np.where(np.isfinite(part), np.maximum(w, part), w)
        wm = (w >= 0.4).astype(np.uint8) * 255
        wl, wh = src.get("wfrac", (0.002, 0.05)); assert wl <= (wm > 0).mean() < wh, (slug, (wm > 0).mean())     # a river and some lakes, not a flood (coastal squares: per-city bounds)
        Image.fromarray(wm, "L").save(base / f"{slug}_water.png", optimize=True)
        print(f"{slug}: relief {z.min():.0f}-{z.max():.0f} m, water {(wm > 0).mean() * 100:.2f}% of the square")


if __name__ == "__main__":
    main()
