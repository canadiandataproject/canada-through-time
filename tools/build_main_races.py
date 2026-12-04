"""Main-lane race Shorts M1–M5 (2026-12-04) for YouTube + X + TikTok, Dec 13–29. Same engine, look and rules as
tools/build_tiktok_races.py: every story number is computed here from registered files and asserted.

  python3 tools/build_main_races.py      then   python3 render/timelapse.py timelapses/<id>.json --build short-race
"""
import collections
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
W = ROOT / "web/data"; (W / "shorts").mkdir(exist_ok=True)
rd = lambda p: json.loads((W / p).read_text())
COMMON = dict(format="9x16", fps=30, theme="bluehour", channel="The Canadian Data Project", autoInk=True, otherColor="#2C5190")
PINK, ICE, SKY, MINT, LILAC = "#F09AC4", "#BDEBFF", "#8FBDF2", "#9FE3CF", "#C9B6FF"
P10 = {"NL": "Newfoundland and Labrador", "PE": "Prince Edward Island", "NS": "Nova Scotia", "NB": "New Brunswick", "QC": "Quebec",
       "ON": "Ontario", "MB": "Manitoba", "SK": "Saskatchewan", "AB": "Alberta", "BC": "British Columbia"}
SHORTP = {"Newfoundland and Labrador": "Newfoundland", "Prince Edward Island": "P.E.I.", "British Columbia": "B.C.", "Nova Scotia": "Nova Scotia",
          "Northwest Territories and Nunavut": "N.W.T. & Nunavut"}
signed = lambda n: ("+" if n > 0 else "−" if n < 0 else "") + f"{abs(n):,}"
OUT = {}


def leaders(series, years, asc=False):
    L = {}
    for y in years:
        vals = {k: v[y] for k, v in series.items() if v.get(y) is not None}
        L[y] = sorted(vals, key=lambda k: ((vals[k] if asc else -vals[k]), k))[0]
    return L


def write(name, data, names, cfg):
    (W / "shorts" / f"race-{name}.json").write_text(json.dumps({"source_id": cfg["sources"], "data": data}, ensure_ascii=False))
    cfg = {**COMMON, **cfg}; cfg["data"] = dict(kind="generic", file=f"../data/shorts/race-{name}.json", field="v", names=names)
    p = ROOT / "timelapses" / f"{cfg['id']}.json"; p.write_text(json.dumps(cfg, indent=1, ensure_ascii=False))
    print(p.relative_to(ROOT), f"{sum(s['s'] for s in cfg['plan']):.1f} s"); OUT[cfg["id"]] = cfg


# ======================================================================= M1: which province do Canadians leave?
f = rd("explorer/flows.json"); PER = f["complete_periods"]
net = collections.defaultdict(dict)
for y in PER:
    n = collections.Counter()
    for o, d, x in f["data"][str(y)]: n[o] -= x; n[d] += x
    assert sum(n.values()) == 0
    for k, v in n.items(): net[k][y] = v
L1 = leaders(net, PER, asc=True); c1 = collections.Counter(L1.values()); ch1 = sum(a != b for a, b in zip(PER, PER[1:]) if L1[a] != L1[b])
worst = min((v, y, k) for k in net for y, v in net[k].items())
on23 = net["ON"][2023]; second = sorted((v, y, k) for k in net for y, v in net[k].items())[1]
print("M1", dict(c1), "changes", ch1, "worst", worst, "2nd", second, "last", L1[PER[-1]])
assert worst == (-46429, 1977, "QC") and second == (on23, 2023, "ON") and c1.most_common(1)[0][0] == "ON" and len(c1) == 5
assert L1[PER[-1]] == "ON"
NAME8 = {**P10, "YT": "Yukon", "NT+NU": "Northwest Territories and Nunavut", "NT": "Northwest Territories", "NU": "Nunavut"}
ix = lambda y: y - PER[0]
write("canadians-leave", {k: {str(y): {"v": v} for y, v in net[k].items()} for k in net}, {k: NAME8[k] for k in net}, dict(
    id="short-m1-canadians-leave", title="Which province do Canadians leave? Every year since 1971", years=[PER[0], PER[-1]], top=6, order="asc", signed=True, barAbs=True,
    noun="province", kicker="Lost to other provinces, minus gained from them", short=SHORTP,
    hook=dict(seconds=3.0, question="Which province do Canadians <em>leave</em> the most?"),
    colors={"Quebec": ICE, "Ontario": PINK, "Saskatchewan": MINT, "Alberta": SKY, "British Columbia": LILAC},
    plan=[
        dict(kind="run", to=1.2, s=3.0, ease="linear"),
        dict(kind="run", to=ix(1977), s=3.2, ease="inout"),
        dict(kind="beat", s=3.2, kicker="1977–78 · the most any province has lost", big=signed(worst[0]), line="people from <em>Quebec</em> to the rest of Canada", focus=["Quebec"], sfx="hit", cardTop=720),
        dict(kind="run", to=ix(2022), s=10.0, ease="linear"),
        dict(kind="run", to=ix(2023), s=1.2, ease="inout"),
        dict(kind="beat", s=3.2, kicker="2023–24 · the second-most ever", big=signed(on23), line="from <em>Ontario</em>", focus=["Ontario"], sfx="hit", cardTop=720),
        dict(kind="run", to=ix(PER[-1]), s=1.6, ease="out"),
        dict(kind="summary", s=4.2),
        dict(kind="loop", s=0.8),
    ],
    summary=dict(country="Ontario", chartCaption=f"Ontario, {PER[0]}–{PER[-1]} (below the line = lost people)", kicker=f"{len(c1)} provinces have been #1", big=f"{c1['ON']} yrs",
                 line=f"<em>Ontario</em> lost the most in {c1['ON']} of {len(PER)} years. Quebec {c1['QC']}.", sub="Did you leave yours? 👇"),
    between="Between cards, the year counts up; the box shows the province with the largest net loss to other provinces that year. Bar length = size of the loss.",
    note=f"<b>Source:</b> Statistics Canada, table 17-10-0045-01, interprovincial migrants, July 1 to June 30 ({PER[0]} = July {PER[0]} to June {PER[0] + 1}; last: {PER[-1]}–{str(PER[-1] + 1)[2:]}). Net = departures to other provinces minus arrivals from them. Bars glide between years as animation.",
    sources=["statcan_17100045"],
    method="Net interprovincial migration summed over the four quarters of each July–June year; each year's nets sum to zero (checked). Ranked lowest first; bar length is the size of the net loss.",
    figures=dict(leaders={str(y): L1[y] for y in PER}, counts=dict(c1), changes=ch1, worst=list(worst), second=list(second)),
    post=dict(title="Which province do Canadians leave? Every year since 1971",
              caption=f"Every year since 1971, one province loses the most people to the rest of Canada. 5 have been #1. Biggest ever: Quebec {signed(worst[0])} in 1977–78. Second: Ontario {signed(on23)} in 2023–24. Did you leave yours? 👇\n\nFree explorer, link in bio.\n\n#ontario #quebec #canada #moving #dataviz",
              desc_hook=f"Every year since 1971, one province loses the most people to the rest of Canada. Five different provinces have been #1.",
              x=f"Which province do Canadians leave most? Every year since 1971 (net interprovincial migration). Biggest loss ever: Quebec {signed(worst[0])} (1977–78). Second: Ontario {signed(on23)} (2023–24). Ontario has been #1 in {c1['ON']} of {len(PER)} years. StatCan 17-10-0045."),
))

# ======================================================================= M2: hardest city to rent in (lowest vacancy)
H = rd("housing/cities.json")["cities"]; VAC = {c["name"]: {int(y): v for y, v in c["vacancy"].items() if v is not None} for c in H}
Y0, Y1 = 1990, max(y for v in VAC.values() for y in v)
YR2 = range(Y0, Y1 + 1)
def lows(y): vals = {k: v[y] for k, v in VAC.items() if y in v}; m = min(vals.values()); return sorted(k for k in vals if vals[k] == m), m
L2 = {y: lows(y) for y in YR2}
cities2 = sorted({k for y in YR2 for k in L2[y][0]}); low_ever = min(L2[y][1] for y in YR2)
low_years = [(y, L2[y][0]) for y in YR2 if L2[y][1] == low_ever]
print("M2", len(cities2), "cities at #1 since", Y0, "lowest", low_ever, low_years, Y1, L2[Y1])
assert len(cities2) >= 15 and low_ever == 0.0 and low_years == [(2000, ["Barrie"]), (2007, ["Kelowna"])] and L2[Y1] == (["Greater Sudbury"], 1.3)
names2 = {f"C{i}": k for i, k in enumerate(sorted(VAC))}; code2 = {v: k for k, v in names2.items()}
ix2 = lambda y: y - Y0
write("hardest-to-rent", {code2[k]: {str(y): {"v": v} for y, v in VAC[k].items() if Y0 <= y <= Y1} for k in VAC}, names2, dict(
    id="short-m2-hardest-to-rent", title="Canada's hardest city to rent in, every year since 1990", years=[Y0, Y1], top=8, row=62, order="asc", valueFormat="pct1",
    noun="city", kicker="Apartment vacancy rate, October · lowest ranked #1", short={"Kitchener-Cambridge-Waterloo": "Kitchener–Waterloo", "Abbotsford-Mission": "Abbotsford", "Ottawa-Gatineau": "Ottawa–Gatineau", "St. Catharines-Niagara": "St. Catharines"},
    hook=dict(seconds=3.0, question="Which Canadian city is <em>hardest to rent</em> in?"),
    colors={"Kelowna": PINK, "Greater Sudbury": MINT, "Victoria": ICE, "Barrie": SKY, "Québec": LILAC},
    plan=[
        dict(kind="run", to=1.0, s=3.0, ease="linear"),
        dict(kind="run", to=ix2(2006), s=6.6, ease="linear"),
        dict(kind="run", to=ix2(2007), s=1.2, ease="inout"),
        dict(kind="beat", s=3.2, kicker="2007 · Kelowna", big="0.0%", line="Rounded, zero empty apartments. Only Barrie (2000) has matched it", focus=["Kelowna"], sfx="hit", cardTop=720),
        dict(kind="run", to=ix2(Y1), s=9.8, ease="linear"),
        dict(kind="beat", s=2.8, kicker=f"{Y1} · #1 now", big="Sudbury", line=f"<em>Greater Sudbury</em>, {L2[Y1][1]}%", focus=["Greater Sudbury"], cardTop=720),
        dict(kind="summary", s=4.2),
        dict(kind="loop", s=0.8),
    ],
    summary=dict(country="Greater Sudbury", chartCaption=f"Greater Sudbury vacancy rate, {Y0}–{Y1}", kicker=f"Since {Y0}", big=f"{len(cities2)}",
                 line="different cities have been the hardest to rent in", sub="Is yours worse? 👇"),
    between="Between cards, the year counts up; the box shows the city with the lowest apartment vacancy rate that year (ties shown together).",
    note=f"<b>Source:</b> CMHC Rental Market Survey via Statistics Canada table 34-10-0127-01: vacancy rate, apartments in structures of 6+ units, October, census metropolitan areas, {Y0}–{Y1}. Lowest ranked #1; ties shared. Bars glide between years as animation.",
    sources=["statcan_34100127"],
    method="CMHC October vacancy rates for privately initiated apartment structures of six units and over, by CMA, as published (one decimal). Ranked lowest first; ties for #1 are shown together. Cities with no published rate for a year are left out that year.",
    figures=dict(leaders={str(y): L2[y] for y in YR2}, cities_at_1=cities2, lowest=[low_ever, low_years]),
    post=dict(title="Canada's hardest city to rent in, every year since 1990",
              caption=f"Lowest apartment vacancy rate in Canada, every year since 1990: {len(cities2)} different cities have been #1. Record: Kelowna, 0.0% empty (2007). {Y1}: Greater Sudbury, {L2[Y1][1]}%. Is yours worse? 👇\n\nFree explorer, link in bio.\n\n#rent #housing #canada #sudbury #dataviz",
              desc_hook=f"The city with Canada's lowest apartment vacancy rate, every year since 1990. {len(cities2)} different cities have held #1.",
              x=f"Canada's hardest city to rent in, every year since 1990 (lowest apartment vacancy rate). {len(cities2)} different cities have been #1. Record low: Kelowna 0.0% (2007), matched only by Barrie (2000). {Y1}: Greater Sudbury {L2[Y1][1]}%. CMHC via StatCan 34-10-0127."),
))

# ======================================================================= M3: highest median after-tax income
inc = rd("housing/income.json")["data"]; YR3 = sorted(int(y) for y in inc["CAN"])
INC = {k: {y: inc[k][str(y)] for y in YR3 if inc[k].get(str(y)) is not None} for k in P10}
L3 = leaders(INC, YR3); c3 = collections.Counter(L3.values())
alone = lambda k, y: all(INC[k][y] > INC[j][y] for j in P10 if j != k)   # strictly #1 (2004 is an exact AB–ON tie, shown shared on screen)
on_run = [y for y in YR3 if 1984 <= y <= 2000]; ab_since = min(y for y in YR3 if all(alone("AB", z) for z in YR3 if z >= y))
print("M3", dict(c3), "AB every year since", ab_since, YR3[-1], INC["AB"][YR3[-1]], INC["ON"][YR3[-1]])
assert all(alone("ON", y) for y in on_run) and alone("AB", 1983) and alone("AB", 2001) and ab_since == 2005 and INC["AB"][2004] == INC["ON"][2004]
gap3 = INC["AB"][YR3[-1]] - max(INC[k][YR3[-1]] for k in P10 if k != "AB"); sec3 = sorted(P10, key=lambda k: -INC[k][YR3[-1]])[1]
ix3 = lambda y: y - YR3[0]
write("top-income", {k: {str(y): {"v": v} for y, v in INC[k].items()} for k in P10}, P10, dict(
    id="short-m3-top-income", title="Which province has the highest median income? Every year since 1976", years=[YR3[0], YR3[-1]], top=8, row=62,
    noun="province", kicker="Median after-tax income, families and singles · 2024 dollars", short=SHORTP, valuePrefix="$",
    hook=dict(seconds=3.0, question="Which province has the <em>highest income</em>?"),
    colors={"Alberta": PINK, "Ontario": ICE, "British Columbia": MINT},
    plan=[
        dict(kind="run", to=1.0, s=3.0, ease="linear"),
        dict(kind="run", to=ix3(2000), s=8.0, ease="linear"),
        dict(kind="beat", s=2.8, kicker="1984–2000", big="Ontario", line="#1 for 17 years straight", focus=["Ontario"], cardTop=720),
        dict(kind="run", to=ix3(ab_since), s=2.6, ease="inout"),
        dict(kind="beat", s=2.8, kicker=f"{ab_since}", big="Alberta", line="takes #1, and hasn't let go since", focus=["Alberta", "Ontario"], sfx="hit", cardTop=720),
        dict(kind="run", to=ix3(YR3[-1]), s=5.6, ease="linear"),
        dict(kind="summary", s=4.2),
        dict(kind="loop", s=0.8),
    ],
    summary=dict(country="Alberta", chartCaption=f"Alberta median after-tax income, {YR3[0]}–{YR3[-1]} (2024 dollars)", kicker=f"{YR3[-1]} · Alberta ahead of {SHORTP.get(P10[sec3], P10[sec3])} by", big=f"${gap3:,.0f}",
                 line=f"<em>Alberta</em> #1 {YR3[-1] - ab_since + 1} years in a row", sub="Does that match your paycheque? 👇"),
    between="Between cards, the year counts up; the box shows the province with the highest median after-tax income that year.",
    note=f"<b>Source:</b> Statistics Canada, table 11-10-0190-01, median after-tax income of economic families and persons not in an economic family, {YR3[0]}–{YR3[-1]}, 2024 constant dollars. Survey changes in 1993 and 2012. Bars glide between years as animation.",
    sources=["statcan_11100190"],
    method="Median after-tax income, economic families and persons not in an economic family, 2024 constant dollars, as published. Survey of Consumer Finances 1976–1992, SLID 1993–2011, Canadian Income Survey 2012 on (series breaks).",
    figures=dict(leaders={str(y): L3[y] for y in YR3}, counts=dict(c3), ab_since=ab_since, latest={k: INC[k][YR3[-1]] for k in P10}),
    post=dict(title="Highest median income by province, every year since 1976",
              caption=f"Ontario had Canada's highest median after-tax income 17 years straight (1984–2000). Alberta has been #1 every year since {ab_since}. {YR3[-1]}: Alberta ahead by ${gap3:,.0f}. Match your paycheque? 👇\n\nFree explorer, link in bio.\n\n#alberta #ontario #income #canada #dataviz",
              desc_hook=f"The province with Canada's highest median after-tax income, every year since 1976 (2024 dollars).",
              x=f"Highest median after-tax income by province, 1976–{YR3[-1]} (2024 $). Ontario #1 for 17 straight years (1984–2000); Alberta #1 every year since {ab_since}, ahead by ${gap3:,.0f} in {YR3[-1]}. StatCan 11-10-0190."),
))

# ======================================================================= M4: oldest province (median age)
age = rd("demography/age.json"); A = age["data"]; YR4 = sorted(int(y) for y in A["CAN"])
MED = {k: {y: A[k][str(y)]["median"] for y in YR4} for k in P10}
L4 = leaders(MED, YR4); c4 = collections.Counter(L4.values())
young71 = min(P10, key=lambda k: MED[k][YR4[0]])
alone4 = lambda k, y: all(MED[k][y] > MED[j][y] for j in P10 if j != k)
nl_first = min(y for y in YR4 if all(alone4("NL", z) for z in YR4 if z >= y))   # 2005 is an NL–NS tie (shown shared on screen)
print("M4", dict(c4), "youngest 1971", young71, MED["NL"][YR4[0]], "NL first #1", nl_first, YR4[-1], MED["NL"][YR4[-1]])
assert young71 == "NL" and nl_first == 2006 and MED["NL"][2005] == MED["NS"][2005] and YR4[-1] >= age["prelim_from"]
ix4 = lambda y: y - YR4[0]
write("oldest-province", {k: {str(y): {"v": v} for y, v in MED[k].items()} for k in P10}, P10, dict(
    id="short-m4-oldest-province", title="Canada's oldest province, every year since 1971", years=[YR4[0], YR4[-1]], top=10, row=50, valueFormat="dec1",
    noun="province", kicker="Median age, July 1 each year", short=SHORTP,
    hook=dict(seconds=3.0, question="Which province is <em>the oldest</em>?"),
    colors={"Newfoundland and Labrador": PINK, "British Columbia": ICE, "Quebec": MINT, "Nova Scotia": SKY},
    plan=[
        dict(kind="run", to=0.2, s=2.0, ease="linear"),
        dict(kind="beat", s=3.0, kicker=f"{YR4[0]}", big="Youngest", line=f"<em>Newfoundland</em>: median age {MED['NL'][YR4[0]]:.1f}, last of 10", focus=["Newfoundland and Labrador"], cardTop=720, instant=False),
        dict(kind="run", to=ix4(nl_first), s=10.0, ease="linear"),
        dict(kind="beat", s=3.0, kicker=f"{nl_first}", big="Oldest", line="<em>Newfoundland</em> alone at #1. Every year since.", focus=["Newfoundland and Labrador"], sfx="hit", cardTop=720),
        dict(kind="run", to=ix4(YR4[-1]), s=5.0, ease="linear"),
        dict(kind="summary", s=4.2),
        dict(kind="loop", s=0.8),
    ],
    summary=dict(country="Newfoundland and Labrador", chartCaption=f"Newfoundland median age, {YR4[0]}–{YR4[-1]}", kicker=f"Newfoundland, {YR4[0]} → {YR4[-1]}", big=f"+{MED['NL'][YR4[-1]] - MED['NL'][YR4[0]]:.1f}",
                 line=f"years: median age {MED['NL'][YR4[0]]:.1f} → <em>{MED['NL'][YR4[-1]]:.1f}</em>. Youngest to oldest.", sub="Why do you think? 👇"),
    between="Between cards, the year counts up; the box shows the province with the highest median age that year.",
    note=f"<b>Source:</b> Statistics Canada, table 17-10-0005-01, population estimates on July 1 by age, {YR4[0]}–{YR4[-1]} ({YR4[-1]} preliminary). Median age as published. Bars glide between years as animation.",
    sources=["statcan_17100005"],
    method="Median age as published by Statistics Canada in table 17-10-0005-01 (the 'Median age' row), July 1 each year. The latest year is preliminary.",
    figures=dict(leaders={str(y): L4[y] for y in YR4}, counts=dict(c4), nl={str(y): MED["NL"][y] for y in YR4}),
    post=dict(title="Canada's oldest province, every year since 1971",
              caption=f"In {YR4[0]}, Newfoundland was Canada's youngest province (median age {MED['NL'][YR4[0]]:.1f}). Since {nl_first} it's been the oldest. Now: {MED['NL'][YR4[-1]]:.1f}. Why do you think? 👇\n\nFree explorer, link in bio.\n\n#newfoundland #canada #aging #demographics #dataviz",
              desc_hook=f"In {YR4[0]} Newfoundland was Canada's youngest province. Since {nl_first} it has been the oldest.",
              x=f"Canada's oldest province by median age, {YR4[0]}–{YR4[-1]}. Newfoundland went from youngest ({MED['NL'][YR4[0]]:.1f} in {YR4[0]}) to oldest (#1 every year since {nl_first}; {MED['NL'][YR4[-1]]:.1f} now). StatCan 17-10-0005."),
))

# ======================================================================= M5: most babies per 1,000 people
comp = rd("explorer/components.json")["data"]; pop = rd("population.json"); D = pop["dates"]; S = pop["series"]
YR5 = sorted(int(y) for y in comp["CAN"] if f"{y}-07-01" in D)
BR = {k: {y: round(comp[k][str(y)]["births"] / float(S[k][D.index(f"{y}-07-01")]) * 1000, 2) for y in YR5} for k in P10}   # 2 decimals: no ties for #1 or last (checked)
L5 = leaders(BR, YR5); c5 = collections.Counter(L5.values())
for y in YR5:
    v = sorted(BR[k][y] for k in P10); assert v[-1] != v[-2] and v[0] != v[1], y
nl_last = [y for y in YR5 if min(P10, key=lambda k: (BR[k][y], k)) == "NL"]
print("M5", dict(c5), "NL #1", [y for y in YR5 if L5[y] == "NL"], "NL last", len(nl_last), YR5[-1], L5[YR5[-1]], BR[L5[YR5[-1]]][YR5[-1]])
assert L5[YR5[0]] == "NL" and c5.most_common(1)[0][0] == "AB" and len(nl_last) >= 30 and L5[YR5[-1]] == "AB"
ix5 = lambda y: y - YR5[0]
write("most-babies", {k: {str(y): {"v": v} for y, v in BR[k].items()} for k in P10}, P10, dict(
    id="short-m5-most-babies", title="Which province has the most babies? Every year since 1971", years=[YR5[0], YR5[-1]], top=10, row=50, valueFormat="dec2",
    noun="province", kicker="Births per 1,000 people, July to June", short=SHORTP,
    hook=dict(seconds=3.0, question="Which province has the <em>most babies</em>?"),
    colors={"Newfoundland and Labrador": PINK, "Alberta": ICE, "Saskatchewan": MINT},
    plan=[
        dict(kind="run", to=0.2, s=2.0, ease="linear"),
        dict(kind="beat", s=3.0, kicker=f"{YR5[0]}–{str(YR5[0] + 1)[2:]}", big=f"{BR['NL'][YR5[0]]:.2f}", line="births per 1,000 in <em>Newfoundland</em>. #1 in Canada", focus=["Newfoundland and Labrador"], cardTop=720),
        dict(kind="run", to=ix5(1995), s=8.0, ease="linear"),
        dict(kind="beat", s=2.8, kicker="Now look at the bottom", big="Last", line=f"<em>Newfoundland</em>: fewest births per person in {len(nl_last)} of {len(YR5)} years", focus=["Newfoundland and Labrador"], cardTop=720),
        dict(kind="run", to=ix5(YR5[-1]), s=7.0, ease="linear"),
        dict(kind="summary", s=4.2),
        dict(kind="loop", s=0.8),
    ],
    summary=dict(country="Alberta", chartCaption=f"Alberta births per 1,000 people, {YR5[0]}–{YR5[-1]}", kicker=f"#1 most often", big=f"{c5['AB']} yrs",
                 line=f"<em>Alberta</em>, out of {len(YR5)}. Saskatchewan {c5['SK']}.", sub="How many siblings do you have? 👇"),
    between="Between cards, the year counts up; the box shows the province with the most births per 1,000 people that year.",
    note=f"<b>Source:</b> Statistics Canada, tables 17-10-0008-01 (births, July 1 to June 30) and 17-10-0009-01 (population on July 1), {YR5[0]}–{YR5[-1]}. Rate = births in the year starting July 1 ÷ population on that July 1 × 1,000, two decimals. Bars glide between years as animation.",
    sources=["statcan_17100008", "statcan_17100009"],
    method="Births from the components of growth (July 1 of year Y to June 30 of Y+1) divided by the July 1, Y population estimate, times 1,000, rounded to two decimals (no ties for #1 or last). Recent years are preliminary.",
    figures=dict(leaders={str(y): L5[y] for y in YR5}, counts=dict(c5), nl_last_years=len(nl_last)),
    post=dict(title="Which province has the most babies? Every year since 1971",
              caption=f"In 1971, Newfoundland had the most births per person in Canada ({BR['NL'][YR5[0]]:.2f} per 1,000). It's been last in {len(nl_last)} of {len(YR5)} years since. Alberta has been #1 {c5['AB']} times. How many siblings do you have? 👇\n\nFree explorer, link in bio.\n\n#alberta #newfoundland #canada #babies #dataviz",
              desc_hook=f"The province with the most births per 1,000 people, every year since 1971.",
              x=f"Most births per 1,000 people by province, {YR5[0]}–{YR5[-1]}. Newfoundland #1 in {YR5[0]} ({BR['NL'][YR5[0]]:.2f}), then last in {len(nl_last)} of {len(YR5)} years. Alberta #1 {c5['AB']} times. StatCan 17-10-0008, 17-10-0009."),
))
(ROOT / "shorts2/out/main_races_copy.json").write_text(json.dumps({k: v["post"] for k, v in OUT.items()}, indent=1, ensure_ascii=False))

# ======================================================================= M6: fastest-growing province (year-end, Dec 31)
YP = [int(d[:4]) for d in D if d.endswith("-07-01")]; YR6 = YP[1:]
pv = lambda k, y: float(S[k][D.index(f"{y}-07-01")])
GR = {k: {y: round((pv(k, y) / pv(k, y - 1) - 1) * 100, 2) for y in YR6} for k in P10}
top6 = lambda y: sorted(P10, key=lambda k: -GR[k][y])
L6 = {y: top6(y)[0] for y in YR6}
alone6 = lambda y: GR[top6(y)[0]][y] > GR[top6(y)[1]][y]
c6 = collections.Counter(L6[y] for y in YR6 if alone6(y)); pe_run = [y for y in YR6 if alone6(y) and L6[y] == "PE"]
rec6 = max(((GR[k][y], y, k) for k in P10 for y in YR6 if y >= 2000)); last6 = YR6[-1]
print("M6", dict(c6), "ties", [y for y in YR6 if not alone6(y)], "PEI", pe_run, "record since 2000", rec6, last6, L6[last6], GR[L6[last6]][last6])
assert c6.most_common(1)[0][0] == "AB" and [y for y in pe_run if y >= 2019] == [2019, 2020, 2021, 2022] and rec6[1:] == (2024, "AB") and L6[last6] == "AB" and alone6(last6)
assert last6 >= 2025   # latest July 1 estimates are preliminary (said in the note)
ix6 = lambda y: y - YR6[0]
write("fastest-province", {k: {str(y): {"v": v} for y, v in GR[k].items()} for k in P10}, P10, dict(
    id="short-m6-fastest-province", title=f"Canada's fastest-growing province, every year since {YR6[0]}", years=[YR6[0], last6], top=10, row=50, valueFormat="pct2",
    noun="province", kicker="Population growth in one year, July 1 to July 1", short=SHORTP,
    hook=dict(seconds=3.0, question="Which province is <em>growing fastest</em>?"),
    colors={"Alberta": PINK, "British Columbia": ICE, "Prince Edward Island": MINT, "Ontario": SKY},
    plan=[
        dict(kind="run", to=1.0, s=3.0, ease="linear"),
        dict(kind="run", to=ix6(2018), s=10.0, ease="linear"),
        dict(kind="run", to=ix6(2022), s=2.4, ease="linear"),
        dict(kind="beat", s=2.8, kicker="2019–2022", big="P.E.I.", line="#1 four years in a row. The smallest province", focus=["Prince Edward Island"], cardTop=720),
        dict(kind="run", to=ix6(2024), s=1.6, ease="inout"),
        dict(kind="beat", s=3.0, kicker="2024 · fastest of any province since 2000", big=f"{rec6[0]:.2f}%", line="<em>Alberta</em>, in one year", focus=["Alberta"], sfx="hit", cardTop=720),
        dict(kind="run", to=ix6(last6), s=1.6, ease="out"),
        dict(kind="summary", s=4.2),
        dict(kind="loop", s=0.8),
    ],
    summary=dict(country="Alberta", chartCaption=f"Alberta's growth each year, {YR6[0]}–{last6}", kicker=f"{last6}: Alberta again", big=f"{c6['AB']} yrs",
                 line=f"<em>Alberta</em> #1 in {c6['AB']} years since {YR6[0]}. B.C. {c6['BC']}.", sub="Who takes 2027? 👇"),
    between="Between cards, the year counts up; the box shows the province whose population grew fastest in the year to July 1 (ties shown together).",
    note=f"<b>Source:</b> Statistics Canada, table 17-10-0009-01, population estimates on July 1, {YR6[0] - 1}–{last6} (recent years preliminary). Growth = July 1 to July 1. Bars glide between years as animation.",
    sources=["statcan_17100009"],
    method="Growth for year Y is the July 1 population estimate for Y divided by July 1 of Y−1, minus one, rounded to 2 decimals. Ranked highest first; ties for #1 shown together and not counted as anyone's year. Recent estimates are preliminary.",
    figures=dict(leaders={str(y): L6[y] for y in YR6}, counts=dict(c6), record_since_2000=list(rec6)),
    post=dict(title="Canada's fastest-growing province, every year since 1972",
              caption=f"Alberta has been Canada's fastest-growing province {c6['AB']} times since {YR6[0]}. P.E.I. took it 4 years straight (2019–22). Record since 2000: Alberta {rec6[0]:.2f}% (2024). {last6}: Alberta again. Who takes 2027? 👇\n\nFree explorer, link in bio.\n\n#alberta #pei #bc #canada #dataviz",
              desc_hook=f"The province whose population grew fastest, every year since {YR6[0]}.",
              x=f"Canada's fastest-growing province, {YR6[0]}–{last6}: Alberta #1 {c6['AB']} times, B.C. {c6['BC']}. P.E.I. 4 straight (2019–22). Fastest since 2000: Alberta {rec6[0]:.2f}% (2024). StatCan 17-10-0009 (recent years preliminary)."),
))
(ROOT / "shorts2/out/main_races_copy.json").write_text(json.dumps({k: v["post"] for k, v in OUT.items()}, indent=1, ensure_ascii=False))
