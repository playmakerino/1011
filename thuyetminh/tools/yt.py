"""YouTube channel helper: upload, edit metadata, list videos, read stats.

Uses the YouTube Data API v3 and YouTube Analytics API with a personal OAuth
client (Desktop app type). Files live in D:\\keys, never in the repo:
  D:\\keys\\.env.youtube-oauth-client.json   OAuth client downloaded from Console
  D:\\keys\\.env.youtube-token.json          token written by `login`

  py -I tools\\yt.py login
  py -I tools\\yt.py channel
  py -I tools\\yt.py list [--max 50]
  py -I tools\\yt.py playlists
  py -I tools\\yt.py playlist-create "Title" [--desc ...] [--privacy public]
  py -I tools\\yt.py upload video.mp4 --title "..." [--desc-file d.txt] [--tags a,b]
        [--privacy private] [--srt sub.srt --lang vi] [--thumb t.jpg] [--playlist ID]
  py -I tools\\yt.py update VIDEO_ID [--title ...] [--desc-file ...] [--tags ...]
        [--privacy ...] [--playlist ID] [--srt sub.srt --lang vi] [--thumb t.jpg]
  py -I tools\\yt.py stats [--days 28] [--video VIDEO_ID]
"""
import argparse
import datetime as dt
import os
import sys

from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build
from googleapiclient.http import MediaFileUpload

KEYS = r"D:\keys"
CLIENT = os.path.join(KEYS, ".env.youtube-oauth-client.json")
TOKEN = os.path.join(KEYS, ".env.youtube-token.json")
SCOPES = [
    "https://www.googleapis.com/auth/youtube.force-ssl",
    "https://www.googleapis.com/auth/yt-analytics.readonly",
]


def creds(interactive=False):
    c = None
    if os.path.exists(TOKEN):
        c = Credentials.from_authorized_user_file(TOKEN, SCOPES)
    if c and c.valid:
        return c
    if c and c.expired and c.refresh_token:
        c.refresh(Request())
    else:
        if not interactive:
            sys.exit("No token. Run: py -I tools\\yt.py login")
        if not os.path.exists(CLIENT):
            sys.exit(f"Missing OAuth client file: {CLIENT}")
        flow = InstalledAppFlow.from_client_secrets_file(CLIENT, SCOPES)
        c = flow.run_local_server(port=0, prompt="consent")
    with open(TOKEN, "w", encoding="utf-8") as f:
        f.write(c.to_json())
    return c


def yt():
    return build("youtube", "v3", credentials=creds(), cache_discovery=False)


def read_desc(a):
    if getattr(a, "desc_file", None):
        with open(a.desc_file, encoding="utf-8") as f:
            return f.read()
    return getattr(a, "desc", None)


def snippet_from(a, base=None):
    s = dict(base or {})
    if a.title is not None:
        s["title"] = a.title
    d = read_desc(a)
    if d is not None:
        s["description"] = d
    if a.tags is not None:
        s["tags"] = [t.strip() for t in a.tags.split(",") if t.strip()]
    s.setdefault("categoryId", "1")  # Film & Animation
    s.setdefault("defaultLanguage", "vi")
    s.setdefault("defaultAudioLanguage", "vi")
    return s


def add_extras(y, vid, a):
    if a.srt:
        body = {"snippet": {"videoId": vid, "language": a.lang, "name": ""}}
        y.captions().insert(part="snippet", body=body,
                            media_body=MediaFileUpload(a.srt)).execute()
        print(f"captions uploaded ({a.lang})")
    if a.thumb:
        y.thumbnails().set(videoId=vid, media_body=MediaFileUpload(a.thumb)).execute()
        print("thumbnail set")
    if a.playlist:
        y.playlistItems().insert(part="snippet", body={"snippet": {
            "playlistId": a.playlist,
            "resourceId": {"kind": "youtube#video", "videoId": vid}}}).execute()
        print(f"added to playlist {a.playlist}")


def cmd_login(a):
    creds(interactive=True)
    print(f"token saved to {TOKEN}")
    cmd_channel(a)


def cmd_channel(a):
    r = yt().channels().list(part="snippet,statistics", mine=True).execute()
    for ch in r.get("items", []):
        st = ch["statistics"]
        print(f"{ch['id']}  {ch['snippet']['title']}  "
              f"videos={st.get('videoCount')} views={st.get('viewCount')} "
              f"subs={st.get('subscriberCount')}")


def cmd_list(a):
    y = yt()
    ch = y.channels().list(part="contentDetails", mine=True).execute()["items"][0]
    uploads = ch["contentDetails"]["relatedPlaylists"]["uploads"]
    ids, tok = [], None
    while len(ids) < a.max:
        r = y.playlistItems().list(part="contentDetails", playlistId=uploads,
                                   maxResults=min(50, a.max - len(ids)),
                                   pageToken=tok).execute()
        ids += [i["contentDetails"]["videoId"] for i in r["items"]]
        tok = r.get("nextPageToken")
        if not tok:
            break
    for i in range(0, len(ids), 50):
        r = y.videos().list(part="snippet,status,statistics",
                            id=",".join(ids[i:i + 50])).execute()
        for v in r["items"]:
            print(f"{v['id']}  {v['status']['privacyStatus']:8}  "
                  f"views={v['statistics'].get('viewCount', 0):>7}  "
                  f"{v['snippet']['title']}")


def cmd_playlists(a):
    r = yt().playlists().list(part="snippet,status,contentDetails", mine=True,
                              maxResults=50).execute()
    for p in r.get("items", []):
        print(f"{p['id']}  {p['status']['privacyStatus']:8}  "
              f"items={p['contentDetails']['itemCount']:>3}  {p['snippet']['title']}")


def cmd_playlist_create(a):
    body = {"snippet": {"title": a.title, "description": a.desc or "",
                        "defaultLanguage": "vi"},
            "status": {"privacyStatus": a.privacy}}
    p = yt().playlists().insert(part="snippet,status", body=body).execute()
    print(f"{p['id']}  {a.title}")


def cmd_upload(a):
    y = yt()
    body = {"snippet": snippet_from(a),
            "status": {"privacyStatus": a.privacy, "selfDeclaredMadeForKids": False,
                       "embeddable": True, "publicStatsViewable": True}}
    media = MediaFileUpload(a.video, chunksize=16 * 1024 * 1024, resumable=True)
    req = y.videos().insert(part="snippet,status", body=body, media_body=media)
    resp = None
    while resp is None:
        status, resp = req.next_chunk()
        if status:
            print(f"upload {status.progress() * 100:.0f}%", flush=True)
    vid = resp["id"]
    print(f"uploaded: https://youtu.be/{vid}  ({resp['status']['privacyStatus']})")
    add_extras(y, vid, a)


def cmd_update(a):
    y = yt()
    v = y.videos().list(part="snippet,status", id=a.video_id).execute()["items"]
    if not v:
        sys.exit("video not found")
    v = v[0]
    keep = {k: v["snippet"][k] for k in
            ("title", "description", "tags", "categoryId",
             "defaultLanguage", "defaultAudioLanguage") if k in v["snippet"]}
    body = {"id": a.video_id, "snippet": snippet_from(a, keep)}
    parts = ["snippet"]
    if a.privacy:
        # status is replaced as a whole: resend the current fields or YouTube
        # resets embeddable/publicStatsViewable to false.
        st = {k: v["status"][k] for k in
              ("embeddable", "publicStatsViewable", "license",
               "selfDeclaredMadeForKids") if k in v["status"]}
        st.setdefault("selfDeclaredMadeForKids", False)
        st["privacyStatus"] = a.privacy
        body["status"] = st
        parts.append("status")
    y.videos().update(part=",".join(parts), body=body).execute()
    print(f"updated {a.video_id}")
    add_extras(y, a.video_id, a)


def cmd_stats(a):
    ya = build("youtubeAnalytics", "v2", credentials=creds(), cache_discovery=False)
    end = dt.date.today()
    start = end - dt.timedelta(days=a.days)
    q = dict(ids="channel==MINE", startDate=str(start), endDate=str(end),
             metrics="views,estimatedMinutesWatched,averageViewDuration,"
                     "averageViewPercentage,subscribersGained")
    if a.video:
        q.update(dimensions="day", filters=f"video=={a.video}", sort="day")
    else:
        q.update(dimensions="video", sort="-views", maxResults=50)
    r = ya.reports().query(**q).execute()
    cols = [h["name"] for h in r["columnHeaders"]]
    print("  ".join(cols))
    for row in r.get("rows", []):
        print("  ".join(str(x) for x in row))


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    p = argparse.ArgumentParser()
    sub = p.add_subparsers(dest="cmd", required=True)
    sub.add_parser("login").set_defaults(f=cmd_login)
    sub.add_parser("channel").set_defaults(f=cmd_channel)
    s = sub.add_parser("list")
    s.add_argument("--max", type=int, default=50)
    s.set_defaults(f=cmd_list)
    sub.add_parser("playlists").set_defaults(f=cmd_playlists)
    s = sub.add_parser("playlist-create")
    s.add_argument("title")
    s.add_argument("--desc")
    s.add_argument("--privacy", default="public",
                   choices=["private", "unlisted", "public"])
    s.set_defaults(f=cmd_playlist_create)

    def meta(s, privacy_default):
        s.add_argument("--title")
        s.add_argument("--desc")
        s.add_argument("--desc-file")
        s.add_argument("--tags", help="comma separated")
        s.add_argument("--privacy", default=privacy_default,
                       choices=["private", "unlisted", "public"])
        s.add_argument("--srt")
        s.add_argument("--lang", default="vi")
        s.add_argument("--thumb")
        s.add_argument("--playlist")

    s = sub.add_parser("upload")
    s.add_argument("video")
    meta(s, "private")
    s.set_defaults(f=cmd_upload)
    s = sub.add_parser("update")
    s.add_argument("video_id")
    meta(s, None)
    s.set_defaults(f=cmd_update)
    s = sub.add_parser("stats")
    s.add_argument("--days", type=int, default=28)
    s.add_argument("--video")
    s.set_defaults(f=cmd_stats)
    a = p.parse_args()
    if a.cmd == "upload" and not a.title:
        a.title = os.path.splitext(os.path.basename(a.video))[0]
    a.f(a)


if __name__ == "__main__":
    main()
