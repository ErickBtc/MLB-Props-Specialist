from __future__ import annotations

import math
from collections import defaultdict
from typing import Any

from sot_survivor.models import PlayerProfile
from sot_survivor.probability import (
    POSITION_PRIORS,
    gamma_poisson_at_least_one,
    posterior_shots_on_target_rate,
)


def _logit(probability: float) -> float:
    probability = max(1e-6, min(1.0 - 1e-6, probability))
    return math.log(probability / (1.0 - probability))


def _sigmoid(value: float) -> float:
    if value >= 0:
        return 1.0 / (1.0 + math.exp(-value))
    exponential = math.exp(value)
    return exponential / (1.0 + exponential)


def fit_logit_calibration(
    rows: list[dict[str, Any]],
    *,
    iterations: int = 30,
    ridge: float = 1e-3,
) -> dict[str, float | int]:
    if not rows:
        return {"intercept": 0.0, "slope": 1.0, "observations": 0}
    intercept = 0.0
    slope = 1.0
    for _ in range(iterations):
        gradient_intercept = 0.0
        gradient_slope = 0.0
        h00 = ridge
        h01 = 0.0
        h11 = ridge
        for row in rows:
            x = _logit(float(row["probability"]))
            outcome = int(row["outcome"])
            fitted = _sigmoid(intercept + slope * x)
            residual = outcome - fitted
            weight = fitted * (1.0 - fitted)
            gradient_intercept += residual
            gradient_slope += residual * x
            h00 += weight
            h01 += weight * x
            h11 += weight * x * x
        determinant = h00 * h11 - h01 * h01
        if determinant <= 1e-12:
            break
        delta_intercept = (
            gradient_intercept * h11 - gradient_slope * h01
        ) / determinant
        delta_slope = (
            gradient_slope * h00 - gradient_intercept * h01
        ) / determinant
        intercept += delta_intercept
        slope += delta_slope
        if abs(delta_intercept) + abs(delta_slope) < 1e-8:
            break
    return {
        "intercept": round(max(-5.0, min(5.0, intercept)), 8),
        "slope": round(max(0.05, min(3.0, slope)), 8),
        "observations": len(rows),
    }


def calibrate_probability(
    probability: float,
    calibration: dict[str, Any] | None,
) -> float:
    if not calibration or int(calibration.get("observations", 0)) <= 0:
        return probability
    value = float(calibration.get("intercept", 0.0)) + float(
        calibration.get("slope", 1.0)
    ) * _logit(probability)
    return _sigmoid(value)


def apply_walk_forward_calibration(
    rows: list[dict[str, Any]],
    *,
    min_train: int = 250,
) -> list[dict[str, Any]]:
    calibrated: list[dict[str, Any]] = []
    prior: list[dict[str, Any]] = []
    by_date: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for row in rows:
        by_date[str(row["date"])].append(row)
    for date in sorted(by_date):
        calibration = (
            fit_logit_calibration(prior)
            if len(prior) >= min_train
            else {"intercept": 0.0, "slope": 1.0, "observations": 0}
        )
        current = by_date[date]
        for row in current:
            calibrated.append(
                {
                    **row,
                    "calibrated_probability": calibrate_probability(
                        float(row["probability"]),
                        calibration,
                    ),
                }
            )
        prior.extend(current)
    return calibrated


def build_walk_forward_rows(records: list[dict[str, Any]]) -> list[dict[str, Any]]:
    history: dict[str, dict[str, float]] = defaultdict(
        lambda: {"nineties": 0.0, "sot": 0.0}
    )
    rows = []
    for record in sorted(records, key=lambda row: (str(row["date"]), str(row["player_id"]))):
        player_id = str(record["player_id"])
        prior = history[player_id]
        minutes = float(record.get("minutes", 0.0))
        sot = float(record.get("sot", 0.0))
        profile = PlayerProfile(
            player_id=player_id,
            name=player_id,
            team="historical",
            position=str(record.get("position", "MF")),
            club="",
            nineties=prior["nineties"],
            shots=0.0,
            shots_on_target=prior["sot"],
            seasons=(),
            source_health="partial",
        )
        alpha, beta = posterior_shots_on_target_rate(profile)
        probability = gamma_poisson_at_least_one(
            alpha,
            beta,
            exposure=max(minutes, 0.0) / 90.0,
        )
        rows.append(
            {
                **record,
                "prior_nineties": prior["nineties"],
                "prior_sot": prior["sot"],
                "probability": probability,
                "outcome": int(sot >= 1),
            }
        )
        prior["nineties"] += max(minutes, 0.0) / 90.0
        prior["sot"] += sot
    return rows


def evaluate_backtest(rows: list[dict[str, Any]]) -> dict[str, float | int]:
    if not rows:
        return {"observations": 0, "brier": 0.0, "log_loss": 0.0}
    brier = 0.0
    log_loss = 0.0
    for row in rows:
        probability = max(
            1e-9,
            min(
                1.0 - 1e-9,
                float(row.get("calibrated_probability", row["probability"])),
            ),
        )
        outcome = int(row["outcome"])
        brier += (probability - outcome) ** 2
        log_loss -= outcome * math.log(probability) + (1 - outcome) * math.log(1 - probability)
    count = len(rows)
    return {
        "observations": count,
        "brier": round(brier / count, 6),
        "log_loss": round(log_loss / count, 6),
    }


def _position_bucket(position: str) -> str:
    primary = str(position).split(",", 1)[0].strip().upper()
    return primary if primary in POSITION_PRIORS else "MF"


def evaluate_backtest_by_position(
    rows: list[dict[str, Any]],
) -> dict[str, dict[str, float | int]]:
    grouped: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for row in rows:
        grouped[_position_bucket(row.get("position", "MF"))].append(row)
    return {position: evaluate_backtest(group) for position, group in grouped.items()}


def build_live_rows(
    picks: list[dict[str, Any]],
    daily_rankings: dict[str, dict[str, Any]],
    positions: dict[str, str] | None = None,
) -> list[dict[str, Any]]:
    positions = positions or {}
    rows: list[dict[str, Any]] = []
    for pick in picks:
        if pick.get("status") != "GRADED":
            continue
        date = str(pick.get("date"))
        player_id = str(pick.get("player_id"))
        ranking = daily_rankings.get(date) or {}
        projected = next(
            (
                row
                for row in ranking.get("projections", [])
                if row.get("player_id") == player_id
            ),
            None,
        )
        if projected is None:
            continue
        probability = projected.get(
            "raw_probability_at_least_one",
            projected.get("probability_at_least_one"),
        )
        if probability is None:
            continue
        rows.append(
            {
                "date": date,
                "player_id": player_id,
                "position": positions.get(player_id, "MF"),
                "probability": float(probability),
                "outcome": int(pick.get("result") == "SURVIVED"),
            }
        )
    return rows
