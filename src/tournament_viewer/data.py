"""Location of the summarized tournament data and helpers to load it."""

import json
from pathlib import Path

PACKAGE_DIR = Path(__file__).resolve().parent

# tournaments.html fetches output.json from its own directory, so the data must live
# next to it.
OUTPUT_PATH = PACKAGE_DIR / "output.json"
SUMMARIZE_SCRIPT = PACKAGE_DIR / "tournaments" / "scripts" / "summarize_data.py"


def load_tournaments() -> list[dict]:
    """Return the tournaments in output.json, or an empty list if it doesn't exist."""
    if not OUTPUT_PATH.exists():
        return []
    with open(OUTPUT_PATH) as f:
        return json.load(f)
