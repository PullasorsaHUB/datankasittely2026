# SQLite-tietokanta: taulut ja tallennus

import sqlite3
from pathlib import Path

import pandas as pd

from cs2_pipeline import config

SCHEMA = """
CREATE TABLE IF NOT EXISTS snapshots (
    snapshot_id   INTEGER PRIMARY KEY,
    snapshot_date TEXT NOT NULL UNIQUE
);

CREATE TABLE IF NOT EXISTS teams (
    team_id   INTEGER PRIMARY KEY,
    team_name TEXT NOT NULL UNIQUE,
    region    TEXT
);

CREATE TABLE IF NOT EXISTS standings (
    snapshot_id    INTEGER NOT NULL REFERENCES snapshots(snapshot_id),
    team_id        INTEGER NOT NULL REFERENCES teams(team_id),
    rank           INTEGER NOT NULL,
    points         INTEGER NOT NULL,
    roster         TEXT,
    rank_change    INTEGER,
    points_change  INTEGER,
    points_avg_3   REAL,
    roster_changed INTEGER NOT NULL DEFAULT 0,
    PRIMARY KEY (snapshot_id, team_id)
);

CREATE TABLE IF NOT EXISTS matches (
    match_id       INTEGER PRIMARY KEY,
    played_on      TEXT NOT NULL,
    winner_team_id INTEGER NOT NULL REFERENCES teams(team_id),
    loser_team_id  INTEGER NOT NULL REFERENCES teams(team_id)
);

CREATE TABLE IF NOT EXISTS team_form (
    team_id        INTEGER PRIMARY KEY REFERENCES teams(team_id),
    matches_played INTEGER NOT NULL,
    wins           INTEGER NOT NULL,
    losses         INTEGER NOT NULL,
    win_rate       REAL NOT NULL,
    form_last_5    TEXT,
    last_match_on  TEXT
);

CREATE INDEX IF NOT EXISTS idx_standings_team ON standings(team_id);
CREATE INDEX IF NOT EXISTS idx_matches_played_on ON matches(played_on);

-- taulut valmiiksi yhdistettynä dashboardia varten
CREATE VIEW IF NOT EXISTS v_standings AS
SELECT s.snapshot_date, t.team_name, t.region, st.rank, st.points, st.roster,
       st.rank_change, st.points_change, st.points_avg_3, st.roster_changed
FROM standings st
JOIN snapshots s ON s.snapshot_id = st.snapshot_id
JOIN teams t     ON t.team_id = st.team_id;
"""


def connect(database_path: Path = config.DATABASE_PATH) -> sqlite3.Connection:
    """Yhteys kantaan ja viiteavaimet päälle"""
    database_path.parent.mkdir(parents=True, exist_ok=True)
    connection = sqlite3.connect(database_path)
    connection.execute("PRAGMA foreign_keys = ON")
    return connection


def _none_if_nan(value):
    """NaN -> None (eli NULL kantaan)"""
    return None if pd.isna(value) else value


def save_all(
    standings: pd.DataFrame,
    regions: pd.DataFrame,
    matches: pd.DataFrame,
    form: pd.DataFrame,
    database_path: Path = config.DATABASE_PATH,
) -> dict:
    """Tallentaa kaiken yhdessä transaktiossa ja palauttaa rivimäärät"""
    connection = connect(database_path)
    try:
        with connection:  # commit tai rollback
            connection.executescript(SCHEMA)
            # vanhat pois
            for table in ["standings", "matches", "team_form", "snapshots", "teams"]:
                connection.execute(f"DELETE FROM {table}")

            # --- snapshots ---
            dates = sorted(standings["snapshot_date"].dt.strftime("%Y-%m-%d").unique())
            connection.executemany("INSERT INTO snapshots (snapshot_date) VALUES (?)", [(d,) for d in dates])
            snapshot_ids = dict(connection.execute("SELECT snapshot_date, snapshot_id FROM snapshots"))

            # --- teams (myös vastustajat) ---
            region_by_team = dict(zip(regions["team_name"], regions["region"]))
            team_names = set(standings["team_name"]) | set(matches["winner"]) | set(matches["loser"])
            connection.executemany(
                "INSERT INTO teams (team_name, region) VALUES (?, ?)",
                [(name, region_by_team.get(name)) for name in sorted(team_names)],
            )
            team_ids = dict(connection.execute("SELECT team_name, team_id FROM teams"))

            # --- standings ---
            connection.executemany(
                """INSERT INTO standings (snapshot_id, team_id, rank, points, roster,
                                          rank_change, points_change, points_avg_3, roster_changed)
                   VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                [
                    (
                        snapshot_ids[row.snapshot_date.strftime("%Y-%m-%d")],
                        team_ids[row.team_name],
                        int(row.rank),
                        int(row.points),
                        row.roster,
                        _none_if_nan(row.rank_change),
                        _none_if_nan(row.points_change),
                        _none_if_nan(row.points_avg_3),
                        int(row.roster_changed),
                    )
                    for row in standings.itertuples()
                ],
            )

            # --- matches ---
            connection.executemany(
                "INSERT INTO matches (match_id, played_on, winner_team_id, loser_team_id) VALUES (?, ?, ?, ?)",
                [
                    (int(row.match_id), row.played_on.strftime("%Y-%m-%d"), team_ids[row.winner], team_ids[row.loser])
                    for row in matches.itertuples()
                ],
            )

            # --- team_form ---
            connection.executemany(
                """INSERT INTO team_form (team_id, matches_played, wins, losses, win_rate, form_last_5, last_match_on)
                   VALUES (?, ?, ?, ?, ?, ?, ?)""",
                [
                    (
                        team_ids[row.team_name],
                        int(row.matches_played),
                        int(row.wins),
                        int(row.losses),
                        float(row.win_rate),
                        row.form_last_5,
                        row.last_match_on.strftime("%Y-%m-%d"),
                    )
                    for row in form.itertuples()
                ],
            )

        tables = ["snapshots", "teams", "standings", "matches", "team_form"]
        return {table: connection.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0] for table in tables}
    finally:
        connection.close()
