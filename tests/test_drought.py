"""Drought: the published areas match a rebuild from the registered Drought Monitor files; headline numbers hold."""
import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "pipeline"))
PUB = json.loads((ROOT / "web/data/drought/cdm.json").read_text())
RAW = (ROOT / "data/raw/aafc/cdm/cdm_2509_drought_areas_shp.zip").exists()
A = PUB["assessed_km2"]


@pytest.mark.skipif(not RAW, reason="Drought Monitor zips are gitignored; download them from the manifest URLs")
def test_rebuild_matches_published():
    import ingest_drought
    assert ingest_drought.build() == PUB


def test_months_and_maps():
    assert PUB["months"][0] == "2002-11" and PUB["months"][-1] == "2026-10" and len(PUB["months"]) == 286
    assert PUB["missing_months"] == ["2003-08", "2004-02"]
    assert all((ROOT / f"web/data/drought/m/{m}.json").exists() for m in PUB["months"])
    assert all(a[0] > 0 for a in PUB["areas"])          # every month read (a wrong projection gives zero)


def test_nested_and_consistent():
    for i, a in enumerate(PUB["areas"]):
        assert a == sorted(a, reverse=True)            # D0 >= D1 >= ... >= D4
        for k in range(5):
            assert abs(sum(PUB["prov"][p][i][k] for p in PUB["prov"]) - a[k]) <= 13   # rounding, one km² per province
    assert "NU" not in PUB["prov"] and 7.3e6 < A < 7.5e6


def test_matches_aafc_reports():
    # AAFC monthly reports: 71% (Jul 2025), 85% (Sep 2025), 77% (Dec 2025) abnormally dry or worse
    for m, aafc in (("2025-07", 71), ("2025-09", 85), ("2025-12", 77)):
        assert abs(PUB["areas"][PUB["months"].index(m)][0] / A * 100 - aafc) <= 2.5
    widest = max(range(len(PUB["months"])), key=lambda i: PUB["areas"][i][1])
    assert PUB["months"][widest] == "2025-09" and round(PUB["areas"][widest][1] / A * 100) == 69
