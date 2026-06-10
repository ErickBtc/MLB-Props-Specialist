from __future__ import annotations

from dataclasses import asdict, dataclass, field
from enum import StrEnum
from typing import Any


class LineupStatus(StrEnum):
    CONFIRMED_STARTER = "confirmed_starter"
    PROBABLE = "probable"
    UNCERTAIN = "uncertain"
    BENCH = "bench"
    UNAVAILABLE = "unavailable"


class Serializable:
    def to_dict(self) -> dict[str, Any]:
        return _json_value(asdict(self))


def _json_value(value: Any) -> Any:
    if isinstance(value, dict):
        return {key: _json_value(item) for key, item in value.items()}
    if isinstance(value, (list, tuple)):
        return [_json_value(item) for item in value]
    if isinstance(value, StrEnum):
        return value.value
    return value


@dataclass(frozen=True)
class SourceRecord(Serializable):
    source: str
    url: str
    fetched_at: str
    status: str
    raw_path: str
    notes: str
    payload_hash: str = ""


@dataclass(frozen=True)
class Match(Serializable):
    match_id: int
    date: str
    home: str
    away: str
    venue: str
    kickoff_utc: str
    stage: str


@dataclass(frozen=True)
class PlayerProfile(Serializable):
    player_id: str
    name: str
    team: str
    position: str
    club: str
    nineties: float
    shots: float
    shots_on_target: float
    seasons: tuple[str, ...]
    source_health: str
    penalties: bool = False
    set_pieces: bool = False
    international_nineties: float = 0.0
    international_shots_on_target: float = 0.0


@dataclass(frozen=True)
class ContextSnapshot(Serializable):
    date: str
    generated_at: str
    player_id: str
    match_id: int
    lineup_status: str = LineupStatus.UNCERTAIN
    attack_factor: float = 1.0
    opponent_defense_factor: float = 1.0
    role_factor: float = 1.0
    injury_factor: float = 1.0
    penalty_taker: bool = False
    set_piece_taker: bool = False
    rest_factor: float = 1.0
    venue_factor: float = 1.0
    tactical_factor: float = 1.0
    news: str = ""
    sources: tuple[str, ...] = ()
    source_health: str = "missing"


@dataclass(frozen=True)
class PlayerProjection(Serializable):
    player_id: str
    player_name: str
    team: str
    opponent: str
    match_id: int
    kickoff_utc: str
    lineup_status: str
    expected_minutes: float
    posterior_sot_per90: float
    probability_at_least_one: float
    estimated_popularity: float
    future_value: float
    win_score: float
    source_health: str
    alerts: tuple[str, ...]
    rationale: str
    raw_probability_at_least_one: float = 0.0


@dataclass(frozen=True)
class SurvivorState(Serializable):
    initial_field_size: int
    current_field_size: int
    used_player_ids: tuple[str, ...] = ()
    picks: tuple[dict[str, Any], ...] = ()
    field_history: tuple[dict[str, Any], ...] = ()


@dataclass(frozen=True)
class DailyRanking(Serializable):
    date: str
    as_of: str
    recommended_player_id: str | None
    projections: tuple[PlayerProjection, ...]
    field_size: int
    simulations: int
    warnings: tuple[str, ...] = field(default_factory=tuple)
