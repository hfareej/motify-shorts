"""
NOT USED BY DEFAULT (main.py uses fetch_images.py / the image-slideshow
mode instead). Kept here as an optional alternative if you later want
actual moving background video clips instead of an image slideshow.

Fetches a free, legal, royalty-free background video clip from Pexels
(https://www.pexels.com/api/) based on a keyword, so we never touch
copyrighted Pinterest/Instagram art.

Pexels API is free: sign up at https://www.pexels.com/api/ and put the key
in the PEXELS_API_KEY GitHub secret.

Usage: python fetch_background.py "mountain time lapse" output.mp4
"""
import os
import random
import sys

import requests

PEXELS_API_KEY = os.environ["PEXELS_API_KEY"]
HEADERS = {"Authorization": PEXELS_API_KEY}


def fetch(keyword: str, out_path: str):
    resp = requests.get(
        "https://api.pexels.com/videos/search",
        headers=HEADERS,
        params={"query": keyword, "orientation": "portrait", "per_page": 10},
        timeout=30,
    )
    resp.raise_for_status()
    videos = resp.json().get("videos", [])
    if not videos:
        raise RuntimeError(f"No Pexels videos found for keyword: {keyword}")

    video = random.choice(videos)
    # Pick the highest-quality portrait file available (HD-ish, not 4K, to
    # keep the download/processing fast).
    files = sorted(
        [f for f in video["video_files"] if f.get("width", 0) <= 1080],
        key=lambda f: f.get("width", 0),
        reverse=True,
    ) or video["video_files"]
    file_url = files[0]["link"]

    with requests.get(file_url, stream=True, timeout=60) as r:
        r.raise_for_status()
        with open(out_path, "wb") as f:
            for chunk in r.iter_content(chunk_size=8192):
                f.write(chunk)

    print(f"Saved background clip for '{keyword}' to {out_path}")


if __name__ == "__main__":
    fetch(sys.argv[1], sys.argv[2])
