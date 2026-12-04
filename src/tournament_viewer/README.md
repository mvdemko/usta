# Tournament Viewer

This package contains utilities for collecting and visualizing USTA tournament data.

## Configuration

API keys and your home address are read through `src/settings.py`, which loads the repository root `.env` (see the root README). Scripts can be run from any directory.

## Updating the tournament data

The tournament data is collected and summarized into `output.json` by the summary script.
To update `output.json`, run the summary script with Poetry (or `make update-data` from `src/tournament_viewer`):

```bash
poetry run python src/tournament_viewer/tournaments/scripts/summarize_data.py
```

To scrape only some sections, pass `--section` once per section, for example `--section "Southern California"`. The new `output.json` contains only those sections.

It scrapes each section listed in `SECTIONS` with headless Chrome and geocodes every tournament, so a full run takes several minutes.

On success this will (re)write `src/tournament_viewer/output.json`, next to `tournaments.html`, with the tournaments from all sections. The path is resolved from the script's location, so the working directory doesn't matter.

## Viewing the data in a browser

A simple static server can be used to view `tournaments.html` and the JSON data locally. Start the server from the `src/tournament_viewer` directory so the HTML can fetch `output.json` from the same folder:

```bash
cd src/tournament_viewer
poetry run python3 -m http.server 8000
# then open http://localhost:8000/tournaments.html in your browser
```

If you see stale results in the browser, confirm you're running the server from `src/tournament_viewer` and that `output.json` was updated by `summarize_data.py`. Some additional troubleshooting tips:

- Use `curl -v http://localhost:8000/output.json` to see exactly what the server is serving.
- Disable browser cache in DevTools (Network → Disable cache) or hard-reload (Cmd+Shift+R) to force a fresh fetch.
- The HTML uses a plain `fetch('output.json')`, so it expects `output.json` to be in the same directory as `tournaments.html`.

Note: For best results open the URL in Google Chrome. Safari may cache requests more aggressively while you're developing and can appear to show stale JSON.

## HTML generation script

There is also a helper script that can generate or regenerate `tournaments.html` programmatically:

- `src/tournament_viewer/tournaments/scripts/generate_html.py`

The script contains logic (and a prompt used with Anthropic) to produce a map-based visualization HTML file. The repository also includes a hand-written `tournaments.html` that fetches `output.json` and renders the data on a Leaflet map.

When developing, you can either edit the included `tournaments.html` directly or regenerate it with `generate_html.py` and then serve the directory as shown above.

## Notes

- Always run the `summarize_data.py` script before serving to ensure `output.json` is up to date.
- For development, you can modify `tournaments.html` to add cache-busting for `output.json` (for example, append `?ts=${Date.now()}` or use `fetch('output.json', { cache: 'no-store' })`).
