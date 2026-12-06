"""Storms: the published file matches a rebuild from NOAA HURDAT2; known Canadian storms come out as recorded."""
import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "pipeline"))
PUB = json.loads((ROOT / "web/data/storms/hurdat2.json").read_text())
RAW = (ROOT / "data/raw/noaa/hurdat2-1851-2025-092326.txt").exists()
BY = {(s["name"], s["year"]): s for s in PUB["storms"]}


@pytest.mark.skipif(not RAW, reason="HURDAT2 file is gitignored; download it from the registry URL")
def test_rebuild_matches_published():
    import ingest_storms
    assert ingest_storms.build() == PUB


def test_counts_consistent():
    assert sum(PUB["n_by_year"]) == len(PUB["storms"]) == 279
    assert PUB["years"][0] == 1851 and PUB["years"][-1] == 2025


def test_known_storms():
    fiona, juan, igor = BY[("Fiona", 2022)], BY[("Juan", 2003)], BY[("Igor", 2010)]
    assert fiona["near_min_mb"] == 931 and fiona["near"]["g"] == "NS" and {l["g"] for l in fiona["landfall"]} == {"NS", "QC"}
    assert min((s for s in PUB["storms"] if s["near_min_mb"]), key=lambda s: s["near_min_mb"]) is fiona   # lowest pressure near Canada on record
    assert juan["landfall"][0]["g"] == "NS" and juan["landfall"][0]["st"] == "HU"
    assert igor["near"]["g"] == "NL" and igor["near"]["st"] == "HU"
    assert BY[("Hazel", 1954)]["near"]["g"] == "ON"


def test_since_1950_headline():
    s = [x for x in PUB["storms"] if x["year"] >= 1950]
    assert len(s) == 134 and sum(1 for x in s if x["near"]["st"] == "HU") == 14 and sum(1 for x in s if x["landfall"]) == 23
