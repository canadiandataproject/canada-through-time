"""Sprint S1 Shorts (Dec 15-19, 2026): five Shorts, each different on every attribute (shorts2/experiments.json).

  python3 build.py E1 [E2 ...]      -> out/<id>.mp4 (+ out/<id>.timeline.json)

Each Short: voice lines (Kokoro, local) -> timeline -> HTML page drawn at time t -> JPEG frames -> H.264, mixed with a
steady music bed (no swells, whooshes or dings). Every number on screen or spoken is listed in NUMBERS with its source.
"""
import json, subprocess, sys, base64, math
from pathlib import Path
import numpy as np, soundfile as sf

H = Path(__file__).parent; OUT = H / "out"; FR = H / "frames"; FPS = 30; SR = 24000
F = (H / "fonts").as_uri() + "/"
FONTS = f"""@font-face{{font-family:Crisis;src:url('{F}ClimateCrisis[YEAR].ttf')}}
@font-face{{font-family:Anton;src:url('{F}Anton-Regular.ttf')}}
@font-face{{font-family:Over;src:url('{F}Overpass[wght].ttf');font-weight:100 900}}
@font-face{{font-family:VT;src:url('{F}VT323-Regular.ttf')}}
@font-face{{font-family:Marker;src:url('{F}PermanentMarker-Regular.ttf')}}
html,body{{margin:0;width:1080px;height:1920px;overflow:hidden}} body{{position:relative}} *{{box-sizing:border-box}}"""

# ------------------------------------------------------------------ the five Shorts
# lines: (beat, text, earliest start s). voice None = no narration (beats at the given times).
X = {
 "E1": dict(voice="am_michael", speed=1.0, music="pulse", tail=2.2, lines=[
    ("title", "Alberta ran on coal.", 0.25),
    ("y2008", "In 2008, seventy-eight percent of its electricity came from burning it.", 0),
    ("run", "Then the plants started switching.", 0),
    ("y2015", "2015: sixty-seven percent.", 0),
    ("y2020", "2020: thirty.", 0),
    ("y2025", "2025: zero.", 0),
    ("gas", "But most of it went to natural gas. Seventeen percent, to seventy-four.", 0),
    ("ask", "So what should power Alberta next?", 0)]),
 "E2": dict(voice="af_heart", speed=1.0, music="keys", tail=2.4, lines=[
    ("hook", "Your power bill depends on where you live.", 0.2),
    ("same", "Same thousand kilowatt hours a month, before taxes.", 0),
    ("s0", "Montreal: eighty-three dollars.", 0),
    ("s1", "Winnipeg: a hundred and five.", 0),
    ("s2", "Toronto: a hundred and fifty-six.", 0),
    ("s3", "Halifax: two hundred and five.", 0),
    ("s4", "Calgary: two hundred and twenty-nine. Almost three times Montreal.", 0),
    ("s5", "And New York? Five hundred and twenty-five.", 0),
    ("ask", "Where's your city on this road?", 0)]),
 "E3": dict(voice=None, music="calm", tail=0, dur=35.0, lines=[
    ("head", "", 0.0), ("when", "", 3.0), ("num", "", 4.6), ("def", "", 8.0), ("bars", "", 11.0),
    ("time", "", 17.0), ("ctx", "", 23.5), ("rec", "", 27.5), ("ask", "", 31.0)]),
 "E4": dict(voice="bm_george", speed=1.0, music="bed", tail=2.4, lines=[
    ("q", "Where does Prince Edward Island get its power?", 0.3),
    ("not", "Mostly, not from Prince Edward Island.", 0),
    ("made", "In 2025, the island made six hundred and thirty-four gigawatt hours.", 0),
    ("used", "It used about seventeen hundred.", 0),
    ("cable", "About eighty-one percent of what it used came in from other provinces, by cable under the Northumberland Strait.", 0),
    ("wind", "What it does make is almost all wind, and a little solar.", 0),
    ("chart", "And every year since 2008, about three quarters or more has come from off the island.", 0),
    ("ask", "Should the island build more of its own?", 0)]),
 "E5": dict(voice="af_bella", speed=1.08, music="pulse_fast", tail=1.0, lines=[
    ("t75", "toronto in 1975.", 0.55),
    ("now", "and now.", 0),
    ("km", "three hundred ninety-nine square kilometres of buildings became six hundred thirty-two.", 0),
    ("dots", "every bright speck is ground built on after 1975.", 0),
    ("ask", "where's your street?", 0)]),
}
NUMBERS = {
 "E1": "Alberta share of generation from coal 2008 78.4%, 2015 67.2%, 2020 29.9%, 2025 0.0%; gas 2008 17.4%, 2025 74.0%: StatCan 25-10-0015/0019/0084 via web/data/power (branch power-world 0f0e5cb)",
 "E2": "Hydro-Québec 2025 comparison, 1,000 kWh/month before taxes, Apr 1 2025: Montréal 8.29, Winnipeg 10.53, Toronto 15.57, Halifax 20.48, Calgary 22.90, New York 52.48 ¢/kWh",
 "E3": "StatCan 17-10-0008 components (web/data/explorer/components.json): net interprovincial migration Jul 1977-Jun 1978; QC -46,429 lowest of any province any year 1971-2025; ON 2023-24 -42,689 second",
 "E4": "StatCan 25-10-0015/0016, PEI 2025: generated 634 GWh, available 1,690 GWh, receipts from other provinces 1,367 GWh (80.9%); 2008-2025 receipts share 74.9-91.1%; 2025 mix wind 91%, solar 8%",
 "E5": "JRC GHS-BUILT-S R2023A via web/data/sprawl: Toronto land covered by buildings 398.7 km² (1975) -> 632.26 km² (2020)",
}
YEARS = list(range(2008, 2026))
AB = {"coal": [78.4, 77.5, 76.4, 68.7, 66.2, 66.7, 67.7, 67.2, 66.8, 61.8, 52.5, 49.3, 29.9, 21.6, 13.2, 10.0, 2.2, 0.0]}
QC = json.loads(Path("/tmp/comp.json").read_text())["data"]


def voice(id_):
    """Speak each line, lay them out in time, return (timeline, voice track)."""
    x = X[id_]; T = {}
    if not x["voice"]:
        for b, _, at in x["lines"]: T[b] = at
        return T, x["dur"], np.zeros(int(x["dur"] * SR), np.float32)
    from kokoro_onnx import Kokoro
    k = Kokoro("/home/claude/tts/kokoro-v1.0.onnx", "/home/claude/tts/voices-v1.0.bin")
    lang = "en-gb" if x["voice"].startswith("b") else "en-us"
    clips, t = [], 0.0
    for b, text, at in x["lines"]:
        a, sr = k.create(text, voice=x["voice"], speed=x["speed"], lang=lang)
        a = np.asarray(a, np.float32); nz = np.nonzero(np.abs(a) > 0.01)[0]
        a = a[max(0, nz[0] - 600): nz[-1] + 1200] if len(nz) else a
        start = max(at, t + (0.18 if clips else 0)); T[b] = round(start, 3); T[b + "_end"] = round(start + len(a) / SR, 3)
        clips.append((start, a)); t = start + len(a) / SR
    dur = t + x["tail"]; v = np.zeros(int(dur * SR) + SR, np.float32)
    for s, a in clips: i = int(s * SR); v[i:i + len(a)] += a
    return T, dur, v[:int(dur * SR)]


def music(id_, dur):
    st = X[id_]["music"]; p = OUT / f"{id_}_bed.wav"
    if st == "bed":
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-stream_loop", "-1", "-i", str(H / "audio/bed.wav"), "-t", f"{dur:.2f}", str(p)], check=True)
    elif st == "calm":
        subprocess.run(["python3", str(H / "tools/make_bed_calm.py"), f"{dur:.2f}", str(p)], check=True)
    elif st == "pulse_fast":
        raw = OUT / f"{id_}_raw.wav"; subprocess.run(["python3", str(H / "tools/make_music.py"), "pulse", f"{dur * 1.1 + 1:.2f}", str(raw), ""], check=True)
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(raw), "-af", "atempo=1.1", "-t", f"{dur:.2f}", str(p)], check=True)
    else:
        subprocess.run(["python3", str(H / "tools/make_music.py"), st, f"{dur:.2f}", str(p), ""], check=True)
    return p


def mix(id_, v, dur, bed):
    vp = OUT / f"{id_}_voice.wav"; sf.write(vp, v, SR); out = OUT / f"{id_}_mix.wav"
    has_v = X[id_]["voice"] is not None
    bedvol = 0.22 if has_v else 0.55
    fc = (f"[1]aresample=48000,volume={bedvol},afade=t=in:d=0.3,afade=t=out:st={dur - 1.2:.2f}:d=1.2[b];"
          f"[0]aresample=48000,highpass=f=80,acompressor=threshold=-20dB:ratio=3:attack=5:release=120,volume=1.6[v];"
          f"[v][b]amix=inputs=2:duration=longest:normalize=0,loudnorm=I=-15:TP=-1.5:LRA=7")
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(vp), "-i", str(bed), "-filter_complex", fc, "-t", f"{dur:.2f}", "-ac", "2", str(out)], check=True)
    return out


def img64(p): return "data:image/png;base64," + base64.b64encode(Path(p).read_bytes()).decode()


def page(id_, T, dur):
    js = {"T": T, "dur": dur, "AB": AB, "YEARS": YEARS}
    pw = json.loads(Path("/tmp/power.json").read_text()); FK = [f[0] for f in pw["fuels"]]
    def sh(g):
        out = []
        for r in pw["mix"][g]:
            t = sum(r); d = dict(zip(FK, r)); out.append([d["coal"] / t, d["gas"] / t, (d["wind"] + d["solar"]) / t, (d["hydro"] + d["oil"] + d["bio"] + d["other"] + d["nuclear"]) / t])
        return out
    js["ABMIX"] = sh("AB")
    js["PE"] = [round(r[2] / r[1] * 100, 1) for r in pw["trade"]["PE"]]
    if id_ == "E3":
        js["QC"] = [[int(y), v["net_interprovincial"]] for y, v in sorted(QC["QC"].items()) if v.get("net_interprovincial") is not None]
        js["Y77"] = {p: QC[p]["1977"]["net_interprovincial"] for p in ["QC", "MB", "NL", "SK", "NB", "NS", "ON", "BC", "AB"]}
    if id_ == "E5": js["L75"], js["L20"] = img64(OUT / "tor75.png"), img64(OUT / "tor20.png")
    body = (H / f"page_{id_}.html").read_text()
    return f"<!doctype html><meta charset=utf-8><style>{FONTS}</style><script>const D={json.dumps(js)};</script>" + body


def toronto_layers():
    """Night-lights look: 1975 ground = cool white; built after 1975 = electric yellow. Full-bleed crop 1080x1920."""
    from PIL import Image
    a = np.array(Image.open(H / "toronto.png")); w = np.array(Image.open(H / "toronto_water.png").resize((1100, 1100))) > 0
    rel = np.array(Image.open(H / "toronto_relief.png").resize((1100, 1100))).astype(np.float32)
    base = np.zeros((1100, 1100, 3), np.float32); base[:] = (10, 12, 22); base += (rel[..., None] - rel.mean()) * 0.35
    base[w] = (4, 6, 14)
    def lay(maxcode):
        im = base.copy(); old = a == 1; new = (a > 1) & (a <= maxcode)
        im[old] = (205, 222, 255); im[new] = (255, 228, 60)
        return Image.fromarray(np.clip(im, 0, 255).astype(np.uint8)).resize((1925, 1925), Image.LANCZOS).crop((420, 0, 1500, 1920))
    lay(1).save(OUT / "tor75.png"); lay(6).save(OUT / "tor20.png")


def build(id_):
    T, dur, v = voice(id_)
    (OUT / f"{id_}.timeline.json").write_text(json.dumps({"T": T, "dur": dur, "numbers": NUMBERS[id_]}, indent=1))
    if id_ == "E5": toronto_layers()
    html = OUT / f"{id_}.html"; html.write_text(page(id_, T, dur))
    import os
    if os.environ.get("STILLS"):
        from playwright.sync_api import sync_playwright
        with sync_playwright() as p:
            b = p.chromium.launch(executable_path="/usr/bin/google-chrome"); pg = b.new_page(viewport=dict(width=1080, height=1920))
            pg.goto(html.as_uri()); pg.wait_for_timeout(1500)
            ts = [0, 0.7] + [T[k] + 1.2 for k in T if not k.endswith("_end")] + [dur - 0.2]
            for t in sorted(set(round(x, 2) for x in ts if x < dur)):
                pg.evaluate(f"render({t})"); pg.screenshot(path=str(OUT / f"{id_}_still_{t:05.2f}.png"))
            b.close()
        print(id_, "timeline", {k: v for k, v in T.items() if not k.endswith('_end')}, f"dur {dur:.1f}"); return
    fd = FR / id_; fd.mkdir(parents=True, exist_ok=True); [p.unlink() for p in fd.glob("*.jpg")]
    from playwright.sync_api import sync_playwright
    n = int(round(dur * FPS))
    with sync_playwright() as p:
        b = p.chromium.launch(executable_path="/usr/bin/google-chrome", args=["--force-device-scale-factor=1"])
        pg = b.new_page(viewport=dict(width=1080, height=1920)); pg.goto(html.as_uri()); pg.wait_for_timeout(1500)
        for i in range(n):
            pg.evaluate(f"render({i / FPS:.4f})"); pg.screenshot(path=str(fd / f"{i:05d}.jpg"), type="jpeg", quality=90)
        b.close()
    bed = music(id_, dur); a = mix(id_, v, dur, bed)
    mp4 = OUT / f"{id_}.mp4"
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-framerate", str(FPS), "-i", str(fd / "%05d.jpg"), "-i", str(a), "-c:v", "libx264", "-preset", "veryfast",
                    "-crf", "18", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k", "-shortest", "-movflags", "+faststart", str(mp4)], check=True)
    print(id_, f"{dur:.1f} s", mp4)


if __name__ == "__main__":
    for i in sys.argv[1:]: build(i)
