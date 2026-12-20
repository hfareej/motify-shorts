"""
Grows the idea bank automatically so you never have to hand-write captions
forever. Runs weekly (see .github/workflows/generate_ideas.yml), not on
every video — it tops up content/ideas.json with a batch of NEW ideas and
commits the file back to the repo.

How it finds "good" motivations, concretely:
  1. Google's Gemini API (free tier for TEXT — unlike video, this is
     genuinely free at this volume, official, no reseller tricks) is given
     a prompt that encodes the exact pattern we found in your 5 reference
     reels: a short, SURPRISING, personally-relatable one-liner — not a
     generic "believe in yourself" quote.
  2. It must return structured JSON (id/caption/lines/hashtags/keyword) in
     our exact schema, ready to drop into ideas.json.
  3. A cheap duplicate filter rejects anything too similar (by word overlap)
     to captions already in the bank, so it doesn't repeat itself.
  4. Nothing is auto-trusted blindly forever: every batch is appended to a
     "content/ideas_review.json" file FIRST. You skim it once (30 seconds,
     delete anything weak) before it's promoted into ideas.json. This is a
     deliberate human checkpoint — fully unattended quality control is how
     channels end up posting "mokkai" (low-effort/off-brand) content.

Usage: python generate_ideas.py 15   # generates 15 new candidate ideas
"""
import json
import os
import re
import sys

import requests

from icon_bank import names_for_prompt

GEMINI_API_KEY = os.environ["GEMINI_API_KEY"]
MODEL = os.environ.get("GEMINI_MODEL", "gemini-3.8-flash")
IDEAS_PATH = os.path.join(os.path.dirname(__file__), "..", "content", "ideas.json")
REVIEW_PATH = os.path.join(os.path.dirname(__file__), "..", "content", "ideas_review.json")

PROMPT_TEMPLATE = """You write short motivational captions for a faceless
Instagram/Facebook/YouTube Shorts channel called "motIFY". Study this
pattern from the channel's best-performing reference reels before writing:

- NOT generic ("believe in yourself", "never give up" on its own).
- A SURPRISING or counter-intuitive twist the viewer doesn't see coming
  ("Nobody is coming to save you. And that's the best news you'll hear all
  year.").
- Written so the reader personally relates to it and wants to send it to
  someone ("send this to a friend who needs it").
- Short: 15-30 words total.
- Plain, spoken English, no corporate/cliche phrasing, no emoji.

Existing captions already used (do NOT repeat these ideas or phrasing):
{existing}

Return exactly {count} NEW ideas as a JSON array. Each item must have:
- "caption_full": the full one-liner (string)
- "lines": the same caption split into 3-6 short phrases for on-screen
  captions, in reading order (array of strings)
- "hashtags": 5 relevant hashtags, space-separated, starting with # (string)
- "icons": array with exactly ONE icon name per entry of "lines" (same order),
  each a small illustration that visually matches that phrase. Use ONLY names
  from this list: {icon_names}
- "mood": exactly one of "energetic" (fired-up, push-harder, discipline, hustle,
  comeback, winning), "sad" (heartbreak, love failure, loss, loneliness,
  regret, healing — a quiet, melancholic feel) or "calm" (peace, patience,
  gratitude, gentle hope). Pick what the caption truly feels like.
- "visual_keyword": 2-4 words for a stock VIDEO search whose footage matches
  the mood. energetic: dynamic motion, e.g. "running sunrise city", "boxing
  training gym", "mountain climbing". sad: e.g. "rain window night", "lonely
  road fog", "empty street evening". calm: e.g. "ocean waves sunrise" (string)

Return ONLY the JSON array, no other text.
"""


def load_existing_captions():
    with open(IDEAS_PATH, "r", encoding="utf-8") as f:
        ideas = json.load(f)
    return ideas, [i["caption_full"] for i in ideas]


def too_similar(new_caption: str, existing_captions, threshold=0.6) -> bool:
    new_words = set(re.findall(r"\w+", new_caption.lower()))
    for existing in existing_captions:
        existing_words = set(re.findall(r"\w+", existing.lower()))
        if not existing_words:
            continue
        overlap = len(new_words & existing_words) / len(new_words | existing_words)
        if overlap >= threshold:
            return True
    return False


def call_gemini(prompt: str) -> str:
    url = (
        f"https://generativelanguage.googleapis.com/v1beta/models/"
        f"{MODEL}:generateContent?key={GEMINI_API_KEY}"
    )
    body = {
        "contents": [{"parts": [{"text": prompt}]}],
        "generationConfig": {"response_mime_type": "application/json"},
    }
    resp = requests.post(url, json=body, timeout=120)
    resp.raise_for_status()
    data = resp.json()
    return data["candidates"][0]["content"]["parts"][0]["text"]


def main(count: int):
    ideas, existing_captions = load_existing_captions()
    next_id = max(int(i["id"]) for i in ideas) + 1

    prompt = PROMPT_TEMPLATE.format(
        existing="\n".join(f"- {c}" for c in existing_captions[-40:]),
        count=count,
        icon_names=names_for_prompt(),
    )
    raw = call_gemini(prompt)
    candidates = json.loads(raw)

    accepted = []
    for c in candidates:
        if too_similar(c["caption_full"], existing_captions):
            print(f"Skipped (too similar): {c['caption_full'][:60]}")
            continue
        c["id"] = f"{next_id:03d}"
        next_id += 1
        accepted.append(c)
        existing_captions.append(c["caption_full"])

    # Append to the REVIEW file (not directly into ideas.json) so a human
    # skims it before it goes live.
    if os.path.exists(REVIEW_PATH):
        with open(REVIEW_PATH, "r", encoding="utf-8") as f:
            review = json.load(f)
    else:
        review = []
    review.extend(accepted)
    with open(REVIEW_PATH, "w", encoding="utf-8") as f:
        json.dump(review, f, indent=2, ensure_ascii=False)

    print(f"Added {len(accepted)} new candidate ideas to content/ideas_review.json")
    print("Review them, then move the good ones into content/ideas.json.")


if __name__ == "__main__":
    main(int(sys.argv[1]) if len(sys.argv) > 1 else 15)
