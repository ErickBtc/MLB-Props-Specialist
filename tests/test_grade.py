import pandas as pd

from src.grade import grade_row, profit_for_result


def test_profit_for_win_negative_odds():
    assert profit_for_result(stake_u=3, odds_american=-110, wlp="W") == 2.727


def test_profit_for_loss():
    assert profit_for_result(stake_u=3, odds_american=-110, wlp="L") == -3.0


def test_profit_for_push():
    assert profit_for_result(stake_u=3, odds_american=-110, wlp="P") == 0.0


def test_grade_row_over_win():
    row = pd.Series({"side": "over", "line": 5.5, "stake_u": 3, "odds_american": -110})
    graded = grade_row(row, actual_result=6)
    assert graded["wlp"] == "W"
    assert graded["profit_u"] == 2.727
