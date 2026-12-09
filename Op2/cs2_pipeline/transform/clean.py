# Siivous: tyypit ja tyhjät arvot ja duplikaatit

import pandas as pd


def _roster_key(roster: str) -> str:
    """Kokoonpano vertailukelpoiseksi (pienet kirjaimet ja aakkosjärjestys)"""
    players = [name.strip().lower() for name in str(roster).split(",") if name.strip()]
    return ",".join(sorted(players))


def clean_standings(raw: pd.DataFrame) -> tuple[pd.DataFrame, dict]:
    """Siivoaa rankingit ja palauttaa raportin poistetuista riveistä"""
    report = {"raw_rows": len(raw)}
    df = raw.copy()

    df["team_name"] = df["team_name"].str.strip()
    df["rank"] = pd.to_numeric(df["rank"], errors="coerce")
    df["points"] = pd.to_numeric(df["points"], errors="coerce")
    df["snapshot_date"] = pd.to_datetime(df["snapshot_date"], format="%Y_%m_%d", errors="coerce")

    # tyhjät pois
    before = len(df)
    df = df.dropna(subset=["snapshot_date", "team_name", "rank", "points"])
    df = df[df["team_name"] != ""]
    report["dropped_missing_values"] = before - len(df)
    df["rank"] = df["rank"].astype(int)
    df["points"] = df["points"].astype(int)

    # duplikaatit pois ja parempi sija jää
    before = len(df)
    df = df.sort_values(["snapshot_date", "rank"])
    df = df.drop_duplicates(subset=["snapshot_date", "team_name"], keep="first")
    report["dropped_duplicates"] = before - len(df)

    # vain kuukauden eka ranking
    df["month"] = df["snapshot_date"].dt.to_period("M")
    first_per_month = df.groupby("month")["snapshot_date"].transform("min")
    before = len(df)
    df = df[df["snapshot_date"] == first_per_month].drop(columns="month")
    report["dropped_extra_snapshots_in_month"] = before - len(df)

    df["roster_key"] = df["roster"].map(_roster_key)
    report["clean_rows"] = len(df)
    report["snapshots"] = df["snapshot_date"].nunique()
    return df.reset_index(drop=True), report


def clean_regions(raw: pd.DataFrame) -> tuple[pd.DataFrame, dict]:
    """Joukkueen uusin alue"""
    df = raw.dropna(subset=["team_name", "region"]).copy()
    df["team_name"] = df["team_name"].str.strip()
    df = df.sort_values("snapshot_date").drop_duplicates(subset="team_name", keep="last")
    report = {"raw_rows": len(raw), "teams_with_region": len(df)}
    return df[["team_name", "region"]].reset_index(drop=True), report


def clean_team_matches(raw: pd.DataFrame) -> tuple[pd.DataFrame, dict]:
    """Siivoaa joukkueiden ottelulistat"""
    report = {"raw_rows": len(raw)}
    df = raw.copy()
    df["match_id"] = pd.to_numeric(df["match_id"], errors="coerce")
    df["played_on"] = pd.to_datetime(df["played_on"], errors="coerce")
    df["opponent"] = df["opponent"].str.strip()
    df["h2h_adjustment"] = pd.to_numeric(df["h2h_adjustment"], errors="coerce")

    before = len(df)
    df = df.dropna(subset=["match_id", "played_on", "opponent"])
    df = df[df["result"].isin(["W", "L"])]
    report["dropped_invalid_rows"] = before - len(df)

    before = len(df)
    df = df.drop_duplicates(subset=["team_name", "match_id"])
    report["dropped_duplicates"] = before - len(df)

    df["match_id"] = df["match_id"].astype(int)
    report["clean_rows"] = len(df)
    return df.reset_index(drop=True), report


def build_matches(team_matches: pd.DataFrame) -> tuple[pd.DataFrame, dict]:
    """Yksi rivi per ottelu (sama ottelu on molempien joukkueiden tiedostossa)"""
    df = team_matches.copy()
    is_win = df["result"] == "W"
    df["winner"] = df["team_name"].where(is_win, df["opponent"])
    df["loser"] = df["opponent"].where(is_win, df["team_name"])

    matches = df.drop_duplicates(subset="match_id")[["match_id", "played_on", "winner", "loser"]]
    report = {
        "team_match_rows": len(df),
        "unique_matches": len(matches),
        "duplicates_merged": len(df) - len(matches),
    }
    return matches.sort_values("played_on").reset_index(drop=True), report
