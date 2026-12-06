"""Pollution: the published files match a rebuild from the registered NPRI files; headline numbers hold."""
import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "pipeline"))
P = ROOT / "web/data/pollution"
IDX = json.loads((P / "index.json").read_text())
RAW = (ROOT / "data/raw/eccc/npri/NPRI-INRP_ReleasesRejets_1993-present.csv").exists()
SUB = {s["key"]: s for s in IDX["substances"]}


@pytest.mark.skipif(not RAW, reason="NPRI bulk files are gitignored; download them from the registry URLs")
def test_rebuild_matches_published():
    import ingest_pollution
    out, files = ingest_pollution.build()
    assert out == IDX
    for k, d in files.items():
        assert d == json.loads((P / f"{k}.json").read_text())


def test_years_and_totals():
    assert IDX["years"] == list(range(2002, 2026))
    assert (SUB["so2"]["total"][0], SUB["so2"]["total"][-1]) == (1977532.0, 467503.0)        # -76%
    assert (SUB["pb"]["total"][0], SUB["pb"]["total"][-1]) == (423421.8, 69004.6)            # -84%, kg
    assert (SUB["so2"]["n"][0], SUB["so2"]["n"][-1]) == (656, 1009)
    for k, s in SUB.items():
        d = json.loads((P / f"{k}.json").read_text())
        assert [round(sum(v for _, v in r), 1) for r in d["rows"]] == s["total"] and [len(r) for r in d["rows"]] == s["n"]


def test_top_emitters_2025():
    so2 = json.loads((P / "so2.json").read_text())["rows"][-1][0]; pb = json.loads((P / "pb.json").read_text())["rows"][-1][0]
    assert IDX["facilities"][so2[0]][2] == "Poplar River Power Station" and round(so2[1]) == 31009
    assert IDX["facilities"][pb[0]][2] == "Glencore Canada Corporation - Fonderie Horne" and round(pb[1]) == 45386
