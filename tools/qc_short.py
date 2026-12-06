"""Quality check for a Short before it goes in the queue: PASS, REVIEW or FAIL, with findings (2026-12-06).

  python3 tools/qc_short.py <video.mp4> [--cues <cues.json>] [--copy <post_copy.json> --key <num>] [--tiktok "<title>|<caption>"] [--json out.json]

Checks (each finding says which rule and what to do):
  format      1080x1920, H.264, yuv420p, 30 fps, every frame present
  length      15-60 s (outside: REVIEW; no length is assumed best, the scorecard decides)
  audio       a track exists; integrated loudness -18..-14 LUFS; true peak <= -1 dBTP; loudness range <= 3 LU (steady bed rule)
  frames      first frame not blank (the hook must be on frame 1), last frame not black
  safe zone   (cues of the map-story engine) every hook, number, card, question, call to action and source stamp inside
              x 60..960, y 160..1440. TikTok and YouTube publish no exact organic safe zone; these margins follow the
              conservative third-party guides (bottom ~480 px for caption and username, right ~120 px for the buttons).
              The full credit line may sit lower: it is repeated in every post description.
  hook        words on screen in the first 2.5 s; at most 8 words; the first key number by 14 s
  source      a source credit or stamp on screen
  copy        X <= 280 characters, YouTube title <= 100, TikTok title <= 90, caption <= 2200; every number in the post
              text also appears on screen or in the cue file's checked facts (else REVIEW: a number nobody checked)
  duplicate   difference hashes of three frames against every Short already checked (exports/qc/hashes.json)
"""
import argparse, json, re, subprocess, sys
from pathlib import Path
import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
HASHES = ROOT / "exports/qc/hashes.json"
SAFE = dict(x0=60, x1=960, y0=160, y1=1440)
CRITICAL = {"hook", "text", "card", "question", "cta", "stamp"}


def probe(v):
    j = json.loads(subprocess.run(["ffprobe", "-v", "error", "-show_streams", "-show_format", "-of", "json", v], capture_output=True, text=True, check=True).stdout)
    vs = next(s for s in j["streams"] if s["codec_type"] == "video"); a = [s for s in j["streams"] if s["codec_type"] == "audio"]
    num, den = map(int, vs["r_frame_rate"].split("/"))
    return dict(w=vs["width"], h=vs["height"], codec=vs["codec_name"], pix=vs.get("pix_fmt"), fps=num / den, frames=int(vs.get("nb_frames") or 0),
                dur=float(j["format"]["duration"]), audio=bool(a))


def loudness(v):
    e = subprocess.run(["ffmpeg", "-nostats", "-i", v, "-af", "ebur128=peak=true", "-f", "null", "-"], capture_output=True, text=True).stderr
    s = e[e.rfind("Summary:"):]
    g = lambda k: float(re.search(rf"{k}:\s+(-?[\d.]+)", s).group(1))  # noqa: E731
    return dict(I=g("I"), LRA=g("LRA"), TP=g("Peak"))


def frame(v, t):
    raw = subprocess.run(["ffmpeg", "-v", "error", "-ss", f"{t:.3f}", "-i", v, "-frames:v", "1", "-f", "rawvideo", "-pix_fmt", "gray", "-s", "270x480", "-"], capture_output=True).stdout
    return np.frombuffer(raw, np.uint8).reshape(480, 270).astype(np.float32) if raw else None


def dhash(g):
    im = np.array(Image.fromarray(g.astype(np.uint8)).resize((17, 16), Image.LANCZOS), np.float32)
    return "".join("1" if b else "0" for b in (im[:, 1:] > im[:, :-1]).flatten())


def numbers(s):
    return {n.replace(",", "").replace(" ", "").rstrip(".") for n in re.findall(r"\d[\d, ]*(?:\.\d+)?", s)}


def check(a):
    F = []   # (level, rule, finding)
    add = lambda lvl, rule, msg: F.append((lvl, rule, msg))  # noqa: E731
    p = probe(a.video)
    if (p["w"], p["h"]) != (1080, 1920): add("FAIL", "format", f"{p['w']}x{p['h']}, expected 1080x1920")
    if p["codec"] != "h264" or p["pix"] != "yuv420p": add("FAIL", "format", f"{p['codec']}/{p['pix']}, expected h264/yuv420p")
    if abs(p["fps"] - 30) > 0.01: add("REVIEW", "format", f"{p['fps']:.2f} fps, expected 30")
    if p["frames"] and abs(p["frames"] - p["dur"] * p["fps"]) > 2: add("FAIL", "format", f"{p['frames']} frames for {p['dur']:.2f} s: render incomplete")
    if not 15 <= p["dur"] <= 60: add("REVIEW", "length", f"{p['dur']:.1f} s is outside 15-60 s")
    if not p["audio"]: add("REVIEW", "audio", "no audio track")
    else:
        L = loudness(a.video)
        if not -18 <= L["I"] <= -14: add("REVIEW", "audio", f"loudness {L['I']} LUFS, aim -16")
        if L["TP"] > -1: add("REVIEW", "audio", f"true peak {L['TP']} dBTP, keep <= -1")
        if L["LRA"] > 3: add("REVIEW", "audio", f"loudness range {L['LRA']} LU: the bed swells (Tyson: steady bed only)")
    f0, fl = frame(a.video, 0.0), frame(a.video, max(0, p["dur"] - 0.1))
    if f0 is None or f0.std() < 8: add("FAIL", "frames", "first frame is blank: the hook must be on frame 1")
    if fl is None or fl.mean() < 6: add("REVIEW", "frames", "last frame is black")
    shown = ""
    if a.cues:
        cues = json.loads(Path(a.cues).read_text())
        lay = Path(a.video).with_suffix("").as_posix() + ".layout"
        subprocess.run([sys.executable, str(ROOT / "shorts2/canada_story.py"), a.cues, lay, "--layout"], check=True, capture_output=True)
        log = json.loads(Path(lay + ".layout.json").read_text()); Path(lay + ".layout.json").unlink()
        bad = {}
        for fr in log:
            for role, txt, x0, y0, x1, y1 in fr["boxes"]:
                shown += " " + str(txt)
                if role in CRITICAL and (x0 < SAFE["x0"] or x1 > SAFE["x1"] or y0 < SAFE["y0"] or y1 > SAFE["y1"]):
                    e = bad.setdefault(role, {"t": [], "ex": str(txt)[:30], "y": [y0, y1]}); e["t"].append(fr["t"]); e["y"] = [min(e["y"][0], y0), max(e["y"][1], y1)]
        for role, e in bad.items():   # one finding per kind of text, e.g. every frame of a moving counter together
            add("REVIEW", "safe zone", f"{role} (e.g. '{e['ex']}') reaches y {e['y'][0]}-{e['y'][1]}, outside {SAFE['y0']}-{SAFE['y1']}, at {e['t'][0]:.1f}-{e['t'][-1]:.1f} s")
        early = [b for fr in log if fr["t"] <= 2.5 for b in fr["boxes"] if b[0] in ("hook", "text")]
        if not early: add("FAIL", "hook", "no words on screen in the first 2.5 s")
        hook = cues.get("hook", {}).get("text", "")
        if len(hook.split()) > 8: add("REVIEW", "hook", f"hook has {len(hook.split())} words (aim <= 8): '{hook}'")
        if cues.get("cards") and min(c["t0"] for c in cues["cards"]) > 14: add("REVIEW", "hook", "first key-number card after 14 s")
        if not any(b[0] in ("credit", "stamp") for fr in log for b in fr["boxes"]): add("FAIL", "source", "no source on screen")
        for c in cues.get("cards", []): shown += f" {c.get('kick', '')} {c.get('big', '')} {c.get('sub', '')}"
        shown += " " + json.dumps(cues.get("facts", {})) + " " + cues.get("credit", "")
    if a.copy:
        c = json.loads(Path(a.copy).read_text())[a.key]
        if len(c["x"]) > 280: add("FAIL", "copy", f"X text {len(c['x'])} > 280")
        if len(c["title"]) > 100: add("FAIL", "copy", f"YouTube title {len(c['title'])} > 100")
        texts = [c["title"], c["desc"], c["x"]]
        if a.tiktok:
            tt, cap = a.tiktok.split("|", 1); texts += [tt, cap]
            if len(tt) > 90 or len(cap) > 2200: add("FAIL", "copy", "TikTok title > 90 or caption > 2200")
        if shown:
            ok = numbers(shown); ok |= {n.split(".")[0] for n in ok}
            unk = sorted({n for t in texts for n in numbers(re.sub(r"https?://\S+|#\S+", "", t))} - ok - {str(y) for y in range(1850, 2031)})
            if unk: add("REVIEW", "copy", f"numbers in the post text not on screen or in the checked facts: {', '.join(unk)}")
        if "Source" not in c["desc"] and "Data" not in c["desc"]: add("REVIEW", "copy", "description names no source")
    hs = [dhash(g) for g in (frame(a.video, p["dur"] * k) for k in (0.3, 0.6, 0.9)) if g is not None]
    db = json.loads(HASHES.read_text()) if HASHES.exists() else {}
    name = Path(a.video).name
    for other, oh in db.items():
        if other != name and len(oh) == len(hs) and all(sum(x != y for x, y in zip(h1, h2)) < 12 for h1, h2 in zip(hs, oh)):
            add("REVIEW", "duplicate", f"looks like {other} at 30/60/90% of its length")
    db[name] = hs; HASHES.parent.mkdir(parents=True, exist_ok=True); HASHES.write_text(json.dumps(db))
    lvl = "FAIL" if any(f[0] == "FAIL" for f in F) else "REVIEW" if F else "PASS"
    return dict(video=name, result=lvl, probe=p, findings=[dict(level=l, rule=r, finding=m) for l, r, m in F])


if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("video"); ap.add_argument("--cues"); ap.add_argument("--copy"); ap.add_argument("--key"); ap.add_argument("--tiktok"); ap.add_argument("--json")
    a = ap.parse_args(); r = check(a)
    print(f"{r['result']:6} {r['video']}  {r['probe']['dur']:.1f} s")
    for f in r["findings"]: print(f"  {f['level']:6} {f['rule']:10} {f['finding']}")
    if a.json: Path(a.json).write_text(json.dumps(r, indent=1, ensure_ascii=False))
    sys.exit(1 if r["result"] == "FAIL" else 0)
