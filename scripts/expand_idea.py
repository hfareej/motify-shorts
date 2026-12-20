"""
Turns a rough idea YOU feed in (a half-formed thought, a theme, or even a
full quote you found somewhere) into the full structured format the
pipeline needs: caption_full, lines (with **emphasis** marked), hashtags,
visual_keyword. Uses Gemini's free text tier — same as generate_ideas.py.

Usage: python expand_idea.py "raw idea or theme text"
"""
import json
import os
import sys

import requests

from icon_bank import names_for_prompt

GEMINI_API_KEY = os.environ["GEMINI_API_KEY"]
MODEL = os.environ.get("GEMINI_MODEL", "gemini-3.8-flash")

PROMPT_TEMPLATE = """You write short motivational captions for a faceless
Instagram/Facebook/YouTube Shorts channel called "motIFY". The pattern that
works for this channel: a SURPRISING or counter-intuitive twist (not a
generic "believe in yourself" quote), written so the reader personally
relates to it and wants to share it, 15-35 words, plain spoken English, no
emoji.

A person feeding ideas into this channel gave you this raw idea/theme to
turn into a finished caption:

"{raw_idea}"

If it's already a complete, well-written line, polish it lightly to fit
the pattern above instead of replacing it. If it's just a theme or rough
thought, write a brand new caption that captures it, in that pattern.

Return ONLY a single JSON object (no array, no other text) with these keys:
- "caption_full": the full one-liner (string)
- "lines": the caption split into 3-6 short phrases for on-screen captions,
  in reading order (array of strings). Mark the ONE strongest word or short
  phrase per relevant line with **double asterisks** so it renders bigger
  on screen — don't overdo it, 1-2 marked phrases total is enough.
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
"""


def expand(raw_idea: str) -> dict:
    url = (
        f"https://generativelanguage.googleapis.com/v1beta/models/"
        f"{MODEL}:generateContent?key={GEMINI_API_KEY}"
    )
    body = {
        "contents": [{"parts": [{"text": PROMPT_TEMPLATE.format(raw_idea=raw_idea, icon_names=names_for_prompt())}]}],
        "generationConfig": {"response_mime_type": "application/json"},
    }
    resp = requests.post(url, json=body, timeout=120)
    resp.raise_for_status()
    text = resp.json()["candidates"][0]["content"]["parts"][0]["text"]
    return json.loads(text)


if __name__ == "__main__":
    idea = expand(sys.argv[1])
    print(json.dumps(idea))
