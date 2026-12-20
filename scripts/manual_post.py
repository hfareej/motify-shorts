"""
On-demand entry point: YOU feed in a new idea (a rough thought, a theme, or
a quote you found), this expands it into the full format, posts a video
from it RIGHT NOW (doesn't wait for the daily rotation), and also saves it
into content/ideas.json so it's in the rotation forever after.

Triggered from the GitHub Actions tab (workflow_dispatch input) — see
.github/workflows/manual_idea.yml — so you never need to touch code, just
paste your idea into a text box and click "Run workflow".

Usage: python manual_post.py "raw idea or theme text"
"""
import json
import os
import sys

from expand_idea import expand
from pipeline import process_idea

IDEAS_PATH = os.path.join(os.path.dirname(__file__), "..", "content", "ideas.json")


def main(raw_idea: str):
    idea = expand(raw_idea)

    with open(IDEAS_PATH, "r", encoding="utf-8") as f:
        ideas = json.load(f)
    next_id = max(int(i["id"]) for i in ideas) + 1
    idea["id"] = f"{next_id:03d}"

    # Post it immediately
    process_idea(idea)

    # Then save it for future rotation too
    ideas.append(idea)
    with open(IDEAS_PATH, "w", encoding="utf-8") as f:
        json.dump(ideas, f, indent=2, ensure_ascii=False)
    print(f"Saved new idea #{idea['id']} into content/ideas.json for future rotation.")


if __name__ == "__main__":
    main(sys.argv[1])
