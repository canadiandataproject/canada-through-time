"""Hook system for Shorts (2026-12-06): candidate opening lines for any dataset, checked and ranked.

    from hooks import candidates
    for h in candidates(spec)[:3]: print(h["text"], h["score"], h["why"])
    python3 shorts2/hooks.py shorts2/cues/story/drought-v2.json     # spec from a cue file's "hook_spec"

A spec says what the viewer is looking at, in plain words, and which claims the data supports:
    {"kind": "map_time" | "record" | "ranking" | "then_now" | "inventory" | "cost" | "flow",
     "place": "Canada", "thing": "wildfire", "things": "wildfires", "measure": "drought", "y0": 1959, "y1": 2025,
     "superlative": "deepest", "record": true, "verb_past": "dried out", "unit": "province", "verb": "grew"}

Rules every hook must pass (from the Shorts checklist and the growth plan):
  1. at most 8 words on screen; 2. names the place (Canada, a province or a city); 3. no answer in the hook: no number
  except a year; 4. a superlative ("biggest", "deepest", "record") only if the spec says the data supports it
  (spec["record"] is true, which the cue file's facts assert); 5. no loaded words (shocking, insane, destroyed, crisis);
  6. no "every / all / how many does X have" when spec["complete"] is false (the source misses part of the country);
  7. no "spread" when spec["no_spread"] (the animation shows separate years, not movement).
Score (higher first): curiosity (a question or "watch"), clarity (says what is shown and when), brevity, place first.
The weights are a starting guess; the scorecard (stayed %, avg watched) should re-weight them by hook type.
"""
import json, re, sys
from pathlib import Path

LOADED = re.compile(r"\b(shocking|insane|destroyed|crisis|disaster|terrifying|you won'?t believe|nobody|exposed)\b", re.I)
TEMPLATES = {
    "map_time": ["Watch {measure} spread across {place} since {y0}", "How much of {place} {verb_past}?", "Every {thing} in {place} since {y0}",
                 "Where did {place} {verb_present} the most?", "{place}, {y0} to {y1}: watch {measure} move"],
    "record": ["The {superlative} {thing} to hit {place}", "Which {thing} was {place}'s {superlative}?", "How {adj} did it get in {place}?",
               "{place}'s {superlative} {thing} on record"],
    "ranking": ["Which {unit} {verb} the most?", "Who's #1 in {place} for {measure}?", "Which {unit} leads {place} in {measure}?",
                "Watch {place}'s {measure} race since {y0}"],
    "then_now": ["{place}: {y0} vs {y1}", "How much has {measure} changed in {place}?", "Watch {place} change since {y0}"],
    "inventory": ["{place}'s {things}, mapped", "How many {things} does {place} have?", "Every {thing} in {place}, on one map",
                  "Where are {place}'s {things}?"],
    "cost": ["How many hours of work does {item} cost?", "What does {item} cost in your city?", "{item} in {place}: {y0} vs {y1}"],
    "flow": ["Where are {people} moving in {place}?", "Which {unit} are {people} leaving?", "Watch {people} move across {place}"],
}


def check(text, spec):
    why, bad = [], []
    words = len(re.findall(r"[\w'’#-]+", text))
    if words > 8: bad.append(f"{words} words (max 8)")
    if spec.get("place") and spec["place"].lower() not in text.lower() and not spec.get("place_optional"): bad.append("does not name the place")
    nums = [n for n in re.findall(r"\d[\d,.]*", text) if not re.fullmatch(r"(18|19|20)\d\d", n) and n != "1"]
    if nums: bad.append(f"gives a number away ({', '.join(nums)})")
    if re.search(r"\b(biggest|largest|deepest|worst|record|highest|lowest|most|fastest)\b", text, re.I) and not spec.get("record") and "?" not in text:
        bad.append("superlative the facts do not assert")
    if LOADED.search(text): bad.append("loaded word")
    if spec.get("complete") is False and re.search(r"\b(every|all)\b|how many .* (does|do) .* have", text, re.I):
        bad.append("claims a full count, but the data is incomplete (e.g. jurisdictions that do not report)")
    if spec.get("no_spread") and re.search(r"\b(spread|move)", text, re.I): bad.append("'spread' or 'move' suggests motion the animation does not show")
    score = 0
    if "?" in text or text.lower().startswith("watch"): score += 3; why.append("curiosity")
    if spec.get("y0") and str(spec["y0"]) in text: score += 1; why.append("says when")
    score += max(0, 8 - words) * 0.4
    if spec.get("place") and text.lower().startswith(spec["place"].lower()): score += 0.5; why.append("place first")
    return score, why, bad


def candidates(spec):
    out = []
    for t in TEMPLATES.get(spec["kind"], []) + spec.get("extra", []):
        try:
            text = t.format(**{k: v for k, v in spec.items() if isinstance(v, (str, int))})
        except KeyError:
            continue
        text = text[0].upper() + text[1:]
        score, why, bad = check(text, spec)
        out.append(dict(text=text, score=round(score, 2), why=why, problems=bad, ok=not bad))
    out = list({h["text"]: h for h in out}.values())
    return sorted(out, key=lambda h: (not h["ok"], -h["score"]))


if __name__ == "__main__":
    spec = json.loads(Path(sys.argv[1]).read_text())["hook_spec"]
    for h in candidates(spec):
        print(f"{'OK ' if h['ok'] else 'NO '} {h['score']:5}  {h['text']}" + (f"   ({'; '.join(h['problems'])})" if h["problems"] else f"   [{', '.join(h['why'])}]"))
