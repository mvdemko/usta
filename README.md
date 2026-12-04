# USTA

Utilities for USTA league and tournament play. The repository contains two packages under `src/`:

| Package | What it does |
| --- | --- |
| [`tournament_viewer`](src/tournament_viewer/README.md) | Collects USTA tournament data, summarizes it into `output.json`, and shows it on a Leaflet map (`tournaments.html`). |
| [`agent`](src/agent/README.md) | A Google ADK agent that runs on Claude through LiteLLM. |

Shared configuration lives in `src/settings.py`.

## Setup

Requirements:

- Python 3.14 (pinned in `.python-version`)
- [Poetry](https://python-poetry.org/) 2.x
- SSH access to GitHub, because the `data-retrieval` dependency is installed from `git+ssh://git@github.com/mvdemko/data-retrieval.git`

Install the dependencies and the local packages:

```bash
poetry install
```

### Environment variables

Create a `.env` file in the repository root:

```bash
ANTHROPIC_API_KEY=...
GEOCODIO_API_KEY=...
HOME_ADDRESS=...
```

| Variable | Used by |
| --- | --- |
| `ANTHROPIC_API_KEY` | `agent`, and `generate_html.py` in `tournament_viewer` |
| `GEOCODIO_API_KEY` | `tournament_viewer`, to geocode tournament locations |
| `HOME_ADDRESS` | `tournament_viewer`, to compute `distance_from_home_mi` |
| `MAP_PORT` | Optional. Port for the tournament map that the `agent` links to. Defaults to 8000. |

`.env` is listed in `.gitignore`, so don't commit it.

`src/settings.py` loads this file by absolute path, so commands work from any directory.

Usage for each package is documented in its own README (linked in the table above).

## Development

`black` and `pre-commit` are in Poetry's `dev` group (installed by default). Pre-commit hooks are configured in `.pre-commit-config.yaml`:

```bash
poetry run pre-commit install
```

## License

GPL-3.0-or-later. See [`LICENSE`](LICENSE).
