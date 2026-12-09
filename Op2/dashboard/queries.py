# Dashboardin SQL-haut

import sqlite3

import pandas as pd

from cs2_pipeline import config


def _read(sql: str, params: tuple = ()) -> pd.DataFrame:
    """SELECT -> DataFrame"""
    with sqlite3.connect(config.DATABASE_PATH) as connection:
        return pd.read_sql_query(sql, connection, params=params)


def snapshot_dates() -> list[str]:
    """Rankingien päivät"""
    return _read("SELECT snapshot_date FROM snapshots ORDER BY snapshot_date")["snapshot_date"].tolist()


def latest_standings(region: str | None, limit: int) -> pd.DataFrame:
    """Uusin ranking halutessa yhdeltä alueelta"""
    sql = """
        SELECT * FROM v_standings
        WHERE snapshot_date = (SELECT MAX(snapshot_date) FROM snapshots)
          AND (? IS NULL OR region = ?)
        ORDER BY rank
        LIMIT ?
    """
    return _read(sql, (region, region, limit))


def team_history(team_names: list[str], start_date: str, end_date: str) -> pd.DataFrame:
    """Valittujen joukkueiden historia"""
    if not team_names:
        return pd.DataFrame()
    placeholders = ",".join("?" * len(team_names))
    sql = f"""
        SELECT * FROM v_standings
        WHERE team_name IN ({placeholders}) AND snapshot_date BETWEEN ? AND ?
        ORDER BY snapshot_date
    """
    return _read(sql, (*team_names, start_date, end_date))


def points_vs_form(region: str | None) -> pd.DataFrame:
    """Pisteet ja voitto-% top-joukkueille"""
    sql = """
        SELECT v.team_name, v.region, v.rank, v.points,
               f.win_rate, f.matches_played, f.form_last_5
        FROM team_form f
        JOIN teams t ON t.team_id = f.team_id
        JOIN v_standings v ON v.team_name = t.team_name
        WHERE v.snapshot_date = (SELECT MAX(snapshot_date) FROM snapshots)
          AND (? IS NULL OR v.region = ?)
    """
    return _read(sql, (region, region))


def team_matches(team_name: str) -> pd.DataFrame:
    """Yhden joukkueen ottelut"""
    sql = """
        SELECT m.played_on AS "Päivä",
               CASE WHEN w.team_name = ? THEN l.team_name ELSE w.team_name END AS "Vastustaja",
               CASE WHEN w.team_name = ? THEN 'Voitto' ELSE 'Tappio' END AS "Tulos"
        FROM matches m
        JOIN teams w ON w.team_id = m.winner_team_id
        JOIN teams l ON l.team_id = m.loser_team_id
        WHERE w.team_name = ? OR l.team_name = ?
        ORDER BY m.played_on DESC, m.match_id
    """
    return _read(sql, (team_name, team_name, team_name, team_name))


def biggest_movers(region: str | None, limit: int = 10) -> pd.DataFrame:
    """Kuukauden suurimmat nousijat"""
    sql = """
        SELECT team_name AS "Joukkue", rank AS "Sija", rank_change AS "Muutos",
               points_change AS "Pisteiden muutos",
               CASE roster_changed WHEN 1 THEN 'Kyllä' ELSE '' END AS "Uusi kokoonpano"
        FROM v_standings
        WHERE snapshot_date = (SELECT MAX(snapshot_date) FROM snapshots)
          AND rank <= 100 AND rank_change IS NOT NULL
          AND (? IS NULL OR region = ?)
        ORDER BY rank_change DESC
        LIMIT ?
    """
    return _read(sql, (region, region, limit))
