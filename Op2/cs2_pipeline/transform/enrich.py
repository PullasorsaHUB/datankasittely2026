# Rikastus: lasketut muuttujat

import pandas as pd


def add_trend_columns(standings: pd.DataFrame) -> pd.DataFrame:
    """Kuukausimuutokset ja liukuva keskiarvo ja kokoonpanon vaihdos"""
    df = standings.sort_values(["team_name", "snapshot_date"]).copy()
    by_team = df.groupby("team_name")

    previous_rank = by_team["rank"].shift(1)
    previous_roster = by_team["roster_key"].shift(1)

    df["rank_change"] = previous_rank - df["rank"]  # + = nousu
    df["points_change"] = df["points"] - by_team["points"].shift(1)
    df["points_avg_3"] = (
        by_team["points"].rolling(window=3, min_periods=1).mean().reset_index(level=0, drop=True).round(1)
    )
    df["roster_changed"] = previous_roster.notna() & (previous_roster != df["roster_key"])

    return df.sort_values(["snapshot_date", "rank"]).reset_index(drop=True)


def _form_string(results: pd.Series, count: int = 5) -> str:
    """Viimeiset tulokset esim. WWLWL"""
    return "".join(results.head(count))


def team_form(team_matches: pd.DataFrame) -> pd.DataFrame:
    """Voittoprosentti ja vire joukkueittain"""
    df = team_matches.sort_values("played_on", ascending=False)
    grouped = df.groupby("team_name")

    stats = pd.DataFrame({
        "matches_played": grouped.size(),
        "wins": grouped["result"].apply(lambda results: (results == "W").sum()),
        "form_last_5": grouped["result"].apply(_form_string),
        "last_match_on": grouped["played_on"].max(),
    })
    stats["losses"] = stats["matches_played"] - stats["wins"]
    stats["win_rate"] = (stats["wins"] / stats["matches_played"]).round(3)
    return stats.reset_index()
