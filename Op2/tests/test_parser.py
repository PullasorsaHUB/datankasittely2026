# Parserin testit

from cs2_pipeline.ingest.vrs_parser import parse_standings, parse_team_matches

STANDINGS_MD = """### Standings as of 2026_12_07<br />

| Standing | Points | Team Name | Roster | |
| :- | -: | :- | :- | :- |
| 1        |   1959 | MOUZ      | PR, Spinx, torzsi, xelex, xertioN | [details](details/2026_12_07/0001--mouz.md) |
| 2        |   1938 | FURIA     | FalleN, KSCERATO, molodoy, YEKINDAR, yuurih | [details](details/2026_12_07/0002--furia.md) |
"""

MATCHES_MD = """| Match Played | Match ID | Date | Opponent | W/L | Age | Event | Bounty | Net | LAN | H2H | Roster |
| -: | -: | :- | :- | :- | :- | :- | :- | :- | :- | -: | :- |
| 44 | 454 | 2026-11-14 | Spirit | L | 1.000 | - | - | - | - | -20.96 | PR, Spinx |
| 43 | 489 | 2026-11-13 | Vitality | W | 1.000 | 1.000 | 1.000 | 0.394 | 1 | 11.21 | PR, Spinx |
"""


def test_parse_standings_reads_rows_and_details_link():
    df = parse_standings(STANDINGS_MD, "2026_12_07")
    assert len(df) == 2
    first = df.iloc[0]
    assert first["team_name"] == "MOUZ"
    assert first["rank"] == "1" and first["points"] == "1959"
    assert first["details_path"] == "details/2026_12_07/0001--mouz.md"


def test_parse_team_matches_reads_results():
    df = parse_team_matches(MATCHES_MD, "MOUZ")
    assert list(df["result"]) == ["L", "W"]
    assert list(df["opponent"]) == ["Spirit", "Vitality"]
    assert df.iloc[0]["match_id"] == "454"
