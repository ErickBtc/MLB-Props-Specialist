from __future__ import annotations

import argparse
import json
from pathlib import Path

from src.config import load_config
from src.fetchers.base import FetchCache
from src.fetchers.bovada import fetch_bovada_props
from src.fetchers.bovada import BovadaAudit
from src.freshness import coverage_drop_warnings, stale_source_warnings
from src.fetchers.mlb_stats import (
    fetch_active_rosters,
    fetch_hitter_season_stats,
    fetch_pitcher_season_stats,
    fetch_pitcher_splits,
    fetch_schedule,
    fetch_team_hitting_splits,
)
from src.fetchers.savant import fetch_batter_savant_metrics
from src.models import SourceRecord
from src.pipeline import build_batter_context, build_prop_candidates
from src.report import render_daily_report
from src.snapshots import build_candidate_snapshots
from src.tracker import append_tracker_rows


def _audit_from_dict(payload: dict) -> BovadaAudit:
    return BovadaAudit(
        props_parsed=int(payload.get("props_parsed", 0)),
        pitcher_props=int(payload.get("pitcher_props", 0)),
        pitcher_pairs=int(payload.get("pitcher_pairs", 0)),
        batter_props=int(payload.get("batter_props", 0)),
        unknown_open_markets=int(payload.get("unknown_open_markets", 0)),
        skipped_outcomes=int(payload.get("skipped_outcomes", 0)),
    )


def _read_bovada_audit(path: Path) -> BovadaAudit | None:
    if not path.exists():
        return None
    try:
        return _audit_from_dict(json.loads(path.read_text(encoding="utf-8")))
    except (json.JSONDecodeError, OSError, ValueError):
        return None


def _audit_from_props(props: list[dict]) -> BovadaAudit:
    pitcher_props = [prop for prop in props if str(prop.get("prop_type", "")).startswith("pitcher_")]
    batter_props = [prop for prop in props if str(prop.get("prop_type", "")).startswith("batter_")]
    return BovadaAudit(
        props_parsed=len(props),
        pitcher_props=len(pitcher_props),
        pitcher_pairs=0,
        batter_props=len(batter_props),
        unknown_open_markets=0,
        skipped_outcomes=0,
    )


def _batter_teams(props: list[dict]) -> set[str]:
    return {
        str(prop.get("team", ""))
        for prop in props
        if str(prop.get("prop_type", "")).startswith("batter_") and prop.get("team")
    }


def _slate_teams(games: list[dict]) -> set[str]:
    teams: set[str] = set()
    for game in games:
        for side in ("away_team", "home_team"):
            team = game.get(side)
            if team:
                teams.add(str(team))
    return teams


def _roster_player_ids(rosters: dict[str, dict[str, dict]]) -> set[int]:
    return {
        int(player["player_id"])
        for players in rosters.values()
        for player in players.values()
        if player.get("player_id")
    }


def build_arg_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Run MLB Props Specialist slate")
    parser.add_argument("--date", required=True, help="Slate date YYYY-MM-DD")
    parser.add_argument("--book", default="bovada", choices=["bovada"], help="Execution book")
    parser.add_argument("--fetch", action="store_true", help="Fetch source data")
    parser.add_argument("--project-root", default=".", help="Project root path")
    parser.add_argument("--config", default="config.json", help="Config JSON path")
    parser.add_argument("--append-tracker", action="store_true", help="Append BET and WATCH candidates to props_tracker.csv")
    return parser


def run(argv: list[str] | None = None) -> int:
    parser = build_arg_parser()
    args = parser.parse_args(argv)
    root = Path(args.project_root)
    outputs = root / "outputs"
    outputs.mkdir(parents=True, exist_ok=True)
    data_root = root / "data"
    cache = FetchCache(data_root, args.date)
    config_path = Path(args.config)
    if not config_path.is_absolute():
        config_path = root / config_path
    config = load_config(config_path)
    sources: list[SourceRecord] = []
    games: list[dict] = []
    candidates = []
    batter_context = {}
    bovada_audit = BovadaAudit(0, 0, 0, 0, 0, 0)
    bovada_audit_path = data_root / "processed" / f"{args.date}-bovada-audit.json"
    previous_bovada_audit = _read_bovada_audit(bovada_audit_path)
    previous_bovada_audit_mtime = bovada_audit_path.stat().st_mtime if bovada_audit_path.exists() else None

    if args.fetch:
        games, schedule_record = fetch_schedule(args.date, cache)
        sources.append(schedule_record)
        props, book_record = fetch_bovada_props(args.date, cache)
        sources.append(book_record)
        current_mtime = bovada_audit_path.stat().st_mtime if bovada_audit_path.exists() else None
        if current_mtime is not None and current_mtime != previous_bovada_audit_mtime:
            bovada_audit = _read_bovada_audit(bovada_audit_path) or _audit_from_props(props)
        else:
            bovada_audit = _audit_from_props(props)
        pitcher_stats, stat_records = fetch_pitcher_season_stats(games, cache, args.date[:4])
        sources.extend(stat_records)
        pitcher_splits, pitcher_split_records = fetch_pitcher_splits(games, cache, args.date[:4])
        sources.extend(pitcher_split_records)
        team_hitting_splits: dict = {}
        slate_teams = _slate_teams(games)
        if slate_teams:
            team_hitting_splits, team_split_records = fetch_team_hitting_splits(args.date[:4], slate_teams, cache)
            sources.extend(team_split_records)
        batter_teams = _batter_teams(props)
        context_teams = set(slate_teams) | batter_teams
        if context_teams:
            rosters, roster_records = fetch_active_rosters(args.date[:4], context_teams, cache)
            sources.extend(roster_records)
            hitter_stats, hitter_records = fetch_hitter_season_stats(_roster_player_ids(rosters), cache, args.date[:4])
            sources.extend(hitter_records)
            savant_metrics, savant_records = fetch_batter_savant_metrics(args.date[:4], cache)
            sources.extend(savant_records)
            batter_context = build_batter_context(
                rosters,
                hitter_stats,
                savant_metrics.get("batting_expected", {}),
                savant_metrics.get("batting_statcast", {}),
            )
        candidates = build_prop_candidates(
            props,
            games,
            pitcher_stats,
            bankroll_unit_mxn=config.bankroll_unit_mxn,
            daily_cap_u=config.caps.daily_u,
            pitcher_daily_cap_u=config.caps.pitcher_daily_u,
            batter_daily_cap_u=config.caps.batter_daily_u,
            pitcher_daily_cap_mxn=config.caps.pitcher_daily_mxn,
            batter_daily_cap_mxn=config.caps.batter_daily_mxn,
            player_cap_u=config.caps.player_u,
            tier_stakes_u=config.tier_stakes_u,
            game_cap_u=config.caps.game_u,
            team_cap_u=config.caps.team_u,
            correlated_cluster_cap_u=config.caps.correlated_cluster_u,
            batter_beta_daily_pct=config.caps.batter_beta_daily_pct,
            tier_stakes_mxn=config.tier_stakes_mxn,
            batter_context=batter_context,
            pitcher_splits=pitcher_splits,
            team_hitting_splits=team_hitting_splits,
        )

    cache.write_source_log(sources)
    warnings = stale_source_warnings(sources, config.freshness.stale_max_minutes)
    warnings.extend(coverage_drop_warnings(bovada_audit, previous_bovada_audit, config.freshness.coverage_drop_pct))
    cache.write_processed_json(build_candidate_snapshots(candidates, sources, bovada_audit, warnings), "candidate-snapshots")
    if args.append_tracker:
        append_tracker_rows(root / "props_tracker.csv", [candidate for candidate in candidates if candidate.status == "BET"])
    report = render_daily_report(
        args.date,
        candidates,
        sources,
        slate_games=len(games),
        warnings=warnings,
        pitcher_daily_cap_mxn=config.caps.pitcher_daily_mxn,
        batter_daily_cap_mxn=config.caps.batter_daily_mxn,
    )
    report_path = outputs / f"{args.date}-props-report.md"
    report_path.write_text(report, encoding="utf-8")
    print(f"Report written: {report_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(run())
