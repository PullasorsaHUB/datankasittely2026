# Raakadatan haku

import re
from datetime import date

import pandas as pd

from cs2_pipeline import config
from cs2_pipeline.ingest import github_source, vrs_parser

_GLOBAL_FILE = re.compile(r"^standings_global_(\d{4})_(\d{2})_(\d{2})\.md$")


def find_snapshot_dates() -> list[str]:
    """Kaikki päivät joilta löytyy globaali ranking"""
    dates = []
    for year in range(config.FIRST_YEAR, date.today().year + 1):
        for file_name in github_source.list_folder(f"live/{year}"):
            match = _GLOBAL_FILE.match(file_name)
            if match:
                dates.append("_".join(match.groups()))
    return sorted(dates)


def extract_global_standings(snapshot_dates: list[str]) -> pd.DataFrame:
    """Kaikki globaalit rankingit yhteen taulukkoon"""
    tables = []
    for snapshot_date in snapshot_dates:
        year = snapshot_date[:4]
        markdown = github_source.download_text(f"live/{year}/standings_global_{snapshot_date}.md")
        if markdown:
            tables.append(vrs_parser.parse_standings(markdown, snapshot_date))
    return pd.concat(tables, ignore_index=True)


def extract_regional_standings(snapshot_dates: list[str]) -> pd.DataFrame:
    """Alueelliset rankingit joista saadaan joukkueen alue"""
    tables = []
    for snapshot_date in snapshot_dates:
        year = snapshot_date[:4]
        for region in config.REGIONS:
            markdown = github_source.download_text(f"live/{year}/standings_{region}_{snapshot_date}.md")
            if markdown:
                table = vrs_parser.parse_standings(markdown, snapshot_date)
                table["region"] = region
                tables.append(table)
    return pd.concat(tables, ignore_index=True)


def extract_team_matches(global_standings: pd.DataFrame) -> pd.DataFrame:
    """Uusimman rankingin top-joukkueiden ottelut"""
    latest_date = global_standings["snapshot_date"].max()
    latest = global_standings[global_standings["snapshot_date"] == latest_date]
    top_teams = latest.head(config.TEAMS_WITH_MATCHES)

    tables = []
    for _, team in top_teams.iterrows():
        if not team["details_path"]:
            continue
        year = latest_date[:4]
        markdown = github_source.download_text(f"live/{year}/{team['details_path']}")
        if markdown:
            tables.append(vrs_parser.parse_team_matches(markdown, team["team_name"]))
    return pd.concat(tables, ignore_index=True)
