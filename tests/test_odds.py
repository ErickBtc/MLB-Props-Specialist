import pytest

from src.odds import (
    american_to_decimal,
    american_to_implied_prob,
    decimal_to_american,
    expected_value_pct,
    fair_american_odds,
    fair_decimal_odds,
)


def test_american_to_decimal_positive():
    assert american_to_decimal(150) == pytest.approx(2.5)


def test_american_to_decimal_negative():
    assert american_to_decimal(-120) == pytest.approx(1.8333333333)


def test_implied_probability_positive():
    assert american_to_implied_prob(150) == pytest.approx(0.4)


def test_implied_probability_negative():
    assert american_to_implied_prob(-120) == pytest.approx(0.5454545455)


def test_fair_odds():
    assert fair_decimal_odds(0.6) == pytest.approx(1.6666666667)
    assert fair_american_odds(0.6) == -150
    assert fair_american_odds(0.4) == 150


def test_decimal_to_american():
    assert decimal_to_american(2.5) == 150
    assert decimal_to_american(1.8333333333) == -120


def test_expected_value_pct():
    assert expected_value_pct(model_prob=0.6, american_odds=-110) == pytest.approx(14.545454, rel=1e-5)


def test_invalid_probability_rejected():
    with pytest.raises(ValueError):
        fair_decimal_odds(0)
    with pytest.raises(ValueError):
        fair_decimal_odds(1.01)
