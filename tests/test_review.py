import pandas as pd

from src.review import brier_score, render_daily_review, render_weekly_review, run, summarize_by_prop_type


def test_brier_score():
    frame = pd.DataFrame({"model_prob": [0.6, 0.55], "wlp": ["W", "L"]})
    assert brier_score(frame) == 0.23125


def test_summarize_by_prop_type():
    frame = pd.DataFrame(
        {
            "prop_type": ["pitcher_strikeouts", "pitcher_strikeouts", "pitcher_outs"],
            "wlp": ["W", "L", "P"],
            "profit_u": [2.0, -1.0, 0.0],
        }
    )
    summary = summarize_by_prop_type(frame)
    assert summary["pitcher_strikeouts"]["record"] == "1-1-0"
    assert summary["pitcher_strikeouts"]["profit_u"] == 1.0


def test_render_daily_review():
    frame = pd.DataFrame(
        {
            "date": ["2026-05-20"],
            "prop_type": ["pitcher_strikeouts"],
            "tier": ["PRIME PROP"],
            "model_prob": [0.6],
            "wlp": ["W"],
            "player": ["Example Pitcher"],
            "side": ["over"],
            "line": [4.5],
            "odds_american": [120],
            "stake_mxn": [1000.0],
            "profit_u": [2.727],
            "profit_mxn": [1200.0],
            "error_label": ["QUANT-RIGHT"],
        }
    )
    review = render_daily_review("2026-05-20", frame)
    assert "# MLB Props Daily Review - 2026-05-20" in review
    assert "Brier Score" in review
    assert "Net Profit: $1,200.00 MXN" in review
    assert "Risked: $1,000.00 MXN" in review
    assert "Example Pitcher over 4.5" in review


def test_render_daily_review_includes_roi_calibration_and_core_split():
    frame = pd.DataFrame(
        {
            "date": ["2026-05-20", "2026-05-20"],
            "prop_type": ["pitcher_strikeouts", "batter_total_bases"],
            "tier": ["LEAN PROP", "WATCH"],
            "status": ["BET", "WATCH"],
            "model_prob": [0.6, 0.0],
            "wlp": ["W", "L"],
            "player": ["Example Pitcher", "Example Batter"],
            "side": ["over", "over"],
            "line": [4.5, 1.5],
            "odds_american": [120, 110],
            "stake_mxn": [100.0, 0.0],
            "profit_u": [1.2, 0.0],
            "profit_mxn": [120.0, 0.0],
            "error_label": ["", "BETA-WATCH"],
            "source_coverage": ["bovada,mlb_stats", "bovada"],
            "notes": ["", "stale warning"],
        }
    )

    review = render_daily_review("2026-05-20", frame)

    assert "ROI: 120.00%" in review
    assert "## Core Split" in review
    assert "- Pitcher core: 1-0-0 / $120.00 MXN" in review
    assert "- Batter core: 0-0-0 / $0.00 MXN" in review
    assert "Net Units" not in review
    assert "## Calibration" in review
    assert "0.60-0.69: 1-0 / avg model 0.600" in review
    assert "## Source Coverage" in review
    assert "- Excluded WATCH rows: 1" in review


def test_render_daily_review_excludes_open_bets_and_watch_rows_from_metrics():
    frame = pd.DataFrame(
        {
            "date": ["2026-05-23", "2026-05-23", "2026-05-23"],
            "prop_type": ["pitcher_strikeouts", "pitcher_strikeouts", "batter_total_bases"],
            "tier": ["STRONG PROP", "STRONG PROP", "WATCH"],
            "status": ["BET", "BET", "WATCH"],
            "model_prob": [0.58, 0.57, 0.0],
            "wlp": ["W", "", ""],
            "player": ["Taj Bradley", "Chase Petty", "Example Batter"],
            "side": ["over", "under", "over"],
            "line": [4.5, 3.5, 1.5],
            "odds_american": [120, 120, 110],
            "stake_u": [2.0, 2.0, 0.0],
            "stake_mxn": [500.0, 500.0, 0.0],
            "profit_u": [2.4, "", ""],
            "profit_mxn": [600.0, "", ""],
            "error_label": ["", "", ""],
            "source_coverage": ["bovada,mlb_stats", "bovada,mlb_stats", "bovada"],
        }
    )

    review = render_daily_review("2026-05-23", frame)

    assert "- Picks graded: 1" in review
    assert "- Risked: $500.00 MXN" in review
    assert "- Net Profit: $600.00 MXN" in review
    assert "- pitcher_strikeouts: 1-0-0 / $600.00 MXN" in review
    assert "- Excluded open BET rows: 1" in review
    assert "- Excluded WATCH rows: 1" in review
    assert "W: Taj Bradley over 4.5" in review
    assert "Chase Petty under 3.5" not in review
    assert "$nan" not in review


def test_render_weekly_review_includes_roi_and_calibration():
    frame = pd.DataFrame(
        {
            "date": ["2026-05-20", "2026-05-21"],
            "prop_type": ["pitcher_strikeouts", "batter_total_bases"],
            "tier": ["LEAN PROP", "WATCH"],
            "status": ["BET", "WATCH"],
            "model_prob": [0.6, 0.0],
            "wlp": ["W", "L"],
            "stake_mxn": [100.0, 0.0],
            "profit_u": [1.2, 0.0],
            "profit_mxn": [120.0, 0.0],
            "source_coverage": ["bovada,mlb_stats", "bovada"],
        }
    )

    review = render_weekly_review("2026-W21", frame)

    assert "ROI: 120.00%" in review
    assert "## Core Split" in review
    assert "## Calibration" in review


def test_render_weekly_review_excludes_watch_rows_from_metrics():
    frame = pd.DataFrame(
        {
            "date": ["2026-05-20", "2026-05-21"],
            "prop_type": ["pitcher_strikeouts", "batter_total_bases"],
            "tier": ["LEAN PROP", "WATCH"],
            "status": ["BET", "WATCH"],
            "model_prob": [0.6, 0.0],
            "wlp": ["W", "L"],
            "stake_mxn": [100.0, 0.0],
            "profit_u": [1.2, 0.0],
            "profit_mxn": [120.0, 0.0],
            "source_coverage": ["bovada,mlb_stats", "bovada"],
        }
    )

    review = render_weekly_review("2026-W21", frame)

    assert "- Graded rows: 1" in review
    assert "- Pitcher core: 1-0-0 / $120.00 MXN" in review
    assert "- Batter core: 0-0-0 / $0.00 MXN" in review


def test_render_weekly_review_filters_rows_to_requested_iso_week():
    frame = pd.DataFrame(
        {
            "date": ["2026-05-24", "2026-05-25"],
            "prop_type": ["pitcher_strikeouts", "batter_total_bases"],
            "tier": ["LEAN PROP", "LEAN PROP"],
            "status": ["BET", "BET"],
            "model_prob": [0.6, 0.55],
            "wlp": ["W", "L"],
            "stake_mxn": [100.0, 300.0],
            "profit_u": [1.2, -3.0],
            "profit_mxn": [120.0, -300.0],
            "source_coverage": ["bovada,mlb_stats", "bovada,mlb_stats"],
        }
    )
    watch = pd.DataFrame(
        {
            "date": ["2026-05-24", "2026-05-25"],
            "prop_type": ["batter_total_bases", "batter_total_bases"],
            "tier": ["WATCH", "WATCH"],
            "status": ["WATCH", "WATCH"],
            "model_prob": [0.55, 0.56],
            "wlp": ["W", "L"],
            "source_coverage": ["bovada", "bovada"],
        }
    )

    review = render_weekly_review("2026-W22", frame, watch)

    assert "- Graded rows: 1" in review
    assert "- Risked: $300.00 MXN" in review
    assert "- Net Profit: -$300.00 MXN" in review
    assert "- Batter core: 0-1-0 / -$300.00 MXN" in review
    assert "- WATCH record: 0-1-0" in review


def test_separate_watch_recalibration_does_not_affect_financial_reviews():
    bets = pd.DataFrame(
        {
            "date": ["2026-05-20"],
            "prop_type": ["pitcher_strikeouts"],
            "tier": ["LEAN PROP"],
            "status": ["BET"],
            "model_prob": [0.6],
            "wlp": ["W"],
            "player": ["Example Pitcher"],
            "side": ["over"],
            "line": [4.5],
            "odds_american": [120],
            "stake_u": [1.0],
            "stake_mxn": [100.0],
            "profit_u": [1.2],
            "profit_mxn": [120.0],
            "error_label": [""],
            "source_coverage": ["bovada,mlb_stats"],
        }
    )
    watch = pd.DataFrame(
        {
            "date": ["2026-05-20"],
            "prop_type": ["batter_total_bases"],
            "tier": ["WATCH"],
            "status": ["WATCH"],
            "model_prob": [0.55],
            "wlp": ["L"],
            "source_coverage": ["bovada"],
        }
    )

    daily = render_daily_review("2026-05-20", bets, watch)
    weekly = render_weekly_review("2026-W21", bets, watch)

    for review in (daily, weekly):
        assert "- Risked: $100.00 MXN" in review
        assert "- Net Profit: $120.00 MXN" in review
        assert "## Watch Recalibration" in review
        assert "- Graded WATCH observations: 1" in review
        assert "- WATCH record: 0-1-0" in review


def test_run_daily_review_loads_watch_tracker_when_present(tmp_path):
    bets = pd.DataFrame(
        {
            "date": ["2026-05-20"],
            "status": ["BET"],
            "stake_u": [1.0],
            "stake_mxn": [100.0],
            "profit_mxn": [100.0],
            "profit_u": [1.0],
            "wlp": ["W"],
            "prop_type": ["pitcher_strikeouts"],
            "model_prob": [0.6],
        }
    )
    watch = pd.DataFrame(
        {
            "date": ["2026-05-20"],
            "status": ["WATCH"],
            "wlp": ["L"],
            "prop_type": ["batter_total_bases"],
            "model_prob": [0.55],
        }
    )
    bets.to_csv(tmp_path / "props_tracker.csv", index=False)
    watch.to_csv(tmp_path / "watch_props_tracker.csv", index=False)

    assert run(["--daily", "2026-05-20", "--project-root", str(tmp_path)]) == 0
    output = (tmp_path / "reports" / "daily_reviews" / "2026-05-20-review.md").read_text()
    assert "## Watch Recalibration" in output
    assert "- WATCH record: 0-1-0" in output
