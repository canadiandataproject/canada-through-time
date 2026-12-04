"""Cue files for "<city> from space" Shorts (Dec 2026 queue), the format of #16 Edmonton (15K TikTok views) in Blue hour,
music only, ~32 s. Numbers come from web/data/sprawl/sprawl.json and are written into each cue file's `checks`, which
shorts2/sprawl.py asserts against the data again at render time.

  python3 shorts2/build_space_cues.py <slug> [<slug> ...]     -> shorts2/cues/space-<slug>.json
"""
import json, sys
from pathlib import Path
import numpy as np
from PIL import Image
from scipy.ndimage import gaussian_filter

ROOT = Path(__file__).resolve().parents[1]
META = json.loads((ROOT / "web/data/sprawl/sprawl.json").read_text()); E = META["epochs"]
CITIES = {c["slug"]: c for c in META["cities"]}
ratio = lambda c: c["km2"][-1] / c["km2"][0]
RANK = {c["slug"]: i for i, c in enumerate(sorted(CITIES.values(), key=lambda c: -ratio(c)), 1)}
N = len(CITIES)
SHORTNAME = {"ottawa": "Ottawa–Gatineau"}
ENDING = {   # the question each Short ends on (comment bait), per city
    "montreal": "Montréal or Toronto: which spread faster?", "vancouver": "Where would Vancouver go next?", "ottawa": "Ottawa side or Gatineau side?",
    "winnipeg": "Was your street here in 1975?", "saskatoon": "Saskatoon or Regina: which spread more?", "quebec": "Was your street here in 1975?",
    "regina": "Regina or Saskatoon: which spread more?", "kelowna": "Was your street here in 1975?", "victoria": "Was your street here in 1975?",
    "hamilton": "Was your street here in 1975?", "toronto": "Was your street here in 1975?", "halifax": "Was your street here in 1975?",
}
TICK = (3.0, 14.0)
year_t = lambda y: TICK[0] + (TICK[1] - TICK[0]) * (y - E[0]) / (E[-1] - E[0])


def push_point(slug, folder=""):
    ep = np.array(Image.open(ROOT / "web/data/sprawl" / folder / f"{slug}.png"))
    new = gaussian_filter((ep >= 5).astype(np.float32), sigma=ep.shape[0] / 30)   # where most of the 2010 and 2020 ground is
    y, x = np.unravel_index(new.argmax(), new.shape); n = ep.shape[0]
    return [round(float(np.clip(x / n, 0.25, 0.75)), 3), round(float(np.clip(y / n, 0.25, 0.75)), 3)]


def cues(slug):
    c = CITIES[slug]; k = c["km2"]; name = SHORTNAME.get(slug, c["name"])
    k0, k00, k1 = k[0], k[E.index(2000)], k[-1]
    after = k1 - k00; share = round(after / (k1 - k0) * 100)
    r, rk = ratio(c), RANK.get(slug, 0)
    place = f"Fastest of {N}" if rk == 1 else f"Slowest of {N}" if rk == N else f"#{rk} of {N}"
    t2000 = round(year_t(2000), 2)
    cards = [
        dict(t0=0.0, t1=3.0, y=250, kick=f"{name} from space, 1975", big="How far did it spread?"),
        dict(t0=3.0, t1=t2000 - 0.1, y=250, kick="Land covered by buildings", big="Watch it spread", sub="brighter = newer"),
        dict(t0=t2000, t1=TICK[1] + 0.1, y=250, kick="By 2000", big=f"{k00:.0f} km²", sub=f"from {k0:.0f} km² in 1975"),
        dict(t0=14.4, t1=19.2, y=250, kick="Since 2000", big=f"+{after:.0f} km²", sub=f"{share}% of all its growth since 1975"),
        dict(t0=19.4, t1=24.0, y=250, kick="1975 to 2020", big=f"{k0:.0f} to {k1:.0f} km²", sub=f"×{r:.2f}"),
        dict(t0=24.2, t1=28.4, y=250, kick=f"Of {N} Canadian cities", big=place, sub="by how much it multiplied"),
        dict(t0=28.6, t1=32.0, y=250, kick=ENDING.get(slug, "Was your street here in 1975?"), big="Comment below"),
    ]
    return dict(short=f"space-{slug}", city=slug, duration=32.0, map_y=470, mode="dark", bed="steady", loop=True,
                open_zoom={"from": 1.3, "t1": 2.6}, tick={"t0": TICK[0], "t1": TICK[1]},
                push=[{"t0": 14.4, "t1": 19.2, "ramp": 1.1, "zoom": 1.8, "at": push_point(slug, "world" if slug not in RANK else "")}],
                credit="Buildings: EU JRC GHS-BUILT-S · Relief: Copernicus DEM · Water: ESA WorldCover",
                checks=[{"epoch": 1975, "value": round(k0)}, {"epoch": 2000, "value": round(k00)}, {"epoch": 2020, "value": round(k1)},
                        {"a": 2000, "b": 2020, "value": round(after)}],
                facts=dict(km2=k, ratio=round(r, 4), rank=rk, of=N, share_after_2000=share),
                voice="/nonexistent/none.wav", cards=cards)


if __name__ == "__main__":
    for s in sys.argv[1:]:
        cu = cues(s); p = ROOT / f"shorts2/cues/space-{s}.json"; p.write_text(json.dumps(cu, indent=1, ensure_ascii=False))
        print(p.relative_to(ROOT), cu["facts"]["ratio"], f"#{cu['facts']['rank']}/{N}", cu["push"][0]["at"])


def world_cues(slug, ending="You asked for it. Which city next?"):
    """A city outside Canada (web/data/sprawl/world): same format; the ranking card compares it with the 14 Canadian cities."""
    W = json.loads((ROOT / "web/data/sprawl/world/sprawl.json").read_text()); c = next(x for x in W["cities"] if x["slug"] == slug)
    cu = None
    global CITIES, RANK
    k = c["km2"]; r = k[-1] / k[0]; can = sorted(CITIES.values(), key=lambda x: ratio(x)); lo, hi = can[0], can[-1]
    if r < ratio(lo): place, sub = f"Slower than all {N}", f"Canadian cities we've shown (slowest: {lo['name']} ×{ratio(lo):.2f})"
    elif r > ratio(hi): place, sub = f"Faster than all {N}", f"Canadian cities we've shown (fastest: {hi['name']} ×{ratio(hi):.2f})"
    else:
        above = sum(ratio(x) > r for x in can); place, sub = f"#{above + 1} of {N + 1}", f"against {N} Canadian cities, by how much it multiplied"
    CITIES = {**CITIES, slug: c}; base = cues(slug); CITIES = {k_: v for k_, v in CITIES.items() if k_ != slug}
    base["set"] = "world"; base["mode"] = "light"; base["cards"][1]["sub"] = "deeper blue = newer"   # Whiteout: newer squares are a deeper blue
    base["cards"][5] = dict(t0=24.2, t1=28.4, y=250, kick=f"{c['name']} ×{r:.2f}", big=place, sub=sub)
    base["cards"][6] = dict(t0=28.6, t1=32.0, y=250, kick=ending, big="Comment below")
    base["facts"].update(rank=None, of=None, canadian_min=[lo["name"], round(ratio(lo), 4)], canadian_max=[hi["name"], round(ratio(hi), 4)])
    return base
