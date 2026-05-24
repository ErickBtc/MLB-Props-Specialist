import pandas as pd

from src.review import brier_score, render_daily_review, summarize_by_prop_type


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
