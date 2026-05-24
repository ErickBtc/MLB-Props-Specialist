from __future__ import annotations

import argparse
from pathlib import Path

from src.fetchers.base import FetchCache
from src.fetchers.bovada import fetch_bovada_props
from src.fetchers.mlb_stats import fetch_pitcher_season_stats, fetch_schedule
from src.models import SourceRecord
from src.pipeline import build_prop_candidates
from src.report import render_daily_report


def build_arg_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Run MLB Props Specialist slate")
    parser.add_argument("--date", required=True, help="Slate date YYYY-MM-DD")
    parser.add_argument("--book", default="bovada", choices=["bovada"], help="Execution book")
    parser.add_argument("--fetch", action="store_true", help="Fetch source data")
    parser.add_argument("--project-root", default=".", help="Project root path")
    return parser


def run(argv: list[str] | None = None) -> int:
    parser = build_arg_parser()
    args = parser.parse_args(argv)
    root = Path(args.project_root)
    outputs = root / "outputs"
    outputs.mkdir(parents=True, exist_ok=True)
    data_root = root / "data"
    cache = FetchCache(data_root, args.date)
    sources: list[SourceRecord] = []
    games: list[dict] = []
    candidates = []

    if args.fetch:
        games, schedule_record = fetch_schedule(args.date, cache)
        sources.append(schedule_record)
        props, book_record = fetch_bovada_props(args.date, cache)
        sources.append(book_record)
        pitcher_stats, stat_records = fetch_pitcher_season_stats(games, cache, args.date[:4])
        sources.extend(stat_records)
        candidates = build_prop_candidates(props, games, pitcher_stats)

    cache.write_source_log(sources)
    report = render_daily_report(args.date, candidates, sources, slate_games=len(games))
    report_path = outputs / f"{args.date}-props-report.md"
    report_path.write_text(report, encoding="utf-8")
    print(f"Report written: {report_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(run())
