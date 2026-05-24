from __future__ import annotations

import argparse
from pathlib import Path

import pandas as pd


def brier_score(frame: pd.DataFrame) -> float:
    graded = frame[frame["wlp"].isin(["W", "L"])].copy()
    if graded.empty:
        return 0.0
    outcomes = graded["wlp"].map({"W": 1.0, "L": 0.0})
    score = ((graded["model_prob"].astype(float) - outcomes) ** 2).mean()
    return round(float(score), 5)


def summarize_by_prop_type(frame: pd.DataFrame) -> dict[str, dict]:
    summary: dict[str, dict] = {}
    for prop_type, group in frame.groupby("prop_type"):
        wins = int((group["wlp"] == "W").sum())
        losses = int((group["wlp"] == "L").sum())
        pushes = int((group["wlp"] == "P").sum())
        profit = round(float(group["profit_u"].fillna(0).astype(float).sum()), 3)
        summary[str(prop_type)] = {"record": f"{wins}-{losses}-{pushes}", "profit_u": profit}
    return summary


def _money(value: float) -> str:
    sign = "-" if value < 0 else ""
    return f"{sign}${abs(value):,.2f} MXN"


def _numeric_sum(frame: pd.DataFrame, column: str) -> float:
    if column not in frame:
        return 0.0
    return round(float(frame[column].fillna(0).astype(float).sum()), 2)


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


def render_daily_review(date: str, frame: pd.DataFrame) -> str:
    day = frame[frame["date"] == date].copy()
    summary = summarize_by_prop_type(day) if not day.empty else {}
    risked_mxn = _numeric_sum(day, "stake_mxn")
    profit_mxn = _numeric_sum(day, "profit_mxn")
    profit_u = _numeric_sum(day, "profit_u")
    lines = [
        f"# MLB Props Daily Review - {date}",
        "",
        f"- Picks graded: {len(day)}",
        f"- Risked: {_money(risked_mxn)}",
        f"- Net Profit: {_money(profit_mxn)}",
        f"- Net Units: {profit_u:+.3f}u",
        f"- Brier Score: {brier_score(day):.5f}",
        "",
        "## By Prop Type",
        "",
    ]
    for prop_type, values in summary.items():
        lines.append(f"- {prop_type}: {values['record']} / {values['profit_u']}u")
    lines.extend(["", "## Error Labels", ""])
    if "error_label" in day:
        labels = day["error_label"].fillna("").value_counts()
        lines.extend(f"- {label}: {count}" for label, count in labels.items() if label)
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


def render_weekly_review(week: str, frame: pd.DataFrame) -> str:
    lines = [
        f"# MLB Props Weekly Review - {week}",
        "",
        f"- Graded rows: {len(frame)}",
        f"- Brier Score: {brier_score(frame):.5f}",
        "",
        "## By Prop Type",
        "",
    ]
    for prop_type, values in summarize_by_prop_type(frame).items():
        lines.append(f"- {prop_type}: {values['record']} / {values['profit_u']}u")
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
    if args.daily:
        output = render_daily_review(args.daily, frame)
        path = root / "reports" / "daily_reviews" / f"{args.daily}-review.md"
    elif args.weekly:
        output = render_weekly_review(args.weekly, frame)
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
