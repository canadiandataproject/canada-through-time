"""Rank content ideas with the configurable weights in data/analytics/scoring.json (2026-12-06).

  python3 tools/score_ideas.py                  # prints the backlog, best first, and writes data/analytics/backlog.csv

Ratings are 1-5 per criterion in data/analytics/ideas.csv. They start as editorial judgments; once videos are tagged
with their idea, compare scores with results (tools/weekly_report.py) and re-weight. An idea whose data quality is
below the minimum is held back whatever its score: engagement never outranks accuracy.
"""
import csv, json
from pathlib import Path
A = Path(__file__).resolve().parents[1] / "data/analytics"
cfg = json.loads((A / "scoring.json").read_text()); W = cfg["weights"]
rows = list(csv.DictReader(open(A / "ideas.csv")))
for r in rows:
    r["score"] = round(sum(float(r[k]) * w for k, w in W.items()) / 5 * 100, 1)
    r["status"] = "held: data quality" if float(r["data_quality"]) < cfg["min_data_quality"] else ("made" if "(made)" in r["idea"] else "backlog")
rows.sort(key=lambda r: (r["status"] != "backlog", -r["score"]))
with open(A / "backlog.csv", "w", newline="") as f:
    w = csv.DictWriter(f, fieldnames=list(rows[0].keys())); w.writeheader(); w.writerows(rows)
for r in rows: print(f"{r['score']:5}  {r['status']:18} {r['series']:28} {r['idea']}")
