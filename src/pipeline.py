from __future__ import annotations

from dataclasses import replace
from typing import Any
import unicodedata

from src.models import PropCandidate
from src.odds import american_to_implied_prob, expected_value_pct, fair_american_odds, fair_decimal_odds
from src.scoring import Coverage, ScoreInput, score_prop


PITCHER_PROP_TYPES = {
    "pitcher_strikeouts",
    "pitcher_hits_allowed",
    "pitcher_walks",
    "pitcher_outs",
    "pitcher_earned_runs",
}


def _normalize_name(value: str) -> str:
    normalized = unicodedata.normalize("NFKD", value)
    return "".join(char for char in normalized if not unicodedata.combining(char)).lower().strip()


def _parse_innings(value: Any) -> float:
    if value in (None, ""):
        return 0.0
    whole, _, fraction = str(value).partition(".")
    innings = float(int(whole))
    if fraction == "1":
        innings += 1.0 / 3.0
    elif fraction == "2":
        innings += 2.0 / 3.0
    return innings


def _float_stat(stats: dict[str, Any], key: str, default: float = 0.0) -> float:
    value = stats.get(key, default)
    try:
        return float(value)
    except (TypeError, ValueError):
        return default


def _pitcher_index(schedule: list[dict[str, Any]]) -> dict[tuple[str, str], int]:
    index: dict[tuple[str, str], int] = {}
    for game in schedule:
        game_id = str(game.get("game", ""))
        for side in ("away", "home"):
            name = game.get(f"{side}_pitcher")
            pitcher_id = game.get(f"{side}_pitcher_id")
            if name and pitcher_id:
                index[(game_id, _normalize_name(str(name)))] = int(pitcher_id)
    return index


def _paired_pitcher_props(props: list[dict[str, Any]]) -> list[dict[str, dict[str, Any]]]:
    paired: dict[tuple[str, str, str, float], dict[str, dict[str, Any]]] = {}
    for prop in props:
        prop_type = prop.get("prop_type")
        if prop_type not in PITCHER_PROP_TYPES:
            continue
        key = (str(prop.get("game")), str(prop.get("player")), str(prop_type), float(prop.get("line", 0.0)))
        side = str(prop.get("side", "")).lower()
        if side in {"over", "under"}:
            paired.setdefault(key, {})[side] = prop
    return [pair for pair in paired.values() if "over" in pair and "under" in pair]


def _project_pitcher_prop(prop_type: str, line: float, stats: dict[str, Any]) -> float | None:
    games_started = max(_float_stat(stats, "gamesStarted", _float_stat(stats, "gamesPlayed", 0.0)), 1.0)
    innings = _parse_innings(stats.get("inningsPitched"))
    if innings <= 0:
        return None
    projected_ip = min(max(innings / games_started, 3.5), 7.0)
    if prop_type == "pitcher_outs":
        return projected_ip * 3.0
    if prop_type == "pitcher_strikeouts":
        return _float_stat(stats, "strikeoutsPer9Inn") * projected_ip / 9.0
    if prop_type == "pitcher_hits_allowed":
        return _float_stat(stats, "hitsPer9Inn") * projected_ip / 9.0
    if prop_type == "pitcher_walks":
        return _float_stat(stats, "walksPer9Inn") * projected_ip / 9.0
    if prop_type == "pitcher_earned_runs":
        return _float_stat(stats, "runsScoredPer9") * projected_ip / 9.0
    return None


def _no_vig_probabilities(over_odds: int, under_odds: int) -> dict[str, float]:
    over_prob = american_to_implied_prob(over_odds)
    under_prob = american_to_implied_prob(under_odds)
    total = over_prob + under_prob
    return {"over": over_prob / total, "under": under_prob / total}


def _edge_for_side(projected: float, line: float, side: str) -> float:
    if side == "over":
        return projected - line
    return line - projected


def _model_probability(fair_market_prob: float, signed_edge: float, line: float, games_started: float) -> float:
    scale = max(0.75, line * 0.25)
    sample_weight = min(max(games_started / 8.0, 0.45), 1.0)
    adjustment = min(max((signed_edge / scale) * 0.12 * sample_weight, -0.16), 0.16)
    return min(max(fair_market_prob + adjustment, 0.08), 0.92)


def _projection_edge_pts(signed_edge: float, line: float) -> float:
    ratio = signed_edge / max(0.75, line * 0.25)
    return min(max(18.0 + ratio * 10.0, 0.0), 36.0)


def _skill_pts(prop_type: str, side: str, stats: dict[str, Any]) -> float:
    if prop_type == "pitcher_strikeouts":
        signal = _float_stat(stats, "strikeoutsPer9Inn") - 7.5
    elif prop_type == "pitcher_hits_allowed":
        signal = _float_stat(stats, "hitsPer9Inn") - 8.2
    elif prop_type == "pitcher_walks":
        signal = _float_stat(stats, "walksPer9Inn") - 3.0
    elif prop_type == "pitcher_earned_runs":
        signal = _float_stat(stats, "runsScoredPer9") - 4.2
    elif prop_type == "pitcher_outs":
        games_started = max(_float_stat(stats, "gamesStarted", _float_stat(stats, "gamesPlayed", 0.0)), 1.0)
        signal = ((_parse_innings(stats.get("inningsPitched")) / games_started) * 3.0 - 16.5) / 2.0
    else:
        signal = 0.0
    if side == "under" and prop_type != "pitcher_outs":
        signal *= -1.0
    if side == "under" and prop_type == "pitcher_outs":
        signal *= -1.0
    return min(max(10.0 + signal * 3.0, 2.0), 20.0)


def _role_pts(stats: dict[str, Any]) -> float:
    games_started = max(_float_stat(stats, "gamesStarted", _float_stat(stats, "gamesPlayed", 0.0)), 1.0)
    avg_outs = (_parse_innings(stats.get("inningsPitched")) / games_started) * 3.0
    return min(max(5.0 + (avg_outs - 15.0) * 0.8, 2.0), 10.0)


def _recent_form_pts(stats: dict[str, Any]) -> float:
    starts = _float_stat(stats, "gamesStarted", _float_stat(stats, "gamesPlayed", 0.0))
    return min(max(starts / 2.0, 2.0), 5.0)


def _price_pts(ev_pct: float) -> float:
    return min(max(ev_pct / 2.5, 0.0), 8.0)


def _stake_mxn_for_tier(tier: str, status: str) -> float:
    if status != "BET":
        return 0.0
    if tier == "PRIME PROP":
        return 1000.0
    if tier == "STRONG PROP":
        return 500.0
    if tier == "LEAN PROP":
        return 300.0
    return 0.0


def _candidate_from_prop(
    prop: dict[str, Any],
    model_prob: float,
    ev_pct: float,
    score,
    projection: float,
    fair_market_prob: float,
    source_coverage: str,
    bankroll_unit_mxn: float,
) -> PropCandidate:
    fair_decimal = fair_decimal_odds(model_prob)
    notes = (
        f"{score.reason}; projection={projection:.2f} vs line={float(prop['line']):.1f}; "
        f"no_vig_prob={fair_market_prob:.3f}"
    )
    return PropCandidate(
        date=str(prop["date"]),
        game=str(prop["game"]),
        player=str(prop["player"]),
        team=str(prop.get("team", "")),
        opponent=str(prop.get("opponent", "")),
        prop_type=str(prop["prop_type"]),
        side=str(prop["side"]),
        line=float(prop["line"]),
        odds_american=int(prop["odds_american"]),
        book=str(prop["book"]),
        model_prob=round(model_prob, 4),
        fair_odds_decimal=round(fair_decimal, 4),
        fair_odds_american=fair_american_odds(model_prob),
        ev_pct=round(ev_pct, 2),
        quant_score=round(score.quant_score, 1),
        market_external_score=round(score.market_external_score, 1),
        total_score=round(score.total_score, 1),
        tier=score.tier,
        stake_u=score.stake_u,
        stake_mxn=_stake_mxn_for_tier(score.tier, score.status),
        status=score.status,
        source_coverage=source_coverage,
        notes=notes,
    )


def _apply_candidate_caps(candidates: list[PropCandidate], daily_cap_u: float, player_cap_u: float) -> list[PropCandidate]:
    ordered = sorted(candidates, key=lambda item: (item.status == "BET", item.stake_u, item.total_score), reverse=True)
    used_daily = 0.0
    used_by_player: dict[str, float] = {}
    capped: list[PropCandidate] = []
    for candidate in ordered:
        if candidate.status != "BET" or candidate.stake_u <= 0:
            capped.append(candidate)
            continue
        player_used = used_by_player.get(candidate.player, 0.0)
        if used_daily + candidate.stake_u > daily_cap_u or player_used + candidate.stake_u > player_cap_u:
            capped.append(replace(candidate, status="WATCH", tier="WATCH", stake_u=0.0, stake_mxn=0.0, notes=f"{candidate.notes}; Stake cap reached"))
            continue
        used_daily += candidate.stake_u
        used_by_player[candidate.player] = player_used + candidate.stake_u
        capped.append(candidate)
    return capped


def build_prop_candidates(
    props: list[dict[str, Any]],
    schedule: list[dict[str, Any]],
    pitcher_stats: dict[int, dict[str, Any]],
    bankroll_unit_mxn: float = 100.0,
    daily_cap_u: float = 8.0,
    player_cap_u: float = 3.0,
) -> list[PropCandidate]:
    pitcher_ids = _pitcher_index(schedule)
    candidates: list[PropCandidate] = []
    for pair in _paired_pitcher_props(props):
        fair_probs = _no_vig_probabilities(int(pair["over"]["odds_american"]), int(pair["under"]["odds_american"]))
        for side, prop in pair.items():
            pitcher_id = pitcher_ids.get((str(prop["game"]), _normalize_name(str(prop["player"]))))
            stats = pitcher_stats.get(pitcher_id, {}) if pitcher_id is not None else {}
            projection = _project_pitcher_prop(str(prop["prop_type"]), float(prop["line"]), stats) if stats else None
            coverage = Coverage(
                has_book_line=True,
                has_pitcher_confirmed=pitcher_id is not None,
                has_stat_context=projection is not None,
                has_odds=True,
            )
            if projection is None:
                model_prob = fair_probs[side]
                ev_pct = expected_value_pct(model_prob, int(prop["odds_american"]))
                score_input = ScoreInput(0, 0, 0, 0, 0, 0, 0, 0, 0, 0, ev_pct, str(prop["prop_type"]), str(prop["player"]))
                score = score_prop(score_input, coverage)
                candidates.append(_candidate_from_prop(prop, model_prob, ev_pct, score, float(prop["line"]), fair_probs[side], "bovada", bankroll_unit_mxn))
                continue
            games_started = _float_stat(stats, "gamesStarted", _float_stat(stats, "gamesPlayed", 0.0))
            signed_edge = _edge_for_side(projection, float(prop["line"]), side)
            model_prob = _model_probability(fair_probs[side], signed_edge, float(prop["line"]), games_started)
            ev_pct = expected_value_pct(model_prob, int(prop["odds_american"]))
            score_input = ScoreInput(
                projection_edge_pts=_projection_edge_pts(signed_edge, float(prop["line"])),
                pitcher_skill_pts=_skill_pts(str(prop["prop_type"]), side, stats),
                matchup_pts=10.0,
                role_pts=_role_pts(stats),
                recent_form_pts=_recent_form_pts(stats),
                price_pts=_price_pts(ev_pct),
                movement_pts=0.0,
                environment_pts=3.0,
                news_pts=2.0,
                timing_pts=2.0,
                ev_pct=ev_pct,
                prop_type=str(prop["prop_type"]),
                player=str(prop["player"]),
            )
            score = score_prop(score_input, coverage)
            candidates.append(_candidate_from_prop(prop, model_prob, ev_pct, score, projection, fair_probs[side], "bovada,mlb_stats", bankroll_unit_mxn))
    return _apply_candidate_caps(candidates, daily_cap_u, player_cap_u)
