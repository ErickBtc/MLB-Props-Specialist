from __future__ import annotations

import json
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any


DEFAULT_TIER_STAKES_U = {
    "PRIME PROP": 3.0,
    "STRONG PROP": 2.0,
    "LEAN PROP": 1.0,
    "WATCH": 0.0,
    "NO BET": 0.0,
}

DEFAULT_TIER_STAKES_MXN = {
    "PRIME PROP": 1000.0,
    "STRONG PROP": 500.0,
    "LEAN PROP": 300.0,
    "WATCH": 0.0,
    "NO BET": 0.0,
}


@dataclass(frozen=True)
class CapConfig:
    daily_u: float = 8.0
    pitcher_daily_u: float = 4.0
    batter_daily_u: float = 4.0
    pitcher_daily_mxn: float = 3000.0
    batter_daily_mxn: float = 900.0
    player_u: float = 3.0
    game_u: float = 4.0
    team_u: float = 4.0
    correlated_cluster_u: float = 3.0
    batter_beta_daily_pct: float = 0.25
    max_daily_bets: int = 4
    max_pitcher_bets: int = 2
    max_batter_bets: int = 2


@dataclass(frozen=True)
class FreshnessConfig:
    stale_max_minutes: int = 90
    coverage_drop_pct: float = 0.25


@dataclass(frozen=True)
class AppConfig:
    bankroll_unit_mxn: float = 100.0
    tier_stakes_u: dict[str, float] = field(default_factory=lambda: dict(DEFAULT_TIER_STAKES_U))
    tier_stakes_mxn: dict[str, float] = field(default_factory=lambda: dict(DEFAULT_TIER_STAKES_MXN))
    caps: CapConfig = field(default_factory=CapConfig)
    freshness: FreshnessConfig = field(default_factory=FreshnessConfig)


def _float(value: Any, default: float) -> float:
    try:
        return float(value)
    except (TypeError, ValueError):
        return default


def _int(value: Any, default: int) -> int:
    try:
        return int(value)
    except (TypeError, ValueError):
        return default


def load_config(path: str | Path | None = None) -> AppConfig:
    config_path = Path(path) if path is not None else Path("config.json")
    raw: dict[str, Any] = {}
    if config_path.exists():
        raw = json.loads(config_path.read_text(encoding="utf-8"))

    tier_stakes = dict(DEFAULT_TIER_STAKES_U)
    for tier, value in raw.get("tier_stakes_u", {}).items():
        tier_stakes[str(tier)] = _float(value, tier_stakes.get(str(tier), 0.0))

    tier_stakes_mxn = dict(DEFAULT_TIER_STAKES_MXN)
    for tier, value in raw.get("tier_stakes_mxn", {}).items():
        tier_stakes_mxn[str(tier)] = _float(value, tier_stakes_mxn.get(str(tier), 0.0))

    default_caps = CapConfig()
    cap_raw = raw.get("caps", {})
    caps = CapConfig(
        daily_u=_float(cap_raw.get("daily_u"), default_caps.daily_u),
        pitcher_daily_u=_float(cap_raw.get("pitcher_daily_u"), default_caps.pitcher_daily_u),
        batter_daily_u=_float(cap_raw.get("batter_daily_u"), default_caps.batter_daily_u),
        pitcher_daily_mxn=_float(cap_raw.get("pitcher_daily_mxn"), default_caps.pitcher_daily_mxn),
        batter_daily_mxn=_float(cap_raw.get("batter_daily_mxn"), default_caps.batter_daily_mxn),
        player_u=_float(cap_raw.get("player_u"), default_caps.player_u),
        game_u=_float(cap_raw.get("game_u"), default_caps.game_u),
        team_u=_float(cap_raw.get("team_u"), default_caps.team_u),
        correlated_cluster_u=_float(cap_raw.get("correlated_cluster_u"), default_caps.correlated_cluster_u),
        batter_beta_daily_pct=_float(cap_raw.get("batter_beta_daily_pct"), default_caps.batter_beta_daily_pct),
        max_daily_bets=_int(cap_raw.get("max_daily_bets"), default_caps.max_daily_bets),
        max_pitcher_bets=_int(cap_raw.get("max_pitcher_bets"), default_caps.max_pitcher_bets),
        max_batter_bets=_int(cap_raw.get("max_batter_bets"), default_caps.max_batter_bets),
    )

    default_freshness = FreshnessConfig()
    freshness_raw = raw.get("freshness", {})
    freshness = FreshnessConfig(
        stale_max_minutes=_int(freshness_raw.get("stale_max_minutes"), default_freshness.stale_max_minutes),
        coverage_drop_pct=_float(freshness_raw.get("coverage_drop_pct"), default_freshness.coverage_drop_pct),
    )

    return AppConfig(
        bankroll_unit_mxn=_float(raw.get("bankroll_unit_mxn"), 100.0),
        tier_stakes_u=tier_stakes,
        tier_stakes_mxn=tier_stakes_mxn,
        caps=caps,
        freshness=freshness,
    )
