from __future__ import annotations

from dataclasses import dataclass

PRIME_DISABLED = True


@dataclass(frozen=True)
class Coverage:
    has_book_line: bool
    has_pitcher_confirmed: bool
    has_stat_context: bool
    has_odds: bool
    has_player_context: bool = True
    has_opponent_starter_context: bool = True


@dataclass(frozen=True)
class ScoreInput:
    projection_edge_pts: float
    pitcher_skill_pts: float
    matchup_pts: float
    role_pts: float
    recent_form_pts: float
    price_pts: float
    movement_pts: float
    environment_pts: float
    news_pts: float
    timing_pts: float
    ev_pct: float
    prop_type: str
    player: str


@dataclass(frozen=True)
class ScoreResult:
    quant_score: float
    market_external_score: float
    total_score: float
    tier: str
    stake_u: float
    status: str
    reason: str
    prop_type: str
    player: str


def _coverage_block_reason(coverage: Coverage) -> str:
    missing: list[str] = []
    if not coverage.has_book_line:
        missing.append("missing book line")
    if not coverage.has_player_context:
        missing.append("missing player context")
    if not coverage.has_pitcher_confirmed:
        missing.append("missing confirmed pitcher")
    if not coverage.has_opponent_starter_context:
        missing.append("missing opponent starter context")
    if not coverage.has_stat_context:
        missing.append("missing stat context")
    if not coverage.has_odds:
        missing.append("missing current odds")
    return ", ".join(missing)


def classify_tier(ev_pct: float, quant_score: float, market_external_score: float, prop_type: str, player: str) -> ScoreResult:
    total_score = quant_score + market_external_score
    if ev_pct >= 8 and total_score >= 78 and quant_score >= 64:
        if PRIME_DISABLED:
            return ScoreResult(
                quant_score,
                market_external_score,
                total_score,
                "STRONG PROP",
                2.0,
                "BET",
                "Tier thresholds passed; prime_disabled",
                prop_type,
                player,
            )
        return ScoreResult(quant_score, market_external_score, total_score, "PRIME PROP", 3.0, "BET", "Tier thresholds passed", prop_type, player)
    if ev_pct >= 6 and total_score >= 72 and quant_score >= 58:
        return ScoreResult(quant_score, market_external_score, total_score, "STRONG PROP", 2.0, "BET", "Tier thresholds passed", prop_type, player)
    if ev_pct >= 4 and total_score >= 60 and quant_score >= 52:
        return ScoreResult(quant_score, market_external_score, total_score, "LEAN PROP", 1.0, "BET", "Tier thresholds passed", prop_type, player)
    if ev_pct >= 4 and total_score >= 60 and quant_score < 52:
        return ScoreResult(quant_score, market_external_score, total_score, "NO BET", 0.0, "NO BET", "Quant Score below tier floor", prop_type, player)
    if ev_pct >= 3:
        return ScoreResult(quant_score, market_external_score, total_score, "WATCH", 0.0, "WATCH", "Good thesis below bet threshold", prop_type, player)
    return ScoreResult(quant_score, market_external_score, total_score, "NO BET", 0.0, "NO BET", "EV below minimum", prop_type, player)


def score_prop(score_input: ScoreInput, coverage: Coverage) -> ScoreResult:
    block_reason = _coverage_block_reason(coverage)
    quant_score = (
        score_input.projection_edge_pts
        + score_input.pitcher_skill_pts
        + score_input.matchup_pts
        + score_input.role_pts
        + score_input.recent_form_pts
    )
    market_external_score = (
        score_input.price_pts
        + score_input.movement_pts
        + score_input.environment_pts
        + score_input.news_pts
        + score_input.timing_pts
    )
    if block_reason:
        return ScoreResult(
            quant_score=quant_score,
            market_external_score=market_external_score,
            total_score=quant_score + market_external_score,
            tier="NO BET",
            stake_u=0.0,
            status="NO BET",
            reason=block_reason,
            prop_type=score_input.prop_type,
            player=score_input.player,
        )
    return classify_tier(score_input.ev_pct, quant_score, market_external_score, score_input.prop_type, score_input.player)


def apply_daily_caps(results: list[ScoreResult], daily_cap_u: float, player_cap_u: float) -> list[ScoreResult]:
    ordered = sorted(results, key=lambda item: (item.stake_u, item.total_score), reverse=True)
    used_daily = 0.0
    used_by_player: dict[str, float] = {}
    capped: list[ScoreResult] = []
    for item in ordered:
        player_used = used_by_player.get(item.player, 0.0)
        if item.stake_u == 0.0:
            capped.append(item)
            continue
        if used_daily + item.stake_u > daily_cap_u or player_used + item.stake_u > player_cap_u:
            capped.append(
                ScoreResult(
                    item.quant_score,
                    item.market_external_score,
                    item.total_score,
                    "WATCH",
                    0.0,
                    "WATCH",
                    "Stake cap reached",
                    item.prop_type,
                    item.player,
                )
            )
            continue
        used_daily += item.stake_u
        used_by_player[item.player] = player_used + item.stake_u
        capped.append(item)
    return capped
