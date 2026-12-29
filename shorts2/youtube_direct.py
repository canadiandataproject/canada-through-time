"""Upload Shorts straight to YouTube with Google's own API, no Buffer. Used by buffer_queue.py when these repo secrets exist:
YT_CLIENT_ID, YT_CLIENT_SECRET, YT_REFRESH_TOKEN (scope https://www.googleapis.com/auth/youtube).

A Short is uploaded as private with a publish time, so YouTube itself puts it live on the minute even if GitHub runs late.
Since Nov 2 2026 uploads from unverified API projects may be public (YouTube Data API revision history). The Google consent
screen must be "In production", not "Testing": Testing sign-ins expire after 7 days.
Safety: never uploads a title that is already on the channel, never deletes a video that is public."""
import datetime, json, os, urllib.error, urllib.parse, urllib.request

API, UP = "https://www.googleapis.com/youtube/v3/", "https://www.googleapis.com/upload/youtube/v3/videos"
CHANNEL = "UC9Zz32MMbgtJnHIS81ZpKgA"
_tok = None


def ready():
    return all(os.environ.get(k) for k in ("YT_CLIENT_ID", "YT_CLIENT_SECRET", "YT_REFRESH_TOKEN"))


def token():
    global _tok
    if not _tok:
        body = urllib.parse.urlencode(dict(client_id=os.environ["YT_CLIENT_ID"], client_secret=os.environ["YT_CLIENT_SECRET"],
                                           refresh_token=os.environ["YT_REFRESH_TOKEN"], grant_type="refresh_token")).encode()
        _tok = json.load(urllib.request.urlopen("https://oauth2.googleapis.com/token", body, timeout=60))["access_token"]
    return _tok


def call(method, url, params=None, body=None, headers=None):
    """Returns (json, response headers). Raises RuntimeError with Google's own message, never with a credential."""
    data = body if isinstance(body, bytes) or body is None else json.dumps(body).encode()
    h = {"Authorization": "Bearer " + token(), **({} if data is None else {"Content-Type": "application/json; charset=UTF-8"}), **(headers or {})}
    req = urllib.request.Request(url + ("?" + urllib.parse.urlencode(params) if params else ""), data=data, headers=h, method=method)
    try:
        with urllib.request.urlopen(req, timeout=600) as r:
            t = r.read(); return (json.loads(t) if t else {}), r.headers
    except urllib.error.HTTPError as err:
        raise RuntimeError(f"YouTube {err.code}: {err.read().decode('utf-8', 'replace')[:300]}") from None


def on_channel():
    """{title: video id} for the newest 50 uploads, scheduled ones included. Also proves we are on the right channel."""
    ch = call("GET", API + "channels", dict(part="id,contentDetails", mine="true"))[0].get("items", [])
    if not ch or ch[0]["id"] != CHANNEL: raise RuntimeError("signed in to the wrong YouTube channel, nothing uploaded")
    pl = ch[0]["contentDetails"]["relatedPlaylists"]["uploads"]
    it = call("GET", API + "playlistItems", dict(part="snippet", playlistId=pl, maxResults=50))[0]["items"]
    return {i["snippet"]["title"].strip(): i["snippet"]["resourceId"]["videoId"] for i in it}


def upload(media_url, copy, due):
    """due = aware datetime. Returns (video id, note)."""
    have = on_channel()
    if copy["title"].strip() in have: return have[copy["title"].strip()], "already on the channel, not uploaded again"
    video = urllib.request.urlopen(media_url, timeout=300).read()
    assert len(video) > 100_000, "video file looks empty"
    status = {"privacyStatus": "public", "selfDeclaredMadeForKids": False, "embeddable": True}
    if due > datetime.datetime.now(datetime.timezone.utc) + datetime.timedelta(minutes=10):
        status.update(privacyStatus="private", publishAt=due.astimezone(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"))
    meta = {"snippet": {"title": copy["title"], "description": copy["desc"], "categoryId": "27"}, "status": status}
    _, h = call("POST", UP, dict(uploadType="resumable", part="snippet,status", notifySubscribers="true"), meta,
                {"X-Upload-Content-Type": "video/mp4", "X-Upload-Content-Length": str(len(video))})
    r, _ = call("PUT", h["Location"], body=video, headers={"Content-Type": "video/mp4"})
    got = r.get("status", {})
    if got.get("privacyStatus") != status["privacyStatus"] or ("publishAt" in status and not got.get("publishAt")):
        return r["id"], f"WARNING: YouTube saved it as {got}"
    return r["id"], "uploaded"


def state(vid):
    it = call("GET", API + "videos", dict(part="status,statistics", id=vid))[0].get("items")
    if not it: return "failed: not on the channel"
    s = it[0]["status"]
    if s["privacyStatus"] == "public": return f"sent https://www.youtube.com/shorts/{vid}"
    return f'scheduled for {s["publishAt"]}' if s.get("publishAt") else f'failed: {s["privacyStatus"]}, {s.get("uploadStatus")} {s.get("rejectionReason", "")}'.strip()


def remove(vid):
    """Only a video that has not gone public yet."""
    if state(vid).startswith("sent"): return "left alone: already public"
    call("DELETE", API + "videos", dict(id=vid)); return "deleted"
