"""Power: the published files match a rebuild from the registered sources; headline numbers hold."""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "pipeline"))
P = ROOT / "web/data/power"
IDX = json.loads((P / "index.json").read_text())
TOWNS = json.loads((P / "towns.json").read_text())
FK = [f[0] for f in IDX["fuels"]]


def share(g, y, *keys):
    r = IDX["mix"][g][IDX["years"].index(y)]
    return sum(r[FK.index(k)] for k in keys) / sum(r)


def test_rebuild_matches_published():
    import ingest_power
    out, towns = ingest_power.build()
    assert out == IDX
    assert towns == TOWNS["towns"]


def test_every_source_registered():
    import yaml
    reg = yaml.safe_load((ROOT / "registry/sources.yaml").read_text())["sources"]
    for sid in IDX["sources"] + TOWNS["sources"]:
        assert sid in reg, sid


def test_years_and_canada_total():
    assert IDX["years"] == list(range(2008, 2026))
    assert round(sum(IDX["mix"]["CA"][-1]) / 1e3) == 625                 # TWh in 2025
    assert round(share("CA", 2025, "hydro") * 100) == 55


def test_coal_phase_outs():
    assert round(share("AB", 2008, "coal") * 100) == 78
    assert share("AB", 2025, "coal") == 0                                # Alberta's last coal unit stopped June 2024
    assert round(share("ON", 2008, "coal") * 100) == 15 and share("ON", 2025, "coal") == 0
    assert share("NS", 2025, "coal") > 0.4                                 # still Nova Scotia's main source


def test_prices_from_hydro_quebec_2025():
    c = {x[0]: x[4] for x in IDX["prices"]["cities"]}
    assert c["Montréal"] == [7.39, 7.59, 7.81, 8.05, 8.29]
    assert c["Calgary"][-1] == 22.9 and c["Toronto"][-1] == 15.57
    assert {u[0]: u[2] for u in IDX["prices"]["us"]}["New York"] == 52.48
    assert len(c) == 12 and len(IDX["prices"]["us"]) == 10


def test_plants_and_changes():
    p = {(x[2], IDX["provinces"][x[5]]): x for x in IDX["plants"]}
    assert FK[p[("Sundance", "AB")][3]] == "gas" and p[("Sundance", "AB")][4] == 401
    assert all(FK[x[3]] != "coal" for x in IDX["plants"] if IDX["provinces"][x[5]] == "AB")
    assert FK[p[("Belledune", "NB")][3]] == "coal"
    assert p[("Site C", "BC")][7] == 2 and p[("Robert-Bourassa", "QC")][4] == 5616


def test_towns_cover_the_north():
    names = {(t[0], IDX["provinces"][t[1]]) for t in TOWNS["towns"]}
    for n in [("Rankin Inlet", "NU"), ("Fort McMurray", "AB"), ("Sherwood Park", "AB"), ("Olds", "AB"), ("Iqaluit", "NU")]:
        assert n in names, n
