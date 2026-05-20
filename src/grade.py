from __future__ import annotations

import argparse
from pathlib import Path

import pandas as pd


def profit_for_result(stake_u: float, odds_american: int, wlp: str) -> float:
    if wlp == "P":
        return 0.0
    if wlp == "L":
        return round(-float(stake_u), 3)
    if odds_american > 0:
        return round(float(stake_u) * odds_american / 100.0, 3)
    return round(float(stake_u) * 100.0 / abs(odds_american), 3)


def grade_row(row: pd.Series, actual_result: float) -> dict:
    line = float(row["line"])
    side = str(row["side"]).lower()
    if actual_result == line:
        wlp = "P"
    elif side == "over":
        wlp = "W" if actual_result > line else "L"
    else:
        wlp = "W" if actual_result < line else "L"
    profit_u = profit_for_result(float(row["stake_u"]), int(row["odds_american"]), wlp)
    return {"wlp": wlp, "profit_u": profit_u, "profit_mxn": round(profit_u * 100.0, 2)}


def build_arg_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Grade MLB props tracker rows")
    parser.add_argument("--date", required=True)
    parser.add_argument("--project-root", default=".")
    return parser


def run(argv: list[str] | None = None) -> int:
    args = build_arg_parser().parse_args(argv)
    tracker_path = Path(args.project_root) / "props_tracker.csv"
    if not tracker_path.exists():
        print(f"Tracker not found: {tracker_path}")
        return 1
    frame = pd.read_csv(tracker_path)
    open_rows = frame[(frame["date"] == args.date) & (frame["wlp"].fillna("") == "")]
    print(f"Rows needing manual result entry for {args.date}: {len(open_rows)}")
    print("Enter actual results in props_tracker.csv, then rerun daily review.")
    return 0


if __name__ == "__main__":
    raise SystemExit(run())
