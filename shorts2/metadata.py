"""Platform-specific post copy from one story spec (2026-12-06): YouTube, X and TikTok each get their own text.

    python3 shorts2/metadata.py shorts2/cues/story/fires-v2.json          # prints the three, checked
    from metadata import build; copy = build(cues)                          # {"youtube": {...}, "x": "...", "tiktok": {...}}

Every number in the copy comes from cue["post"]["points"], whose values the render asserts against the data (the cue's
"facts"), so the copy cannot say a number the video did not check. tools/qc_short.py checks the result again.
What differs by platform, and why:
  YouTube  searchable title (subject and place first, <= 100), a description with the numbers, method and full source,
           and a link to the matching explorer view. YouTube Shorts are found through search too.
  X        one short paragraph, the source named, the link; <= 280 characters including the link.
  TikTok   a title (<= 90) and a short caption: the hook question, the two numbers that matter, a question to answer,
           "free explorer, link in bio" (TikTok captions do not make links clickable) and 3-5 topic hashtags.
Hashtags come from the topic, never trending tags unrelated to the video.
"""
import json, sys
from pathlib import Path

SITE = "https://canadiandataproject.github.io/canada-through-time/"
TAGS = {"climate": ["#Canada", "#Climate", "#Maps"], "drought": ["#Drought"], "fire": ["#Wildfire"], "storm": ["#Hurricane"], "mining": ["#Mining", "#Environment"],
        "cost": ["#CostOfLiving", "#Rent"], "cities": ["#Cities", "#FromSpace"], "people": ["#Population", "#Immigration"], "money": ["#Taxes", "#Budget"],
        "jobs": ["#Jobs", "#Economy"], "history": ["#History"], "pollution": ["#Canada", "#Pollution", "#Environment"], "rent": ["#Canada", "#Rent", "#CostOfLiving", "#Housing"]}


def build(c):
    P = c["post"]; pts = P["points"]; link = SITE + P["view"]
    tags = list(dict.fromkeys(t for k in P["topics"] for t in TAGS.get(k, [])))[:5]
    yt_title = P["title"][:100]
    lines = "\n".join(f"• {p}" for p in pts)
    yt_desc = (f"{P['lede']}\n\n📊 The numbers ({P['source_short']})\n{lines}\n\n💬 {P['question']}\n\n{P['method']}\n\nSource: {P['source_full']}\n\n"
               f"Explore it yourself, free: {link}\n\n{' '.join(tags[:3])}")
    x = f"{P['x_lead']}\n\n{pts[0]}.\n\nData: {P['source_short']}\n{link}"
    if len(x) > 280: x = f"{P['x_lead']}\n\nData: {P['source_short']}\n{link}"
    tt_title = P.get("tiktok_title", P["title"])[:90]
    tt_cap = f"{P['x_lead']} {P['question']} 👇\n\nData: {P['source_short']}. Free explorer, link in bio.\n\n{' '.join(t.lower() for t in tags)}"
    out = {"youtube": {"title": yt_title, "desc": yt_desc}, "x": x, "tiktok": {"title": tt_title, "caption": tt_cap}}
    assert len(x) <= 280 and len(yt_title) <= 100 and len(tt_title) <= 90 and len(tt_cap) <= 2200
    return out


if __name__ == "__main__":
    print(json.dumps(build(json.loads(Path(sys.argv[1]).read_text())), indent=1, ensure_ascii=False))
