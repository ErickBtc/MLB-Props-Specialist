from __future__ import annotations

from dataclasses import replace

import pytest

from sot_survivor.models import (
    ContextSnapshot,
    LineupStatus,
    Match,
    PlayerProfile,
    SurvivorState,
)
from sot_survivor.optimizer import (
    _recommendation_is_popularity_sensitive,
    observed_field_daily_survival,
    rank_daily_players,
    simulate_candidate_win_score,
)
from sot_survivor.projection import project_player


def player(
    player_id: str,
    name: str,
    team: str,
    *,
    sot: float,
    nineties: float = 20.0,
    position: str = "FW",
) -> PlayerProfile:
    return PlayerProfile(
        player_id=player_id,
        name=name,
        team=team,
        position=position,
        club="Club",
        nineties=nineties,
        shots=sot * 2,
        shots_on_target=sot,
        seasons=("2025-2026",),
        source_health="ok",
    )


MATCH = Match(
    match_id=1,
    date="2026-06-11",
    home="Norway",
    away="Iraq",
    venue="metlife",
    kickoff_utc="2026-06-11T19:00:00Z",
    stage="groups",
)


def context(player_id: str, **changes: object) -> ContextSnapshot:
    values = {
        "date": "2026-06-11",
        "generated_at": "2026-06-11T12:00:00Z",
        "player_id": player_id,
        "match_id": 1,
        "lineup_status": LineupStatus.PROBABLE,
        "source_health": "ok",
    }
    values.update(changes)
    return ContextSnapshot(**values)


def test_projection_applies_role_and_opponent_adjustments() -> None:
    profile = player("nor-haaland", "Erling Haaland", "Norway", sot=30)
    baseline = project_player(profile, MATCH, context(profile.player_id), future_value=0.4)
    boosted = project_player(
        profile,
        MATCH,
        context(profile.player_id, role_factor=1.12, opponent_defense_factor=1.10),
        future_value=0.4,
    )

    assert boosted.probability_at_least_one > baseline.probability_at_least_one
    assert boosted.posterior_sot_per90 > baseline.posterior_sot_per90


def test_projection_applies_injury_penalty_and_set_piece_context() -> None:
    profile = player("nor-haaland", "Erling Haaland", "Norway", sot=30)
    baseline = project_player(profile, MATCH, context(profile.player_id), future_value=0.4)
    injured = project_player(
        profile,
        MATCH,
        context(profile.player_id, injury_factor=0.75),
        future_value=0.4,
    )
    primary_taker = project_player(
        profile,
        MATCH,
        context(
            profile.player_id,
            penalty_taker=True,
            set_piece_taker=True,
        ),
        future_value=0.4,
    )

    assert injured.probability_at_least_one < baseline.probability_at_least_one
    assert primary_taker.probability_at_least_one > baseline.probability_at_least_one


def test_projection_marks_missing_context_and_caps_confidence() -> None:
    profile = player("irq-forward", "Iraq Forward", "Iraq", sot=8, nineties=4)
    projection = project_player(
        profile,
        MATCH,
        context(profile.player_id, source_health="missing"),
        future_value=0.1,
    )

    assert projection.source_health == "partial"
    assert "context_missing" in projection.alerts
    assert projection.probability_at_least_one < 0.60


def test_projection_applies_saved_probability_calibration() -> None:
    profile = player("nor-haaland", "Erling Haaland", "Norway", sot=30)
    baseline = project_player(profile, MATCH, context(profile.player_id), future_value=0.4)
    calibrated = project_player(
        profile,
        MATCH,
        context(profile.player_id),
        future_value=0.4,
        calibration={"intercept": -0.5, "slope": 1.0, "observations": 1000},
    )

    assert calibrated.probability_at_least_one < baseline.probability_at_least_one


def test_daily_ranking_excludes_used_and_unavailable_players() -> None:
    available = player("nor-haaland", "Erling Haaland", "Norway", sot=30)
    used = player("nor-sorloth", "Alexander Sorloth", "Norway", sot=22)
    unavailable = player("irq-forward", "Iraq Forward", "Iraq", sot=14)
    contexts = {
        available.player_id: context(available.player_id),
        used.player_id: context(used.player_id),
        unavailable.player_id: context(
            unavailable.player_id,
            lineup_status=LineupStatus.UNAVAILABLE,
        ),
    }
    state = SurvivorState(
        initial_field_size=200,
        current_field_size=160,
        used_player_ids=(used.player_id,),
    )

    ranking = rank_daily_players(
        date="2026-06-11",
        as_of="2026-06-11T08:00:00-06:00",
        matches=[MATCH],
        profiles=[available, used, unavailable],
        contexts=contexts,
        state=state,
        remaining_matches={"Norway": 5, "Iraq": 2},
        simulations=500,
        seed=7,
    )

    assert [row.player_id for row in ranking.projections] == [available.player_id]
    assert ranking.recommended_player_id == available.player_id


def test_future_value_can_preserve_star_for_later() -> None:
    star = player("nor-star", "Star", "Norway", sot=34)
    alternative = player("nor-alt", "Alternative", "Norway", sot=27)
    star_projection = project_player(star, MATCH, context(star.player_id), future_value=0.95)
    alt_projection = project_player(
        alternative,
        MATCH,
        context(alternative.player_id),
        future_value=0.10,
    )

    star_score = simulate_candidate_win_score(
        replace(star_projection, estimated_popularity=0.45),
        field_size=200,
        simulations=2_000,
        seed=11,
    )
    alt_score = simulate_candidate_win_score(
        replace(alt_projection, estimated_popularity=0.18),
        field_size=200,
        simulations=2_000,
        seed=11,
    )

    assert star_projection.probability_at_least_one > alt_projection.probability_at_least_one
    assert alt_score > star_score


def test_simulation_is_deterministic_for_same_seed() -> None:
    profile = player("nor-haaland", "Erling Haaland", "Norway", sot=30)
    projection = project_player(profile, MATCH, context(profile.player_id), future_value=0.4)

    first = simulate_candidate_win_score(projection, 200, simulations=1_000, seed=99)
    second = simulate_candidate_win_score(projection, 200, simulations=1_000, seed=99)

    assert first == second


def test_projection_exposes_raw_probability_before_calibration() -> None:
    profile = player("nor-haaland", "Erling Haaland", "Norway", sot=30)
    calibrated = project_player(
        profile,
        MATCH,
        context(profile.player_id),
        future_value=0.4,
        calibration={"intercept": -0.5, "slope": 1.0, "observations": 1000},
    )

    assert calibrated.raw_probability_at_least_one > calibrated.probability_at_least_one


def test_observed_field_daily_survival_uses_history_average() -> None:
    no_history = SurvivorState(initial_field_size=200, current_field_size=200)
    assert observed_field_daily_survival(no_history) == 0.58

    with_history = SurvivorState(
        initial_field_size=200,
        current_field_size=160,
        field_history=(
            {"date": "2026-06-11", "survival_pct": 80.0},
            {"date": "2026-06-12", "survival_pct": 90.0},
        ),
    )
    assert observed_field_daily_survival(with_history) == pytest.approx(0.85)


def test_field_daily_survival_history_changes_win_score() -> None:
    profile = player("nor-haaland", "Erling Haaland", "Norway", sot=30)
    projection = project_player(profile, MATCH, context(profile.player_id), future_value=0.4)

    low_survival = simulate_candidate_win_score(
        projection, 200, simulations=2_000, seed=5, field_daily_survival=0.40
    )
    high_survival = simulate_candidate_win_score(
        projection, 200, simulations=2_000, seed=5, field_daily_survival=0.90
    )

    assert high_survival < low_survival


def test_recommendation_flags_popularity_sensitivity() -> None:
    base = project_player(
        player("nor-a", "Player A", "Norway", sot=30),
        MATCH,
        context("nor-a"),
        future_value=0.0,
    )
    other = project_player(
        player("irq-b", "Player B", "Iraq", sot=12),
        MATCH,
        context("irq-b"),
        future_value=0.0,
    )

    candidate_a = replace(
        base, probability_at_least_one=0.95, estimated_popularity=0.60, win_score=1.13709631
    )
    candidate_b = replace(
        other, probability_at_least_one=0.80, estimated_popularity=0.15, win_score=1.23593862
    )

    sensitive = _recommendation_is_popularity_sensitive(
        [candidate_b, candidate_a],
        field_size=200,
        simulations=4_000,
        seed=42,
        field_daily_survival=0.58,
    )

    assert sensitive is True


def test_recommendation_not_flagged_with_single_candidate() -> None:
    profile = player("nor-haaland", "Erling Haaland", "Norway", sot=30)
    projection = project_player(profile, MATCH, context(profile.player_id), future_value=0.4)
    projection = replace(projection, win_score=0.5)

    sensitive = _recommendation_is_popularity_sensitive(
        [projection],
        field_size=200,
        simulations=2_000,
        seed=42,
        field_daily_survival=0.58,
    )

    assert sensitive is False
