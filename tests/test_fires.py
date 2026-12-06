"""Wildfires: the published file matches a rebuild from the registered NFDB file; headline numbers hold."""
import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "pipeline"))
PUB = json.loads((ROOT / "web/data/fires/nfdb.json").read_text())
RAW = (ROOT / "data/raw/cwfis/NFDB_point_txt_20260811.zip").exists()


@pytest.mark.skipif(not RAW, reason="NFDB zip is gitignored; download it from the registry URL")
def test_rebuild_matches_published():
    import ingest_fires
    assert ingest_fires.build() == PUB


def test_record_year_and_decades():
    area = dict(zip(PUB["years"], PUB["area_ha"]))
    assert max(area, key=area.get) == 2023 and round(area[2023] / 1e6, 2) == 17.61
    assert sorted(area, key=area.get, reverse=True)[:3] == [2023, 2025, 1989]
    d20 = [area[y] for y in PUB["years"] if y >= 2020]
    assert round(sum(d20) / len(d20) / 1e6, 2) == 6.26


def test_causes_since_1990():
    i = [k for k, y in enumerate(PUB["years"]) if y >= 1990]
    ab = [sum(PUB["area_by_cause"][k][c] for k in i) for c in range(3)]
    nb = [sum(PUB["n_by_cause"][k][c] for k in i) for c in range(3)]
    assert round(ab[0] / sum(ab) * 100) == 88 and round(ab[1] / sum(ab) * 100) == 8
    assert nb[1] > nb[0]                      # people start more fires than lightning…
    assert ab[0] / nb[0] > 10 * ab[1] / nb[1]  # …but the average lightning fire is over ten times larger


def test_totals_consistent():
    for k, y in enumerate(PUB["years"]):
        assert sum(PUB["area_by_cause"][k]) - PUB["area_ha"][k] in (-2, -1, 0, 1, 2)
        assert sum(PUB["n_by_cause"][k]) == PUB["fires_n"][k]
    assert PUB["checks"]["mapped_large_fires"] == len(PUB["fires"]) and all(f[5] >= 200 and f[2] >= 1959 for f in PUB["fires"])
