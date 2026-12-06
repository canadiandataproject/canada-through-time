"""Safe-zone check for any rendered Short, whatever engine made it: reads the text in the frames (Tesseract OCR) and
reports large text that falls where TikTok/YouTube cover the picture (caption + username at the bottom, buttons on the
right, status bar at the top). Same zone as tools/qc_short.py: x 60-960, y 160-1440 on a 1080x1920 frame.

Small text (word height under MIN_H px: source credits, map labels) is ignored; the credit is allowed at the bottom
because the post description repeats it. Only words OCR reads with confidence >= MIN_CONF count.

    python3 tools/ocr_safezone.py media/*.mp4 [--every 0.5] [--json out.json]
"""
import argparse, json, subprocess, sys
from pathlib import Path
import numpy as np
from PIL import Image
import pytesseract

SAFE = dict(x0=60, x1=960, y0=160, y1=1440)
MIN_H, MIN_CONF = 30, 70


def frames(video, every):
    """Yield (t, PIL image) every `every` seconds at 1080x1920."""
    cmd = ["ffmpeg", "-v", "error", "-i", str(video), "-vf", f"fps=1/{every},scale=1080:1920", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"]
    p = subprocess.Popen(cmd, stdout=subprocess.PIPE); n = 1080 * 1920 * 3; i = 0
    while True:
        b = p.stdout.read(n)
        if len(b) < n: break
        yield i * every, Image.frombuffer("RGB", (1080, 1920), b); i += 1
    p.wait()


BANDS = [(0, 0, 1080, 300), (0, 1300, 1080, 1920), (840, 300, 1080, 1300), (0, 300, 180, 1300)]   # read only the edges, with overlap


def words(im):
    """Large, confidently read words: [(text, x0, y0, x1, y1)] in frame pixels. OCR on normal and inverted greyscale
    (light-on-dark text), only in the edge bands where an app covers the picture (with overlap, so text that straddles
    a line is still read)."""
    g = np.asarray(im.convert("L")); out = []
    for bx0, by0, bx1, by1 in BANDS:
        crop = g[by0:by1, bx0:bx1]
        for arr in (crop, 255 - crop):
            d = pytesseract.image_to_data(Image.fromarray(arr), output_type=pytesseract.Output.DICT, config="--psm 11")
            for t, x, y, w, h, c in zip(d["text"], d["left"], d["top"], d["width"], d["height"], d["conf"]):
                t = t.strip()
                if len(t) >= 2 and float(c) >= MIN_CONF and h >= MIN_H and any(ch.isalnum() for ch in t):
                    out.append((t, bx0 + x, by0 + y, bx0 + x + w, by0 + y + h))
    return out


def outside(b):
    _, x0, y0, x1, y1 = b
    return x0 < SAFE["x0"] or x1 > SAFE["x1"] or y0 < SAFE["y0"] or y1 > SAFE["y1"]


def check(video, every=0.5):
    hits = []
    for t, im in frames(video, every):
        for b in words(im):
            if outside(b): hits.append({"t": round(t, 1), "text": b[0], "box": b[1:]})
    zones = {"bottom": [h for h in hits if h["box"][3] > SAFE["y1"]], "right": [h for h in hits if h["box"][2] > SAFE["x1"] and h["box"][3] <= SAFE["y1"]],
             "top": [h for h in hits if h["box"][1] < SAFE["y0"]], "left": [h for h in hits if h["box"][0] < SAFE["x0"]]}
    secs = len({h["t"] for h in hits}) * every
    lvl = "PASS" if not hits else "REVIEW"
    return {"video": Path(video).name, "level": lvl, "seconds_with_text_outside": secs,
            "zones": {k: {"n": len(v), "ex": sorted({h["text"] for h in v})[:8], "t": [v[0]["t"], v[-1]["t"]] if v else []} for k, v in zones.items() if v}}


if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("videos", nargs="+"); ap.add_argument("--every", type=float, default=0.5); ap.add_argument("--json")
    a = ap.parse_args(); res = []
    for v in a.videos:
        r = check(v, a.every); res.append(r)
        print(f"{r['level']:<7}{r['video']:<44}{r['seconds_with_text_outside']:>5.1f} s  " + "; ".join(f"{k}: {z['n']} ({', '.join(z['ex'][:4])})" for k, z in r["zones"].items()), flush=True)
    if a.json: Path(a.json).write_text(json.dumps(res, indent=1, ensure_ascii=False))
