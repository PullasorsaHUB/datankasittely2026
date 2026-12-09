# Dagster: assetit ja job ja ajastus

import pandas as pd
from dagster import (
    AssetExecutionContext,
    Definitions,
    MaterializeResult,
    ScheduleDefinition,
    asset,
    define_asset_job,
)

from cs2_pipeline import config
from cs2_pipeline.ingest import extract
from cs2_pipeline.storage import database
from cs2_pipeline.transform import clean, enrich

# --- ingest ---


@asset(group_name="ingest")
def snapshot_dates() -> list[str]:
    """Rankingien päivämäärät"""
    return extract.find_snapshot_dates()


@asset(group_name="ingest")
def raw_global_standings(context: AssetExecutionContext, snapshot_dates: list[str]) -> pd.DataFrame:
    """Globaalit rankingit raakana"""
    df = extract.extract_global_standings(snapshot_dates)
    context.add_output_metadata({"rows": len(df), "snapshots": len(snapshot_dates)})
    return df


@asset(group_name="ingest")
def raw_regional_standings(context: AssetExecutionContext, snapshot_dates: list[str]) -> pd.DataFrame:
    """Alueelliset rankingit raakana"""
    df = extract.extract_regional_standings(snapshot_dates)
    context.add_output_metadata({"rows": len(df)})
    return df


@asset(group_name="ingest")
def raw_team_matches(context: AssetExecutionContext, raw_global_standings: pd.DataFrame) -> pd.DataFrame:
    """Top-joukkueiden ottelut raakana"""
    df = extract.extract_team_matches(raw_global_standings)
    context.add_output_metadata({"rows": len(df), "teams": config.TEAMS_WITH_MATCHES})
    return df


# --- transform ---


@asset(group_name="transform")
def standings_clean(context: AssetExecutionContext, raw_global_standings: pd.DataFrame) -> pd.DataFrame:
    """Siivottu ranking"""
    df, report = clean.clean_standings(raw_global_standings)
    context.add_output_metadata(report)
    return df


@asset(group_name="transform")
def standings_enriched(standings_clean: pd.DataFrame) -> pd.DataFrame:
    """Ranking + trendit"""
    return enrich.add_trend_columns(standings_clean)


@asset(group_name="transform")
def team_regions(context: AssetExecutionContext, raw_regional_standings: pd.DataFrame) -> pd.DataFrame:
    """Joukkueiden alueet"""
    df, report = clean.clean_regions(raw_regional_standings)
    context.add_output_metadata(report)
    return df


@asset(group_name="transform")
def team_matches_clean(context: AssetExecutionContext, raw_team_matches: pd.DataFrame) -> pd.DataFrame:
    """Siivotut ottelulistat"""
    df, report = clean.clean_team_matches(raw_team_matches)
    context.add_output_metadata(report)
    return df


@asset(group_name="transform")
def matches(context: AssetExecutionContext, team_matches_clean: pd.DataFrame) -> pd.DataFrame:
    """Ottelut ilman tuplia"""
    df, report = clean.build_matches(team_matches_clean)
    context.add_output_metadata(report)
    return df


@asset(group_name="transform")
def team_form(team_matches_clean: pd.DataFrame) -> pd.DataFrame:
    """Voitto-% ja vire"""
    return enrich.team_form(team_matches_clean)


# --- storage ---


@asset(group_name="storage")
def sqlite_database(
    standings_enriched: pd.DataFrame,
    team_regions: pd.DataFrame,
    matches: pd.DataFrame,
    team_form: pd.DataFrame,
) -> MaterializeResult:
    """Kaikki SQLiteen"""
    row_counts = database.save_all(standings_enriched, team_regions, matches, team_form)
    return MaterializeResult(metadata={"database": str(config.DATABASE_PATH), **row_counts})


# --- job + ajastus ---

full_pipeline_job = define_asset_job(name="full_pipeline", selection="*")

# joka tiistai klo 6
weekly_schedule = ScheduleDefinition(job=full_pipeline_job, cron_schedule="0 6 * * 2")

defs = Definitions(
    assets=[
        snapshot_dates,
        raw_global_standings,
        raw_regional_standings,
        raw_team_matches,
        standings_clean,
        standings_enriched,
        team_regions,
        team_matches_clean,
        matches,
        team_form,
        sqlite_database,
    ],
    jobs=[full_pipeline_job],
    schedules=[weekly_schedule],
)
