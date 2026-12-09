# Valven Markdown-taulukot -> pandas

import re

import pandas as pd

_DETAILS_LINK = re.compile(r"\((details/[^)]+\.md)\)")


def _table_rows(markdown: str) -> list[list[str]]:
    """Taulukon datarivit soluiksi pilkottuna"""
    rows = []
    for line in markdown.splitlines():
        if not line.startswith("|"):
            continue
        cells = [cell.strip() for cell in line.strip().strip("|").split("|")]
        if cells and cells[0].isdigit():
            rows.append(cells)
    return rows


def parse_standings(markdown: str, snapshot_date: str) -> pd.DataFrame:
    """Rankingtiedosto taulukoksi"""
    records = []
    for cells in _table_rows(markdown):
        if len(cells) < 4:
            continue
        link = _DETAILS_LINK.search(cells[4]) if len(cells) > 4 else None
        records.append({
            "snapshot_date": snapshot_date,
            "rank": cells[0],
            "points": cells[1],
            "team_name": cells[2],
            "roster": cells[3],
            "details_path": link.group(1) if link else None,
        })
    return pd.DataFrame(records)


def parse_team_matches(markdown: str, team_name: str) -> pd.DataFrame:
    """Joukkueen ottelut sen omasta tiedostosta"""
    records = []
    for cells in _table_rows(markdown):
        if len(cells) < 12 or not re.fullmatch(r"\d{4}-\d{2}-\d{2}", cells[2]):
            continue
        records.append({
            "team_name": team_name,
            "match_id": cells[1],
            "played_on": cells[2],
            "opponent": cells[3],
            "result": cells[4],
            "h2h_adjustment": cells[10],
        })
    return pd.DataFrame(records)
