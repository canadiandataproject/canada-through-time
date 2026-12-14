"""Score a Shorts sprint: which attribute values are working.

  python3 tools/sprint_score.py [S1]

Reads shorts2/experiments.json (each Short's attributes, and which metric judges each attribute) and shorts2/metrics.csv
(one row per Short per platform at the 31.7 h read). For every metric, each Short gets an index: 100 = the median of
the last 10 non-sprint Shorts on that platform. YouTube and TikTok indexes are averaged where both exist.
Each attribute value then scores the mean of the indexes of the metrics that judge it, and gets keep (>=115),
tweak (90-115) or drop (<90). Prints a table and writes shorts2/out/<sprint>_scores.md.
"""
import csv
import json
import statistics as st
import sys
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
X = json.loads((ROOT / "shorts2/experiments.json").read_text())
SID = sys.argv[1] if len(sys.argv) > 1 else X["sprints"][-1]["id"]
SP = next(s for s in X["sprints"] if s["id"] == SID)
rows = list(csv.DictReader(open(ROOT / "shorts2/metrics.csv", encoding="utf-8")))


def f(r, k):
    try: return float(r[k])
    except (KeyError, TypeError, ValueError): return None


def metrics(r):
    v = f(r, "engaged_views") or f(r, "views") or 0   # engaged views first: public Shorts views count every start and replay
    per_k = lambda *ks: (sum(f(r, k) or 0 for k in ks) / v * 1000) if v else None   # noqa: E731
    avg = f(r, "avg_watched_s"); ln = f(r, "length_s")
    return {"stayed": f(r, "stayed_pct"), "avg_pct": (avg / ln * 100) if avg and ln else f(r, "full_watch_pct"),
            "talk_per_k": per_k("likes", "comments"), "spread_per_k": per_k("shares", "saves"), "follow_per_k": per_k("follows"),
            "views_31h": v or None}


base = defaultdict(lambda: defaultdict(list))   # platform -> metric -> values from the last 10 non-sprint posts
for r in sorted((r for r in rows if not r["num"].startswith("E")), key=lambda r: r["posted"])[::-1]:
    for k, val in metrics(r).items():
        if val is not None and len(base[r["platform"]][k]) < 10: base[r["platform"]][k].append(val)
med = {p: {k: st.median(v) for k, v in m.items() if v} for p, m in base.items()}

idx = defaultdict(dict)   # Short -> metric -> index (platforms averaged)
for num in SP["shorts"]:
    per = defaultdict(list)
    for r in (r for r in rows if r["num"] == num):
        for k, val in metrics(r).items():
            b = med.get(r["platform"], {}).get(k)
            if val is not None and b: per[k].append(val / b * 100)
    idx[num] = {k: st.mean(v) for k, v in per.items()}

metric_of = {j: X["judged_by"][j]["metric"] for j in X["judged_by"]}
Wt = {k: v for k, v in X.get("weights", {}).items() if isinstance(v, (int, float))}
score = defaultdict(list)    # (attribute, value) -> (index, weight)
for num, s in SP["shorts"].items():
    for attr, val in s["genes"].items():
        for j in X["attributes"][attr]:
            i = idx[num].get(metric_of[j])
            if i is not None: score[(attr, val)].append((i, Wt.get(j, 1)))

out = [f"# {SID} scores ({SP['dates']})", "", "Index 100 = median of the last 10 regular Shorts on the same platform at 31.7 h. Metric weights: " + ", ".join(f"{k} {v}" for k, v in Wt.items()) + ".", "",
       "## Each Short", "", "| Short | " + " | ".join(metric_of.values()) + " |", "|---|" + "---|" * len(metric_of)]
for num in SP["shorts"]:
    out.append(f"| {num} | " + " | ".join(f"{idx[num][m]:.0f}" if m in idx[num] else "–" for m in metric_of.values()) + " |")
out += ["", "## Each attribute value", "", "| Attribute | Value | Score | Verdict |", "|---|---|---|---|"]
wmean = lambda v: sum(i * w for i, w in v) / sum(w for _, w in v)   # noqa: E731
for (attr, val), v in sorted(score.items(), key=lambda kv: -wmean(kv[1])):
    m = wmean(v); verdict = "keep" if m >= 115 else "tweak" if m >= 90 else "drop"
    out.append(f"| {attr} | {val} | {m:.0f} | {verdict} |")
gut = {r["num"]: r.get("gut") for r in rows if r["num"] in SP["shorts"] and r.get("gut")}
if gut: out += ["", "Tyson's gut score: " + ", ".join(f"{k} {v}/5" for k, v in gut.items())]
text = "\n".join(out) + "\n"
(ROOT / "shorts2/out").mkdir(exist_ok=True)
(ROOT / f"shorts2/out/{SID}_scores.md").write_text(text)
print(text)
