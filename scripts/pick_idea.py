"""
Picks the next content idea from content/ideas.json WITHOUT needing any
external database — it rotates deterministically using the current UTC date
and the run-of-day (1st, 2nd or 3rd video today), so three separate GitHub
Actions runs on the same day never pick the same idea, and nothing needs to
be "remembered" between runs.
"""
import json
import os
import sys
from datetime import datetime, timezone

IDEAS_PATH = os.path.join(os.path.dirname(__file__), "..", "content", "ideas.json")


def pick():
    with open(IDEAS_PATH, "r", encoding="utf-8") as f:
        ideas = json.load(f)

    now = datetime.now(timezone.utc)
    day_index = now.timetuple().tm_yday  # 1..366, changes every day
    # RUN_SLOT env var is set by the workflow to 0, 1 or 2 depending on which
    # of the day's 3 scheduled runs this is.
    run_slot = int(os.environ.get("RUN_SLOT", "0"))

    index = (day_index * 3 + run_slot) % len(ideas)
    idea = ideas[index]
    return idea


if __name__ == "__main__":
    idea = pick()
    # Print as JSON on stdout so the workflow / next script can capture it.
    print(json.dumps(idea))
