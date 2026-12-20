"""
The shared core: given ONE idea dict (whichever way it was chosen — the
daily rotation, or a manually-fed idea), builds the video and posts it
everywhere. Both main.py (scheduled, 3x/day) and manual_post.py (on-demand,
when you feed in a new idea) call this same function, so there's only one
pipeline to maintain.
"""
import json
import os
import subprocess
import sys
import traceback

sys.path.insert(0, os.path.dirname(__file__))
from icon_bank import choose  # noqa: E402

SCRIPTS = os.path.dirname(__file__)
WORK = "/tmp/run"

BRAND_TEXT = os.environ.get("BRAND_TEXT", "motIFY")


def run(cmd):
    print("+", " ".join(cmd))
    subprocess.run(cmd, check=True)


def process_idea(idea: dict) -> list:
    os.makedirs(WORK, exist_ok=True)
    print("Idea:", idea["id"], idea["caption_full"])

    voice_path = f"{WORK}/voice.wav"
    out_path = f"{WORK}/final.mp4"
    img_prefix = f"{WORK}/img"
    mood = idea.get("mood", "energetic")
    if mood not in ("energetic", "sad", "calm"):
        mood = "energetic"
    num_images = {"energetic": 5, "sad": 3, "calm": 3}[mood]

    # 1. Slideshow images (free, royalty-free, via Pexels Photos API)
    images_csv = subprocess.check_output(
        [sys.executable, f"{SCRIPTS}/fetch_media.py", idea["visual_keyword"], str(num_images), f"{WORK}/media"]
    ).decode().strip().splitlines()[-1]

    # 2. Voice-over (free, open-source, via Piper TTS)
    run([sys.executable, f"{SCRIPTS}/generate_voice.py", idea["caption_full"], voice_path, "en_US-amy-medium", mood])

    # 3. Background music (local royalty-free file you committed)
    music_path = subprocess.check_output([sys.executable, f"{SCRIPTS}/pick_music.py", mood]).decode().strip()

    icons = choose(idea.get("icons"), len(idea["lines"]), mood)

    # 4. Assemble final slideshow video with synced, variable-size captions
    run([
        sys.executable, f"{SCRIPTS}/generate_video.py",
        images_csv, voice_path, music_path,
        json.dumps(idea["lines"]), BRAND_TEXT, out_path, mood, ",".join(icons),
    ])

    full_caption = f"{idea['caption_full']}\n\n{idea['hashtags']}"
    results = []

    # 5. Post to Facebook
    try:
        run([sys.executable, f"{SCRIPTS}/post_facebook.py", out_path, full_caption])
        results.append("Facebook: posted")
    except Exception:
        traceback.print_exc()
        results.append("Facebook: FAILED (see Actions log)")

    # 6. Post to YouTube
    try:
        run([sys.executable, f"{SCRIPTS}/post_youtube.py", out_path, idea["caption_full"], full_caption])
        results.append("YouTube: posted")
    except Exception:
        traceback.print_exc()
        results.append("YouTube: FAILED (see Actions log)")

    # 7. Notify
    message = f"[{BRAND_TEXT}] Idea #{idea['id']} — {idea['caption_full'][:60]}...\n" + "\n".join(results)
    try:
        run([sys.executable, f"{SCRIPTS}/notify_telegram.py", message])
    except Exception:
        traceback.print_exc()

    return results
