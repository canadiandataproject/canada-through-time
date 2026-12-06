"""Pick a cover frame for a Short (R8, 2026-12-06). Buffer can only set the cover as a frame offset (thumbnailOffset,
ms), and TikTok's profile grid shows roughly the middle 3:4 of a 9:16 frame (y 240-1680 on 1080x1920). Frame 0 (the
hook) usually has its text near the top, so the grid crops it.

For frames every --every s (skipping the first second and the last 4 s, where the loop blends back), OCR finds the big
words (height >= 44 px). Score = sum of word heights squared (words with digits count 4x) for words fully inside the crop band, minus the same for
words the crop cuts or hides. The best frame wins; ties go to the earlier one. Writes nothing to the video.

    python3 tools/pick_cover.py <video.mp4> [--every 1.0] [--sheet out.jpg]      -> prints "<ms> <score>"
"""
import argparse, subprocess, io, json
from pathlib import Path
import numpy as np
from PIL import Image
import pytesseract

CROP = (240, 1680); MIN_H, MIN_CONF = 44, 70


def dur(v):
    return float(subprocess.check_output(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", v]))


def frame(v, t):
    b = subprocess.run(["ffmpeg", "-v", "error", "-ss", f"{t:.2f}", "-i", v, "-frames:v", "1", "-vf", "scale=1080:1920", "-f", "image2pipe", "-vcodec", "png", "-"], capture_output=True).stdout
    return Image.open(io.BytesIO(b)).convert("RGB")


def score(im):
    g = np.asarray(im.convert("L").resize((540, 960)))   # half size: big words stay readable, OCR is 4x faster
    s, words = 0.0, []
    for arr in (g, 255 - g):
        d = pytesseract.image_to_data(Image.fromarray(arr), output_type=pytesseract.Output.DICT, config="--psm 11")
        for t, y, h, c in zip(d["text"], d["top"], d["height"], d["conf"]):
            t = t.strip(); y, h = 2 * y, 2 * h
            if len(t) < 1 or float(c) < MIN_CONF or h < MIN_H or not any(ch.isalnum() for ch in t): continue
            inside = y >= CROP[0] and y + h <= CROP[1]
            wt = 1.0 if any(ch.isdigit() for ch in t) else 0.25   # the key number sells a cover; plain words count less
            s += wt * (h * h) * (1 if inside else -1); words.append((t, y, h, inside))
    return s, words


def pick(v, every=1.0):
    D = dur(v); best = (-1e18, 0.0, [])
    t = 1.0
    while t <= D - 4.0:
        s, w = score(frame(v, t))
        if s > best[0] + 1e-6: best = (s, t, w)
        t += every
    return int(round(best[1] * 1000)), best[0], best[2]


if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("video"); ap.add_argument("--every", type=float, default=1.0); ap.add_argument("--sheet")
    a = ap.parse_args(); ms, s, w = pick(a.video, a.every)
    print(ms, round(s), json.dumps([x[0] for x in w if x[3]][:8], ensure_ascii=False))
    if a.sheet:   # the chosen frame, with the grid crop drawn, beside frame 0
        f0, fc = frame(a.video, 0.0), frame(a.video, ms / 1000)
        sh = Image.new("RGB", (1100, 960), (20, 20, 20))
        for i, im in enumerate((f0, fc)):
            c = im.crop((0, CROP[0], 1080, CROP[1])).resize((540, 720)); sh.paste(c, (i * 560, 120))
        sh.save(a.sheet, quality=85)
