"""Icon bank helpers: list names for prompts, pick icons for a video."""
import json
import os
import random

ICON_DIR = os.path.join(os.path.dirname(__file__), "..", "assets", "icons")
with open(os.path.join(ICON_DIR, "bank.json"), encoding="utf-8") as _f:
    BANK = json.load(_f)


def names_for_prompt() -> str:
    return ", ".join(sorted(BANK))


def choose(requested, n, mood):
    """Returns n icon PNG paths: Gemini's picks where valid, else mood-fitting
    icons, never repeating one within a video."""
    picks = [r for r in (requested or []) if r in BANK][:n]
    pool = [k for k, v in BANK.items() if mood in v and k not in picks]
    random.shuffle(pool)
    while len(picks) < n and pool:
        picks.append(pool.pop())
    return [os.path.join(ICON_DIR, p + ".png") for p in picks]
