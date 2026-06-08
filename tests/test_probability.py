from __future__ import annotations

import math

import pytest

from sot_survivor.models import LineupStatus, PlayerProfile
from sot_survivor.probability import (
    expected_minutes,
    gamma_poisson_at_least_one,
    posterior_shots_on_target_rate,
)


def profile(**overrides: object) -> PlayerProfile:
    values = {
        "player_id": "eng-bukayo-saka",
        "name": "Bukayo Saka",
        "team": "England",
        "position": "FW",
        "club": "Arsenal",
        "nineties": 24.7,
        "shots": 71.0,
        "shots_on_target": 27.0,
        "seasons": ("2025-2026",),
        "source_health": "ok",
    }
    values.update(overrides)
    return PlayerProfile(**values)


def test_gamma_poisson_probability_is_monotonic_in_minutes() -> None:
    alpha, beta = posterior_shots_on_target_rate(profile(), prior_rate=0.45, prior_strength=8.0)
    short = gamma_poisson_at_least_one(alpha, beta, exposure=30 / 90)
    long = gamma_poisson_at_least_one(alpha, beta, exposure=85 / 90)

    assert 0 < short < long < 1


def test_posterior_rate_shrinks_small_samples_toward_position_prior() -> None:
    small = profile(nineties=0.5, shots_on_target=1.0)
    alpha, beta = posterior_shots_on_target_rate(small, prior_rate=0.30, prior_strength=8.0)

    assert alpha / beta == pytest.approx((0.30 * 8.0 + 1.0) / 8.5)
    assert alpha / beta < 2.0


@pytest.mark.parametrize(
    ("status", "minutes"),
    [
        (LineupStatus.CONFIRMED_STARTER, 82.0),
        (LineupStatus.PROBABLE, 72.0),
        (LineupStatus.UNCERTAIN, 54.0),
        (LineupStatus.BENCH, 24.0),
        (LineupStatus.UNAVAILABLE, 0.0),
    ],
)
def test_expected_minutes_by_lineup_status(status: LineupStatus, minutes: float) -> None:
    assert expected_minutes(status) == minutes


def test_gamma_poisson_zero_exposure_is_zero_probability() -> None:
    assert math.isclose(gamma_poisson_at_least_one(4.0, 8.0, exposure=0.0), 0.0)

