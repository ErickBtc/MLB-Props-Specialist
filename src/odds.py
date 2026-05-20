from __future__ import annotations


def american_to_decimal(odds: int) -> float:
    if odds == 0:
        raise ValueError("American odds cannot be zero")
    if odds > 0:
        return 1.0 + odds / 100.0
    return 1.0 + 100.0 / abs(odds)


def american_to_implied_prob(odds: int) -> float:
    if odds == 0:
        raise ValueError("American odds cannot be zero")
    if odds > 0:
        return 100.0 / (odds + 100.0)
    return abs(odds) / (abs(odds) + 100.0)


def decimal_to_american(decimal_odds: float) -> int:
    if decimal_odds <= 1.0:
        raise ValueError("Decimal odds must be greater than 1.0")
    if decimal_odds >= 2.0:
        return round((decimal_odds - 1.0) * 100.0)
    return round(-100.0 / (decimal_odds - 1.0))


def fair_decimal_odds(model_prob: float) -> float:
    if model_prob <= 0.0 or model_prob >= 1.0:
        raise ValueError("Model probability must be between 0 and 1")
    return 1.0 / model_prob


def fair_american_odds(model_prob: float) -> int:
    return decimal_to_american(fair_decimal_odds(model_prob))


def expected_value_pct(model_prob: float, american_odds: int) -> float:
    if model_prob <= 0.0 or model_prob >= 1.0:
        raise ValueError("Model probability must be between 0 and 1")
    decimal_odds = american_to_decimal(american_odds)
    return ((model_prob * decimal_odds) - 1.0) * 100.0
