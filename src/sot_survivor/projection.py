from __future__ import annotations

from typing import Any

from sot_survivor.backtest import calibrate_probability
from sot_survivor.models import (
    ContextSnapshot,
    LineupStatus,
    Match,
    PlayerProfile,
    PlayerProjection,
)
from sot_survivor.probability import (
    expected_minutes,
    gamma_poisson_at_least_one,
    posterior_shots_on_target_rate,
)


def _clamp(value: float, low: float, high: float) -> float:
    return max(low, min(high, value))


def _health(profile: PlayerProfile, context: ContextSnapshot) -> tuple[str, tuple[str, ...]]:
    alerts: list[str] = []
    if profile.source_health == "missing":
        alerts.append("shooting_data_missing")
    elif profile.source_health == "partial":
        alerts.append("shooting_sample_small")
    if context.source_health == "missing":
        alerts.append("context_missing")
    elif context.source_health == "partial":
        alerts.append("context_partial")
    if context.injury_factor < 1.0:
        alerts.append("injury_adjustment")
    if "missing" in {profile.source_health, context.source_health}:
        return "partial", tuple(alerts)
    if "partial" in {profile.source_health, context.source_health}:
        return "partial", tuple(alerts)
    return "ok", tuple(alerts)


def estimate_popularity(
    probability: float,
    posterior_rate: float,
    lineup_status: LineupStatus | str,
) -> float:
    status = LineupStatus(lineup_status)
    starter_bonus = 0.06 if status == LineupStatus.CONFIRMED_STARTER else 0.0
    star_bonus = _clamp((posterior_rate - 0.8) * 0.08, 0.0, 0.12)
    estimate = 0.03 + max(probability - 0.30, 0.0) * 0.75 + starter_bonus + star_bonus
    return round(_clamp(estimate, 0.02, 0.68), 4)


def project_player(
    profile: PlayerProfile,
    match: Match,
    context: ContextSnapshot,
    *,
    future_value: float,
    calibration: dict[str, Any] | None = None,
) -> PlayerProjection:
    if profile.team not in {match.home, match.away}:
        raise ValueError(f"{profile.name} does not belong to match {match.match_id}")
    if context.player_id != profile.player_id or context.match_id != match.match_id:
        raise ValueError("context does not match player and fixture")
    status = LineupStatus(context.lineup_status)
    minutes = expected_minutes(status)
    alpha, beta = posterior_shots_on_target_rate(profile)
    base_rate = alpha / beta
    role_factor = context.role_factor
    if profile.penalties or context.penalty_taker:
        role_factor *= 1.06
    if profile.set_pieces or context.set_piece_taker:
        role_factor *= 1.03
    adjustment = _clamp(
        context.attack_factor
        * context.opponent_defense_factor
        * role_factor
        * context.injury_factor
        * context.rest_factor
        * context.venue_factor
        * context.tactical_factor,
        0.55,
        1.60,
    )
    adjusted_rate = base_rate * adjustment
    raw_probability = gamma_poisson_at_least_one(
        alpha,
        beta,
        exposure=(minutes / 90.0) * adjustment,
    )
    probability = calibrate_probability(raw_probability, calibration)
    source_health, alerts = _health(profile, context)
    if context.source_health == "missing":
        probability = min(probability, 0.59)
    if status == LineupStatus.UNAVAILABLE:
        probability = 0.0
    popularity = estimate_popularity(probability, adjusted_rate, status)
    opponent = match.away if profile.team == match.home else match.home
    rationale = (
        f"Posterior {adjusted_rate:.2f} SoT/90; {minutes:.0f} expected minutes; "
        f"{probability:.1%} calibrated chance of at least one shot on target."
    )
    return PlayerProjection(
        player_id=profile.player_id,
        player_name=profile.name,
        team=profile.team,
        opponent=opponent,
        match_id=match.match_id,
        kickoff_utc=match.kickoff_utc,
        lineup_status=status.value,
        expected_minutes=minutes,
        posterior_sot_per90=round(adjusted_rate, 4),
        probability_at_least_one=round(probability, 6),
        raw_probability_at_least_one=round(raw_probability, 6),
        estimated_popularity=popularity,
        future_value=round(_clamp(future_value, 0.0, 1.0), 4),
        win_score=0.0,
        source_health=source_health,
        alerts=alerts,
        rationale=rationale,
    )
