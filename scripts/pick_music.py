"""
Picks a random royalty-free track from content/music/<mood>/ (energetic,
sad, calm). Falls back to any track if that mood folder is empty.
Usage: python pick_music.py [mood]
"""
import os
import random
import sys

MUSIC_DIR = os.path.join(os.path.dirname(__file__), "..", "content", "music")
EXT = (".mp3", ".wav", ".m4a")


def _tracks(d):
    if not os.path.isdir(d):
        return []
    out = [os.path.join(d, f) for f in os.listdir(d) if f.lower().endswith(EXT)]
    for sub in os.listdir(d):
        p = os.path.join(d, sub)
        if os.path.isdir(p) and not out:
            out += _tracks(p)
    return out


def pick(mood="energetic"):
    tracks = _tracks(os.path.join(MUSIC_DIR, mood)) or _tracks(MUSIC_DIR)
    if not tracks:
        raise RuntimeError("No music files found in content/music/")
    return random.choice(tracks)


if __name__ == "__main__":
    print(pick(sys.argv[1] if len(sys.argv) > 1 else "energetic"))
