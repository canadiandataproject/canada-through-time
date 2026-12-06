"""Mines: the published files match a rebuild from the registered NRCan files; headline numbers hold."""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "pipeline"))
M = json.loads((ROOT / "web/data/mines/mines.json").read_text())
O = json.loads((ROOT / "web/data/mines/oam.json").read_text())


def test_rebuild_matches_published():
    import ingest_mines
    m, o = ingest_mines.build()
    assert m == M and o == O


def test_editions():
    assert M["years"] == list(range(2018, 2026))
    assert [len(e["mines"]) for e in M["editions"]] == [208, 212, 209, 200, 206, 199, 184, 183]
    for e in M["editions"]:
        assert sum(e["by_group"]) == len(e["mines"]) == sum(e["by_prov"].values())
    assert M["editions"][-1]["by_group"] == [81, 83, 11, 8] and len(M["editions"][-1]["works"]) == 86
    assert M["editions"][-1]["by_prov"]["ON"] == 52 and M["editions"][-1]["by_group"][3] == sum(1 for m in M["editions"][-1]["mines"] if m[2] == 3 and m[9] == M["provinces"].index("AB"))


def test_abandoned_inventory():
    assert O["total"] == len(O["sites"]) == 8771
    assert O["by_class"] == {"A": 86, "B": 325, "C": 2420, "D": 2450, "O": 3490}
    assert sorted(O["not_reporting"]) == ["AB", "MB", "NB", "NT", "PE"]
    assert sum(sum(c.values()) for c in O["by_jur"].values()) == O["total"]
    assert O["by_jur"]["ON"] == {"C": 2276, "D": 1930, "B": 297, "A": 52}
