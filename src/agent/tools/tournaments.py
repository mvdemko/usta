"""Tools that let the agent answer questions about USTA tournament registrations.

The data comes from tournament_viewer's summarize_data.py, which writes output.json.
Filtering and counting happen here in code, so the model never has to tally entries
itself.
"""

import os
import re
import subprocess
import sys
import time
import urllib.request
from datetime import datetime

from google.adk.tools import FunctionTool

from settings import settings
from tournament_viewer.data import (
    OUTPUT_PATH,
    PACKAGE_DIR,
    SUMMARIZE_SCRIPT,
    load_tournaments,
)

INSTRUCTION = """
## Tournaments

Use the tournament tools for questions about USTA adult tournament registrations.

About the data:
- It is scraped from playtennis.usta.com and only covers tournaments whose
  registration was open at scrape time, in the sections listed by get_data_status.
- "Entries" in an event means registered players. In doubles events that counts
  players, not teams; say so when it matters.
- Event names are not standardized. One division can appear as
  "NTRP 4.5 Women's 18 & over Singles" in one tournament and differently in another,
  and some events cover a rating range (for example "Women's doubles NTRP 3.5 - 5").

How to answer:
1. Use search_events to find the exact event names for the division the user means.
   Try a few keyword variations if the first search finds little.
2. Pass all matching names to find_tournaments, with the section and minimum entries
   the user asked for. Use the count it returns. Don't count tournaments yourself.
3. Say which event names you included. Mention range events that would also accept
   the user's rating but that you left out.
4. Mention when the data was last updated if it's more than a day old.

Only call refresh_tournament_data when the user asks for fresh data.

When the user wants to see tournaments on a map, or where tournaments are, call
get_tournament_map_link and give them the link. The map shows every tournament in
the data, with each tournament's dates, location and entries by event.
"""

REFRESH_PID_FILE = PACKAGE_DIR / ".refresh.pid"
REFRESH_LOG_FILE = PACKAGE_DIR / "refresh.log"
MAP_PAGE = "tournaments.html"


def _tokens(text: str) -> set[str]:
    """Split text into lowercase words, keeping ratings like 4.5 intact.

    Possessive "'s" is dropped so "Women's" becomes "women". Matching whole words
    keeps "men" from matching "women".
    """
    text = text.lower().replace("’", "'").replace("'s", "")
    return set(re.findall(r"\d+\.\d+|[a-z0-9]+", text))


def _match_section(section: str | None, tournaments: list[dict]) -> tuple[str, str]:
    """Resolve a section name case-insensitively. Returns (section, error)."""
    if not section:
        return "", ""
    known = sorted({t.get("section") for t in tournaments if t.get("section")})
    for name in known:
        if name.lower() == section.strip().lower():
            return name, ""
    return "", f"Unknown section {section!r}. Sections in the data: {known}"


def _refresh_pid() -> int | None:
    """Return the PID of a refresh this agent started, if it is still running."""
    try:
        pid = int(REFRESH_PID_FILE.read_text())
        os.kill(pid, 0)
        return pid
    except (FileNotFoundError, ValueError, ProcessLookupError, PermissionError):
        return None


def get_data_status() -> dict:
    """Describe the tournament data: when it was last updated, how many tournaments
    it holds per section, and whether a refresh is running.

    Call this first if the user asks how current the data is, or before answering
    when you don't yet know which sections exist.
    """
    tournaments = load_tournaments()
    by_section: dict[str, int] = {}
    for t in tournaments:
        name = t.get("section") or "Unknown"
        by_section[name] = by_section.get(name, 0) + 1

    now = datetime.now()
    updated = (
        datetime.fromtimestamp(OUTPUT_PATH.stat().st_mtime)
        if OUTPUT_PATH.exists()
        else None
    )
    return {
        "current_time": now.isoformat(timespec="minutes"),
        "last_updated": updated.isoformat(timespec="minutes") if updated else None,
        "data_age_hours": (
            round((now - updated).total_seconds() / 3600, 1) if updated else None
        ),
        "tournament_count": len(tournaments),
        "tournaments_by_section": by_section,
        "refresh_running": _refresh_pid() is not None,
    }


def search_events(keywords: list[str], section: str = "") -> dict:
    """Find the exact event names whose words include every keyword.

    Event names vary between tournaments (for example "NTRP 4.5 Women's 18 & over
    Singles" or "Women's doubles NTRP 3.5 - 5"), so use this to find the exact
    names before calling find_tournaments.

    Args:
        keywords: Whole words that must all appear in the event name, case
            insensitive, for example ["4.5", "women", "singles"]. "women" does not
            match "men".
        section: Optional USTA section to limit the search to, for example
            "Southern California". Empty means all sections.

    Returns:
        Matching event names, each with how many tournaments offer it and the total
        entries across them.
    """
    tournaments = load_tournaments()
    section_name, error = _match_section(section, tournaments)
    if error:
        return {"error": error}

    wanted = set().union(*(_tokens(k) for k in keywords)) if keywords else set()
    events: dict[str, dict] = {}
    for t in tournaments:
        if section_name and t.get("section") != section_name:
            continue
        for event, entries in (t.get("players_by_event") or {}).items():
            if wanted <= _tokens(event):
                summary = events.setdefault(
                    event.strip(), {"tournaments": 0, "total_entries": 0}
                )
                summary["tournaments"] += 1
                summary["total_entries"] += entries

    return {
        "events": [{"event": name, **counts} for name, counts in sorted(events.items())]
    }


def find_tournaments(
    events: list[str],
    min_entries: int = 1,
    section: str = "",
    max_distance_mi: int = 0,
) -> dict:
    """Count and list tournaments where any of the given events has at least
    min_entries entries.

    Args:
        events: Exact event names from search_events. A tournament matches if any
            one of these events meets min_entries, so pass every naming variant of
            the same division.
        min_entries: Minimum number of registered players in the event.
        section: Optional USTA section, for example "Southern California". Empty
            means all sections.
        max_distance_mi: Optional maximum distance from the user's home in miles.
            0 means no limit. Tournaments with an unknown distance are excluded when
            a limit is set.

    Returns:
        The number of matching tournaments and, for each one, its name, dates,
        location, section, distance from home, link, and entries in the matching
        events.
    """
    tournaments = load_tournaments()
    section_name, error = _match_section(section, tournaments)
    if error:
        return {"error": error}

    wanted = {e.strip() for e in events}
    matches = []
    for t in tournaments:
        if section_name and t.get("section") != section_name:
            continue
        distance = t.get("distance_from_home_mi")
        if max_distance_mi and (distance is None or distance > max_distance_mi):
            continue
        matching_events = {
            name.strip(): entries
            for name, entries in (t.get("players_by_event") or {}).items()
            if name.strip() in wanted and entries >= min_entries
        }
        if matching_events:
            matches.append(
                {
                    "name": t["name"],
                    "dates": t["dates"],
                    "location": t["facility"]["location"],
                    "section": t.get("section"),
                    "distance_from_home_mi": distance,
                    "url": t["url"],
                    "matching_events": matching_events,
                }
            )

    return {"count": len(matches), "tournaments": matches}


def refresh_tournament_data(sections: list[str] = []) -> dict:
    """Start re-scraping USTA tournament data in the background.

    A full scrape takes a long time (often 30 minutes or more); a single section is
    much faster. The existing data stays available until the new output.json is
    written at the end. Only call this when the user asks to refresh or update the
    data.

    Args:
        sections: USTA sections to scrape, for example ["Southern California"].
            Empty means the default list. The new output.json contains only the
            sections scraped, so tell the user other sections will drop out.
    """
    pid = _refresh_pid()
    if pid:
        return {"status": "already_running", "pid": pid}

    command = [sys.executable, str(SUMMARIZE_SCRIPT)]
    for section in sections:
        command += ["--section", section]

    log = open(REFRESH_LOG_FILE, "w")
    process = subprocess.Popen(
        command,
        stdout=log,
        stderr=subprocess.STDOUT,
        start_new_session=True,
    )
    REFRESH_PID_FILE.write_text(str(process.pid))
    return {
        "status": "started",
        "sections": sections or "default",
        "pid": process.pid,
        "log_file": str(REFRESH_LOG_FILE),
        "note": "Started. Tell the user it is running and that you can check on it.",
    }


def _serves_map(base_url: str) -> bool:
    """Return True if base_url serves this package's tournament map page."""
    try:
        with urllib.request.urlopen(base_url + MAP_PAGE, timeout=2) as response:
            return b"output.json" in response.read()
    except OSError:
        return False


def get_tournament_map_link() -> dict:
    """Get a link to an interactive map of the tournaments in the data.

    Each tournament is a pin showing its name, dates, location and entries by event.
    Starts the local map server if it isn't already running.

    Returns:
        The map's URL, or an error if the map's port is used by something else.
    """
    base_url = f"http://localhost:{settings.map_port}/"
    started = False
    if not _serves_map(base_url):
        try:
            with urllib.request.urlopen(base_url, timeout=2):
                pass
            return {
                "error": f"Port {settings.map_port} is used by another program, so "
                "the map can't be served there. Set MAP_PORT in .env to a free port."
            }
        except OSError:
            pass  # nothing listening, so start the server

        subprocess.Popen(
            [
                sys.executable,
                "-m",
                "http.server",
                str(settings.map_port),
                "--bind",
                "127.0.0.1",
                "--directory",
                str(PACKAGE_DIR),
            ],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            start_new_session=True,
        )
        started = True
        for _ in range(20):
            if _serves_map(base_url):
                break
            time.sleep(0.25)
        else:
            return {"error": "The map server didn't start."}

    return {
        "url": base_url + MAP_PAGE,
        "tournaments_on_map": len(load_tournaments()),
        "started_map_server": started,
        "note": "Pins can take a few seconds to appear while locations load.",
    }


TOOLS = [
    FunctionTool(get_data_status),
    FunctionTool(search_events),
    FunctionTool(find_tournaments),
    FunctionTool(refresh_tournament_data),
    FunctionTool(get_tournament_map_link),
]
