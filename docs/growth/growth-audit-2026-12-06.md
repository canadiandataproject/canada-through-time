# The Canadian Data Project: growth audit and implementation (v1.0, 2026-12-06)

This answers "Growth Optimization V1.0" in its own order: the audit first, then what was built and tested today, then what comes next. Nothing live was changed. The 30+ queued videos are untouched. The new versions are separate copies, ready for review.

---

## 1. Audit

### What works (keep it)

- **Accuracy machinery.**
  - Every dataset is registered with its URL, retrieval date, licence, method notes, limitations and SHA-256.
  - The pipelines rebuild every published number, and tests compare the result.
  - Video engines assert the numbers they print against the data.
  - This is the project's real moat. Nothing below weakens it.
- **Production and publishing.**
  - Seven video engines: race, sprawl/"from space", zoom, journey, migration, map-story and the older studio.
  - One queue file on `main` feeds Buffer through GitHub Actions for YouTube, X and TikTok, with retries.
  - Media is hosted on GitHub Pages. The queue runs to January 26, 2027.
- **What audiences have rewarded so far** (small samples):
  - On YouTube, real maps of Canadian places: explorer zoom (Toronto, 64.3% stayed), satellite "from space" (Edmonton, 60.6%), provinces map (57.3%).
  - On TikTok, the two breakouts were a Canadian city from space (Edmonton, about 15K views) and a "who's #1" race (PR countries, 5,216 views, 31 comments).
- **The explorer.** Fourteen bilingual sections, local-first, all sourced, with related-map links. It is the right "central destination". It just isn't linked from the videos in a way people can follow yet (see 1.3).

### What is weak (evidence → fix)

| # | Finding | Evidence | Status |
|---|---|---|---|
| A1 | **Text under the app's buttons and caption.** | The new quality check found that all four map Shorts made today put their key-number cards and closing question at y 1,380–1,720 px. That is inside the bottom ~480 px TikTok covers with the caption and username. The top counters start above 160 px. | **Fixed in v2 copies** (see 2.2) |
| A2 | **No reason to follow.** | 50 TikTok followers from about 31,000 lifetime views (≈0.16%). 10 YouTube subscribers from about 16,000 (≈0.06%). No video asks or shows a series. | **v2 adds a quiet end card**; series proposed (section 3) |
| A3 | **Views depend on rare breakouts.** | TikTok: 2 of 28 videos have about half of all views (average 1,364; 738 without the top two). YouTube: median 498, best 1,307, no breakout. | Forecast models this honestly (2.6) |
| A4 | **Numbers in post text that nothing checked.** | The QC found 8 numbers in two of today's posts that were not asserted anywhere. They were correct, but unverified. | **Fixed**: facts now asserted, and copy built from checked points (2.4) |
| A5 | **Analytics have gaps that block learning.** | 24 h and 72 h reads are mostly missed (the nightly run lands at about 7.7/31.7/55.7 h). TikTok per-video numbers are known for 10 of 28 videos. X is blank. Look, voice and topic tags are empty for about half the tracker rows. | **Baseline file + tagging fields built**; reads still need Tyson's Studio sign-ins |
| A6 | **Two different "TikTok totals".** | The 28-day figure is 38,200; the lifetime sum of posts was 30,884 on Dec 5. They measure different things. | Kept separate in the forecast (lifetime is the target metric) |
| A7 | **Template fatigue is real and fast.** | Neighbourhood rankings fell 48.8% → 36.1% → 18.0% stayed in three posts. World-city columns: 0 for 5. | The scoring backlog rotates formats; the experiment rules limit repeats |
| A8 | **Hooks are written ad hoc.** | Some give the answer away. The tracker's "Hook" column is empty for most rows, so hooks can't be compared. | **Hook system built** (2.3) |
| A9 | **Covers.** | Buffer accepts only a frame offset for covers (no custom image), so the cover is frame 0, the hook frame. TikTok's profile grid crops roughly the middle 3:4 of the frame, so a hook at the very top can be cut off there. | v2 moves the hook into the safe band; a cover-frame option is next |
| A10 | **Same-day and morning posts never got tested.** | Same-day batch: 14–24 views. 8–9 AM posts: 115–203 views. | Already fixed in the schedule (one main post a day, 1:30 PM / 7 PM) |

### Bottlenecks

1. **Reading analytics needs Tyson's sign-in** for YouTube Studio and TikTok Studio, and both sign out often. Everything downstream (forecast, report, scoring) is only as good as those reads.
2. **Rendering** runs on 2 CPUs: about 4–6 minutes per 30-second map Short, one at a time. Fine for one to three a day.
3. **Narration** waits on Tyson's recordings. Music-only Shorts don't.

---

## 2. Built and tested today (all on branch `explorer-cleanup`, commit 495261c)

### 2.1 Quality control: `tools/qc_short.py` → PASS / REVIEW / FAIL

It checks:
- format: 1080×1920, H.264, 30 fps, every frame present;
- length;
- audio loudness, peak and range (the steady-bed rule);
- a blank first frame and a black last frame;
- **safe zone**: every hook, number, card, question, call to action and source stamp must sit inside x 60–960, y 160–1,440;
- hook length and timing;
- a source on screen;
- post-copy limits;
- **every number in the post text** must be on screen or in the cue's asserted facts;
- near-duplicates against every Short checked before.

**Results on today's four queued Shorts (v1):** REVIEW. Every one has text outside the safe area, and two have unchecked numbers in the post copy.

TikTok and YouTube don't publish an exact safe zone for regular posts. The margins used here follow the conservative third-party guides and Google's ad overlays. They are a rule we chose, written down in the tool.

### 2.2 Video template v2 (map-story engine), separate copies of the four new Shorts

- **Text in the safe band:**
  - the hook and counters move down 80 px;
  - cards and the question sit at about y 1,065–1,410 on glass;
  - everything is inside x 120–960, clear of the right-hand buttons.
- **A short source stamp** under the counter, so the source survives the app's caption covering the bottom. The full credit stays at the bottom and in every post description.
- **An end card** for the last 3.6 s: "Follow for Canada, one dataset at a time". It is one line, it sits on the accent colour, and it never covers the data.
- **No other change.** Same hooks, music, colours and timings, so any difference in results can be put down to layout and the call to action.

Files: `shorts2/cues/story/*-v2.json`; renders `short-story-*-v2.mp4`.

### 2.3 Hook system: `shorts2/hooks.py`

It generates candidate opening lines per kind of story (map over time, record, ranking, then vs now, inventory, cost, flow), then rejects and ranks them.

**Rejects:**
- more than 8 words;
- no place named;
- a number that gives the answer away;
- a superlative the facts don't assert;
- loaded words;
- "every / all / how many does X have" when the source is incomplete. This caught "Every abandoned mine in Canada", which is false because five jurisdictions report none;
- "spread / move" over an animation of separate years.

**Ranks:** curiosity, says when, brevity.

The weights are a starting guess, to be re-fit by hook type once the tracker's Hook column is filled.

### 2.4 Platform metadata: `shorts2/metadata.py`

One story spec produces three different texts:
- **YouTube:** a searchable title, plus a description with the numbers, the method, the full source and a link to the matching explorer view.
- **X:** 280 characters or fewer, with the source named and the link.
- **TikTok:** title and caption with the question, "free explorer, link in bio" and 3–5 topic hashtags.

All numbers come from the spec's checked points. Regression tests check every v2 cue.

### 2.5 French switch (same engine)

`"lang": "fr"` plus a translation block in the cue file gives a French cut. French number formats ("69 %", "17,6 millions d'ha", narrow spaces) and French months are built in. Tested on drought. Nothing is posted.

### 2.6 Analytics, forecast, scoring, weekly report

- **`data/analytics/shorts.csv`:** one row per video and platform, from the tracker. Blank means unknown, never zero.
- **`tools/forecast.py`:** a Monte Carlo of a lognormal "typical" plus a Beta-estimated "breakout" mixture, 20,000 runs. Every assumption is in `forecast.json`, and each run is logged so forecast error can be measured later.
- **`tools/score_ideas.py`:** the plan's weights, configurable in `scoring.json`. An idea with data quality below 3 is held back whatever it scores. 22 ideas are rated in `ideas.csv`, and the output is `backlog.csv`.
- **`tools/weekly_report.py`:** groups mature videos by look, topic, voice and length against the platform median. Groups with fewer than 3 videos are marked "too few to conclude".

### 2.7 Regression tests: `tests/test_shorts_quality.py`

10 tests, all passing:
- hook guards;
- post copy numbers ⊂ checked facts (4 Shorts);
- v2 text inside the safe area (4 Shorts);
- a wrong cue number stops the render.

---

## 3. Baseline and forecast (as of 2026-12-06)

**YouTube** (27 videos with per-video numbers): median 498 views, mean 595, best 1,307. Lifetime about 16,100.

**TikTok:** lifetime 30,884 (sum of posts, Dec 5). 28-day figure 38,200. Per-video numbers known for 10 videos.

**Forecast to Dec 31** (46 TikTok posts and 25 YouTube posts already scheduled):

| | Conservative (P10) | Central (P50) | Optimistic (P90) | Runs that reach target |
|---|---|---|---|---|
| TikTok lifetime (target 100,000) | 72,000 | 106,000 | 173,000 | 57% |
| same, breakout rate from the last ~15 posts (0 breakouts) | 67,000 | 85,000 | 148,000 | 34% |
| YouTube lifetime (target 50,000) | 26,000 | 33,000 | 63,000 | 19% |

**Read it this way:** whether TikTok reaches 100K depends on at least one new breakout, and the recent run of posts has had none. The honest range for the central case is about 85,000–106,000. YouTube reaching 50,000 needs a breakout it hasn't had yet. These are ranges from very little data, not predictions. The log records each forecast so we can see how wrong it was.

---

## 4. Improvement register (priority order)

| ID | Priority | Improvement | Contributes to | Status |
|---|---|---|---|---|
| R1 | P0 | QC on every Short before it enters the queue (`qc_short.py`) | accuracy, retention | **Done** |
| R2 | P0 | Per-video analytics file, unknown ≠ 0 | analytics | **Done** (needs filling) |
| R3 | P1 | Safe-zone layout v2 for map Shorts | readability, retention | **Done**, copies for review |
| R4 | P1 | Follow end card | conversion | **Done** in v2 |
| R5 | P1 | Hook system with accuracy guards | retention, accuracy | **Done** |
| R6 | P1 | Platform-specific copy from checked facts | discoverability, accuracy | **Done** for map Shorts |
| R7 | P1 | Run QC and the safe-zone check on the other engines (race, sprawl, zoom, journey, migration) | readability | Next: they need the same layout log |
| R8 | P1 | Cover frame: choose a frame for Buffer's thumbnailOffset where the key number sits in TikTok's 3:4 grid crop | discoverability | Next |
| R9 | P2 | Auto-tag every queued Short (topic, look, voice, hook, length, CTA) from its cue and queue entry, so the tracker's tags are never blank | analytics | Next |
| R10 | P2 | Weekly report and forecast run inside the nightly review | analytics | Next (tools exist) |
| R11 | P2 | Experiment log (section 5) kept in `data/analytics/experiments.csv` | improvement | Started |
| R12 | P3 | Series names on screen and in titles (below) | conversion | Proposed |
| R13 | P3 | Each video links to its exact explorer view (the YouTube description already does; TikTok needs a link-in-bio page with a "latest videos → open the map" list) | conversion, website | Proposed |
| R14 | P3 | French account pilot, Jan–Feb | reach | Proposed (engine ready) |
| R15 | P4 | Editorial independence and corrections policy page in the explorer's About section | trust | Proposed |

**Proposed series** (names from the plan; each maps to formats that already exist):
- **Canada Through Time:** fires, drought, SO2.
- **The Cost of Being Canadian:** rent in hours, gas, renters stretched.
- **Canada's Changing Cities:** from space.
- **Where Canadians Are Moving:** races, flows.
- **Your Province Compared:** report card topics.
- **Canada by the Numbers:** records: Fiona, the smelter, the Tims.

---

## 5. Experiments for the next 30 videos

**Rules:** one variable at a time, matched formats, at least 4 videos per arm before deciding. Compare at the same age (31.7 h read) and against the platform median. One video never proves a strategy.

| # | Hypothesis | Change (only this) | Matched set | Metric | Decide when |
|---|---|---|---|---|---|
| E1 | Text in the safe band keeps more viewers | v2 vs v1 layout | Map-story Shorts (the 4 queued + next 4) | stayed %, avg watched | 4 vs 4 |
| E2 | A quiet end card raises follows without hurting retention | End card on vs off | "From space" series, alternate days | follows/1,000 views; stayed % | 5 vs 5 |
| E3 | A question hook beats a statement hook | Hook form | Same series, from `hooks.py` candidates | stayed % at 3 s if available; views at 31.7 h | 5 vs 5 |
| E4 | Shorter cuts help on TikTok, longer on YouTube | 22 s vs 32 s of the same story | 4 stories × 2 cuts, one per platform | avg watched %, views | 4 pairs |
| E5 | Narration earns follows | Voice vs music only (running: #34/#38/#40) | From-space voiced vs not | follows, comments | 3 vs 4 (in progress) |
| E6 | Canadian place > world city | Place | Already answered: world-city columns 0 for 5 | | Closed: keep Canadian |
| E7 | Series label raises return viewing | "Part of: The Cost of Being Canadian" on frame 1 | Cost series | follows, returning viewers | 4 vs 4 |
| E8 | French audience exists | Separate French account | 6–10 Quebec-relevant Shorts | views, follows | after 10 posts |

---

## 6. Remaining opportunities

- Fill the analytics gaps (24 h/72 h, all TikTok rows, X). This is the single biggest limit on learning.
- Bring the other engines into the QC layout check (R7) and the metadata builder.
- Cover-frame selection (R8), link-in-bio page (R13), series labels (R12).
- New topics ready in the scored backlog: interprovincial flows (89), federal spending by department (86), rent in hours by city (85), housing starts per person (85), temporary residents (85).
- Commercial readiness (P4) only after follower conversion improves. Nothing here needs it yet.
