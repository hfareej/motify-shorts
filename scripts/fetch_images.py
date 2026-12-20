"""
Fetches N free, legal, royalty-free photos from Pixabay matching a keyword —
used to build an image slideshow instead of a single video clip background.

Switched from Pexels to Pixabay because Pexels paused issuing new API keys
(https://www.pexels.com/api/ — "New API key issuance is currently paused and
cannot be requested", checked Dec 2026). Pixabay's API is free and still
issuing keys.

Usage: python fetch_images.py "mountain sunrise" 3 /tmp/run/img
  -> writes /tmp/run/img_0.jpg, img_1.jpg, img_2.jpg
"""
import os
import random
import sys

import requests

PIXABAY_API_KEY = os.environ["PIXABAY_API_KEY"]


def fetch(keyword: str, count: int, out_prefix: str):
    resp = requests.get(
        "https://pixabay.com/api/",
        params={
            "key": PIXABAY_API_KEY,
            "q": keyword,
            "image_type": "photo",
            "orientation": "vertical",
            "safesearch": "true",
            "per_page": 20,
        },
        timeout=30,
    )
    resp.raise_for_status()
    hits = resp.json().get("hits", [])
    if not hits:
        # retry without orientation lock — some niche keywords have only
        # horizontal shots
        resp = requests.get(
            "https://pixabay.com/api/",
            params={
                "key": PIXABAY_API_KEY,
                "q": keyword,
                "image_type": "photo",
                "safesearch": "true",
                "per_page": 20,
            },
            timeout=30,
        )
        resp.raise_for_status()
        hits = resp.json().get("hits", [])
    if not hits:
        raise RuntimeError(f"No Pixabay photos found for keyword: {keyword}")

    random.shuffle(hits)
    chosen = hits[:count]
    if len(chosen) < count:
        # not enough unique results — repeat to fill
        chosen = (chosen * count)[:count]

    paths = []
    for i, hit in enumerate(chosen):
        # largeImageURL (<=1280px) is available on the free/Standard tier;
        # fullHDURL/imageURL need an approved account, so don't rely on them.
        url = hit.get("largeImageURL") or hit["webformatURL"]
        out_path = f"{out_prefix}_{i}.jpg"
        with requests.get(url, stream=True, timeout=60) as r:
            r.raise_for_status()
            with open(out_path, "wb") as f:
                for chunk in r.iter_content(chunk_size=8192):
                    f.write(chunk)
        paths.append(out_path)
        print(f"Saved {out_path} (contributor: {hit.get('user')})")

    return paths


if __name__ == "__main__":
    keyword, count, out_prefix = sys.argv[1], int(sys.argv[2]), sys.argv[3]
    fetch(keyword, count, out_prefix)
