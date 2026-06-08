from __future__ import annotations

from sot_survivor.models import LineupStatus, PlayerProfile

POSITION_PRIORS: dict[str, float] = {
    "FW": 0.55,
    "MF": 0.30,
    "DF": 0.12,
    "GK": 0.01,
}

LINEUP_MINUTES: dict[LineupStatus, float] = {
    LineupStatus.CONFIRMED_STARTER: 82.0,
    LineupStatus.PROBABLE: 72.0,
    LineupStatus.UNCERTAIN: 54.0,
    LineupStatus.BENCH: 24.0,
    LineupStatus.UNAVAILABLE: 0.0,
}


def position_prior(position: str) -> float:
    primary = position.split(",", 1)[0].strip().upper()
    return POSITION_PRIORS.get(primary, POSITION_PRIORS["MF"])


def posterior_shots_on_target_rate(
    profile: PlayerProfile,
    *,
    prior_rate: float | None = None,
    prior_strength: float = 8.0,
) -> tuple[float, float]:
    if prior_strength <= 0:
        raise ValueError("prior_strength must be positive")
    if profile.nineties < 0 or profile.shots_on_target < 0:
        raise ValueError("observations cannot be negative")
    rate = position_prior(profile.position) if prior_rate is None else prior_rate
    international_weight = 0.75
    alpha = (
        rate * prior_strength
        + profile.shots_on_target
        + international_weight * profile.international_shots_on_target
    )
    beta = (
        prior_strength
        + profile.nineties
        + international_weight * profile.international_nineties
    )
    return alpha, beta


def gamma_poisson_at_least_one(alpha: float, beta: float, *, exposure: float) -> float:
    if alpha <= 0 or beta <= 0:
        raise ValueError("alpha and beta must be positive")
    if exposure < 0:
        raise ValueError("exposure cannot be negative")
    if exposure == 0:
        return 0.0
    probability_zero = (beta / (beta + exposure)) ** alpha
    return 1.0 - probability_zero


def expected_minutes(status: LineupStatus | str) -> float:
    return LINEUP_MINUTES[LineupStatus(status)]
