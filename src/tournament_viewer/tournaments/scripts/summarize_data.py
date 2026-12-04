import argparse

from data_retrieval.usta.tournaments import client
from data_retrieval.usta.tournaments.models.category import Category
from data_retrieval.usta.tournaments.models.section import Section
from pydantic import TypeAdapter

from tournament_viewer.data import OUTPUT_PATH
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


def main():
    parser = argparse.ArgumentParser(description="Scrape and summarize tournaments.")
    parser.add_argument(
        "--section",
        action="append",
        type=Section,
        choices=list(Section),
        metavar="NAME",
        help=(
            "USTA section to scrape, for example 'Southern California'. Repeat for "
            "several. Defaults to SECTIONS. output.json is overwritten with only "
            "the sections scraped."
        ),
    )
    sections = parser.parse_args().section or SECTIONS

    tournament_summaries = []
    for section in sections:
        tournament_summaries.extend(summarize_tournaments(CATEGORY, section))
    write_data(tournament_summaries)


def summarize_tournaments(category: Category, section: Section):
    tournaments = client.fetch_tournaments(category, section)

    return [
        TournamentSummary(**tournament.model_dump(), section=section.value)
        for tournament in tournaments
    ]


def write_data(tournament_summaries: list[TournamentSummary]) -> None:
    adapter = TypeAdapter(list[TournamentSummary])
    json_data_adapter = adapter.dump_json(tournament_summaries, indent=4).decode(
        "utf-8"
    )
    with open(OUTPUT_PATH, "w") as f:
        f.write(json_data_adapter)


if __name__ == "__main__":
    main()
