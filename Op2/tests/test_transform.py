# Siivouksen ja rikastuksen testit

import pandas as pd

from cs2_pipeline.transform.clean import build_matches, clean_standings, clean_team_matches
from cs2_pipeline.transform.enrich import add_trend_columns, team_form


def raw_standings(rows):
    return pd.DataFrame(rows, columns=["snapshot_date", "rank", "points", "team_name", "roster", "details_path"])


def test_clean_standings_removes_missing_and_duplicates():
    raw = raw_standings([
        ("2026_11_02", "1", "1900", "MOUZ", "a, b", None),
        ("2026_11_02", "5", "1500", "MOUZ", "a, b", None),   # duplikaatti jolla huonompi sija
        ("2026_11_02", "2", "", "FURIA", "c, d", None),      # pisteet puuttuu
    ])
    df, report = clean_standings(raw)
    assert list(df["team_name"]) == ["MOUZ"]
    assert df.iloc[0]["rank"] == 1
    assert report["dropped_missing_values"] == 1
    assert report["dropped_duplicates"] == 1


def test_clean_standings_keeps_first_snapshot_of_month():
    raw = raw_standings([
        ("2025_01_06", "1", "1900", "G2", "a", None),
        ("2025_01_13", "1", "1910", "G2", "a", None),  # saman kuukauden toinen julkaisu
        ("2025_02_03", "1", "1920", "G2", "a", None),
    ])
    df, _ = clean_standings(raw)
    assert list(df["snapshot_date"].dt.strftime("%Y-%m-%d")) == ["2025-01-06", "2025-02-03"]


def test_trend_columns():
    raw = raw_standings([
        ("2026_10_05", "5", "1500", "MOUZ", "a, b", None),
        ("2026_11_02", "2", "1700", "MOUZ", "B, A", None),  # sama kokoonpano eri järjestyksessä
        ("2026_12_07", "1", "1900", "MOUZ", "a, c", None),  # pelaaja vaihtui
    ])
    df = add_trend_columns(clean_standings(raw)[0])
    assert pd.isna(df.iloc[0]["rank_change"])  # ei edellistä kuukautta
    assert df.iloc[1]["rank_change"] == 3      # 5 -> 2 = nousu 3 sijaa
    assert df.iloc[2]["points_change"] == 200
    assert df.iloc[2]["points_avg_3"] == 1700.0
    assert list(df["roster_changed"]) == [False, False, True]


def test_build_matches_merges_both_sides_of_same_match():
    raw = pd.DataFrame([
        ("MOUZ", "454", "2026-11-14", "Spirit", "L", "-20.96"),
        ("Spirit", "454", "2026-11-14", "MOUZ", "W", "20.96"),  # sama ottelu Spiritin tiedostosta
        ("MOUZ", "489", "2026-11-13", "Vitality", "W", "-"),
    ], columns=["team_name", "match_id", "played_on", "opponent", "result", "h2h_adjustment"])
    team_matches, _ = clean_team_matches(raw)
    matches, report = build_matches(team_matches)
    assert len(matches) == 2
    assert report["duplicates_merged"] == 1
    assert matches.set_index("match_id").loc[454, "winner"] == "Spirit"

    form = team_form(team_matches).set_index("team_name")
    assert form.loc["MOUZ", "win_rate"] == 0.5
    assert form.loc["MOUZ", "form_last_5"] == "LW"  # uusin ensin
