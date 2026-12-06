"""Everyday places (Tim Hortons): the published file matches a rebuild from the registered raw snapshot."""
import json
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
