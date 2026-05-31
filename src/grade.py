from __future__ import annotations

import argparse
from pathlib import Path
import unicodedata

import pandas as pd

from src.config import load_config
from src.fetchers.base import FetchCache
from src.fetchers.mlb_stats import fetch_boxscore, fetch_schedule

TRACKER_FILENAMES = ("props_tracker.csv", "watch_props_tracker.csv")


def profit_for_result(stake_u: float, odds_american: int, wlp: str) -> float:
    if wlp == "P":
        return 0.0
    if wlp == "L":
        return round(-float(stake_u), 3)
    if odds_american > 0:
        return round(float(stake_u) * odds_american / 100.0, 3)
    return round(float(stake_u) * 100.0 / abs(odds_american), 3)


def _stake_mxn_for_row(row: pd.Series, unit_mxn: float) -> float:
    stake_mxn = row.get("stake_mxn", "")
    if not pd.isna(stake_mxn) and str(stake_mxn).strip():
        return float(stake_mxn)
    return float(row["stake_u"]) * unit_mxn


def _normalize_name(value: str) -> str:
    normalized = unicodedata.normalize("NFKD", value)
    return "".join(char for char in normalized if not unicodedata.combining(char)).lower().strip()


def grade_row(row: pd.Series, actual_result: float, unit_mxn: float = 100.0) -> dict:
    line = float(row["line"])
    side = str(row["side"]).lower()
    if actual_result == line:
        wlp = "P"
    elif side == "over":
        wlp = "W" if actual_result > line else "L"
    else:
        wlp = "W" if actual_result < line else "L"
    profit_mxn = round(profit_for_result(_stake_mxn_for_row(row, unit_mxn), int(row["odds_american"]), wlp), 2)
    profit_u = round(profit_mxn / unit_mxn, 3)
    return {"wlp": wlp, "profit_u": profit_u, "profit_mxn": profit_mxn}


def _metrics_for_player(row: pd.Series, player_results: dict[str, dict[str, float]]) -> dict[str, float] | None:
    player = str(row.get("player", ""))
    if player in player_results:
        return player_results[player]
    normalized = _normalize_name(player)
    for result_player, metrics in player_results.items():
        if _normalize_name(result_player) == normalized:
            return metrics
    return None


def actual_result_for_prop(row: pd.Series, player_results: dict[str, dict[str, float]]) -> float | None:
    prop_type = str(row.get("prop_type", ""))
    metrics = _metrics_for_player(row, player_results)
    if metrics is not None and prop_type in metrics:
        return float(metrics[prop_type])
    return None


def _is_dnp_void(row: pd.Series, player_results: dict[str, dict[str, float]]) -> bool:
    metrics = _metrics_for_player(row, player_results)
    if metrics is None:
        return False
    prop_type = str(row.get("prop_type", ""))
    if prop_type.startswith("batter_"):
        return metrics.get("_batter_appeared") == 0.0
    if prop_type.startswith("pitcher_"):
        return metrics.get("_pitcher_appeared") == 0.0
    return False


def auto_grade_frame(
    frame: pd.DataFrame,
    player_results: dict[str, dict[str, float]],
    unit_mxn: float = 100.0,
    date: str | None = None,
) -> pd.DataFrame:
    graded = frame.copy()
    for column in ("result", "wlp", "profit_u", "profit_mxn", "error_label"):
        if column not in graded:
            graded[column] = ""
        graded[column] = graded[column].astype(object)
    for index, row in graded.iterrows():
        if date is not None and str(row.get("date", "")) != date:
            continue
        if str(row.get("status", "")) not in {"BET", "WATCH"}:
            continue
        existing_wlp = row.get("wlp", "")
        if not pd.isna(existing_wlp) and str(existing_wlp).strip():
            continue
        actual_result = actual_result_for_prop(row, player_results)
        if actual_result is None:
            if _is_dnp_void(row, player_results):
                graded.at[index, "result"] = "DNP"
                graded.at[index, "wlp"] = "P"
                graded.at[index, "profit_u"] = 0.0
                graded.at[index, "profit_mxn"] = 0.0
                graded.at[index, "error_label"] = "DNP-VOID"
                continue
            graded.at[index, "error_label"] = "AUTO-GRADE-MISSING-RESULT"
            continue
        result = grade_row(row, actual_result, unit_mxn=unit_mxn)
        graded.at[index, "result"] = actual_result
        graded.at[index, "wlp"] = result["wlp"]
        graded.at[index, "profit_u"] = result["profit_u"]
        graded.at[index, "profit_mxn"] = result["profit_mxn"]
    return graded


def build_arg_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Grade MLB props tracker rows")
    parser.add_argument("--date", required=True)
    parser.add_argument("--project-root", default=".")
    parser.add_argument("--auto", action="store_true", help="Fetch MLB boxscores and grade BET/WATCH rows")
    parser.add_argument("--config", default="config.json", help="Config JSON path")
    return parser


def run(argv: list[str] | None = None) -> int:
    args = build_arg_parser().parse_args(argv)
    root = Path(args.project_root)
    tracker_path = root / TRACKER_FILENAMES[0]
    if not tracker_path.exists():
        print(f"Tracker not found: {tracker_path}")
        return 1
    tracker_paths = [root / filename for filename in TRACKER_FILENAMES if (root / filename).exists()]
    if args.auto:
        config_path = Path(args.config)
        if not config_path.is_absolute():
            config_path = root / config_path
        config = load_config(config_path)
        cache = FetchCache(root / "data", args.date)
        schedule, _schedule_record = fetch_schedule(args.date, cache)
        player_results: dict[str, dict[str, float]] = {}
        for game in schedule:
            game_pk = game.get("game_pk")
            if not game_pk:
                continue
            boxscore_results, _record = fetch_boxscore(int(game_pk), cache)
            player_results.update(boxscore_results)
        for path in tracker_paths:
            frame = pd.read_csv(path)
            frame = auto_grade_frame(frame, player_results, unit_mxn=config.bankroll_unit_mxn, date=args.date)
            frame.to_csv(path, index=False)
            print(f"Auto-graded tracker rows for {args.date}: {path}")
        return 0
    open_rows = 0
    for path in tracker_paths:
        frame = pd.read_csv(path)
        open_rows += len(frame[(frame["date"] == args.date) & (frame["wlp"].fillna("") == "")])
    print(f"Rows needing manual result entry for {args.date}: {open_rows}")
    print("Enter actual results in the tracker ledgers, then rerun daily review.")
    return 0


if __name__ == "__main__":
    raise SystemExit(run())
