from __future__ import annotations

import hashlib
import math
import random
from dataclasses import replace
from typing import Any

from sot_survivor.models import (
    ContextSnapshot,
    DailyRanking,
    LineupStatus,
    Match,
    PlayerProfile,
    PlayerProjection,
    SurvivorState,
)
from sot_survivor.probability import posterior_shots_on_target_rate
from sot_survivor.projection import project_player


def _candidate_seed(seed: int, player_id: str) -> int:
    digest = hashlib.sha256(f"{seed}:{player_id}".encode()).hexdigest()
    return int(digest[:16], 16)


def _bounded_gaussian_count(rng: random.Random, count: int, probability: float) -> int:
    if count <= 0 or probability <= 0:
        return 0
    if probability >= 1:
        return count
    mean = count * probability
    standard_deviation = math.sqrt(count * probability * (1.0 - probability))
    return max(0, min(count, int(round(rng.gauss(mean, standard_deviation)))))


def simulate_candidate_win_score(
    projection: PlayerProjection,
    field_size: int,
    *,
    simulations: int = 10_000,
    seed: int = 2026,
    field_daily_survival: float = 0.58,
) -> float:
    if simulations <= 0:
        raise ValueError("simulations must be positive")
    if field_size <= 0:
        raise ValueError("field_size must be positive")
    rng = random.Random(_candidate_seed(seed, projection.player_id))
    rivals = max(field_size - 1, 0)
    total_utility = 0.0
    future_multiplier = 1.0 - 0.55 * projection.future_value
    for _ in range(simulations):
        if rng.random() > projection.probability_at_least_one:
            continue
        same_pick = _bounded_gaussian_count(
            rng,
            rivals,
            projection.estimated_popularity,
        )
        other_survivors = _bounded_gaussian_count(
            rng,
            rivals - same_pick,
            field_daily_survival,
        )
        competitors = 1 + same_pick + other_survivors
        total_utility += future_multiplier / competitors
    return round((total_utility / simulations) * field_size, 8)


def _future_value(profile: PlayerProfile, remaining_matches: float) -> float:
    alpha, beta = posterior_shots_on_target_rate(profile)
    quality = min((alpha / beta) / 1.15, 1.0)
    schedule = min(max(remaining_matches - 1, 0) / 5.0, 1.0)
    return round(quality * schedule, 4)


def _default_context(date: str, player: PlayerProfile, match: Match) -> ContextSnapshot:
    return ContextSnapshot(
        date=date,
        generated_at="",
        player_id=player.player_id,
        match_id=match.match_id,
        lineup_status=LineupStatus.UNCERTAIN,
        source_health="missing",
    )


def rank_daily_players(
    *,
    date: str,
    as_of: str,
    matches: list[Match],
    profiles: list[PlayerProfile],
    contexts: dict[str, ContextSnapshot],
    state: SurvivorState,
    remaining_matches: dict[str, float],
    simulations: int = 10_000,
    seed: int = 2026,
    calibration: dict[str, Any] | None = None,
) -> DailyRanking:
    by_team: dict[str, Match] = {}
    for match in matches:
        by_team[match.home] = match
        by_team[match.away] = match
    used = set(state.used_player_ids)
    projections: list[PlayerProjection] = []
    for profile in profiles:
        match = by_team.get(profile.team)
        if match is None or profile.player_id in used:
            continue
        context = contexts.get(profile.player_id) or _default_context(date, profile, match)
        if LineupStatus(context.lineup_status) == LineupStatus.UNAVAILABLE:
            continue
        projection = project_player(
            profile,
            match,
            context,
            future_value=_future_value(profile, remaining_matches.get(profile.team, 1)),
            calibration=calibration,
        )
        score = simulate_candidate_win_score(
            projection,
            state.current_field_size,
            simulations=simulations,
            seed=seed,
        )
        projections.append(replace(projection, win_score=score))
    projections.sort(
        key=lambda item: (
            item.win_score,
            item.probability_at_least_one,
            -item.future_value,
            item.player_id,
        ),
        reverse=True,
    )
    warnings = ()
    if not projections:
        warnings = ("no_eligible_players",)
    return DailyRanking(
        date=date,
        as_of=as_of,
        recommended_player_id=projections[0].player_id if projections else None,
        projections=tuple(projections),
        field_size=state.current_field_size,
        simulations=simulations,
        warnings=warnings,
    )
