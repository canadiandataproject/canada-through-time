"""Everyday places (Tim Hortons): the published file matches a rebuild from the registered raw snapshot."""
import json

import pytest
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "pipeline"))
import ingest_everyday  # noqa: E402

PUB = json.loads((ROOT / "web/data/everyday/tim_hortons.json").read_text())


def test_rebuild_matches_published():
    assert ingest_everyday.build("tim_hortons") == PUB


def test_counts_add_up():
    assert sum(v["n"] for v in PUB["prov"].values()) == PUB["n"] == len(PUB["pts"]) == len(PUB["city"]) == 3942
    assert sum(c[2] for c in PUB["hex"]["cells"]) == PUB["n"]


def test_people_per_location():
    pop = json.loads((ROOT / "web/data/population.json").read_text())
    i = pop["dates"].index("2026-07-01")
    assert PUB["canada"]["pop"] == pop["series"]["CAN"][i] == 41798407
    assert PUB["canada"]["per"] == round(41798407 / 3942) == 10603
    for g, v in PUB["prov"].items():
        assert v["pop"] == pop["series"][g][i]
        assert v["per"] == (round(v["pop"] / v["n"]) if v["n"] else None)


def test_headline_facts():
    on = PUB["prov"]["ON"]
    assert f"{on['n'] / PUB['n'] * 100:.1f}" == "49.8" and f"{on['pop'] / PUB['canada']['pop'] * 100:.1f}" == "38.9"
    prov10 = {g: v["per"] for g, v in PUB["prov"].items() if g not in ("YT", "NT", "NU")}
    assert min(prov10, key=prov10.get) == "NS" and max(prov10, key=prov10.get) == "BC"
    assert PUB["isolated"][0]["city"] == "Hall Beach" and PUB["isolated"][0]["g"] == "NU"
    assert PUB["busiest"]["city"] == "Toronto" and PUB["busiest"]["n"] == 41


IDX = json.loads((ROOT / "web/data/everyday/index.json").read_text())
# Rough totals each company reports for Canada (2025–26), used only as a sanity band: a snapshot far outside it is
# incomplete or double-counted and must not be published (that is why Starbucks and Canadian Tire are out).
BANDS = {"tim_hortons": (3600, 4300), "mcdonalds": (1350, 1700), "subway": (2500, 3300), "dairy_queen": (600, 800), "mary_browns": (250, 350),
         "dollarama": (1500, 1900), "shoppers": (1200, 1400), "walmart": (330, 420), "costco": (100, 130), "home_depot": (170, 195), "ikea": (12, 30), "canada_post": (5000, 6500)}


def test_every_chain_within_its_reported_band():
    assert set(IDX) == set(BANDS)
    for b, (lo, hi) in BANDS.items():
        assert lo <= IDX[b]["n"] <= hi, (b, IDX[b]["n"])


@pytest.mark.parametrize("b", sorted(BANDS))
def test_chain_rebuild_matches(b):
    src = ingest_everyday.load_registry()["sources"][ingest_everyday.BRANDS[b]["source"]]
    if not (ROOT / src["raw_file"]).exists():
        pytest.skip("raw snapshot is gitignored; download it from the registry URL")
    pub = json.loads((ROOT / f"web/data/everyday/{b}.json").read_text())
    assert ingest_everyday.build(b) == pub
    assert sum(v["n"] for v in pub["prov"].values()) == pub["n"] == IDX[b]["n"]
