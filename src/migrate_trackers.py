from __future__ import annotations

import argparse
from dataclasses import dataclass
from pathlib import Path

import pandas as pd

from src.tracker import deduplicate_tracker_rows, read_tracker, tracker_key

ALLOWED_STATUSES = {"BET", "WATCH"}


@dataclass(frozen=True)
class TrackerMigrationResult:
    input_rows: int
    bet_rows: int
    watch_rows: int
    duplicates_removed: int
    bet_path: Path
    watch_path: Path


def _validate_destination(frame: pd.DataFrame, status: str) -> None:
    statuses = set(frame["status"].astype(str))
    if statuses - {status}:
        raise ValueError(f"{status} tracker contains unexpected statuses: {sorted(statuses)}")
    keys = [tracker_key(row) for row in frame.to_dict("records")]
    if len(keys) != len(set(keys)):
        raise ValueError(f"{status} tracker still contains duplicate tracker keys")


def migrate_trackers(project_root: str | Path) -> TrackerMigrationResult:
    root = Path(project_root)
    bet_path = root / "props_tracker.csv"
    watch_path = root / "watch_props_tracker.csv"
    if not bet_path.exists():
        raise FileNotFoundError(f"Tracker not found: {bet_path}")

    sources = [read_tracker(bet_path)]
    if watch_path.exists():
        sources.append(read_tracker(watch_path))
    source = pd.concat(sources, ignore_index=True)
    statuses = set(source["status"].astype(str))
    unsupported = statuses - ALLOWED_STATUSES
    if unsupported:
        raise ValueError(f"Unsupported tracker statuses: {', '.join(sorted(unsupported))}")

    bets = deduplicate_tracker_rows(source[source["status"] == "BET"])
    watch = deduplicate_tracker_rows(source[source["status"] == "WATCH"])
    _validate_destination(bets, "BET")
    _validate_destination(watch, "WATCH")

    result = TrackerMigrationResult(
        input_rows=len(source),
        bet_rows=len(bets),
        watch_rows=len(watch),
        duplicates_removed=len(source) - len(bets) - len(watch),
        bet_path=bet_path,
        watch_path=watch_path,
    )
    bets.to_csv(bet_path, index=False)
    watch.to_csv(watch_path, index=False)
    return result


def run(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Split BET and WATCH tracker rows into separate CSV ledgers.")
    parser.add_argument("--project-root", default=".", help="Project directory containing props_tracker.csv")
    args = parser.parse_args(argv)
    result = migrate_trackers(args.project_root)
    print(
        "Tracker migration complete: "
        f"input_rows={result.input_rows}, "
        f"bet_rows={result.bet_rows}, "
        f"watch_rows={result.watch_rows}, "
        f"duplicates_removed={result.duplicates_removed}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(run())
