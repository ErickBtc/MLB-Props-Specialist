from __future__ import annotations

import argparse
from pathlib import Path

import pandas as pd


GRADED_RESULTS = {"W", "L", "P"}


def _numeric_column(frame: pd.DataFrame, column: str) -> pd.Series:
    if column not in frame:
        return pd.Series(0.0, index=frame.index, dtype=float)
    return pd.to_numeric(frame[column], errors="coerce").fillna(0.0)


def _graded_mask(frame: pd.DataFrame) -> pd.Series:
    if "wlp" not in frame:
        return pd.Series(False, index=frame.index)
    return frame["wlp"].fillna("").astype(str).isin(GRADED_RESULTS)


def _executed_bet_mask(frame: pd.DataFrame) -> pd.Series:
    if frame.empty:
        return pd.Series(False, index=frame.index)
    if "status" in frame:
        status = frame["status"].fillna("").astype(str)
    else:
        status = pd.Series("BET", index=frame.index)
    stake_u = _numeric_column(frame, "stake_u")
    stake_mxn = _numeric_column(frame, "stake_mxn")
    return status.eq("BET") & ((stake_u > 0) | (stake_mxn > 0))


def _reviewable_frame(frame: pd.DataFrame) -> pd.DataFrame:
    return frame[_executed_bet_mask(frame) & _graded_mask(frame)].copy()


def _watch_reviewable_frame(frame: pd.DataFrame) -> pd.DataFrame:
    if frame.empty:
        return frame.copy()
    if "status" in frame:
        frame = frame[frame["status"].fillna("").astype(str).eq("WATCH")]
    return frame[_graded_mask(frame)].copy()


def _filter_iso_week(frame: pd.DataFrame, week: str) -> pd.DataFrame:
    if frame.empty or "date" not in frame:
        return frame.copy()
    try:
        year_text, week_text = week.split("-W", 1)
        iso_year = int(year_text)
        iso_week = int(week_text)
    except (ValueError, AttributeError):
        return frame.copy()
    dates = pd.to_datetime(frame["date"], errors="coerce")
    calendar = dates.dt.isocalendar()
    mask = ((calendar["year"] == iso_year) & (calendar["week"] == iso_week)).fillna(False)
    return frame[mask].copy()


def brier_score(frame: pd.DataFrame) -> float:
    graded = frame[frame["wlp"].isin(["W", "L"])].copy()
    if graded.empty:
        return 0.0
    outcomes = graded["wlp"].map({"W": 1.0, "L": 0.0})
    score = ((pd.to_numeric(graded["model_prob"], errors="coerce").fillna(0.0) - outcomes) ** 2).mean()
    return round(float(score), 5)


def summarize_by_prop_type(frame: pd.DataFrame) -> dict[str, dict]:
    summary: dict[str, dict] = {}
    for prop_type, group in frame.groupby("prop_type"):
        wins = int((group["wlp"] == "W").sum())
        losses = int((group["wlp"] == "L").sum())
        pushes = int((group["wlp"] == "P").sum())
        profit = round(float(pd.to_numeric(group["profit_u"], errors="coerce").fillna(0.0).sum()), 3)
        if "profit_mxn" in group:
            profit_mxn = _numeric_sum(group, "profit_mxn")
        else:
            profit_mxn = round(float(_numeric_column(group, "profit_u").sum()) * 100.0, 2)
        summary[str(prop_type)] = {"record": f"{wins}-{losses}-{pushes}", "profit_u": profit, "profit_mxn": profit_mxn}
    return summary


def _record(frame: pd.DataFrame) -> str:
    wins = int((frame["wlp"] == "W").sum()) if "wlp" in frame else 0
    losses = int((frame["wlp"] == "L").sum()) if "wlp" in frame else 0
    pushes = int((frame["wlp"] == "P").sum()) if "wlp" in frame else 0
    return f"{wins}-{losses}-{pushes}"


def _money(value: float) -> str:
    sign = "-" if value < 0 else ""
    return f"{sign}${abs(value):,.2f} MXN"


def _numeric_sum(frame: pd.DataFrame, column: str) -> float:
    return round(float(_numeric_column(frame, column).sum()), 2)


def _roi_pct(profit_mxn: float, risked_mxn: float) -> float:
    if risked_mxn == 0:
        return 0.0
    return round((profit_mxn / risked_mxn) * 100.0, 2)


def _calibration_lines(frame: pd.DataFrame) -> list[str]:
    if "model_prob" not in frame or "wlp" not in frame:
        return ["- No calibrated picks."]
    graded = frame[(frame["wlp"].isin(["W", "L"])) & (_numeric_column(frame, "model_prob") > 0)].copy()
    if graded.empty:
        return ["- No calibrated picks."]
    lines: list[str] = []
    for lower in [0.5, 0.6, 0.7, 0.8, 0.9]:
        upper = lower + 0.09
        model_prob = _numeric_column(graded, "model_prob")
        bucket = graded[(model_prob >= lower) & (model_prob < lower + 0.1)]
        if bucket.empty:
            continue
        wins = int((bucket["wlp"] == "W").sum())
        losses = int((bucket["wlp"] == "L").sum())
        avg_prob = float(_numeric_column(bucket, "model_prob").mean())
        lines.append(f"- {lower:.2f}-{upper:.2f}: {wins}-{losses} / avg model {avg_prob:.3f}")
    return lines or ["- No calibrated picks."]


def _core_split_lines(frame: pd.DataFrame) -> list[str]:
    if frame.empty or "prop_type" not in frame:
        return ["- Pitcher core: 0-0-0 / $0.00 MXN", "- Batter core: 0-0-0 / $0.00 MXN"]
    pitcher = frame[frame["prop_type"].astype(str).str.startswith("pitcher_")]
    batter = frame[frame["prop_type"].astype(str).str.startswith("batter_")]
    pitcher_profit = _numeric_sum(pitcher, "profit_mxn")
    batter_profit = _numeric_sum(batter, "profit_mxn")
    return [
        f"- Pitcher core: {_record(pitcher)} / {_money(pitcher_profit)}",
        f"- Batter core: {_record(batter)} / {_money(batter_profit)}",
    ]


def _excluded_row_lines(raw_day: pd.DataFrame) -> list[str]:
    if raw_day.empty:
        return ["- Total excluded rows: 0"]
    status = raw_day["status"].fillna("").astype(str) if "status" in raw_day else pd.Series("BET", index=raw_day.index)
    reviewable = _executed_bet_mask(raw_day) & _graded_mask(raw_day)
    open_bets = _executed_bet_mask(raw_day) & ~_graded_mask(raw_day)
    return [
        f"- Total excluded rows: {int((~reviewable).sum())}",
        f"- Excluded open BET rows: {int(open_bets.sum())}",
        f"- Excluded WATCH rows: {int(status.eq('WATCH').sum())}",
        f"- Excluded NO BET rows: {int(status.eq('NO BET').sum())}",
    ]


def _pick_detail_lines(day: pd.DataFrame) -> list[str]:
    if day.empty:
        return ["- No picks graded."]
    lines: list[str] = []
    for row in day.to_dict("records"):
        error_label = row.get("error_label")
        error_suffix = f" / error: {error_label}" if isinstance(error_label, str) and error_label else ""
        lines.append(
            f"- {row.get('wlp', '')}: {row.get('player', '')} {row.get('side', '')} {row.get('line', '')} "
            f"({row.get('odds_american', '')}) / {row.get('tier', '')} / stake {_money(float(row.get('stake_mxn') or 0))} "
            f"/ profit {_money(float(row.get('profit_mxn') or 0))}{error_suffix}"
        )
    return lines


def _watch_recalibration_lines(frame: pd.DataFrame) -> list[str]:
    watch = _watch_reviewable_frame(frame)
    lines = [
        "",
        "## Watch Recalibration",
        "",
        f"- Graded WATCH observations: {len(watch)}",
        f"- WATCH record: {_record(watch)}",
        "",
        "### Calibration Buckets",
        "",
    ]
    lines.extend(_calibration_lines(watch))
    lines.extend(["", "### Source Coverage", ""])
    if "source_coverage" in watch:
        coverage = watch["source_coverage"].fillna("").value_counts()
        source_lines = [f"- {label}: {count}" for label, count in coverage.items() if label]
        lines.extend(source_lines or ["- No source coverage recorded."])
    else:
        lines.append("- No source coverage recorded.")
    return lines


def render_daily_review(date: str, frame: pd.DataFrame, watch_frame: pd.DataFrame | None = None) -> str:
    raw_day = frame[frame["date"] == date].copy()
    day = _reviewable_frame(raw_day)
    summary = summarize_by_prop_type(day) if not day.empty else {}
    risked_mxn = _numeric_sum(day, "stake_mxn")
    profit_mxn = _numeric_sum(day, "profit_mxn")
    lines = [
        f"# MLB Props Daily Review - {date}",
        "",
        f"- Picks graded: {len(day)}",
        f"- Risked: {_money(risked_mxn)}",
        f"- Net Profit: {_money(profit_mxn)}",
        f"- ROI: {_roi_pct(profit_mxn, risked_mxn):.2f}%",
        f"- Brier Score: {brier_score(day):.5f}",
        "",
        "## By Prop Type",
        "",
    ]
    for prop_type, values in summary.items():
        lines.append(f"- {prop_type}: {values['record']} / {_money(values['profit_mxn'])}")
    lines.extend(["", "## Error Labels", ""])
    if "error_label" in day:
        labels = day["error_label"].fillna("").value_counts()
        lines.extend(f"- {label}: {count}" for label, count in labels.items() if label)
    lines.extend(["", "## Core Split", ""])
    lines.extend(_core_split_lines(day))
    lines.extend(["", "## Calibration", ""])
    lines.extend(_calibration_lines(day))
    lines.extend(["", "## Source Coverage", ""])
    if "source_coverage" in day:
        coverage = day["source_coverage"].fillna("").value_counts()
        lines.extend(f"- {label}: {count}" for label, count in coverage.items() if label)
    else:
        lines.append("- No source coverage recorded.")
    if watch_frame is not None:
        watch_day = watch_frame[watch_frame["date"] == date].copy()
        lines.extend(_watch_recalibration_lines(watch_day))
    lines.extend(["", "## Excluded Rows", ""])
    lines.extend(_excluded_row_lines(raw_day))
    lines.extend(["", "## Pick Details", ""])
    lines.extend(_pick_detail_lines(day))
    lines.extend(
        [
            "",
            "## Adjustment Discipline",
            "",
            "- No model changes from one isolated day unless a data, scraping, or formula bug is confirmed.",
        ]
    )
    return "\n".join(lines) + "\n"


def render_weekly_review(week: str, frame: pd.DataFrame, watch_frame: pd.DataFrame | None = None) -> str:
    frame = _filter_iso_week(frame, week)
    if watch_frame is not None:
        watch_frame = _filter_iso_week(watch_frame, week)
    frame = _reviewable_frame(frame)
    risked_mxn = _numeric_sum(frame, "stake_mxn")
    profit_mxn = _numeric_sum(frame, "profit_mxn")
    lines = [
        f"# MLB Props Weekly Review - {week}",
        "",
        f"- Graded rows: {len(frame)}",
        f"- Risked: {_money(risked_mxn)}",
        f"- Net Profit: {_money(profit_mxn)}",
        f"- ROI: {_roi_pct(profit_mxn, risked_mxn):.2f}%",
        f"- Brier Score: {brier_score(frame):.5f}",
        "",
        "## By Prop Type",
        "",
    ]
    for prop_type, values in summarize_by_prop_type(frame).items():
        lines.append(f"- {prop_type}: {values['record']} / {_money(values['profit_mxn'])}")
    lines.extend(["", "## Core Split", ""])
    lines.extend(_core_split_lines(frame))
    lines.extend(["", "## Calibration", ""])
    lines.extend(_calibration_lines(frame))
    lines.extend(["", "## Source Coverage", ""])
    if "source_coverage" in frame:
        coverage = frame["source_coverage"].fillna("").value_counts()
        lines.extend(f"- {label}: {count}" for label, count in coverage.items() if label)
    else:
        lines.append("- No source coverage recorded.")
    if watch_frame is not None:
        lines.extend(_watch_recalibration_lines(watch_frame))
    lines.extend(["", "## Adjustment Rules", "", "- Minor prop-type adjustments require n >= 20.", "- Scoring changes require n >= 50 or a confirmed bug."])
    return "\n".join(lines) + "\n"


def build_arg_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Review MLB props model performance")
    parser.add_argument("--daily")
    parser.add_argument("--weekly")
    parser.add_argument("--project-root", default=".")
    return parser


def run(argv: list[str] | None = None) -> int:
    args = build_arg_parser().parse_args(argv)
    root = Path(args.project_root)
    tracker_path = root / "props_tracker.csv"
    if not tracker_path.exists():
        print(f"Tracker not found: {tracker_path}")
        return 1
    frame = pd.read_csv(tracker_path)
    watch_path = root / "watch_props_tracker.csv"
    watch_frame = pd.read_csv(watch_path) if watch_path.exists() else None
    if args.daily:
        output = render_daily_review(args.daily, frame, watch_frame)
        path = root / "reports" / "daily_reviews" / f"{args.daily}-review.md"
    elif args.weekly:
        output = render_weekly_review(args.weekly, frame, watch_frame)
        path = root / "reports" / "weekly_reviews" / f"{args.weekly}-review.md"
    else:
        print("Use --daily YYYY-MM-DD or --weekly YYYY-Www")
        return 1
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(output, encoding="utf-8")
    print(f"Review written: {path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(run())
