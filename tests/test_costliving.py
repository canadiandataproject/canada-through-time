"""Cost of living by city: the published file matches a rebuild from registered files; headline numbers hold."""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "pipeline"))
PUB = json.loads((ROOT / "web/data/costliving/cities.json").read_text())
C = {c["name"]: c for c in PUB["cities"]}


def test_rebuild_matches_published():
    import ingest_costliving
    assert ingest_costliving.build() == PUB


def test_headlines():
    assert len(PUB["cities"]) == 44 and sorted(PUB["unplaced"]) == ["Brantford", "Guelph", "St. Catharines-Niagara"]
    assert C["Vancouver"]["rent"]["2025"] == 2364.0 and C["Saguenay"]["rent"]["2025"] == 986.0
    assert C["Vancouver"]["renth"]["2025"] == 72.8 and C["Saguenay"]["renth"]["2025"] == 32.9
    assert C["Kelowna"]["unaff_rent"] == {"2021": 43.7, "2016": 45.9}
    assert C["Whitehorse"]["gas"]["2025"] == 164.7 and PUB["gas_last_month"] == "2026-10"
    rent = [c for c in PUB["cities"] if "rent" in c]; assert len(rent) == 33


def test_gas_years_are_complete_years():
    # a year is shown only with all twelve months; the partial year (2026) is not among them
    assert PUB["gas_years"][-1] == 2025 and PUB["gas_years"][0] == 1990   # self-serve regular is in the file from 1990
