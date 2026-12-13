#!/usr/bin/env python3
"""Refresh data/stats.json for the site.

- Telegram: reads the public subscriber count from https://t.me/<channel> (no token needed).
- YouTube:  uses the YouTube Data API v3 (needs the YOUTUBE_API_KEY environment variable).

If one source fails, its previous values are kept, so the site never loses data.
"""

import datetime
import json
import os
import pathlib
import re
import sys
import urllib.parse
import urllib.request

TELEGRAM_CHANNEL = "werfank"
YOUTUBE_HANDLE = "werfank"

OUT = pathlib.Path(__file__).resolve().parent.parent / "data" / "stats.json"
UA = "Mozilla/5.0 (compatible; merfank-site-stats/1.0)"


def http_get(url):
    req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept-Language": "en"})
    with urllib.request.urlopen(req, timeout=20) as resp:
        return resp.read().decode("utf-8", "replace")


def parse_telegram_subscribers(html):
    """Return the subscriber count from a t.me channel page, or None."""
    m = re.search(r'class="tgme_page_extra">([^<]+)<', html)
    if not m:
        return None
    text = m.group(1)
    m = re.match(r"\s*([\d\s\u00a0\u202f,.]+?)\s*(subscribers?|members?)", text, re.I)
    if not m:
        return None
    digits = re.sub(r"\D", "", m.group(1))
    return int(digits) if digits else None


def telegram_subscribers():
    return parse_telegram_subscribers(http_get(f"https://t.me/{TELEGRAM_CHANNEL}"))


def youtube_api(path, key, **params):
    params["key"] = key
    url = "https://www.googleapis.com/youtube/v3/" + path + "?" + urllib.parse.urlencode(params)
    return json.loads(http_get(url))


def youtube_stats(key):
    ch = youtube_api("channels", key, part="statistics,contentDetails", forHandle=YOUTUBE_HANDLE)
    items = ch.get("items") or []
    if not items:
        raise RuntimeError("YouTube channel not found for handle @" + YOUTUBE_HANDLE)
    item = items[0]

    stats = item.get("statistics", {})
    subs = None
    if not stats.get("hiddenSubscriberCount") and "subscriberCount" in stats:
        subs = int(stats["subscriberCount"])

    latest = None
    uploads = item.get("contentDetails", {}).get("relatedPlaylists", {}).get("uploads")
    if uploads:
        pl = youtube_api("playlistItems", key, part="snippet,contentDetails",
                         playlistId=uploads, maxResults=1)
        vids = pl.get("items") or []
        if vids:
            v = vids[0]
            snip = v.get("snippet", {})
            vid = v.get("contentDetails", {}).get("videoId")
            thumbs = snip.get("thumbnails", {})
            thumb = (thumbs.get("high") or thumbs.get("medium") or thumbs.get("default") or {}).get("url")
            latest = {
                "id": vid,
                "title": snip.get("title"),
                "published": v.get("contentDetails", {}).get("videoPublishedAt") or snip.get("publishedAt"),
                "thumbnail": thumb,
            }
    return subs, latest


def load_previous():
    try:
        return json.loads(OUT.read_text(encoding="utf-8"))
    except Exception:
        return {}


def main():
    data = load_previous()
    data.setdefault("telegram", {})
    data.setdefault("youtube", {})
    before = json.dumps({k: v for k, v in data.items() if k != "updated"}, sort_keys=True)

    try:
        subs = telegram_subscribers()
        if subs is not None:
            data["telegram"]["subscribers"] = subs
        else:
            print("Telegram: subscriber count not found, keeping previous value", file=sys.stderr)
    except Exception as e:
        print(f"Telegram: failed ({e}), keeping previous value", file=sys.stderr)

    key = os.environ.get("YOUTUBE_API_KEY", "").strip()
    if not key:
        print("YouTube: YOUTUBE_API_KEY is not set, skipping", file=sys.stderr)
    else:
        try:
            subs, latest = youtube_stats(key)
            if subs is not None:
                data["youtube"]["subscribers"] = subs
            if latest and latest.get("id"):
                data["youtube"]["latest_video"] = latest
        except Exception as e:
            print(f"YouTube: failed ({e}), keeping previous values", file=sys.stderr)

    after = json.dumps({k: v for k, v in data.items() if k != "updated"}, sort_keys=True)
    if after != before:
        data["updated"] = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")

    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print("stats.json written")


if __name__ == "__main__":
    main()
