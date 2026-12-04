"""History route Shorts (2026-12-04): one story from shorts2/journeys.json + web/data/journeys/<id>.json, ~36 s, music only.

  python3 shorts2/journey.py --make <id> <out-cues.json>     # timings, cards and every number, computed and checked
  python3 shorts2/journey.py <cues.json> <out.mp4> [--stills t1,t2,...]

A marker travels the route stop to stop. Video time per leg mixes the leg's share of the distance and of the days, so
long waits (sieges, winters) still pass visibly; the date chip shows the date the marker stands for, and while a card
is up the clock pauses. Odometer: "route" = distance along the drawn line; "stops" = published distances at the stops,
interpolated between them; none = no odometer.
"""
import datetime as dt, json, math, subprocess, sys
from pathlib import Path
from PIL import Image, ImageDraw
sys.path.insert(0, str(Path(__file__).resolve().parent))
import migration as MG
from style import font

ROOT = Path(__file__).resolve().parents[1]
CFG = json.loads((ROOT / "shorts2/journeys.json").read_text())
W, H, FPS, SS, MAP_Y, MAP = MG.W, MG.H, MG.FPS, MG.SS, MG.MAP_Y, MG.MAP
MON = MG.MON
HOOK, RUN, CARD, END1, END2 = 3.0, 24.0, 2.4, 3.4, 3.0   # RUN grows with the number of cards (at least 9 s of movement)
f_lab = font("mono", 22, 600)
_R = [(0, 1.0), (0.12, 0.76), (0.24, 0.84), (0.19, 0.48), (0.38, 0.66), (0.43, 0.57), (0.62, 0.62), (0.55, 0.42), (0.64, 0.37),
      (0.36, 0.15), (0.41, 0.05), (0.06, 0.10), (0.06, -0.22), (0.0, -0.22)]
LEAF = [(x, y - 0.35) for x, y in _R] + [(-x, y - 0.35) for x, y in reversed(_R[1:-1])]   # simplified flag maple leaf, centred


def day(d):
    y, m, dd = map(int, d.split("-")); return dt.date(y, m, dd).toordinal()


def chip_text(cfg, o):
    x = dt.date.fromordinal(int(round(o)))
    return f"{MON[x.month - 1]} {x.year}" if cfg["chip"] == "month" else f"{MON[x.month - 1]} {x.day}, {x.year}"


def timeline(cfg, st):
    """Events: list of (t0, t1, kind, leg/stop index). Move legs get time from distance+days shares; carded stops pause."""
    S = st["stops"]; R = st["route"]; n = len(S)
    dist = [R[S[i]["i"]][2] - R[S[i - 1]["i"]][2] for i in range(1, n)]
    days = [day(cfg["stops"][i]["d"]) - day(cfg["stops"][i - 1]["d"]) for i in range(1, n)]
    assert all(g >= 0 for g in days), "stops out of date order"
    D, G = max(1e-9, sum(dist)), max(1e-9, sum(days))
    w = [0.0 if cfg["stops"][i + 1].get("jump") else 0.55 * dist[i] / D + 0.45 * days[i] / G for i in range(n - 1)]
    cards = [i for i, s in enumerate(cfg["stops"]) if s.get("card")]
    move = max(RUN - CARD * len(cards), 9.0)
    W_ = sum(w); legs = [max(0.25, move * x / W_) if not cfg["stops"][i + 1].get("jump") else 0.6 for i, x in enumerate(w)]
    k = move / sum(legs); legs = [x * k for x in legs]
    ev, t = [], HOOK
    if 0 in cards: ev.append((t, t + CARD, "card", 0)); t += CARD
    for i in range(1, n):
        ev.append((t, t + legs[i - 1], "move", i)); t += legs[i - 1]
        if i in cards: ev.append((t, t + CARD, "card", i)); t += CARD
    return ev, t


def state(t, cfg, st, ev):
    """Where the marker is (route index as float), the date (ordinal) and the stop index of the card shown, at time t."""
    S = st["stops"]
    if t < ev[0][0]: return S[0]["i"], day(cfg["stops"][0]["d"]), None
    for t0, t1, kind, i in ev:
        if t0 <= t < t1:
            if kind == "card": return S[i]["i"], day(cfg["stops"][i]["d"]), i
            f = MG.ease((t - t0) / (t1 - t0)) if t1 - t0 > 1.2 else (t - t0) / (t1 - t0)
            a, b = S[i - 1]["i"], S[i]["i"]
            if cfg["stops"][i].get("jump"): pos = a if f < 0.5 else b
            else:   # move along the drawn line at constant speed within the leg
                R = st["route"]; k0, k1 = R[a][2], R[b][2]; target = k0 + (k1 - k0) * f; pos = a
                while pos < b and R[pos + 1][2] <= target: pos += 1
                if pos < b and R[pos + 1][2] > R[pos][2]: pos += (target - R[pos][2]) / (R[pos + 1][2] - R[pos][2])
            d0, d1 = day(cfg["stops"][i - 1]["d"]), day(cfg["stops"][i]["d"])
            return pos, d0 + (d1 - d0) * f, None
    return S[-1]["i"], day(cfg["stops"][-1]["d"]), None


def odo(pos, cfg, st):
    R = st["route"]; i = int(pos); fr = pos - i; j = min(i + 1, len(R) - 1)
    km = R[i][2] + (R[j][2] - R[i][2]) * fr
    if cfg["odometer"] == "stops":   # published distance at the stops, interpolated by share of the drawn leg
        S = st["stops"]
        for a, b, sa, sb in zip(S, S[1:], cfg["stops"], cfg["stops"][1:]):
            ka, kb = st["route"][a["i"]][2], st["route"][b["i"]][2]
            if ka <= km <= kb and kb > ka: return sa["km"] + (sb["km"] - sa["km"]) * (km - ka) / (kb - ka)
        return cfg["stops"][-1]["km"] if km >= st["route"][S[-1]["i"]][2] else 0
    return km


def rnd(km): return int(round(km, -2)) if km >= 10000 else int(round(km, -1))


def make(sid, out):
    cfg = CFG[sid]; st = json.loads((ROOT / f"web/data/journeys/{sid}.json").read_text())
    ev, t_end = timeline(cfg, st)
    total_km = odo(len(st["route"]) - 1, cfg, st) if cfg["odometer"] else None
    days = day(cfg["stops"][-1]["d"]) - day(cfg["stops"][0]["d"])
    e = cfg["end"]
    if e.get("big"): big = e["big"]
    elif e.get("big_days"): big = f"{days:,} days"
    else: big = f"{rnd(total_km):,} km"
    cards = [dict(t0=0.0, t1=HOOK, kick=f"{cfg['title']}, {cfg['years']}", big=cfg["hook"])]
    for t0, t1, kind, i in ev:
        if kind == "card": cards.append(dict(t0=round(t0, 3), t1=round(t1, 3), **cfg["stops"][i]["card"]))
    cards.append(dict(t0=round(t_end + 0.3, 3), t1=round(t_end + 0.3 + END1, 3), kick=e["kick"], big=big, sub=e.get("sub")))
    cards.append(dict(t0=round(t_end + 0.5 + END1, 3), t1=round(t_end + 0.5 + END1 + END2, 3), kick=cfg["end_q"], big="Comment below"))
    dur = round(t_end + 0.5 + END1 + END2, 2)
    cues = dict(story=sid, kind="journey", duration=dur, mode=cfg["mode"], music=cfg["music"], voice="/nonexistent/none.wav", bed="steady",
                cards=cards, checks=dict(total_km=total_km, days=days, end_big=big), credit=cfg["credit"])
    Path(out).write_text(json.dumps(cues, indent=1, ensure_ascii=False))
    print(f"wrote {out}: {dur:.1f} s, {len(cards)} cards, end card '{big}'" + (f", drawn {st['km_total']:,.0f} km" if cfg["odometer"] == "route" else ""))


def setup(cues):
    cfg = CFG[cues["story"]]; MG.theme(cfg["mode"])
    global f_lab; f_lab = font("sc" if cfg["mode"] == "expedition" else "mono", 22 if cfg["mode"] != "expedition" else 24, 600)
    st = json.loads((ROOT / f"web/data/journeys/{cues['story']}.json").read_text())
    ev, t_end = timeline(cfg, st)
    if cfg["odometer"] == "route": assert abs(odo(len(st["route"]) - 1, cfg, st) - cues["checks"]["total_km"]) < 1e-6   # numbers on cards = data
    base, P, k = MG.draw_base(st)
    return cfg, st, ev, base, P, k


def frame(t, cues, cfg, st, ev, base, P, k):
    pos, o, card_i = state(t, cfg, st, ev)
    R = st["route"]; i_now = int(pos)
    lay = Image.new("RGBA", (MAP * SS, MAP * SS), (0, 0, 0, 0)); dl = ImageDraw.Draw(lay)
    # the route so far, broken at jumps and at the map seam
    pts = [(R[j][0], R[j][1], R[j][3]) for j in range(0, i_now + 1)]
    fr = pos - i_now
    if fr > 0 and i_now + 1 < len(R) and not R[i_now + 1][3]:
        pts.append((R[i_now][0] + (R[i_now + 1][0] - R[i_now][0]) * fr, R[i_now][1] + (R[i_now + 1][1] - R[i_now][1]) * fr, 0))
    runs, cur = [], []
    for x, y, b in pts:
        if b and cur: runs.append(cur); cur = []
        cur.append(P(x, y))
    if cur: runs.append(cur)
    for r in runs:
        if len(r) < 2: continue
        if MG.DASHED: MG.dash(dl, r, (*MG.PINK, 255), 5 * SS, 16 * SS, 10 * SS)
        else: dl.line(r, fill=(*MG.PINK, 235), width=5 * SS, joint="curve")
    # stops reached so far: a ring and (for carded stops) the name, once per place
    seen = set()
    for s, sc in zip(st["stops"], cfg["stops"]):
        if s["i"] > pos + 1e-6 or s["n"] in seen: continue
        seen.add(s["n"]); x, y = P(s["x"], s["y"]); r = 7 * SS
        dl.ellipse([x - r, y - r, x + r, y + r], outline=(*MG.INK, 230), width=2 * SS, fill=(*MG.HALO, 220))
    # the marker
    x0, y0 = R[i_now][0], R[i_now][1]
    if fr > 0 and i_now + 1 < len(R): x0 += (R[i_now + 1][0] - x0) * fr; y0 += (R[i_now + 1][1] - y0) * fr
    x, y = P(x0, y0); r = 12 * SS
    if cfg["mode"] == "canada":   # a maple leaf for Terry
        sc = 30 * SS; leaf = [(x + px * sc, y - py * sc) for px, py in LEAF]
        dl.polygon([(x + px * sc * 1.18, y - py * sc * 1.18 + 0.05 * sc) for px, py in LEAF], fill=(*MG.HALO, 235))
        dl.polygon(leaf, fill=(*MG.PINK, 255))
    else:
        dl.ellipse([x - r - 3 * SS, y - r - 3 * SS, x + r + 3 * SS, y + r + 3 * SS], fill=(*MG.HALO, 230))
        dl.ellipse([x - r, y - r, x + r, y + r], fill=(*MG.PINK, 255))
    lay = lay.resize((MAP, MAP), Image.LANCZOS)
    mp = base.convert("RGBA"); mp.alpha_composite(lay)
    img = Image.new("RGB", (W, H), MG.BG); img.paste(mp.convert("RGB"), (0, MAP_Y)); d = ImageDraw.Draw(img, "RGBA")
    # stop names (screen space, after downsampling, so they stay crisp); later stops first so the current one wins a clash
    seen, boxes = set(), []
    reached = [s for s in st["stops"] if s["i"] <= pos + 1e-6]
    for s in reversed(reached):
        if s["n"] in seen: continue
        seen.add(s["n"]); sx, sy = P(s["x"], s["y"]); sx, sy = sx / SS, sy / SS + MAP_Y
        if not (20 < sx < W - 20 and MAP_Y + 140 < sy < MAP_Y + MAP - 20): continue
        tw = d.textlength(s["n"], font=f_lab); lx = min(max(sx + 14, 10), W - tw - 10) if sx < W - tw - 30 else sx - 14 - tw
        box = (lx - 6, sy - 15, lx + tw + 6, sy + 15)
        if any(box[0] < b[2] and b[0] < box[2] and box[1] < b[3] and b[1] < box[3] for b in boxes): continue   # no overlapping names
        boxes.append(box)
        d.rounded_rectangle(list(box), 8, fill=(*MG.GLASS[:3], 170))
        d.text((lx, sy), s["n"], font=f_lab, fill=MG.INK, anchor="lm")
    # chips: date (right), odometer (left)
    lab = chip_text(cfg, o); tw = d.textlength(lab, font=MG.f_date)
    d.rounded_rectangle([W - 60 - tw, MAP_Y + 24, W - 30, MAP_Y + 124], 22, fill=(*MG.GLASS[:3], 215)); d.text((W - 45 - tw / 2, MAP_Y + 74), lab, font=MG.f_date, fill=MG.INK, anchor="mm")
    if cfg["odometer"]:
        km = odo(pos, cfg, st); lab = f"{int(km):,} km"; tw = d.textlength(lab, font=MG.f_date)
        d.rounded_rectangle([30, MAP_Y + 24, 60 + tw, MAP_Y + 124], 22, fill=(*MG.GLASS[:3], 215)); d.text((45 + tw / 2, MAP_Y + 74), lab, font=MG.f_date, fill=MG.INK, anchor="mm")
    for km_ in (1, 2, 5, 10, 20, 50, 100, 200, 500, 1000, 2000, 5000):
        if km_ * k / SS > 90: break
    d.rectangle([60, MAP_Y + MAP - 46, 60 + km_ * k / SS, MAP_Y + MAP - 40], fill=MG.INK); d.text((60, MAP_Y + MAP - 58), f"{km_:,} km", font=MG.f_src, fill=MG.INK, anchor="ls")
    if MG.DASHED: MG.compass(d, W - 110, MAP_Y + MAP - 110, 62)
    for c in cues["cards"]:
        if c["t0"] <= t < c["t1"]:
            a = min(1, (t - c["t0"]) / 0.25 if c["t0"] > 0 else 1, (c["t1"] - t) / 0.25); MG.card(d, c, a)
    words, lines = cues["credit"].split(" "), [""]
    for w_ in words:
        if d.textlength((lines[-1] + " " + w_).strip(), font=MG.f_src) > W - 120: lines.append("")
        lines[-1] = (lines[-1] + " " + w_).strip()
    if "approx" not in cues["credit"] and "drawn" not in cues["credit"]: lines.append("Lines between dated stops are drawn by hand and approximate")
    for j, l in enumerate(lines): d.text((W // 2, H - 178 + j * 28), l, font=MG.f_src, fill=MG.INK3, anchor="mm")
    if t > cues["duration"] - 0.4:
        first = frame(0.0, {**cues, "duration": 1e9}, cfg, st, ev, base, P, k); img = Image.blend(img, first, MG.ease((t - (cues["duration"] - 0.4)) / 0.4))
    return img


def main():
    if sys.argv[1] == "--make": make(sys.argv[2], sys.argv[3]); return
    cues = json.loads(Path(sys.argv[1]).read_text()); out = sys.argv[2]
    cfg, st, ev, base, P, k = setup(cues)
    if "--stills" in sys.argv:
        for t in [float(x) for x in sys.argv[sys.argv.index("--stills") + 1].split(",")]: frame(t, cues, cfg, st, ev, base, P, k).save(f"{out}_{t:05.1f}.png")
        return
    p = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
                          "-c:v", "libx264", "-preset", "veryfast", "-crf", "18", "-pix_fmt", "yuv420p", out], stdin=subprocess.PIPE)
    for i in range(int(round(cues["duration"] * FPS))): p.stdin.write(frame(i / FPS, cues, cfg, st, ev, base, P, k).tobytes())
    p.stdin.close(); p.wait(); print("wrote", out)


if __name__ == "__main__":
    main()
