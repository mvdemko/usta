from pathlib import Path

from data_retrieval.usta.tournaments import client
from data_retrieval.usta.tournaments.models.category import Category
from data_retrieval.usta.tournaments.models.section import Section
from pydantic import TypeAdapter

from tournament_viewer.models.tournament_summary import TournamentSummary

CATEGORY = Category("Adult (18+)")
SECTIONS = [
    Section("Southern California"),
    Section("Northern California"),
    Section("National"),
    Section("Southwest"),
    Section("Texas"),
    Section("Pacific Northwest"),
]

# tournaments.html fetches output.json from its own directory: src/tournament_viewer/
OUTPUT_PATH = Path(__file__).resolve().parents[2] / "output.json"


def main():
    tournament_summaries = []
    for section in SECTIONS:
        tournament_summaries.extend(summarize_tournaments(CATEGORY, section))
    write_data(tournament_summaries)


def summarize_tournaments(category: Category, section: Section):
    tournaments = client.fetch_tournaments(category, section)

    return [TournamentSummary(**tournament.model_dump()) for tournament in tournaments]


def write_data(tournament_summaries: list[TournamentSummary]) -> None:
    adapter = TypeAdapter(list[TournamentSummary])
    json_data_adapter = adapter.dump_json(tournament_summaries, indent=4).decode(
        "utf-8"
    )
    with open(OUTPUT_PATH, "w") as f:
        f.write(json_data_adapter)


if __name__ == "__main__":
    main()
