"""Schedule Shorts in Buffer from a file in the repo, so nobody has to paste the Buffer key again.

The key lives only in the repository's encrypted Actions secret BUFFER_KEY. The GitHub workflow
.github/workflows/schedule-shorts.yml runs this whenever shorts2/queue.json changes (or on demand), schedules every
entry whose status is "pending" on YouTube, X and TikTok, and writes the Buffer post ids and status back to the file.

To schedule a new Short: host the video on gh-pages media/, add its post copy to shorts2/out/post_copy.json, add an
entry here with status "pending", commit and push. Check the result in the workflow log or in the file.

    python3 shorts2/buffer_queue.py check     # validate the queue, post nothing (no key needed)
    BUFFER_KEY=... python3 shorts2/buffer_queue.py post
"""
import datetime, json, os, sys, urllib.request
from pathlib import Path
from zoneinfo import ZoneInfo

sys.path.insert(0, str(Path(__file__).resolve().parent))
import youtube_direct as yt

ROOT = Path(__file__).resolve().parents[1]
QUEUE, COPY = ROOT / "shorts2/queue.json", ROOT / "shorts2/out/post_copy.json"
ORG = "6afa9bec49dfc7619b94264c"
CH = {"youtube": "6afa9c26ece6dfde5fdf8b01", "x": "6afa9c4eece6dfde5fdf8e92", "tiktok": "6afb4e3cece6dfde5fe8bdfc"}
BASE = "https://canadiandataproject.github.io/canada-through-time/media/"
TZ = ZoneInfo("America/Edmonton")
DAYS_AHEAD = 2   # only posts due within this many days go to Buffer
D = "mutation($i: DeletePostInput!){ deletePost(input:$i){ __typename ... on DeletePostSuccess { id } ... on MutationError { message } } }"
M = "mutation($i: CreatePostInput!){ createPost(input:$i){ __typename ... on PostActionSuccess { post { id dueAt status } } ... on MutationError { message } } }"


class RateLimited(Exception):
    pass


def q(query, v):
    """One GraphQL call. Buffer answers 429 when called too fast: wait (Retry-After, else 20/40/80 s) and try again,
    then give up with RateLimited so the run still saves what it scheduled and the next run carries on."""
    import time, urllib.error
    for wait in (20, 40, 80, None):
        r = urllib.request.Request("https://api.buffer.com", data=json.dumps({"query": query, "variables": v}).encode(),
                                   headers={"Authorization": "Bearer " + os.environ["BUFFER_KEY"], "Content-Type": "application/json"})
        try:
            return json.load(urllib.request.urlopen(r, timeout=180))
        except urllib.error.HTTPError as err:
            if err.code != 429: raise
            if wait is None: raise RateLimited()
            ra = err.headers.get("Retry-After"); time.sleep(min(int(ra), 300) if ra and ra.isdigit() else wait)


P = "query($i: PostInput!){ post(input:$i){ id status dueAt sentAt externalLink error { message } } }"
L = "query($i: DailyPostingLimitsInput!){ dailyPostingLimits(input:$i){ channelId isAtLimit limit scheduled sent } }"


def read_back(qd, now):
    """Dec 28 2026: X30 said "scheduled" here but never went live. Ask Buffer what really happened to every post due in
    the last 3 days and write it to e["live"][site] ("sent <link>" or "failed: <reason>"). Read-only on Buffer's side,
    and never stops the run. Does not change status, so a failed post is not re-booked by itself. Returns True if
    anything changed."""
    changed = False
    for e in qd["shorts"]:
        for site, w in e["when"].items():
            pid, t = e.get("buffer_ids", {}).get(site), datetime.datetime.fromisoformat(w).replace(tzinfo=TZ)
            vid = e.get("yt_id") if site == "youtube" else None
            if vid and yt.ready() and now - datetime.timedelta(days=3) <= t <= now + datetime.timedelta(days=DAYS_AHEAD) and not e.get("live", {}).get(site, "").startswith("sent"):
                try: state = yt.state(vid)
                except Exception as err: print(f'#{e["num"]} youtube: could not read it back ({str(err)[:200]})'); continue
                print(("::warning::" if state.startswith("failed") else "") + f'#{e["num"]} youtube: due {w}, YouTube says {state}')
                if e.get("live", {}).get(site) != state: e.setdefault("live", {})[site] = state; changed = True
                continue
            if not pid or not now - datetime.timedelta(days=3) <= t <= now or e.get("live", {}).get(site, "").startswith("sent"): continue
            try:
                r = q(P, {"i": {"id": pid}}); post = (r.get("data") or {}).get("post") or {}
            except Exception as err:
                print(f'#{e["num"]} {site}: could not read the post back ({type(err).__name__})'); continue
            if not post: print(f'#{e["num"]} {site}: read-back empty {json.dumps(r)[:300]}'); continue
            why = (post.get("error") or {}).get("message", "")
            state = f'sent {post.get("externalLink") or ""}'.strip() if post["status"] == "sent" else f'failed: {why}' if post["status"] == "error" else post["status"]
            print(("::warning::" if post["status"] == "error" else "") + f'#{e["num"]} {site}: due {w}, Buffer says {state} (sentAt {post.get("sentAt")})')
            if e.get("live", {}).get(site) != state: e.setdefault("live", {})[site] = state; changed = True
    for n in range(DAYS_AHEAD + 2):
        d = now if n == 0 else datetime.datetime.combine(now.date() + datetime.timedelta(days=n), SLOT["youtube"], TZ)
        try: print(f'YouTube limit for {d.isoformat()[:16]}:', json.dumps(q(L, {"i": {"channelIds": [CH["youtube"]], "date": d.isoformat()}}))[:300])
        except Exception as err: print(f"limit check failed ({type(err).__name__})")
    return changed


def roll_overdue(qd, now):
    """A pending YouTube post whose time passed before Buffer would take it (pause, late workflow run) goes out as soon
    as possible instead of being skipped as "in the past". space_youtube then keeps later posts 24 h behind it."""
    moved, soon = False, now.replace(tzinfo=None, second=0, microsecond=0) + datetime.timedelta(minutes=15)
    for e in qd["shorts"]:
        w = e["when"].get("youtube")
        if w and "youtube" not in e.get("cancel", []) and e.get("status", {}).get("youtube", "pending") == "pending" and datetime.datetime.fromisoformat(w) < soon:
            e["when"]["youtube"] = soon.isoformat()[:16]; moved = True
            print(f'#{e["num"]} youtube: {w} has passed, now {soon.isoformat()[:16]}')
    return moved


def is_limit(msg):
    return "limit reached" in (msg or "") or "maximum number of posts" in (msg or "")   # retry on the next run, not an error


def media_ok(name):
    try:
        return urllib.request.urlopen(urllib.request.Request(BASE + name, method="HEAD"), timeout=60).status == 200
    except Exception:
        return False


def inputs(e, copy, site):
    due = datetime.datetime.fromisoformat(e["when"][site]).replace(tzinfo=TZ).isoformat()
    base = dict(channelId=CH[site], schedulingType="automatic", mode="customScheduled", dueAt=due)
    vid = lambda meta: [{"video": {"url": BASE + e["media"], "metadata": meta}}]
    cover = int(e.get("cover_ms", 0))   # cover frame (ms into the video; Buffer applies it on TikTok). tools/pick_cover.py picks it
    if site == "youtube":
        return dict(base, schedulingType=YT_MODE, text=copy["desc"], assets=vid({"thumbnailOffset": cover, "title": copy["title"]}),
                    metadata={"youtube": {"title": copy["title"], "categoryId": "27", "privacy": "public", "madeForKids": False, "notifySubscribers": True, "embeddable": True}})
    if site == "x":
        return dict(base, text=copy["x"], assets=vid({"thumbnailOffset": 0}))
    return dict(base, text=e["tiktok"]["caption"], assets=vid({"thumbnailOffset": cover}),
                metadata={"tiktok": {"title": e["tiktok"]["title"], "isAiGenerated": bool(e.get("ai"))}})


# Dec 29 2026: Buffer switched automatic YouTube publishing off on the free plan (status.buffer.com). "notification" = Buffer
# reminds Tyson's phone and he publishes in the YouTube app. After an upgrade to a paid plan set this back to "automatic".
YT_MODE = "notification"
YT_GAP = datetime.timedelta(hours=23) if YT_MODE == "notification" else datetime.timedelta(hours=24, minutes=2)   # Buffer free plan: 1 YouTube Short per rolling 24 h, else
# "The daily posting limit for this channel has been reached!" (X21 Dec 20, likely E1 Dec 15). Buffer publishes a
# minute or so late, so same-time-every-day posts land just inside 24 h. Keep a margin.


def space_youtube(qd):
    """Push any *pending* YouTube post that is under YT_GAP after the previous YouTube post (pending or scheduled)
    later, to previous + YT_GAP. If that lands after 9 PM, it rolls to the usual slot the next day (later posts follow),
    so daily posts drift 2 min/day (Tyson, Dec 26 2026) and reset instead of sliding into the night. Already-scheduled posts are left
    alone. Returns True if anything moved."""
    yt = sorted((e["when"]["youtube"], e) for e in qd["shorts"] if "youtube" in e["when"] and "youtube" not in e.get("cancel", [])
                and e.get("status", {}).get("youtube", "pending") in ("pending", "scheduled"))
    moved, prev = False, None
    for w, e in yt:
        t = datetime.datetime.fromisoformat(w)
        if prev and t - prev < YT_GAP and e.get("status", {}).get("youtube", "pending") == "pending":
            t = prev + YT_GAP
            if t.time() > datetime.time(21, 0):
                t = datetime.datetime.combine(t.date() + datetime.timedelta(days=1), SLOT["youtube"])
            print(f'#{e["num"]} youtube: {w} is under 24 h after the last YouTube post, moved to {t.isoformat()[:16]}')
            e["when"]["youtube"] = t.isoformat()[:16]; moved = True
        prev = t
    return moved


# YouTube slot moved from 1:30 PM to just after 2:00 AM (08:00 UTC) on Dec 28 2026: since December all Buffer users share a
# daily YouTube cap. Once it is used up Buffer pauses the free plan until 08:00 UTC, which stopped X30 at 1:34 PM on Dec 28.
SLOT = {"youtube": datetime.time(13, 30) if YT_MODE == "notification" else datetime.time(2, 10), "tiktok": datetime.time(19, 0)}   # default Edmonton slots for auto-fill
SLOTS = {"youtube": [SLOT["youtube"]], "tiktok": [datetime.time(12, 30), SLOT["tiktok"]]}   # Tyson, Dec 29 2026: two TikToks a day, 12:30 PM and 7 PM
NOON = datetime.time(16, 0)   # a TikTok before 4 PM fills the 12:30 slot, a later one fills the 7 PM slot
LAST_START = datetime.time(21, 0)   # a missed slot can still be filled the same day until then


def fill_gaps(qd, now):
    """Tyson, Dec 26 2026: at least one post a day on YouTube and on TikTok, no exceptions (Dec 29: two a day on TikTok, SLOTS).
    Any slot from today to DAYS_AHEAD with nothing pending or scheduled takes the next finished video from qd["reserve"][site]
    (a list of entry nums, used in order). Returns (changed, warnings)."""
    changed, warn, by = False, [], {e["num"]: e for e in qd["shorts"]}
    for site, slots in SLOTS.items():
        reserve = qd.setdefault("reserve", {}).setdefault(site, [])
        for n, slot in [(n, slot) for n in range(DAYS_AHEAD + 1) for slot in slots]:
            day, early = (now + datetime.timedelta(days=n)).date(), len(slots) > 1 and slot < NOON
            booked = [datetime.datetime.fromisoformat(e["when"][site]).time() for e in qd["shorts"] if e["when"].get(site, "")[:10] == day.isoformat()
                      and site not in e.get("cancel", []) and e.get("status", {}).get(site, "pending") in ("pending", "scheduled")]
            if booked if len(slots) == 1 else any((w < NOON) == early for w in booked): continue
            t, soon = datetime.datetime.combine(day, slot), now.replace(tzinfo=None, second=0, microsecond=0) + datetime.timedelta(minutes=30)
            if t < soon:
                t = soon
                if t.date() != day or t.time() > LAST_START or early and t.time() >= NOON: continue   # too late today
            while reserve and (reserve[0] not in by or site in by[reserve[0]]["when"]): reserve.pop(0); changed = True   # unknown or already used
            if not reserve: warn.append(f"{site}: nothing to post on {day} and the reserve is empty"); continue
            e = by[reserve.pop(0)]
            e["when"][site] = t.isoformat()[:16]; e.setdefault("status", {})[site] = "pending"; changed = True
            print(f'#{e["num"]} {site}: auto-filled empty day {day} from the reserve')
        if len(reserve) < 3 * len(slots): warn.append(f"{site}: only {len(reserve)} videos left in the reserve")
    return changed, warn


def main():
    mode = sys.argv[1] if len(sys.argv) > 1 else "check"
    qd, copy = json.loads(QUEUE.read_text()), json.loads(COPY.read_text())
    now, problems = datetime.datetime.now(TZ), []
    filled, warnings = fill_gaps(qd, now)
    rolled = roll_overdue(qd, now)
    spaced = space_youtube(qd) or filled or rolled
    for w in warnings: print("::warning::" + w)
    for e in qd["shorts"]:
        c = copy.get(e["num"])
        if not c and ({"youtube", "x"} & set(e["when"])): problems.append(f'#{e["num"]}: no post copy'); continue   # TikTok-only entries carry their own copy
        if c and "x" in e["when"] and len(c["x"]) > 280: problems.append(f'#{e["num"]}: X text {len(c["x"])} > 280')
        if "tiktok" in e["when"] and (len(e["tiktok"]["caption"]) > 2200 or len(e["tiktok"]["title"]) > 90): problems.append(f'#{e["num"]}: TikTok text too long')
        for site, w in e["when"].items():
            if site not in e.get("cancel", []) and e.get("status", {}).get(site, "pending") == "pending" and datetime.datetime.fromisoformat(w).replace(tzinfo=TZ) <= now + datetime.timedelta(minutes=10):
                problems.append(f'#{e["num"]} {site}: {w} is in the past')
        days = {}
    for e in qd["shorts"]:   # never two of our new Shorts on YouTube the same day
        if "youtube" not in e["when"] or "youtube" in e.get("cancel", []): continue   # TikTok-only Shorts, or being taken off YouTube
        d = e["when"]["youtube"][:10]
        if d in days: problems.append(f'#{e["num"]} and #{days[d]} both on YouTube {d}')
        days[d] = e["num"]
    print("\n".join(problems) or "queue ok")
    if mode != "post":
        sys.exit(1 if problems else 0)
    changed = read_back(qd, now) or spaced
    if yt.ready():   # direct upload switched on: take future YouTube posts back from Buffer
        for e in qd["shorts"]:
            w = e["when"].get("youtube")
            if w and e.get("buffer_ids", {}).get("youtube") and e.get("status", {}).get("youtube") == "scheduled" and datetime.datetime.fromisoformat(w).replace(tzinfo=TZ) > now + datetime.timedelta(minutes=10):
                e["replace"] = sorted(set(e.get("replace", [])) | {"youtube"})
    for e in qd["shorts"]:   # "replace": [sites] = a new cut of the video: delete the scheduled Buffer post, then schedule it again (Buffer keeps the old file)
        for site in e.pop("replace", []):
            pid = e.get("buffer_ids", {}).get(site)
            if site == "youtube" and e.get("yt_id"):
                try: gone = yt.remove(e["yt_id"])
                except Exception as err: gone = f"could not remove ({str(err)[:200]})"
                print(f'#{e["num"]} youtube: {e["yt_id"]} {gone}')
                if gone != "deleted": continue   # still on YouTube: leave the entry as it is
                e.pop("yt_id")
            if pid:
                r = q(D, {"i": {"id": pid}}); res = (r.get("data") or {}).get("deletePost") or {}
                print(f'#{e["num"]} {site}: delete {pid} -> {res.get("__typename") or json.dumps(r)[:200]}')
                e["buffer_ids"].pop(site, None)
            e.setdefault("status", {})[site] = "pending"; e.get("errors", {}).pop(site, None); changed = True
    for e in qd["shorts"]:   # "cancel": [sites] = take the post off that site: delete the Buffer post and drop the site from "when"
        for site in e.pop("cancel", []):
            pid = e.get("buffer_ids", {}).get(site)
            if site == "youtube" and e.get("yt_id"):
                try: gone = yt.remove(e["yt_id"])
                except Exception as err: gone = f"could not remove ({str(err)[:200]})"
                print(f'#{e["num"]} youtube: {e["yt_id"]} {gone}')
                if gone != "deleted": continue   # still on YouTube: leave the entry as it is
                e.pop("yt_id")
            if pid:
                r = q(D, {"i": {"id": pid}}); res = (r.get("data") or {}).get("deletePost") or {}
                print(f'#{e["num"]} {site}: cancel {pid} -> {res.get("__typename") or json.dumps(r)[:200]}')
                e["buffer_ids"].pop(site, None)
            w = e["when"].pop(site, None); e.get("status", {}).pop(site, None); e.get("errors", {}).pop(site, None)
            e.setdefault("cancelled", {})[site] = w; changed = True
    for e in qd["shorts"]:   # Buffer's free plan holds 10 queued posts per channel: retry those once slots free up
        for site, err in list(e.get("errors", {}).items()):
            if is_limit(err) and e.get("status", {}).get(site) == "error":
                e["status"][site] = "pending"; del e["errors"][site]; changed = True
        if not e.get("errors"): e.pop("errors", None)
    # earliest due post first on every channel, so Buffer's 10-queued-post cap always holds the next posts in date order
    todo = sorted(((w, e["num"], site, e) for e in qd["shorts"] for site, w in e["when"].items() if e.setdefault("status", {}).get(site, "pending") == "pending"), key=lambda x: x[0])
    # Tyson, Dec 15 2026: never queue far ahead, so each result can change the next video. Later posts stay "pending" here.
    horizon = now + datetime.timedelta(days=DAYS_AHEAD)
    todo = [t for t in todo if datetime.datetime.fromisoformat(t[0]).replace(tzinfo=TZ) <= horizon]
    reach, full = {}, set()
    for w, _, site, e in todo:
        st = e["status"]
        if site in full: continue   # Buffer said this channel is full: the rest wait for the next run (no calls, so no 429)
        if e["media"] not in reach: reach[e["media"]] = media_ok(e["media"])
        if not reach[e["media"]]: print(f'#{e["num"]} {site}: {BASE + e["media"]} not reachable, skipped'); continue
        if True:
            if any(p.startswith(f'#{e["num"]} {site}:') or p.startswith(f'#{e["num"]}:') for p in problems): print(f'#{e["num"]} {site}: skipped (see above)'); continue
            if site == "youtube" and yt.ready():
                try:
                    e["yt_id"], how = yt.upload(BASE + e["media"], copy[e["num"]], datetime.datetime.fromisoformat(w).replace(tzinfo=TZ))
                    st[site] = "scheduled"; changed = True; print(f'#{e["num"]} youtube: {how} {e["yt_id"]}, due {e["when"][site]}')
                    if "WARNING" in how: print(f'::error::#{e["num"]} youtube: {how}')
                except Exception as err: print(f'::error::#{e["num"]} youtube: direct upload failed, will retry next run: {str(err)[:300]}')
                continue
            try:
                r = q(M, {"i": inputs(e, copy.get(e["num"], {}), site)})
            except RateLimited:
                print("Buffer rate limit: stopping here; the next run carries on"); break
            res = (r.get("data") or {}).get("createPost") or {}
            if res.get("__typename") == "PostActionSuccess":
                st[site] = "scheduled"; e.setdefault("buffer_ids", {})[site] = res["post"]["id"]; changed = True
                print(f'#{e["num"]} {site}: scheduled {res["post"]["dueAt"]}')
            elif is_limit(res.get("message")):
                full.add(site); st[site] = "pending"; e.get("errors", {}).pop(site, None); changed = True
                print(f'{site}: Buffer refused for now ({res["message"][:160]}); #{e["num"]} and later {site} posts wait for the next run')
            else:
                st[site] = "error"; e.setdefault("errors", {})[site] = (res.get("message") or json.dumps(r))[:300]; changed = True
                print(f'#{e["num"]} {site}: ERROR {e["errors"][site]}')
    if changed:
        QUEUE.write_text(json.dumps(qd, indent=1, ensure_ascii=False) + "\n")


if __name__ == "__main__":
    main()
