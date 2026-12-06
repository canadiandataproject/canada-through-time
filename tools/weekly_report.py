"""Weekly Shorts report from data/analytics/shorts.csv (2026-12-06): what worked, what did not, by look, topic and length.

  python3 tools/weekly_report.py > exports/reports/week-YYYY-MM-DD.md

Only mature videos (3+ days) are compared, each against the platform median, so young videos do not drag a group
down. Groups with fewer than 3 videos are shown but marked "too few to conclude". Blank cells are unknown, not zero.
"""
import csv, statistics as st
from collections import defaultdict
from pathlib import Path
A = Path(__file__).resolve().parents[1] / "data/analytics"
rows = [r for r in csv.DictReader(open(A / "shorts.csv")) if r["views_age"] == "mature" and r["views"]]
def f(x): return float(x) if x not in ("", None) else None
out = ["# Shorts weekly report", ""]
for plat in ("youtube", "tiktok"):
    R = [r for r in rows if r["platform"] == plat]
    if not R: continue
    v = [f(r["views"]) for r in R]; med = st.median(v)
    out += [f"## {plat.title()}: {len(R)} mature videos with per-video numbers", "",
            f"Median views {med:,.0f} · mean {st.mean(v):,.0f} · best {max(v):,.0f} · worst {min(v):,.0f}. The mean sits above the median because a few videos carry most views.", ""]
    for dim in ("look", "topic", "voice", "length"):
        g = defaultdict(list)
        for r in R:
            key = (("Under 30 s" if f(r["length_s"]) < 30 else "30–40 s" if f(r["length_s"]) <= 40 else "Over 40 s") if r["length_s"] else "unknown") if dim == "length" else (r[dim] or "untagged")
            g[key].append(r)
        out += [f"| {dim.title()} | Videos | Median views | vs median | Median stayed % |", "|---|---|---|---|---|"]
        for k, rs in sorted(g.items(), key=lambda kv: -st.median([f(r["views"]) for r in kv[1]])):
            mv = st.median([f(r["views"]) for r in rs]); sv = [f(r["stayed_pct"]) for r in rs if r["stayed_pct"]]
            out.append(f"| {k}{' (too few to conclude)' if len(rs) < 3 else ''} | {len(rs)} | {mv:,.0f} | {mv / med:.2f}× | {st.median(sv):.1f} |" if sv else f"| {k}{' (too few to conclude)' if len(rs) < 3 else ''} | {len(rs)} | {mv:,.0f} | {mv / med:.2f}× | unknown |")
        out.append("")
print("\n".join(out))
