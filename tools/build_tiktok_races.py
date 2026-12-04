"""TikTok-only race Shorts T6–T9 (2026-12-04), built on the format of Short #6 "Who's #1?" (5,209 TikTok views, 31 comments).

Writes web/data/shorts/race-<name>.json (the race engine's generic data format: data[code][year][field]) and
timelapses/short-t<N>-<name>.json. Every story number is computed here from registered files; the asserts stop the build if
the data no longer supports the wording. Render: python3 render/timelapse.py timelapses/<id>.json --build short-race
"""
import collections
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
W = ROOT / "web/data"
OUT_D = W / "shorts"; OUT_D.mkdir(exist_ok=True)
rd = lambda p: json.loads((W / p).read_text())

COMMON = dict(format="9x16", fps=30, theme="bluehour", channel="The Canadian Data Project", autoInk=True, otherColor="#2C5190")
PINK, ICE, SKY, MINT = "#F09AC4", "#BDEBFF", "#8FBDF2", "#9FE3CF"
PROV = {"NL": "Newfoundland and Labrador", "PE": "Prince Edward Island", "NS": "Nova Scotia", "NB": "New Brunswick", "QC": "Quebec",
        "ON": "Ontario", "MB": "Manitoba", "SK": "Saskatchewan", "AB": "Alberta", "BC": "British Columbia"}
SHORTP = {"Newfoundland and Labrador": "Newfoundland", "Prince Edward Island": "P.E.I.", "British Columbia": "B.C.", "Northwest Territories": "N.W.T.",
          "Northwest Territories and Nunavut": "N.W.T. & Nunavut"}
fmt = lambda n: f"{n:,}"
signed = lambda n: ("+" if n > 0 else "−" if n < 0 else "") + f"{abs(n):,}"


def write(name, data, names, cfg):
    (OUT_D / f"race-{name}.json").write_text(json.dumps({"source_id": cfg["sources"], "data": data}, ensure_ascii=False))
    cfg = {**COMMON, **cfg}
    cfg["data"] = dict(kind="generic", file=f"../data/shorts/race-{name}.json", field="v", names=names)
    p = ROOT / "timelapses" / f"{cfg['id']}.json"; p.write_text(json.dumps(cfg, indent=1, ensure_ascii=False)); print(p.relative_to(ROOT))
    return cfg


def plan_secs(cfg): return sum(s["s"] for s in cfg["plan"] if s["kind"] != "jump")


# ======================================================================= T6: Canada's 4th-biggest city
m = rd("demography/metro.json"); C = m["cmas"]; Y0, Y1 = m["years"]
YRS = range(Y0, Y1 + 1); P = lambda c, y: C[c]["pop"][str(y)]
rank = lambda y: sorted(C, key=lambda c: -P(c, y))
fourth = {y: rank(y)[3] for y in YRS}
CAL, OG, ED = "Calgary", "Ottawa - Gatineau", "Edmonton"
swaps = [y for y in YRS if y > Y0 and fourth[y] != fourth[y - 1]]
assert fourth[Y0] == OG and swaps == [2014, 2021, 2022] and [fourth[y] for y in swaps] == [CAL, OG, CAL], (swaps, fourth)
gap21 = P(OG, 2021) - P(CAL, 2021); assert 0 < gap21 < 100, gap21
gap25_ed = P(OG, Y1) - P(ED, Y1); assert rank(Y1)[3:6] == [CAL, OG, ED] and 0 < gap25_ed < 10000, gap25_ed
assert Y1 >= m["prelim_from"]   # latest year is preliminary: said in the note
print(f"T6: 4th place swaps {swaps}; 2021 gap {gap21}; {Y1} Ottawa–Gatineau ahead of Edmonton by {gap25_ed}")
top8 = sorted(set(c for y in YRS for c in rank(y)[:9]))
code = {c: f"C{i}" for i, c in enumerate(sorted(top8))}
idx = lambda y: y - Y0
t6 = write("fourth-city", {code[c]: {str(y): {"v": P(c, y)} for y in YRS} for c in top8}, {code[c]: c for c in top8}, dict(
    id="short-t6-fourth-city", title="Canada's 4th-biggest city keeps changing", years=[Y0, Y1], top=8, leadRank=3, noun="metro area",
    kicker="Metro population, July 1 each year", short={OG: "Ottawa–Gatineau", "Kitchener - Cambridge - Waterloo": "Kitchener–Waterloo"},
    hook=dict(seconds=3.0, question="Who’s Canada’s <em>#4 city</em> right now?"),
    colors={CAL: PINK, OG: ICE, ED: MINT},
    plan=[
        dict(kind="run", to=1.2, s=3.0, ease="linear"),
        dict(kind="run", to=idx(2013), s=6.0, ease="linear"),
        dict(kind="run", to=idx(2014), s=1.2, ease="inout"),
        dict(kind="beat", s=2.8, kicker="2014", big="Calgary", line="passes <em>Ottawa–Gatineau</em> for #4", focus=[CAL, OG], sfx="hit", cardTop=760),
        dict(kind="run", to=idx(2021), s=4.4, ease="inout"),
        dict(kind="beat", s=3.2, kicker="2021 · Ottawa–Gatineau takes it back", big=f"by {gap21}", line="people. Out of 1.5 million.", focus=[CAL, OG], sfx="hit", cardTop=760),
        dict(kind="run", to=idx(Y1), s=3.8, ease="inout"),
        dict(kind="beat", s=3.4, kicker=f"{Y1} · Calgary #4. Now watch #5", big=fmt(gap25_ed), line=f"people between <em>Ottawa–Gatineau</em> and <em>Edmonton</em>", focus=[OG, ED], sfx="hit", cardTop=720),
        dict(kind="summary", s=4.0),
        dict(kind="loop", s=0.8),
    ],
    summary=dict(country=ED, chartCaption=f"Edmonton metro, {Y0}–{Y1}", kicker="Next swap?", big=fmt(gap25_ed),
                 line="Does <em>Edmonton</em> pass Ottawa–Gatineau next year?", sub="Comment your call 👇"),
    between="Between cards, the year counts up; the box shows which metro area is #4 that year and its published population.",
    note=f"<b>Source:</b> Statistics Canada, table 17-10-0148-01, population estimates by census metropolitan area, July 1, {Y0}–{Y1} (2021 boundaries; {Y1} preliminary). Bars glide between years as animation; every number shown is a published estimate.",
    sources=["statcan_17100148"],
    method="Populations are Statistics Canada's July 1 estimates for census metropolitan areas on 2021 boundaries; the latest year is preliminary. Ranks use published values. Bars move between consecutive years as animation only.",
    figures=dict(fourth={str(y): fourth[y] for y in YRS}, swaps=swaps, gap_2021=gap21, gap_latest_og_ed=gap25_ed,
                 latest={c: P(c, Y1) for c in (CAL, OG, ED)}),
    post=dict(title="Canada's 4th-biggest city keeps changing",
              caption=f"Calgary passed Ottawa–Gatineau for #4 in 2014. Ottawa–Gatineau took it back in 2021 by {gap21} people. Now Edmonton is {fmt(gap25_ed)} behind Ottawa–Gatineau for #5. Your call? 👇\n\nFree explorer, link in bio.\n\n#calgary #edmonton #ottawa #canada #dataviz"),
))

# ======================================================================= T7: fastest-growing big city each year
BIG = [c for c in C if P(c, Y1) >= 500000]
G = {c: {y: round((P(c, y) / P(c, y - 1) - 1) * 100, 2) for y in range(Y0 + 1, Y1 + 1)} for c in BIG}
GY = range(Y0 + 1, Y1 + 1)
lead7 = {y: max(BIG, key=lambda c: (G[c][y], c)) for y in GY}
assert all(sorted(G[c][y] for c in BIG)[-1] != sorted(G[c][y] for c in BIG)[-2] for y in GY)   # no ties for #1 at 2 decimals
leaders = sorted(set(lead7.values())); cnt = collections.Counter(lead7.values())
rec_y = max(GY, key=lambda y: G[lead7[y]][y]); rec_c = lead7[rec_y]
print(f"T7: {len(BIG)} metros >= 500k; leaders {dict(cnt)}; record {rec_c} {rec_y} {G[rec_c][rec_y]}%; {Y1}: {lead7[Y1]}")
assert len(leaders) == 6 and cnt.most_common(1)[0][0] == CAL and (rec_c, rec_y) == (CAL, 2024) and lead7[Y1] == ED
assert all(lead7[y] not in (CAL, ED) for y in range(2016, 2023))      # 2016–2022: neither Alberta city led
code7 = {c: f"C{i}" for i, c in enumerate(sorted(BIG))}
ix7 = lambda y: y - (Y0 + 1)
others = [c for c in leaders if c not in (CAL, ED)]
t7 = write("fastest-city", {code7[c]: {str(y): {"v": G[c][y]} for y in GY} for c in BIG}, {code7[c]: c for c in BIG}, dict(
    id="short-t7-fastest-city", title="Canada's fastest-growing big city, every year since 2002", years=[Y0 + 1, Y1], top=8, row=62, valueFormat="pct2", noun="metro area",
    kicker=f"Population growth in one year · {len(BIG)} metros over 500,000", short={OG: "Ottawa–Gatineau", "Kitchener - Cambridge - Waterloo": "Kitchener–Waterloo", "St. Catharines - Niagara": "St. Catharines–Niagara"},
    hook=dict(seconds=3.0, question="Which big Canadian city is growing <em>fastest</em>?"),
    colors={CAL: PINK, ED: MINT, "Kitchener - Cambridge - Waterloo": ICE, "London": SKY, "Halifax": "#C9B6FF", "Vancouver": "#7FB2FF"},
    plan=[
        dict(kind="run", to=1.0, s=3.0, ease="linear"),
        dict(kind="run", to=ix7(2015), s=6.4, ease="linear"),
        dict(kind="beat", s=2.8, kicker=f"{Y0 + 1}–2015", big="Alberta", line=f"<em>Calgary</em> or <em>Edmonton</em> led {sum(lead7[y] in (CAL, ED) for y in range(Y0 + 1, 2016))} of {2016 - (Y0 + 1)} years", focus=[CAL, ED], cardTop=780),
        dict(kind="run", to=ix7(2022), s=5.2, ease="linear"),
        dict(kind="beat", s=2.8, kicker="2016–2022", big="New #1s", line="<em>Kitchener–Waterloo</em>, <em>London</em> and <em>Halifax</em> took over", focus=["Kitchener - Cambridge - Waterloo", "London", "Halifax"], cardTop=720),
        dict(kind="run", to=ix7(rec_y), s=2.6, ease="inout"),
        dict(kind="beat", s=3.0, kicker=f"{rec_y} · fastest of any year", big=f"{G[rec_c][rec_y]:.2f}%", line=f"<em>Calgary</em>, in a single year", focus=[CAL], sfx="hit", cardTop=780),
        dict(kind="run", to=ix7(Y1), s=1.4, ease="out"),
        dict(kind="summary", s=4.2),
        dict(kind="loop", s=0.8),
    ],
    summary=dict(country=CAL, chartCaption=f"Calgary's growth each year, {Y0 + 1}–{Y1}", kicker=f"{len(leaders)} cities have been #1", big=str(len(leaders)),
                 line=f"{Y1}: <em>Edmonton</em>. Who's #1 next year?", sub="Comment your city 👇"),
    between="Between cards, the year counts up; the box shows the fastest-growing metro that year and its growth.",
    note=f"<b>Source:</b> Statistics Canada, table 17-10-0148-01, July 1 population estimates, census metropolitan areas over 500,000 in {Y1} (2021 boundaries; {Y1} preliminary). Growth = change from July 1 of the year before. Bars glide between years as animation.",
    sources=["statcan_17100148"],
    method=f"Growth for year Y is the July 1 estimate for Y divided by July 1 of Y−1, minus one, rounded to 2 decimals. Metros: CMAs with at least 500,000 people in {Y1} (2021 boundaries). The latest year is preliminary.",
    figures=dict(metros=BIG, leaders={str(y): lead7[y] for y in GY}, lead_counts=dict(cnt), record=[rec_c, rec_y, G[rec_c][rec_y]]),
    post=dict(title="Canada's fastest-growing big city, every year",
              caption=f"{len(leaders)} different cities have been Canada's fastest-growing big metro since 2002. Calgary hit {G[rec_c][rec_y]:.2f}% in one year ({rec_y}). {Y1}: Edmonton. Who's next? 👇\n\nFree explorer, link in bio.\n\n#calgary #edmonton #kitchener #halifax #canada"),
))

# ======================================================================= T8: where Canadians move (net interprovincial)
f = rd("explorer/flows.json"); PER = f["complete_periods"]
net = {y: collections.Counter() for y in PER}
for y in PER:
    for o, d, n in f["data"][str(y)]: net[y][o] -= n; net[y][d] += n
UNITS = sorted(set(k for y in PER for k in net[y]))
for y in PER: assert sum(net[y].values()) == 0
lead8 = {y: max(UNITS, key=lambda k: (net[y][k], k)) for y in PER}
changes8 = sum(lead8[a] != lead8[b] for a, b in zip(PER, PER[1:]))
c8 = collections.Counter(lead8.values())
best = max(((net[y][k], y, k) for y in PER for k in UNITS)); worst = min(((net[y][k], y, k) for y in PER for k in UNITS))
print(f"T8: leaders {dict(c8)}; changes {changes8}; best {best}; worst {worst}")
on_worst = min(PER, key=lambda y: net[y]["ON"])
assert set(c8) == {"AB", "BC", "ON"} and best[1:] == (2023, "AB") and worst[1:] == (1977, "QC") and on_worst == 2023
assert all(lead8[y] == "AB" for y in range(2022, PER[-1] + 1))
assert [y for y in PER if lead8[y] == "ON"] == list(range(1982, 1988))
NAME8 = {**PROV, "YT": "Yukon", "NT+NU": "Northwest Territories and Nunavut", "NT": "Northwest Territories", "NU": "Nunavut"}
ix8 = lambda y: y - PER[0]
PRESENT = {y: {k for o, d, n in f["data"][str(y)] for k in (o, d)} for y in PER}   # N.W.T. + Nunavut are one unit to 1990, two after: missing is not zero
t8 = write("where-canadians-move", {k: {str(y): {"v": net[y][k]} for y in PER if k in PRESENT[y]} for k in UNITS}, {k: NAME8[k] for k in UNITS}, dict(
    id="short-t8-where-canadians-move", title="Where Canadians move: every year since 1971", years=[PER[0], PER[-1]], top=6, signed=True, noun="province",
    kicker="Gained from other provinces, minus lost to them", short=SHORTP,
    hook=dict(seconds=3.0, question="Which province do Canadians <em>move to</em> most?"),
    colors={"Alberta": PINK, "British Columbia": ICE, "Ontario": MINT},
    plan=[
        dict(kind="run", to=1.2, s=3.0, ease="linear"),
        dict(kind="run", to=ix8(1987), s=7.2, ease="linear"),
        dict(kind="beat", s=2.6, kicker="1982–1987", big="Ontario", line="was #1 for six years. Not since.", focus=["Ontario"], cardTop=760),
        dict(kind="run", to=ix8(2021), s=7.0, ease="linear"),
        dict(kind="run", to=ix8(best[1]), s=1.4, ease="inout"),
        dict(kind="beat", s=3.4, kicker=f"{best[1]}–{str(best[1] + 1)[2:]} · most of any province, any year", big=signed(best[0]), line=f"to <em>Alberta</em>. Ontario: {signed(net[2023]['ON'])}, its worst year on record", focus=["Alberta", "Ontario"], sfx="hit", cardTop=740),
        dict(kind="run", to=ix8(PER[-1]), s=1.6, ease="out"),
        dict(kind="summary", s=4.2),
        dict(kind="loop", s=0.8),
    ],
    summary=dict(country="Alberta", chartCaption=f"Alberta, {PER[0]}–{PER[-1]} (below the line = lost people)", kicker=f"{changes8} lead changes since {PER[0]}", big=f"{c8['AB']} yrs",
                 line=f"<em>Alberta</em> #1 in {c8['AB']} of {len(PER)} years. B.C. {c8['BC']}. Ontario {c8['ON']}.", sub="Where did you move from? 👇"),
    between="Between cards, the year counts up; the box shows the province with the largest net gain that year. Bars at the bottom can be negative (a stub with a minus sign).",
    note=f"<b>Source:</b> Statistics Canada, table 17-10-0045-01, interprovincial migrants, sum of four quarters, July 1 to June 30 ({PER[0]} = July {PER[0]} to June {PER[0] + 1}; last: {PER[-1]}–{str(PER[-1] + 1)[2:]}). Net = arrivals from other provinces minus departures to them. Bars glide between years as animation.",
    sources=["statcan_17100045"],
    method="Net interprovincial migration = in-migrants from every other province or territory minus out-migrants to them, summed over the four quarters of each July–June year. Each year's nets sum to zero (checked). Negative values are drawn as a short stub with a minus sign.",
    figures=dict(leaders={str(y): lead8[y] for y in PER}, lead_counts=dict(c8), changes=changes8, best=list(best), worst_any=list(worst), ontario_2023=net[2023]["ON"]),
    post=dict(title="Where Canadians move, every year since 1971",
              caption=f"Every year since 1971, one province gains the most people from the rest of Canada. Only 3 have ever been #1. 2023–24: Alberta {signed(best[0])}, the most any province has ever gained. Ontario {signed(net[2023]['ON'])}, its worst year on record. Where did you move from? 👇\n\nFree explorer, link in bio.\n\n#alberta #ontario #bc #canada #dataviz"),
))

# ======================================================================= T9: new permanent residents per 1,000 people, by province
pr = rd("explorer/pr_citizenship.json"); PRY = range(2015, pr["partial_year"])
pop = rd("population.json"); D = pop["dates"]; S = pop["series"]
popj = lambda k, y: float(S[k][D.index(f"{y}-07-01")])
UNITS9 = [k for k in pr["provinces"] if k in S]
rate = {k: {y: round(pr["provinces"][k]["total"][str(y)] / popj(k, y) * 1000, 1) for y in PRY if pr["provinces"][k]["total"].get(str(y))} for k in UNITS9}
lead9 = {y: max((k for k in UNITS9 if y in rate[k]), key=lambda k: (rate[k][y], k)) for y in PRY}
c9 = collections.Counter(lead9.values()); onbest = min(sorted((k for k in UNITS9 if y in rate[k]), key=lambda k: -rate[k][y]).index("ON") for y in PRY) + 1
for y in PRY:   # no ties for #1 at one decimal
    v = sorted((rate[k][y] for k in UNITS9 if y in rate[k]), reverse=True); assert v[0] != v[1], y
pe_peak_y = max(PRY, key=lambda y: rate["PE"][y])
print(f"T9: units {UNITS9}; leaders {dict(c9)}; Ontario best rank {onbest}; PEI peak {pe_peak_y} {rate['PE'][pe_peak_y]}; last {lead9[max(PRY)]}")
assert c9.most_common(1)[0][0] == "PE" and "ON" not in c9 and lead9[max(PRY)] == "YT" and onbest >= 3
NAME9 = {**PROV, "YT": "Yukon", "NT": "Northwest Territories", "NU": "Nunavut"}
LY = max(PRY); ix9 = lambda y: y - 2015
t9 = write("prs-per-person", {k: {str(y): {"v": rate[k][y]} for y in rate[k]} for k in UNITS9}, {k: NAME9[k] for k in UNITS9}, dict(
    id="short-t9-prs-per-person", title="New permanent residents per 1,000 people, by province", years=[2015, LY], top=8, row=62, valueFormat="dec1", noun="province",
    kicker="New permanent residents per 1,000 people living there", short=SHORTP,
    hook=dict(seconds=3.0, question="Which province takes the most <em>new PRs</em> per person?"),
    colors={"Prince Edward Island": PINK, "Ontario": ICE, "Yukon": MINT, "Saskatchewan": SKY},
    plan=[
        dict(kind="run", to=0.6, s=3.0, ease="linear"),
        dict(kind="run", to=ix9(2019), s=6.2, ease="linear"),
        dict(kind="beat", s=2.8, kicker="Not Ontario", big="P.E.I.", line=f"#1 in {c9['PE']} of {len(PRY)} years, the smallest province", focus=["Prince Edward Island"], cardTop=760),
        dict(kind="run", to=ix9(pe_peak_y), s=7.0, ease="linear"),
        dict(kind="beat", s=3.0, kicker=f"{pe_peak_y} · P.E.I.", big=f"{rate['PE'][pe_peak_y]:.1f}", line=f"new PRs per 1,000 people. Ontario: {rate['ON'][pe_peak_y]:.1f}", focus=["Prince Edward Island", "Ontario"], sfx="hit", cardTop=760),
        dict(kind="run", to=ix9(LY), s=1.6, ease="out"),
        dict(kind="summary", s=4.2),
        dict(kind="loop", s=0.8),
    ],
    summary=dict(country="Prince Edward Island", chartCaption=f"P.E.I., new PRs per 1,000 people, 2015–{LY}", kicker="Ontario's best rank", big=f"#{onbest}",
                 line=f"Ontario has never been #1. {LY}: <em>Yukon</em>.", sub="Surprised? 👇"),
    between="Between cards, the year counts up; the box shows the province or territory with the most new permanent residents per 1,000 people that year.",
    note=f"<b>Source:</b> IRCC open data, admissions of permanent residents by province of intended destination, 2015–{LY} (rounded to 5, preliminary); Statistics Canada 17-10-0009-01, population on July 1. Province = intended destination at admission. Bars glide between years as animation.",
    sources=["ircc_pr_province_category", "statcan_17100009"],
    method="Rate = IRCC calendar-year PR admissions with that province or territory as intended destination, divided by Statistics Canada's July 1 population of the same year, times 1,000, rounded to one decimal. IRCC rounds counts to 5; suppressed values are left out, never zero.",
    figures=dict(leaders={str(y): lead9[y] for y in PRY}, lead_counts=dict(c9), ontario_best_rank=onbest, rates={k: {str(y): v for y, v in rate[k].items()} for k in UNITS9}),
    post=dict(title="Which province takes the most new PRs per person?",
              caption=f"Per person, it's not Ontario. P.E.I. took the most new permanent residents per 1,000 people in {c9['PE']} of {len(PRY)} years. Ontario's best rank: #{onbest}. {LY}: Yukon. Surprised? 👇\n\nFree explorer, link in bio.\n\n#pei #canada #immigration #ontario #dataviz"),
))
for c in (t6, t7, t8, t9): print(c["id"], f"{plan_secs(c):.1f} s")
