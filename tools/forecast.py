"""Growth forecast for the Shorts channels, with honest uncertainty (2026-12-06).

  python3 tools/forecast.py                      # TikTok to Dec 31, from data/analytics/shorts.csv + forecast.json
  python3 tools/forecast.py --platform youtube

Model (deliberately simple; every assumption is in data/analytics/forecast.json and printed):
  * Views per new video are a mixture: most videos are "typical" (lognormal), a few are "breakouts".
  * Breakout rate: Beta posterior from the account's own record (videos past the breakout line / videos posted), so
    with ~28 videos it stays wide. Breakout size: lognormal around the breakouts seen so far.
  * Typical videos: lognormal; its mean is taken from the account-level average excluding breakouts (TikTok's own
    28-day figure), its spread from the videos whose views we have one by one.
  * The back catalogue keeps adding views per day; that rate is a range, drawn per run.
  * 20,000 runs. Output: the 10th, 50th and 90th percentile of lifetime views on the target date, and the share of
    runs that reach the target. With this few videos these are rough ranges, not predictions.
Recalibrate: after each weekly review, add the new per-video numbers to shorts.csv, update the baseline in
forecast.json, and keep the previous forecast in forecast_log.csv so its error can be measured.
"""
import argparse, csv, json, math
from datetime import date
from pathlib import Path
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
A = ROOT / "data/analytics"


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--platform", default="tiktok"); ap.add_argument("--runs", type=int, default=20000); ap.add_argument("--seed", type=int, default=7)
    ap.add_argument("--rate-window", help="breakouts/videos from a recent window instead of all time, e.g. 0/15 (sensitivity)")
    a = ap.parse_args(); cfg = json.loads((A / "forecast.json").read_text())[a.platform]
    rows = [r for r in csv.DictReader(open(A / "shorts.csv")) if r["platform"] == a.platform and r["views_age"] == "mature" and r["views"]]
    v = np.array([float(r["views"]) for r in rows])
    line = cfg["breakout_line"]
    typ = v[v < line]; brk = v[v >= line]
    n_posted = cfg["videos_posted"]; n_brk = cfg.get("breakouts_known", len(brk))
    if a.rate_window: n_brk, n_posted = map(int, a.rate_window.split("/"))
    sig_t = float(np.std(np.log(typ), ddof=1)) if len(typ) > 2 else 1.0
    mean_t = cfg["typical_mean"]; mu_t = math.log(mean_t) - sig_t ** 2 / 2
    mu_b = float(np.mean(np.log(brk))) if len(brk) else math.log(line * 2); sig_b = max(0.4, float(np.std(np.log(brk), ddof=1)) if len(brk) > 1 else 0.6)
    days = (date.fromisoformat(cfg["target_date"]) - date.fromisoformat(cfg["as_of"])).days
    rng = np.random.default_rng(a.seed); N = a.runs; k = cfg["posts_to_target"]
    p_b = rng.beta(n_brk + 1, n_posted - n_brk + 1, N)                         # breakout rate, uncertain
    nb = rng.binomial(k, p_b)                                                  # breakouts among the new posts
    # a post made late gets only part of its views by the target date: scale by its age (half its views in ~2 days)
    ages = np.linspace(days, 0.5, k); share = 1 - np.exp(-ages / cfg["days_to_half"] * math.log(2))
    tot_new = np.zeros(N)
    for i in range(k):
        isb = rng.random(N) < (nb / max(k, 1))
        views = np.where(isb, rng.lognormal(mu_b, sig_b, N), rng.lognormal(mu_t, sig_t, N))
        tot_new += views * share[i]
    tail = rng.uniform(*cfg["catalogue_per_day"], N) * days
    total = cfg["lifetime_now"] + tot_new + tail
    q = np.percentile(total, [10, 50, 90]); hit = float(np.mean(total >= cfg["target"]))
    print(f"{a.platform}: lifetime {cfg['lifetime_now']:,} on {cfg['as_of']}; target {cfg['target']:,} by {cfg['target_date']} ({days} days, {k} new posts)")
    print(f"  per-video data: {len(v)} videos one by one ({len(typ)} typical, {len(brk)} breakouts >= {line:,}); typical mean {mean_t:,} (account-level), log-sd {sig_t:.2f}")
    print(f"  breakout rate {n_brk}/{n_posted} -> Beta posterior mean {np.mean(p_b):.1%}; back catalogue {cfg['catalogue_per_day'][0]}-{cfg['catalogue_per_day'][1]} views/day")
    print(f"  lifetime views on {cfg['target_date']}: conservative (P10) {q[0]:,.0f} · central (P50) {q[1]:,.0f} · optimistic (P90) {q[2]:,.0f}")
    print(f"  runs reaching {cfg['target']:,}: {hit:.0%}  ·  runs with at least one new breakout: {np.mean(nb >= 1):.0%}")
    log = A / "forecast_log.csv"; new = not log.exists()
    with open(log, "a", newline="") as f:
        w = csv.writer(f)
        if new: w.writerow(["made_on", "platform", "target_date", "p10", "p50", "p90", "p_hit", "actual"])
        w.writerow([cfg["as_of"], a.platform, cfg["target_date"], round(q[0]), round(q[1]), round(q[2]), round(hit, 3), ""])


if __name__ == "__main__":
    main()
