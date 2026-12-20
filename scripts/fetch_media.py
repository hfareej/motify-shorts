"""
Fetches 3 background media items for the short: royalty-free Pixabay stock
VIDEO clips first (real motion), topping up with Pixabay photos if there
aren't enough video results. Prints the downloaded paths, comma separated.

Usage: python fetch_media.py "mountain sunrise" 3 /tmp/run/media
"""
import os
import random
import sys

import requests

KEY = os.environ["PIXABAY_API_KEY"].split()[-1]


def download(url, path):
    with requests.get(url, stream=True, timeout=120) as r:
        r.raise_for_status()
        with open(path, "wb") as f:
            for chunk in r.iter_content(chunk_size=1 << 16):
                f.write(chunk)


def fetch_videos(keyword, count, prefix):
    try:
        r = requests.get("https://pixabay.com/api/videos/",
                         params={"key": KEY, "q": keyword, "safesearch": "true", "per_page": 30}, timeout=30)
        r.raise_for_status()
        hits = r.json().get("hits", [])
    except Exception as e:  # noqa
        print("Video search failed:", e)
        return []
    # prefer clips of a sensible length (5-30s)
    hits = [h for h in hits if 4 <= h.get("duration", 0) <= 40] or hits
    random.shuffle(hits)
    paths = []
    for h in hits:
        if len(paths) >= count:
            break
        v = h["videos"]
        for size in ("medium", "small", "large", "tiny"):
            url = v.get(size, {}).get("url")
            if url:
                break
        else:
            continue
        p = f"{prefix}_{len(paths)}.mp4"
        try:
            download(url, p)
            paths.append(p)
            print(f"Saved video {p} ({size}, {h.get('duration')}s, by {h.get('user')})", file=sys.stderr)
        except Exception as e:  # noqa
            print("Video download failed:", e, file=sys.stderr)
    return paths


def fetch_photos(keyword, count, prefix, start):
    params = {"key": KEY, "q": keyword, "image_type": "photo", "orientation": "vertical",
              "safesearch": "true", "per_page": 20}
    hits = requests.get("https://pixabay.com/api/", params=params, timeout=30).json().get("hits", [])
    if not hits:
        params.pop("orientation")
        hits = requests.get("https://pixabay.com/api/", params=params, timeout=30).json().get("hits", [])
    if not hits:
        raise RuntimeError(f"No Pixabay media found for: {keyword}")
    random.shuffle(hits)
    paths = []
    for i in range(count):
        h = hits[i % len(hits)]
        p = f"{prefix}_{start + i}.jpg"
        download(h.get("largeImageURL") or h["webformatURL"], p)
        paths.append(p)
        print(f"Saved photo {p}", file=sys.stderr)
    return paths


if __name__ == "__main__":
    keyword, count, prefix = sys.argv[1], int(sys.argv[2]), sys.argv[3]
    paths = fetch_videos(keyword, count, prefix)
    if len(paths) < count:
        paths += fetch_photos(keyword, count - len(paths), prefix, len(paths))
    print(",".join(paths))
