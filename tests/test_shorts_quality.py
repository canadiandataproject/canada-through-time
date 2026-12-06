"""Regression tests for Short production (2026-12-06): hooks, post copy, safe zones and checked numbers.

Each test guards an error that happened or nearly happened:
  * a hook that claims a full count when the source misses provinces ("Every abandoned mine in Canada");
  * a hook that says "spread" over an animation that shows separate years;
  * post copy with numbers the render never checked (found by tools/qc_short.py on the first four map Shorts);
  * text under TikTok's caption and button area (the v1 map Shorts put cards at y 1380-1722);
  * a cue-file number that no longer matches the data.
"""
import json, subprocess, sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "shorts2")); sys.path.insert(0, str(ROOT / "tools"))
import hooks  # noqa: E402
import metadata  # noqa: E402
from qc_short import numbers, SAFE, CRITICAL  # noqa: E402

CUES = ROOT / "shorts2/cues/story"
V2 = ["drought", "mines", "fires", "fiona", "so2", "lead", "rent"]


def test_hooks_reject_what_the_data_cannot_say():
    spec = {"kind": "inventory", "place": "Canada", "thing": "abandoned mine", "things": "abandoned mines", "complete": False}
    bad = {h["text"]: h for h in hooks.candidates(spec) if not h["ok"]}
    assert "Every abandoned mine in Canada, on one map" in bad and "How many abandoned mines does Canada have?" in bad
    fires = {"kind": "map_time", "place": "Canada", "thing": "big wildfire", "measure": "wildfire", "verb_past": "burned", "verb_present": "burn", "y0": 1959, "y1": 2025, "no_spread": True}
    assert all(not h["ok"] for h in hooks.candidates(fires) if "spread" in h["text"] or " move" in h["text"])
    assert not hooks.check("Canada lost 17.6 million hectares", {"place": "Canada"})[2] == []       # gives the number away
    assert hooks.check("Which province do Canadians leave the most often of all of them?", {"place": "Canada", "place_optional": True})[2]   # > 8 words


@pytest.mark.parametrize("k", V2)
def test_post_copy_numbers_are_checked(k):
    c = json.loads((CUES / f"{k}-v2.json").read_text()); out = metadata.build(c)
    assert len(out["x"]) <= 280 and len(out["youtube"]["title"]) <= 100 and len(out["tiktok"]["title"]) <= 90
    allowed = numbers(json.dumps(c["facts"]) + " ".join(f"{x.get('kick', '')} {x.get('big', '')} {x.get('sub', '')}" for x in c["cards"]) + c["credit"] + " ".join(c["post"]["points"]) + c["post"]["method"])
    allowed |= {n.split(".")[0] for n in allowed} | {str(y) for y in range(1850, 2031)}
    import re
    for text in (out["x"], out["youtube"]["title"], out["youtube"]["desc"], out["tiktok"]["caption"]):
        assert numbers(re.sub(r"https?://\S+|#\S+", "", text)) <= allowed


@pytest.mark.parametrize("k", V2)
def test_v2_text_stays_in_the_safe_area(k, tmp_path):
    subprocess.run([sys.executable, str(ROOT / "shorts2/canada_story.py"), str(CUES / f"{k}-v2.json"), str(tmp_path / k), "--layout"], check=True, capture_output=True)
    log = json.loads((tmp_path / f"{k}.layout.json").read_text())
    out = [(fr["t"], b[0], b[1]) for fr in log for b in fr["boxes"] if b[0] in CRITICAL and (b[2] < SAFE["x0"] or b[4] > SAFE["x1"] or b[3] < SAFE["y0"] or b[5] > SAFE["y1"])]
    assert not out, out[:5]


def test_cue_numbers_must_match_the_data(tmp_path):
    c = json.loads((CUES / "fires-v2.json").read_text()); c["facts"]["mha"] = 18.6
    p = tmp_path / "bad.json"; p.write_text(json.dumps(c))
    r = subprocess.run([sys.executable, str(ROOT / "shorts2/canada_story.py"), str(p), str(tmp_path / "x"), "--stills", "1.0"], capture_output=True, text=True)
    assert r.returncode != 0 and "AssertionError" in r.stderr
