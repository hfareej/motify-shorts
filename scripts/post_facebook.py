"""
Uploads the finished video as a Facebook Reel on your Page, using the
Graph API.

Required GitHub secrets:
  FB_PAGE_ID            - your Page's numeric ID
  FB_PAGE_ACCESS_TOKEN  - a LONG-LIVED Page access token with
                           pages_manage_posts + pages_read_engagement scopes
                           (generate once in Meta Business Suite /
                           Graph API Explorer, then exchange for a long-lived
                           token; Page tokens generated from a long-lived
                           User token do not expire).

Usage: python post_facebook.py video.mp4 "caption text"
"""
import os
import sys

import requests

FB_PAGE_ID = os.environ["FB_PAGE_ID"]
FB_PAGE_ACCESS_TOKEN = os.environ["FB_PAGE_ACCESS_TOKEN"]
GRAPH_VERSION = "v21.0"


def post_reel(video_path: str, caption: str) -> str:
    # Reels upload is a 3-step resumable upload: start -> upload -> publish.
    base = f"https://graph.facebook.com/{GRAPH_VERSION}/{FB_PAGE_ID}"

    start = requests.post(
        f"{base}/video_reels",
        data={"upload_phase": "start", "access_token": FB_PAGE_ACCESS_TOKEN},
        timeout=30,
    )
    start.raise_for_status()
    data = start.json()
    video_id = data["video_id"]
    upload_url = data["upload_url"]

    with open(video_path, "rb") as f:
        video_bytes = f.read()

    upload = requests.post(
        upload_url,
        headers={
            "Authorization": f"OAuth {FB_PAGE_ACCESS_TOKEN}",
            "offset": "0",
            "file_size": str(len(video_bytes)),
        },
        data=video_bytes,
        timeout=300,
    )
    upload.raise_for_status()

    publish = requests.post(
        f"{base}/video_reels",
        data={
            "upload_phase": "finish",
            "video_id": video_id,
            "description": caption,
            "video_state": "PUBLISHED",
            "access_token": FB_PAGE_ACCESS_TOKEN,
        },
        timeout=60,
    )
    publish.raise_for_status()
    return video_id


if __name__ == "__main__":
    video_path, caption = sys.argv[1], sys.argv[2]
    vid = post_reel(video_path, caption)
    print(f"Posted Facebook Reel, video_id={vid}")
