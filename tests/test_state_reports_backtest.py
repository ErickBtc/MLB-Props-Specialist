from __future__ import annotations

import csv
import json
from pathlib import Path

import pytest

from sot_survivor.backtest import (
    apply_walk_forward_calibration,
    build_live_rows,
    build_walk_forward_rows,
    calibrate_probability,
    evaluate_backtest,
    evaluate_backtest_by_position,
    fit_logit_calibration,
)
from sot_survivor.context import build_context_template, load_contexts
from sot_survivor.models import DailyRanking, PlayerProfile, PlayerProjection
from sot_survivor.profiles import merge_squads_and_profiles
from sot_survivor.reports import write_daily_ranking
from sot_survivor.state import (
    PlayerAlreadyUsedError,
    grade_pick,
    load_state,
    record_pick,
    update_field,
)


def fbref_profile() -> PlayerProfile:
    return PlayerProfile(
        player_id="eng-bukayo-saka",
        name="Bukayo Saka",
        team="England",
        position="FW,MF",
        club="Arsenal",
        nineties=40.0,
        shots=120.0,
        shots_on_target=45.0,
        seasons=("2024-2025", "2025-2026"),
        source_health="ok",
    )


def test_merge_squads_uses_official_identity_and_prior_for_missing_players() -> None:
    squads = [
        {
            "player_id": "eng-bukayo-saka",
            "team": "England",
            "team_code": "ENG",
            "position": "FW",
            "name": "Bukayo SAKA",
            "club": "Arsenal",
            "aliases": ["SAKA Bukayo", "Bukayo Saka"],
        },
        {
            "player_id": "eng-unknown-forward",
            "team": "England",
            "team_code": "ENG",
            "position": "FW",
            "name": "Unknown FORWARD",
            "club": "Other",
            "aliases": ["FORWARD Unknown"],
        },
    ]

    merged = merge_squads_and_profiles(
        squads,
        [fbref_profile()],
        team_code_map={"ENG": "England"},
    )

    assert merged[0].player_id == "eng-bukayo-saka"
    assert merged[0].shots_on_target == 45.0
    assert merged[1].shots_on_target == 0.0
    assert merged[1].source_health == "missing"


def test_context_template_round_trip(tmp_path: Path) -> None:
    payload = build_context_template(
        "2026-06-11",
        match_ids={1},
        profiles=[fbref_profile()],
    )
    path = tmp_path / "context.json"
    path.write_text(json.dumps(payload), encoding="utf-8")

    contexts = load_contexts(path)

    assert contexts["eng-bukayo-saka"].lineup_status == "uncertain"
    assert contexts["eng-bukayo-saka"].injury_factor == 1.0
    assert contexts["eng-bukayo-saka"].penalty_taker is False
    assert contexts["eng-bukayo-saka"].set_piece_taker is False
    assert contexts["eng-bukayo-saka"].source_health == "missing"


def test_state_prevents_player_reuse_and_updates_field(tmp_path: Path) -> None:
    path = tmp_path / "state.json"
    state = load_state(path, initial_field_size=200)
    state = record_pick(state, date="2026-06-11", player_id="eng-bukayo-saka")

    with pytest.raises(PlayerAlreadyUsedError):
        record_pick(state, date="2026-06-12", player_id="eng-bukayo-saka")

    updated = update_field(state, date="2026-06-11", survival_pct=62.5)
    assert updated.current_field_size == 125
    assert updated.field_history[-1]["survival_pct"] == 62.5


def test_grade_counts_only_supplied_regulation_sot() -> None:
    state = record_pick(
        load_state(Path("/nonexistent/state.json"), initial_field_size=200),
        date="2026-06-11",
        player_id="eng-bukayo-saka",
    )
    graded = grade_pick(
        state,
        date="2026-06-11",
        regulation_sot=1,
        extra_time_sot=2,
        provider="fifa_match_centre",
    )

    assert graded.picks[0]["result"] == "SURVIVED"
    assert graded.picks[0]["counted_sot"] == 1
    assert graded.picks[0]["extra_time_sot"] == 2


def test_report_writes_json_csv_and_markdown(tmp_path: Path) -> None:
    projection = PlayerProjection(
        player_id="eng-bukayo-saka",
        player_name="Bukayo Saka",
        team="England",
        opponent="Croatia",
        match_id=1,
        kickoff_utc="2026-06-11T19:00:00Z",
        lineup_status="probable",
        expected_minutes=72.0,
        posterior_sot_per90=1.1,
        probability_at_least_one=0.61,
        estimated_popularity=0.24,
        future_value=0.5,
        win_score=0.42,
        source_health="ok",
        alerts=(),
        rationale="Strong volume.",
    )
    ranking = DailyRanking(
        date="2026-06-11",
        as_of="2026-06-11T08:00:00-06:00",
        recommended_player_id=projection.player_id,
        projections=(projection,),
        field_size=200,
        simulations=10_000,
    )

    paths = write_daily_ranking(tmp_path, ranking)

    assert json.loads(paths["json"].read_text())["recommended_player_id"] == projection.player_id
    with paths["csv"].open(newline="", encoding="utf-8") as handle:
        assert next(csv.DictReader(handle))["player_name"] == "Bukayo Saka"
    assert "**Pick recomendado:** Bukayo Saka" in paths["markdown"].read_text()


def test_walk_forward_features_do_not_include_current_or_future_match() -> None:
    records = [
        {"date": "2022-11-20", "player_id": "p1", "position": "FW", "minutes": 90, "sot": 1},
        {"date": "2022-11-24", "player_id": "p1", "position": "FW", "minutes": 90, "sot": 2},
    ]

    rows = build_walk_forward_rows(records)

    assert rows[0]["prior_nineties"] == 0.0
    assert rows[0]["prior_sot"] == 0.0
    assert rows[1]["prior_nineties"] == 1.0
    assert rows[1]["prior_sot"] == 1.0
    metrics = evaluate_backtest(rows)
    assert 0 <= metrics["brier"] <= 1
    assert metrics["observations"] == 2


def test_logit_calibration_reduces_systematic_overconfidence() -> None:
    rows = [
        {"probability": 0.8, "outcome": 1},
        {"probability": 0.8, "outcome": 0},
        {"probability": 0.8, "outcome": 0},
        {"probability": 0.8, "outcome": 0},
        {"probability": 0.2, "outcome": 1},
        {"probability": 0.2, "outcome": 0},
        {"probability": 0.2, "outcome": 0},
        {"probability": 0.2, "outcome": 0},
    ] * 20

    calibration = fit_logit_calibration(rows)
    calibrated_high = calibrate_probability(0.8, calibration)

    assert calibrated_high < 0.8
    assert 0 < calibration["slope"] < 1


def test_evaluate_backtest_by_position_segments_metrics() -> None:
    rows = [
        {"position": "FW", "probability": 0.7, "outcome": 1},
        {"position": "FW", "probability": 0.7, "outcome": 0},
        {"position": "DF", "probability": 0.1, "outcome": 0},
        {"position": "GK,DF", "probability": 0.05, "outcome": 0},
    ]

    metrics = evaluate_backtest_by_position(rows)

    assert set(metrics) == {"FW", "DF", "GK"}
    assert metrics["FW"]["observations"] == 2
    assert metrics["DF"]["observations"] == 1
    assert metrics["GK"]["observations"] == 1


def test_build_live_rows_uses_raw_probability_from_graded_picks() -> None:
    picks = [
        {"date": "2026-06-11", "player_id": "p1", "status": "GRADED", "result": "SURVIVED"},
        {"date": "2026-06-12", "player_id": "p2", "status": "PENDING", "result": ""},
    ]
    daily_rankings = {
        "2026-06-11": {
            "projections": [
                {
                    "player_id": "p1",
                    "probability_at_least_one": 0.8,
                    "raw_probability_at_least_one": 0.65,
                },
            ]
        }
    }

    rows = build_live_rows(picks, daily_rankings, positions={"p1": "FW"})

    assert rows == [
        {
            "date": "2026-06-11",
            "player_id": "p1",
            "position": "FW",
            "probability": 0.65,
            "outcome": 1,
        },
    ]


def test_walk_forward_calibration_uses_only_prior_dates() -> None:
    rows = [
        {"date": "2022-01-01", "probability": 0.8, "outcome": 0},
        {"date": "2022-01-02", "probability": 0.8, "outcome": 0},
        {"date": "2022-01-03", "probability": 0.8, "outcome": 1},
    ]

    calibrated = apply_walk_forward_calibration(rows, min_train=2)

    assert calibrated[0]["calibrated_probability"] == 0.8
    assert calibrated[1]["calibrated_probability"] == 0.8
    assert calibrated[2]["calibrated_probability"] < 0.8
