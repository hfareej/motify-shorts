"""
Picks a random royalty-free music track from content/music/.
You need to download a handful of free tracks yourself (see README) and
commit them into content/music/ once — no API needed for this part.
"""
import os
import random
import sys

MUSIC_DIR = os.path.join(os.path.dirname(__file__), "..", "content", "music")


def pick():
    tracks = [f for f in os.listdir(MUSIC_DIR) if f.lower().endswith((".mp3", ".wav", ".m4a"))]
    if not tracks:
        raise RuntimeError(
            "No music files found in content/music/. Add a few free tracks "
            "(see README) and commit them."
        )
    return os.path.join(MUSIC_DIR, random.choice(tracks))


if __name__ == "__main__":
    print(pick())
