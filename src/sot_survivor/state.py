from __future__ import annotations

from dataclasses import replace
from pathlib import Path

from sot_survivor.models import SurvivorState
from sot_survivor.storage import read_json, write_json


class PlayerAlreadyUsedError(ValueError):
    pass


class DateAlreadyPickedError(ValueError):
    pass


def load_state(path: Path, *, initial_field_size: int = 200) -> SurvivorState:
    payload = read_json(path)
    if not payload:
        return SurvivorState(
            initial_field_size=initial_field_size,
            current_field_size=initial_field_size,
        )
    return SurvivorState(
        initial_field_size=int(payload["initial_field_size"]),
        current_field_size=int(payload["current_field_size"]),
        used_player_ids=tuple(payload.get("used_player_ids", ())),
        picks=tuple(payload.get("picks", ())),
        field_history=tuple(payload.get("field_history", ())),
    )


def save_state(path: Path, state: SurvivorState) -> Path:
    return write_json(path, state.to_dict())


def record_pick(state: SurvivorState, *, date: str, player_id: str) -> SurvivorState:
    if player_id in state.used_player_ids:
        raise PlayerAlreadyUsedError(f"Player already used: {player_id}")
    if any(row.get("date") == date for row in state.picks):
        raise DateAlreadyPickedError(f"A pick is already recorded for {date}")
    pick = {
        "date": date,
        "player_id": player_id,
        "status": "PENDING",
        "counted_sot": None,
        "extra_time_sot": None,
        "provider": "",
        "result": "",
    }
    return replace(
        state,
        used_player_ids=(*state.used_player_ids, player_id),
        picks=(*state.picks, pick),
    )


def grade_pick(
    state: SurvivorState,
    *,
    date: str,
    regulation_sot: int,
    extra_time_sot: int = 0,
    provider: str,
) -> SurvivorState:
    if regulation_sot < 0 or extra_time_sot < 0:
        raise ValueError("shots on target cannot be negative")
    found = False
    picks = []
    for row in state.picks:
        updated = dict(row)
        if row.get("date") == date:
            found = True
            updated.update(
                {
                    "status": "GRADED",
                    "counted_sot": regulation_sot,
                    "extra_time_sot": extra_time_sot,
                    "provider": provider,
                    "result": "SURVIVED" if regulation_sot >= 1 else "ELIMINATED",
                }
            )
        picks.append(updated)
    if not found:
        raise ValueError(f"No recorded pick for {date}")
    return replace(state, picks=tuple(picks))


def update_field(
    state: SurvivorState,
    *,
    date: str,
    survival_pct: float,
) -> SurvivorState:
    if not 0 <= survival_pct <= 100:
        raise ValueError("survival_pct must be between 0 and 100")
    current = max(1, round(state.current_field_size * survival_pct / 100.0))
    history = {
        "date": date,
        "survival_pct": float(survival_pct),
        "field_size_before": state.current_field_size,
        "field_size_after": current,
    }
    return replace(
        state,
        current_field_size=current,
        field_history=(*state.field_history, history),
    )

