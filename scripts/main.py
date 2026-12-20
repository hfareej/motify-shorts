"""
Scheduled entry point: picks today's rotation idea and runs the shared
pipeline. Called 3x/day by .github/workflows/daily_shorts.yml, each with a
different RUN_SLOT (0, 1, 2) so the 3 daily videos are never the same idea.
"""
import json
import subprocess
import sys

from pipeline import SCRIPTS, process_idea


def main():
    idea_json = subprocess.check_output([sys.executable, f"{SCRIPTS}/pick_idea.py"]).decode()
    idea = json.loads(idea_json)
    process_idea(idea)


if __name__ == "__main__":
    main()
