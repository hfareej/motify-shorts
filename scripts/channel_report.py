"""
One Telegram report for ALL channels: YouTube (public stats via API key) and
Facebook Pages (page tokens). Keeps a daily snapshot in
content/stats_history.json so each report shows what changed since the last one.

Env: YT_API_KEY, TELEGRAM_BOT_TOKEN, TELEGRAM_CHAT_ID
     FB_PAGES  (optional) JSON: [{"name": "...", "id": "...", "token": "..."}, ...]
"""
import datetime as dt
import json
import os
import sys

import requests

HERE = os.path.dirname(__file__)
HISTORY = os.path.join(HERE, "..", "content", "stats_history.json")

YT_CHANNELS = [  # name, channel id
    ("Imagine What If", "UCgTut8COCJTqFg4tgzpW9fA"),
    ("Thafseer Tamil", "UCr2uqQhQaAumQ08PO2SAB1Q"),
    ("Pause and Answer", "UCWGuQd_7B9Uv6mMb_mDlJHQ"),
    ("Kidzy", "UC1Nmk1XtUuyt6jmPDKdSqqQ"),
    ("Motify", "UCSmnm_bsp_mEXOjUA3Ccraw"),
]
GRAPH = "https://graph.facebook.com/v21.0"


def clean(v):
    parts = (v or "").split()
    return parts[-1] if parts else ""


def yt_stats(key):
    ids = ",".join(c for _, c in YT_CHANNELS)
    r = requests.get("https://www.googleapis.com/youtube/v3/channels",
                     params={"part": "statistics", "id": ids, "key": key}, timeout=30)
    r.raise_for_status()
    by_id = {i["id"]: i["statistics"] for i in r.json().get("items", [])}
    out = {}
    for name, cid in YT_CHANNELS:
        s = by_id.get(cid)
        if s:
            out["yt:" + name] = {"views": int(s.get("viewCount", 0)),
                                 "subs": int(s.get("subscriberCount", 0)),
                                 "posts": int(s.get("videoCount", 0))}
    return out


def fb_stats(pages):
    out, notes = {}, []
    for p in pages:
        key = "fb:" + p["name"]
        try:
            r = requests.get(f"{GRAPH}/{p['id']}",
                             params={"fields": "followers_count,fan_count", "access_token": p["token"]}, timeout=30)
            r.raise_for_status()
            j = r.json()
            rec = {"subs": int(j.get("followers_count") or j.get("fan_count") or 0)}
        except Exception as e:  # noqa
            notes.append(f"{p['name']}: followers unavailable ({e.__class__.__name__})")
            continue
        try:  # views over the last 28 days (needs read_insights); optional
            r = requests.get(f"{GRAPH}/{p['id']}/insights",
                             params={"metric": "page_media_view", "period": "days_28",
                                     "access_token": p["token"]}, timeout=30)
            vals = r.json()["data"][0]["values"]
            rec["views28"] = int(vals[-1]["value"])
        except Exception:  # noqa
            pass
        out[key] = rec
    return out, notes


def fmt_delta(n):
    return f"+{n:,}" if n > 0 else (f"{n:,}" if n < 0 else "0")


def build_message(today, cur, prev, prev_date, notes):
    lines = [f"📊 motIFY அறிக்கை · {today}"]
    if prev_date:
        lines.append(f"(மாற்றம்: {prev_date}-உடன் ஒப்பிடும்போது)")
    for title, prefix, icon in (("YouTube", "yt:", "▶️"), ("Facebook", "fb:", "📘")):
        rows = [(k[len(prefix):], v) for k, v in cur.items() if k.startswith(prefix)]
        if not rows:
            continue
        lines.append(f"\n{icon} {title}")
        for name, v in rows:
            old = prev.get(prefix + name, {})
            parts = []
            if "views" in v:
                d = f" ({fmt_delta(v['views'] - old['views'])})" if "views" in old else ""
                parts.append(f"views {v['views']:,}{d}")
            if "views28" in v:
                parts.append(f"28d views {v['views28']:,}")
            d = f" ({fmt_delta(v['subs'] - old['subs'])})" if "subs" in old else ""
            parts.append(f"{'subs' if prefix == 'yt:' else 'followers'} {v['subs']:,}{d}")
            if "posts" in v:
                parts.append(f"videos {v['posts']}")
            lines.append(f"• {name}: " + " · ".join(parts))
    if notes:
        lines.append("\n⚠️ " + "; ".join(notes))
    return "\n".join(lines)


def main():
    today = dt.date.today().isoformat()
    cur, notes = yt_stats(clean(os.environ["YT_API_KEY"])), []
    raw = (os.environ.get("FB_PAGES") or "").strip()
    try:
        pages = json.loads(raw or "[]")
    except Exception:
        print("FB_PAGES invalid JSON: len=%d first=%r" % (len(raw), raw[:1]))
        pages = []
    if pages:
        fb, notes = fb_stats(pages)
        cur.update(fb)
    else:
        notes.append("Facebook Pages not connected yet")
    try:
        hist = json.load(open(HISTORY))
    except Exception:  # noqa
        hist = {}
    prev_dates = sorted(d for d in hist if d < today)
    prev_date = prev_dates[-1] if prev_dates else None
    msg = build_message(today, cur, hist.get(prev_date, {}) if prev_date else {}, prev_date, notes)
    hist[today] = cur
    os.makedirs(os.path.dirname(HISTORY), exist_ok=True)
    json.dump(hist, open(HISTORY, "w"), indent=1)
    print(msg)
    if "--dry" not in sys.argv:
        sys.path.insert(0, HERE)
        from notify_telegram import send
        send(msg)


if __name__ == "__main__":
    main()
