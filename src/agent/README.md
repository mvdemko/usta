# Agent

A Google ADK agent, running on Claude Haiku through LiteLLM, for USTA tennis. Today it answers questions about tournament registrations; helping captain and play on league teams is planned. For example:

> How many tournaments have at least 2 entries in 4.5 women's singles in Southern California?

## Structure

Each area of the agent lives in its own module under `tools/` and exposes:

- `TOOLS`: the ADK tools for that area
- `INSTRUCTION`: the part of the system prompt that explains them

`agent.py` combines every module listed in `AREAS`. To add an area, such as league captaining, create `tools/leagues.py` with `TOOLS` and `INSTRUCTION`, then add it to `AREAS`.

| Area | Module |
| --- | --- |
| Tournaments | `tools/tournaments.py` |

## Tournament data

The agent reads `src/tournament_viewer/output.json`, which `tournament_viewer`'s `summarize_data.py` writes. It covers adult tournaments with open registration in the sections listed in that script's `SECTIONS`. Each tournament is tagged with the section it came from.

"Entries" are registered players, so a doubles event counts players, not teams.

## Tournament tools

Defined in `tools/tournaments.py`. The tools do the filtering and counting in code, so the model doesn't tally anything itself.

| Tool | What it does |
| --- | --- |
| `get_data_status` | When the data was last updated, tournaments per section, and whether a refresh is running. |
| `search_events` | Finds exact event names by whole-word keywords (`["4.5", "women", "singles"]`). Event names aren't standardized across tournaments, so the agent looks them up before counting. |
| `find_tournaments` | Counts and lists tournaments where any of the given events has at least `min_entries` entries, optionally filtered by section and distance from home. |
| `get_tournament_map_link` | Returns a link to `tournaments.html`, the map of every tournament in the data. Starts the local map server on `MAP_PORT` (default 8000) if it isn't already running. |
| `refresh_tournament_data` | Starts `summarize_data.py` in the background, optionally for specific sections. A full run often takes 30 minutes or more; one section takes a couple of minutes. The old data stays available until it finishes. The new `output.json` contains only the sections scraped. The log is written to `src/tournament_viewer/refresh.log`. |

## Running the agent

The web UI uses port 8001 so it doesn't collide with the tournament map on port 8000.

From the repository root:

```bash
# Terminal
poetry run adk run src/agent

# Web UI (run from src/)
cd src
poetry run adk web --port 8001
```
