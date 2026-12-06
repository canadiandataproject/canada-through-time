"""How Canada moves: the published file matches a rebuild from the registered raw files; headline numbers hold."""
import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "pipeline"))
PUB = json.loads((ROOT / "web/data/transport/canada.json").read_text())
RAW = all((ROOT / f["file"]).exists() for f in json.loads((ROOT / "data/raw/nrwn/manifest.json").read_text())["files"]) and (ROOT / "data/raw/naturalearth/ne_10m_roads.geojson").exists()


@pytest.mark.skipif(not RAW, reason="NRWN zips and Natural Earth roads are gitignored; download them from the manifest and registry URLs")
def test_rebuild_matches_published(tmp_path, monkeypatch):
    import ingest_transport as t
    monkeypatch.setattr(t, "OUT", tmp_path / "canada.json")
    t.main()
    assert json.loads((tmp_path / "canada.json").read_text()) == PUB


def test_headline_numbers():
    ops = PUB["stats"]["km_main_by_operator"]
    tot = sum(ops.values())
    assert tot == 47690 or abs(tot - PUB["stats"]["km_by_class"]["Main"]) <= len(ops)   # per-operator rounding
    assert round(ops["CN"] / tot * 100) == 49 and round(ops["CP"] / tot * 100) == 29
    assert len(ops) - 2 == 73
    pax = PUB["stats"]["km_main_with_passenger_service"]
    assert round(pax["any"] / tot * 100) == 39 and pax["VIA"] == 14098
    by = {}
    for k, v in PUB["stats"]["km_main_by_province"].items():
        g = k.split("|")[0]; by[g] = by.get(g, 0) + v
    assert max(by, key=by.get) == "ON"


def test_no_us_ports():
    names = {p["name"] for p in PUB["ports"]}
    assert not names & {"Detroit", "Buffalo", "Skagway"} and {"Vancouver", "Halifax", "Montreal", "Prince Rupert"} <= names
