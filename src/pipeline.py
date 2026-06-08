from __future__ import annotations

from dataclasses import replace
import math
from typing import Any
import unicodedata

from src.config import DEFAULT_TIER_STAKES_MXN
from src.models import PropCandidate
from src.odds import american_to_implied_prob, expected_value_pct, fair_american_odds, fair_decimal_odds
from src.scoring import Coverage, ScoreInput, ScoreResult, score_prop


PITCHER_PROP_TYPES = {
    "pitcher_strikeouts",
    "pitcher_hits_allowed",
    "pitcher_walks",
    "pitcher_outs",
    "pitcher_earned_runs",
}

BATTER_PROP_TYPES = {
    "batter_hits",
    "batter_total_bases",
    "batter_home_runs",
    "batter_rbis",
    "batter_runs",
    "batter_stolen_bases",
    "batter_hits_runs_rbis",
}

HIGH_VARIANCE_BATTER_PROPS = {"batter_home_runs", "batter_stolen_bases"}
LOW_PA_SAMPLE = 100.0

# League baselines used to center the opponent matchup multipliers. A
# league-average opponent yields a multiplier of ~1.0; the adjustment is
# bounded so it sharpens projections without becoming an overconfidence lever.
LEAGUE_BA = 0.245
LEAGUE_SLG = 0.400
LEAGUE_OPS = 0.715
LEAGUE_K_PCT = 0.220
LEAGUE_BB_PCT = 0.085
LEAGUE_HR_PER_AB = 0.033

MATCHUP_MULT_MIN = 0.85
MATCHUP_MULT_MAX = 1.15
MIN_SPLIT_PA_BATTER = 30.0
MIN_BF_PITCHER = 40.0
LINEUP_CORE_SIZE = 9
MIN_LINEUP_PROFILE_PA = 60.0

# Map the batter prop to the split count used as its per-PA base rate when a
# handedness split with enough sample exists. Props absent here (runs, stolen
# bases, hits+runs+rbis) fall back to the season rate because the MLB hitting
# split payload omits runs and stolen bases.
BATTER_SPLIT_RATE_FIELD = {
    "batter_hits": "hits",
    "batter_total_bases": "total_bases",
    "batter_home_runs": "home_runs",
    "batter_rbis": "rbi",
}


def _clamp(value: float, low: float, high: float) -> float:
    return min(max(value, low), high)


def _effective_bat_side(bat_side: str, pitch_hand: str) -> str:
    side = str(bat_side).upper()
    if side in ("L", "R"):
        return side
    if side == "S" and str(pitch_hand).upper() in ("L", "R"):
        return "R" if str(pitch_hand).upper() == "L" else "L"
    return ""


def _batter_split_rate(prop_type: str, context: dict[str, Any], season_rate: float, pitch_hand: str) -> float:
    field = BATTER_SPLIT_RATE_FIELD.get(prop_type)
    hand = str(pitch_hand).upper()
    if not field or hand not in ("L", "R"):
        return season_rate
    split = context.get(f"split_v{hand.lower()}")
    if not isinstance(split, dict):
        return season_rate
    split_pa = _float_stat(split, "pa")
    if split_pa < MIN_SPLIT_PA_BATTER:
        return season_rate
    return _float_stat(split, field) / split_pa


def _batter_matchup_multiplier(prop_type: str, opp_pitcher: dict[str, Any] | None, bat_side_eff: str) -> float:
    if not opp_pitcher or bat_side_eff not in ("L", "R"):
        return 1.0
    split = opp_pitcher.get(f"split_v{bat_side_eff.lower()}")
    if not isinstance(split, dict) or _float_stat(split, "bf") < MIN_BF_PITCHER:
        return 1.0
    if prop_type == "batter_hits":
        ratio = _float_stat(split, "avg") / LEAGUE_BA
    elif prop_type == "batter_total_bases":
        ratio = _float_stat(split, "slg") / LEAGUE_SLG
    elif prop_type == "batter_home_runs":
        at_bats = _float_stat(split, "ab")
        hr_per_ab = (_float_stat(split, "hr") / at_bats) if at_bats else LEAGUE_HR_PER_AB
        ratio = hr_per_ab / LEAGUE_HR_PER_AB
    elif prop_type in ("batter_rbis", "batter_runs", "batter_hits_runs_rbis"):
        ratio = _float_stat(split, "ops") / LEAGUE_OPS
    else:
        return 1.0
    if ratio <= 0:
        return 1.0
    return _clamp(ratio, MATCHUP_MULT_MIN, MATCHUP_MULT_MAX)


def _pitcher_matchup_multiplier(prop_type: str, opp_team_splits: dict[str, Any] | None, pitch_hand: str) -> float:
    hand = str(pitch_hand).upper()
    if not opp_team_splits or hand not in ("L", "R"):
        return 1.0
    split = opp_team_splits.get(f"v{hand.lower()}")
    if not isinstance(split, dict):
        return 1.0
    if prop_type == "pitcher_strikeouts":
        ratio = _float_stat(split, "k_pct") / LEAGUE_K_PCT
    elif prop_type == "pitcher_hits_allowed":
        ratio = _float_stat(split, "avg") / LEAGUE_BA
    elif prop_type == "pitcher_walks":
        ratio = _float_stat(split, "bb_pct") / LEAGUE_BB_PCT
    elif prop_type == "pitcher_earned_runs":
        ratio = _float_stat(split, "ops") / LEAGUE_OPS
    elif prop_type == "pitcher_outs":
        ops_ratio = _float_stat(split, "ops") / LEAGUE_OPS
        ratio = (2.0 - ops_ratio) if ops_ratio > 0 else 1.0
    else:
        return 1.0
    if ratio <= 0:
        return 1.0
    return _clamp(ratio, MATCHUP_MULT_MIN, MATCHUP_MULT_MAX)


def _lineup_sort_pa(context: dict[str, Any]) -> float:
    split_pa = max(
        _float_stat(context.get("split_vl", {}) if isinstance(context.get("split_vl"), dict) else {}, "pa"),
        _float_stat(context.get("split_vr", {}) if isinstance(context.get("split_vr"), dict) else {}, "pa"),
    )
    return max(_float_stat(context, "plate_appearances"), split_pa)


def _lineup_row_for_hand(context: dict[str, Any], pitch_hand: str) -> dict[str, Any]:
    hand = str(pitch_hand).upper()
    if hand in ("L", "R"):
        split = context.get(f"split_v{hand.lower()}")
        if isinstance(split, dict) and _float_stat(split, "pa") >= MIN_SPLIT_PA_BATTER:
            return split
    return {
        "pa": _float_stat(context, "plate_appearances"),
        "at_bats": _float_stat(context, "at_bats"),
        "hits": _float_stat(context, "hits"),
        "total_bases": _float_stat(context, "total_bases"),
        "strikeouts": _float_stat(context, "strikeouts"),
        "walks": _float_stat(context, "walks"),
        "avg": _float_stat(context, "avg"),
        "obp": _float_stat(context, "obp"),
        "slg": _float_stat(context, "slugging", _float_stat(context, "slg")),
        "ops": _float_stat(context, "ops"),
    }


def _weighted_by_pa(rows: list[dict[str, Any]], key: str) -> float:
    numerator = 0.0
    denominator = 0.0
    for row in rows:
        value = _float_stat(row, key)
        pa = _float_stat(row, "pa")
        if value <= 0 or pa <= 0:
            continue
        numerator += value * pa
        denominator += pa
    return numerator / denominator if denominator else 0.0


def _aggregate_lineup_rows(rows: list[dict[str, Any]]) -> dict[str, Any] | None:
    total_pa = sum(_float_stat(row, "pa") for row in rows)
    if total_pa < MIN_LINEUP_PROFILE_PA:
        return None
    total_ab = sum(_float_stat(row, "at_bats", _float_stat(row, "ab")) for row in rows)
    total_hits = sum(_float_stat(row, "hits") for row in rows)
    total_bases = sum(_float_stat(row, "total_bases") for row in rows)
    total_strikeouts = sum(_float_stat(row, "strikeouts") for row in rows)
    total_walks = sum(_float_stat(row, "walks") for row in rows)
    avg = (total_hits / total_ab) if total_ab else _weighted_by_pa(rows, "avg")
    slg = (total_bases / total_ab) if total_ab else _weighted_by_pa(rows, "slg")
    ops = _weighted_by_pa(rows, "ops")
    if not ops:
        obp = _weighted_by_pa(rows, "obp")
        ops = (obp + slg) if obp or slg else 0.0
    return {
        "pa": total_pa,
        "k_pct": (total_strikeouts / total_pa) if total_strikeouts else 0.0,
        "bb_pct": (total_walks / total_pa) if total_walks else 0.0,
        "avg": avg,
        "slg": slg,
        "ops": ops,
    }


def _active_lineup_hitting_splits(
    batter_context: dict[tuple[str, str], dict[str, Any]],
) -> dict[str, dict[str, dict[str, Any]]]:
    by_team: dict[str, list[dict[str, Any]]] = {}
    for (team, _player), context in batter_context.items():
        if context.get("active_roster", True) is False:
            continue
        by_team.setdefault(str(team), []).append(context)

    profiles: dict[str, dict[str, dict[str, Any]]] = {}
    for team, contexts in by_team.items():
        core = sorted(contexts, key=_lineup_sort_pa, reverse=True)[:LINEUP_CORE_SIZE]
        team_profile: dict[str, dict[str, Any]] = {}
        for hand in ("L", "R"):
            rows = [_lineup_row_for_hand(context, hand) for context in core]
            rows = [row for row in rows if _float_stat(row, "pa") > 0]
            aggregate = _aggregate_lineup_rows(rows)
            if aggregate:
                team_profile[f"v{hand.lower()}"] = aggregate
        if team_profile:
            profiles[team] = team_profile
    return profiles


def _matchup_note(multiplier: float, label: str) -> str:
    if multiplier == 1.0:
        return ""
    return f"{label} x{multiplier:.2f}"


def _is_batter_prop(prop_type: str) -> bool:
    return prop_type.startswith("batter_")


def _prop_family(prop_type: str) -> str:
    if prop_type.startswith("pitcher_"):
        return "pitcher"
    if prop_type.startswith("batter_"):
        return "batter"
    return "unknown"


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


def _team_starter_index(schedule: list[dict[str, Any]]) -> dict[tuple[str, str], int]:
    """Map (game, team) to that team's probable starter id, for resolving the
    opposing pitcher a batter faces."""
    index: dict[tuple[str, str], int] = {}
    for game in schedule:
        game_id = str(game.get("game", ""))
        for side in ("away", "home"):
            team = str(game.get(f"{side}_team", ""))
            pitcher_id = game.get(f"{side}_pitcher_id")
            if team and pitcher_id:
                index[(game_id, team)] = int(pitcher_id)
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


def _paired_batter_props(props: list[dict[str, Any]]) -> list[dict[str, dict[str, Any]]]:
    paired: dict[tuple[str, str, str, float], dict[str, dict[str, Any]]] = {}
    for prop in props:
        prop_type = str(prop.get("prop_type", ""))
        if prop_type not in BATTER_PROP_TYPES:
            continue
        key = (str(prop.get("game")), str(prop.get("player")), prop_type, float(prop.get("line", 0.0)))
        side = str(prop.get("side", "")).lower()
        if side in {"over", "under"}:
            paired.setdefault(key, {})[side] = prop
    return [pair for pair in paired.values() if "over" in pair and "under" in pair]


def _single_sided_batter_props(props: list[dict[str, Any]]) -> list[dict[str, Any]]:
    paired_keys = {
        (str(pair["over"].get("game")), str(pair["over"].get("player")), str(pair["over"].get("prop_type")), float(pair["over"].get("line", 0.0)))
        for pair in _paired_batter_props(props)
    }
    singles: list[dict[str, Any]] = []
    for prop in props:
        prop_type = str(prop.get("prop_type", ""))
        key = (str(prop.get("game")), str(prop.get("player")), prop_type, float(prop.get("line", 0.0)))
        if prop_type in BATTER_PROP_TYPES and key not in paired_keys:
            singles.append(prop)
    return singles


def _project_pitcher_prop(
    prop_type: str,
    line: float,
    stats: dict[str, Any],
    opp_team_splits: dict[str, Any] | None = None,
    pitch_hand: str = "",
) -> float | None:
    games_started = max(_float_stat(stats, "gamesStarted", _float_stat(stats, "gamesPlayed", 0.0)), 1.0)
    innings = _parse_innings(stats.get("inningsPitched"))
    if innings <= 0:
        return None
    projected_ip = min(max(innings / games_started, 3.5), 7.0)
    if prop_type == "pitcher_outs":
        base = projected_ip * 3.0
    elif prop_type == "pitcher_strikeouts":
        base = _float_stat(stats, "strikeoutsPer9Inn") * projected_ip / 9.0
    elif prop_type == "pitcher_hits_allowed":
        base = _float_stat(stats, "hitsPer9Inn") * projected_ip / 9.0
    elif prop_type == "pitcher_walks":
        base = _float_stat(stats, "walksPer9Inn") * projected_ip / 9.0
    elif prop_type == "pitcher_earned_runs":
        base = _float_stat(stats, "runsScoredPer9") * projected_ip / 9.0
    else:
        return None
    return base * _pitcher_matchup_multiplier(prop_type, opp_team_splits, pitch_hand)


def _batter_projected_pa(context: dict[str, Any]) -> float | None:
    games = _float_stat(context, "games_played")
    plate_appearances = _float_stat(context, "plate_appearances")
    if games <= 0 or plate_appearances <= 0:
        return None
    return min(max(plate_appearances / games, 1.0), 5.0)


def project_batter_prop(
    prop_type: str,
    line: float,
    context: dict[str, Any],
    opp_pitcher: dict[str, Any] | None = None,
) -> float | None:
    projected_pa = _batter_projected_pa(context)
    plate_appearances = _float_stat(context, "plate_appearances")
    if projected_pa is None or plate_appearances <= 0:
        return None
    counts = {
        "batter_hits": _float_stat(context, "hits"),
        "batter_total_bases": _float_stat(context, "total_bases"),
        "batter_home_runs": _float_stat(context, "home_runs"),
        "batter_rbis": _float_stat(context, "rbi"),
        "batter_runs": _float_stat(context, "runs"),
        "batter_stolen_bases": _float_stat(context, "stolen_bases"),
        "batter_hits_runs_rbis": _float_stat(context, "hits") + _float_stat(context, "runs") + _float_stat(context, "rbi"),
    }
    if prop_type not in counts:
        return None
    pitch_hand = str((opp_pitcher or {}).get("pitch_hand", ""))
    season_rate = counts[prop_type] / plate_appearances
    base_rate = _batter_split_rate(prop_type, context, season_rate, pitch_hand)
    bat_side_eff = _effective_bat_side(str(context.get("bat_side", "")), pitch_hand)
    multiplier = _batter_matchup_multiplier(prop_type, opp_pitcher, bat_side_eff)
    projected = base_rate * projected_pa * multiplier
    return round(projected, 2)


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


def _batter_market_probability(fair_market_prob: float, signed_edge: float, line: float, plate_appearances: float) -> float:
    scale = max(0.50, line * 0.35)
    sample_weight = min(max(plate_appearances / 250.0, 0.35), 1.0)
    adjustment = min(max((signed_edge / scale) * 0.11 * sample_weight, -0.14), 0.14)
    return min(max(fair_market_prob + adjustment, 0.05), 0.95)


def _poisson_greater_than(line: float, mean: float) -> float:
    if mean <= 0:
        return 0.01
    threshold = int(math.floor(line))
    cumulative = 0.0
    for count in range(0, threshold + 1):
        cumulative += math.exp(-mean) * (mean**count) / math.factorial(count)
    return min(max(1.0 - cumulative, 0.01), 0.99)


def _projection_edge_pts(signed_edge: float, line: float) -> float:
    ratio = signed_edge / max(0.75, line * 0.25)
    return min(max(18.0 + ratio * 10.0, 0.0), 36.0)


def _batter_projection_edge_pts(signed_edge: float, line: float) -> float:
    ratio = signed_edge / max(0.50, line * 0.35)
    return min(max(18.0 + ratio * 8.0, 0.0), 34.0)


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


def _batter_skill_pts(prop_type: str, context: dict[str, Any]) -> float:
    plate_appearances = max(_float_stat(context, "plate_appearances"), 1.0)
    hits_rate = _float_stat(context, "hits") / plate_appearances
    total_bases_rate = _float_stat(context, "total_bases") / plate_appearances
    hrr_rate = (_float_stat(context, "hits") + _float_stat(context, "runs") + _float_stat(context, "rbi")) / plate_appearances
    hr_rate = _float_stat(context, "home_runs") / plate_appearances
    sb_rate = _float_stat(context, "stolen_bases") / plate_appearances
    if prop_type == "batter_hits":
        signal = (hits_rate - 0.23) * 40.0
    elif prop_type == "batter_total_bases":
        signal = (total_bases_rate - 0.40) * 24.0
    elif prop_type == "batter_hits_runs_rbis":
        signal = (hrr_rate - 0.48) * 18.0
    elif prop_type == "batter_home_runs":
        signal = (hr_rate - 0.045) * 120.0
    elif prop_type == "batter_stolen_bases":
        signal = (sb_rate - 0.025) * 120.0
    elif prop_type in {"batter_rbis", "batter_runs"}:
        stat = "rbi" if prop_type == "batter_rbis" else "runs"
        signal = (_float_stat(context, stat) / plate_appearances - 0.12) * 45.0
    else:
        signal = 0.0
    return min(max(11.0 + signal, 2.0), 20.0)


def _batter_quality_pts(prop_type: str, context: dict[str, Any]) -> float:
    est_woba = _float_stat(context, "est_woba", 0.0)
    est_slg = _float_stat(context, "est_slg", 0.0)
    barrel_pct = _float_stat(context, "brl_percent", 0.0)
    hard_hit_pct = _float_stat(context, "ev95percent", 0.0)
    score = 4.0
    if est_woba:
        score += min(max((est_woba - 0.320) * 35.0, -3.0), 5.0)
    if prop_type in {"batter_total_bases", "batter_home_runs"} and est_slg:
        score += min(max((est_slg - 0.420) * 18.0, -2.0), 4.0)
    if prop_type in {"batter_total_bases", "batter_home_runs"} and barrel_pct:
        score += min(max((barrel_pct - 8.0) * 0.35, -2.0), 4.0)
    if hard_hit_pct:
        score += min(max((hard_hit_pct - 40.0) * 0.12, -1.5), 2.5)
    return min(max(score, 0.0), 12.0)


def _batter_matchup_pts(prop_type: str, context: dict[str, Any], opp_pitcher: dict[str, Any] | None, side: str) -> float:
    quality = _batter_quality_pts(prop_type, context)
    pitch_hand = str((opp_pitcher or {}).get("pitch_hand", ""))
    bat_side_eff = _effective_bat_side(str(context.get("bat_side", "")), pitch_hand)
    multiplier = _batter_matchup_multiplier(prop_type, opp_pitcher, bat_side_eff)
    if multiplier == 1.0:
        return quality
    favorable = (multiplier - 1.0) if side == "over" else (1.0 - multiplier)
    return _clamp(quality + _clamp(favorable * 20.0, -3.0, 3.0), 0.0, 12.0)


def _pitcher_matchup_pts(prop_type: str, opp_team_splits: dict[str, Any] | None, pitch_hand: str, side: str) -> float:
    multiplier = _pitcher_matchup_multiplier(prop_type, opp_team_splits, pitch_hand)
    if multiplier == 1.0:
        return 0.0
    favorable = (multiplier - 1.0) if side == "over" else (1.0 - multiplier)
    return _clamp(5.0 + favorable * 40.0, 2.0, 10.0)


def _role_pts(stats: dict[str, Any]) -> float:
    games_started = max(_float_stat(stats, "gamesStarted", _float_stat(stats, "gamesPlayed", 0.0)), 1.0)
    avg_outs = (_parse_innings(stats.get("inningsPitched")) / games_started) * 3.0
    return min(max(5.0 + (avg_outs - 15.0) * 0.8, 2.0), 10.0)


def _batter_role_pts(context: dict[str, Any]) -> float:
    projected_pa = _batter_projected_pa(context)
    if projected_pa is None:
        return 2.0
    return min(max(2.0 + (projected_pa - 2.0) * 2.5, 2.0), 10.0)


def _recent_form_pts(stats: dict[str, Any]) -> float:
    starts = _float_stat(stats, "gamesStarted", _float_stat(stats, "gamesPlayed", 0.0))
    return min(max(starts / 2.0, 2.0), 5.0)


def _batter_sample_pts(context: dict[str, Any]) -> float:
    plate_appearances = _float_stat(context, "plate_appearances")
    return min(max(plate_appearances / 70.0, 2.0), 5.0)


def _price_pts(ev_pct: float) -> float:
    return min(max(ev_pct / 2.5, 0.0), 8.0)


def _downgrade_to_lean(score: ScoreResult, reason_tag: str) -> ScoreResult:
    if score.status != "BET":
        return score
    reason = score.reason if reason_tag in score.reason else f"{score.reason}; {reason_tag}"
    if score.tier == "LEAN PROP":
        return replace(score, reason=reason)
    if score.tier not in {"PRIME PROP", "STRONG PROP"}:
        return score
    return replace(score, tier="LEAN PROP", stake_u=1.0, status="BET", reason=reason)


def _cap_prime(score: ScoreResult, reason_tag: str) -> ScoreResult:
    if score.status != "BET":
        return score
    reason = score.reason if reason_tag in score.reason else f"{score.reason}; {reason_tag}"
    if score.tier != "PRIME PROP":
        return replace(score, reason=reason)
    return replace(score, tier="STRONG PROP", stake_u=2.0, status="BET", reason=reason)


def _force_watch(score: ScoreResult, reason_tag: str) -> ScoreResult:
    reason = score.reason if reason_tag in score.reason else f"{score.reason}; {reason_tag}"
    return replace(score, tier="WATCH", stake_u=0.0, status="WATCH", reason=reason)


def _calibrate_score(score: ScoreResult, prop_type: str, side: str, stats: dict[str, Any], signed_edge: float) -> ScoreResult:
    if prop_type == "pitcher_strikeouts" and side == "over":
        games_started = _float_stat(stats, "gamesStarted", _float_stat(stats, "gamesPlayed", 0.0))
        if games_started < 8.0:
            score = _downgrade_to_lean(score, "starter_sample_cap")
    if prop_type == "pitcher_hits_allowed" and side == "under" and signed_edge < 0.75:
        score = _downgrade_to_lean(score, "hits_under_gap_cap")
    score = _cap_prime(score, "external_context_cap")
    return score


def _calibrate_batter_score(score: ScoreResult, prop_type: str, context: dict[str, Any], *, paired_market: bool) -> ScoreResult:
    if score.status != "BET":
        return score
    plate_appearances = _float_stat(context, "plate_appearances")
    if plate_appearances < LOW_PA_SAMPLE:
        score = _downgrade_to_lean(score, "low_pa_sample_cap")
    if prop_type in HIGH_VARIANCE_BATTER_PROPS:
        score = _downgrade_to_lean(score, "high_variance_cap")
    if not paired_market:
        score = _cap_prime(score, "single_sided_cap")
    return score


def _stake_u_for_tier(tier: str, status: str, tier_stakes_u: dict[str, float] | None) -> float:
    if status != "BET":
        return 0.0
    if tier_stakes_u is None:
        return {"PRIME PROP": 3.0, "STRONG PROP": 2.0, "LEAN PROP": 1.0}.get(tier, 0.0)
    return float(tier_stakes_u.get(tier, 0.0))


def _stake_mxn_for_tier(
    tier: str,
    status: str,
    stake_u: float,
    bankroll_unit_mxn: float,
    tier_stakes_mxn: dict[str, float] | None,
) -> float:
    if status != "BET":
        return 0.0
    if tier_stakes_mxn is None:
        return round(DEFAULT_TIER_STAKES_MXN.get(tier, stake_u * bankroll_unit_mxn), 2)
    return round(float(tier_stakes_mxn.get(tier, 0.0)), 2)


def _candidate_from_prop(
    prop: dict[str, Any],
    model_prob: float,
    ev_pct: float,
    score,
    projection: float,
    fair_market_prob: float,
    source_coverage: str,
    bankroll_unit_mxn: float,
    tier_stakes_u: dict[str, float] | None,
    tier_stakes_mxn: dict[str, float] | None,
    matchup_note: str = "",
) -> PropCandidate:
    fair_decimal = fair_decimal_odds(model_prob)
    stake_u = _stake_u_for_tier(score.tier, score.status, tier_stakes_u)
    stake_mxn = _stake_mxn_for_tier(score.tier, score.status, stake_u, bankroll_unit_mxn, tier_stakes_mxn)
    notes = (
        f"{score.reason}; projection={projection:.2f} vs line={float(prop['line']):.1f}; "
        f"no_vig_prob={fair_market_prob:.3f}"
    )
    if matchup_note:
        notes = f"{notes}; {matchup_note}"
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
        stake_u=stake_u,
        stake_mxn=stake_mxn,
        status=score.status,
        source_coverage=source_coverage,
        notes=notes,
    )


def _watch_batter_candidate(prop: dict[str, Any], reason: str) -> PropCandidate:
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
        model_prob=0.0,
        fair_odds_decimal=0.0,
        fair_odds_american=0,
        ev_pct=0.0,
        quant_score=0.0,
        market_external_score=0.0,
        total_score=0.0,
        tier="WATCH",
        stake_u=0.0,
        stake_mxn=0.0,
        status="WATCH",
        source_coverage="bovada",
        notes=reason,
    )


def build_batter_context(
    rosters: dict[str, dict[str, dict[str, Any]]],
    hitter_stats: dict[int, dict[str, Any]],
    savant_expected: dict[int, dict[str, Any]] | None = None,
    savant_statcast: dict[int, dict[str, Any]] | None = None,
) -> dict[tuple[str, str], dict[str, Any]]:
    context: dict[tuple[str, str], dict[str, Any]] = {}
    for team, players in rosters.items():
        for normalized_name, roster_player in players.items():
            player_id = int(roster_player["player_id"])
            stats = hitter_stats.get(player_id, {})
            if not stats:
                continue
            row: dict[str, Any] = {**roster_player, **stats}
            row.update((savant_expected or {}).get(player_id, {}))
            row.update((savant_statcast or {}).get(player_id, {}))
            context[(str(team), str(normalized_name))] = row
    return context


def _batter_context_for(prop: dict[str, Any], batter_context: dict[tuple[str, str], dict[str, Any]]) -> dict[str, Any] | None:
    team = str(prop.get("team", ""))
    player = _normalize_name(str(prop.get("player", "")))
    return batter_context.get((team, player))


def _batter_source_coverage(context: dict[str, Any]) -> str:
    sources = ["bovada", "mlb_stats"]
    player_id = context.get("player_id")
    if player_id and any(context.get(key) not in (None, "") for key in ("est_woba", "est_slg", "brl_percent", "ev95percent")):
        sources.append("baseball_savant")
    return ",".join(sources)


def _score_batter_prop(
    prop: dict[str, Any],
    context: dict[str, Any],
    projection: float,
    model_prob: float,
    market_prob: float,
    paired_market: bool,
    bankroll_unit_mxn: float,
    tier_stakes_u: dict[str, float] | None,
    tier_stakes_mxn: dict[str, float] | None,
    opp_pitcher: dict[str, Any] | None = None,
) -> PropCandidate:
    side = str(prop.get("side", ""))
    line = float(prop["line"])
    signed_edge = _edge_for_side(projection, line, side)
    ev_pct = expected_value_pct(model_prob, int(prop["odds_american"]))
    score_input = ScoreInput(
        projection_edge_pts=_batter_projection_edge_pts(signed_edge, line),
        pitcher_skill_pts=_batter_skill_pts(str(prop["prop_type"]), context),
        matchup_pts=_batter_matchup_pts(str(prop["prop_type"]), context, opp_pitcher, side),
        role_pts=_batter_role_pts(context),
        recent_form_pts=_batter_sample_pts(context),
        price_pts=_price_pts(ev_pct),
        movement_pts=0.0,
        environment_pts=0.0,
        news_pts=0.0,
        timing_pts=0.0,
        ev_pct=ev_pct,
        prop_type=str(prop["prop_type"]),
        player=str(prop["player"]),
    )
    coverage = Coverage(
        has_book_line=True,
        has_pitcher_confirmed=True,
        has_stat_context=projection is not None,
        has_odds=True,
    )
    score = score_prop(score_input, coverage)
    score = _calibrate_batter_score(score, str(prop["prop_type"]), context, paired_market=paired_market)
    pitch_hand = str((opp_pitcher or {}).get("pitch_hand", ""))
    bat_side_eff = _effective_bat_side(str(context.get("bat_side", "")), pitch_hand)
    multiplier = _batter_matchup_multiplier(str(prop["prop_type"]), opp_pitcher, bat_side_eff)
    matchup_note = _matchup_note(multiplier, f"vs {pitch_hand}HP" if pitch_hand else "opp SP")
    return _candidate_from_prop(
        prop,
        model_prob,
        ev_pct,
        score,
        projection,
        market_prob,
        _batter_source_coverage(context),
        bankroll_unit_mxn,
        tier_stakes_u,
        tier_stakes_mxn,
        matchup_note,
    )


def apply_candidate_caps(
    candidates: list[PropCandidate],
    daily_cap_u: float,
    player_cap_u: float,
    game_cap_u: float = 4.0,
    team_cap_u: float = 4.0,
    correlated_cluster_cap_u: float = 3.0,
    batter_beta_daily_pct: float = 0.25,
    pitcher_daily_cap_u: float | None = None,
    batter_daily_cap_u: float | None = None,
    pitcher_daily_cap_mxn: float | None = None,
    batter_daily_cap_mxn: float | None = None,
) -> list[PropCandidate]:
    ordered = sorted(candidates, key=lambda item: (item.status == "BET", item.stake_mxn, item.total_score), reverse=True)
    split_caps_enabled = (
        pitcher_daily_cap_mxn is not None
        or batter_daily_cap_mxn is not None
        or pitcher_daily_cap_u is not None
        or batter_daily_cap_u is not None
    )
    used_daily: dict[str, float] = {}
    used_by_player: dict[tuple[str, str], float] = {}
    used_by_game: dict[tuple[str, str], float] = {}
    used_by_team: dict[tuple[str, str], float] = {}
    used_by_cluster: dict[tuple[str, str], float] = {}
    capped: list[PropCandidate] = []
    for candidate in ordered:
        if candidate.status != "BET" or candidate.stake_u <= 0:
            capped.append(candidate)
            continue
        family = _prop_family(candidate.prop_type)
        cap_scope = family if split_caps_enabled else "all"
        player_key = (cap_scope, candidate.player)
        game_key = (cap_scope, candidate.game)
        team_key = (cap_scope, candidate.team)
        cluster = f"{candidate.game}|{candidate.player}"
        cluster_key = (cap_scope, cluster)
        daily_used = used_daily.get(cap_scope, 0.0)
        player_used = used_by_player.get(player_key, 0.0)
        game_used = used_by_game.get(game_key, 0.0)
        team_used = used_by_team.get(team_key, 0.0)
        cluster_used = used_by_cluster.get(cluster_key, 0.0)
        if split_caps_enabled and family == "pitcher":
            daily_cap = float(pitcher_daily_cap_mxn if pitcher_daily_cap_mxn is not None else pitcher_daily_cap_u or 0.0)
            daily_stake = candidate.stake_mxn if pitcher_daily_cap_mxn is not None else candidate.stake_u
        elif split_caps_enabled and family == "batter":
            daily_cap = float(batter_daily_cap_mxn if batter_daily_cap_mxn is not None else batter_daily_cap_u or 0.0)
            daily_stake = candidate.stake_mxn if batter_daily_cap_mxn is not None else candidate.stake_u
        else:
            daily_cap = daily_cap_u
            daily_stake = candidate.stake_u
        cap_reason = ""
        if cluster_used + candidate.stake_u > correlated_cluster_cap_u:
            cap_reason = "Correlated cluster cap reached"
        elif split_caps_enabled and family == "unknown":
            cap_reason = "Unknown prop family cap classification"
        elif split_caps_enabled and family == "pitcher" and daily_used + daily_stake > daily_cap:
            cap_reason = "Pitcher daily stake cap reached"
        elif split_caps_enabled and family == "batter" and daily_used + daily_stake > daily_cap:
            cap_reason = "Batter daily stake cap reached"
        elif not split_caps_enabled and daily_used + daily_stake > daily_cap:
            cap_reason = "Daily stake cap reached"
        elif player_used + candidate.stake_u > player_cap_u:
            cap_reason = "Player stake cap reached"
        elif game_used + candidate.stake_u > game_cap_u:
            cap_reason = "Game stake cap reached"
        elif team_used + candidate.stake_u > team_cap_u:
            cap_reason = "Team stake cap reached"
        if cap_reason:
            capped.append(replace(candidate, status="WATCH", tier="WATCH", stake_u=0.0, stake_mxn=0.0, notes=f"{candidate.notes}; {cap_reason}"))
            continue
        used_daily[cap_scope] = daily_used + daily_stake
        used_by_player[player_key] = player_used + candidate.stake_u
        used_by_game[game_key] = game_used + candidate.stake_u
        used_by_team[team_key] = team_used + candidate.stake_u
        used_by_cluster[cluster_key] = cluster_used + candidate.stake_u
        capped.append(candidate)
    return capped


def _opposing_pitcher_for(
    prop: dict[str, Any],
    team_starter_index: dict[tuple[str, str], int],
    pitcher_splits: dict[int, dict[str, Any]],
) -> dict[str, Any] | None:
    opponent = str(prop.get("opponent", ""))
    starter_id = team_starter_index.get((str(prop.get("game", "")), opponent))
    if starter_id is None:
        return None
    return pitcher_splits.get(starter_id)


def _batter_candidates(
    props: list[dict[str, Any]],
    batter_context: dict[tuple[str, str], dict[str, Any]],
    bankroll_unit_mxn: float,
    tier_stakes_u: dict[str, float] | None,
    tier_stakes_mxn: dict[str, float] | None,
    team_starter_index: dict[tuple[str, str], int] | None = None,
    pitcher_splits: dict[int, dict[str, Any]] | None = None,
) -> list[PropCandidate]:
    team_starter_index = team_starter_index or {}
    pitcher_splits = pitcher_splits or {}
    candidates: list[PropCandidate] = []
    for pair in _paired_batter_props(props):
        fair_probs = _no_vig_probabilities(int(pair["over"]["odds_american"]), int(pair["under"]["odds_american"]))
        for side, prop in pair.items():
            context = _batter_context_for(prop, batter_context)
            if not context:
                candidates.append(_watch_batter_candidate(prop, "missing batter context"))
                continue
            opp_pitcher = _opposing_pitcher_for(prop, team_starter_index, pitcher_splits)
            projection = project_batter_prop(str(prop["prop_type"]), float(prop["line"]), context, opp_pitcher)
            if projection is None:
                candidates.append(_watch_batter_candidate(prop, "missing batter stat context"))
                continue
            signed_edge = _edge_for_side(projection, float(prop["line"]), side)
            model_prob = _batter_market_probability(fair_probs[side], signed_edge, float(prop["line"]), _float_stat(context, "plate_appearances"))
            candidates.append(
                _score_batter_prop(
                    prop,
                    context,
                    projection,
                    model_prob,
                    fair_probs[side],
                    True,
                    bankroll_unit_mxn,
                    tier_stakes_u,
                    tier_stakes_mxn,
                    opp_pitcher,
                )
            )
    for prop in _single_sided_batter_props(props):
        context = _batter_context_for(prop, batter_context)
        if not context:
            candidates.append(_watch_batter_candidate(prop, "missing batter context"))
            continue
        opp_pitcher = _opposing_pitcher_for(prop, team_starter_index, pitcher_splits)
        projection = project_batter_prop(str(prop["prop_type"]), float(prop["line"]), context, opp_pitcher)
        if projection is None:
            candidates.append(_watch_batter_candidate(prop, "missing batter stat context"))
            continue
        market_prob = american_to_implied_prob(int(prop["odds_american"]))
        model_prob = _poisson_greater_than(float(prop["line"]), projection)
        candidates.append(
            _score_batter_prop(
                prop,
                context,
                projection,
                model_prob,
                market_prob,
                False,
                bankroll_unit_mxn,
                tier_stakes_u,
                tier_stakes_mxn,
                opp_pitcher,
            )
        )
    return candidates


def build_prop_candidates(
    props: list[dict[str, Any]],
    schedule: list[dict[str, Any]],
    pitcher_stats: dict[int, dict[str, Any]],
    bankroll_unit_mxn: float = 100.0,
    daily_cap_u: float = 8.0,
    pitcher_daily_cap_u: float | None = 4.0,
    batter_daily_cap_u: float | None = 4.0,
    pitcher_daily_cap_mxn: float | None = 3000.0,
    batter_daily_cap_mxn: float | None = 1500.0,
    player_cap_u: float = 3.0,
    tier_stakes_u: dict[str, float] | None = None,
    game_cap_u: float = 4.0,
    team_cap_u: float = 4.0,
    correlated_cluster_cap_u: float = 3.0,
    batter_beta_daily_pct: float = 0.25,
    tier_stakes_mxn: dict[str, float] | None = None,
    batter_context: dict[tuple[str, str], dict[str, Any]] | None = None,
    pitcher_splits: dict[int, dict[str, Any]] | None = None,
    team_hitting_splits: dict[str, dict[str, Any]] | None = None,
) -> list[PropCandidate]:
    pitcher_ids = _pitcher_index(schedule)
    team_starter_index = _team_starter_index(schedule)
    pitcher_splits = pitcher_splits or {}
    team_hitting_splits = team_hitting_splits or {}
    active_lineup_hitting_splits = _active_lineup_hitting_splits(batter_context or {})
    candidates: list[PropCandidate] = _batter_candidates(
        props,
        batter_context or {},
        bankroll_unit_mxn,
        tier_stakes_u,
        tier_stakes_mxn,
        team_starter_index,
        pitcher_splits,
    )
    for pair in _paired_pitcher_props(props):
        fair_probs = _no_vig_probabilities(int(pair["over"]["odds_american"]), int(pair["under"]["odds_american"]))
        for side, prop in pair.items():
            pitcher_id = pitcher_ids.get((str(prop["game"]), _normalize_name(str(prop["player"]))))
            stats = pitcher_stats.get(pitcher_id, {}) if pitcher_id is not None else {}
            pitch_hand = str(pitcher_splits.get(pitcher_id, {}).get("pitch_hand", "")) if pitcher_id is not None else ""
            opponent = str(prop.get("opponent", ""))
            opp_active_lineup_splits = active_lineup_hitting_splits.get(opponent)
            opp_team_splits = opp_active_lineup_splits or team_hitting_splits.get(opponent)
            projection = (
                _project_pitcher_prop(str(prop["prop_type"]), float(prop["line"]), stats, opp_team_splits, pitch_hand)
                if stats
                else None
            )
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
                candidates.append(
                    _candidate_from_prop(
                        prop,
                        model_prob,
                        ev_pct,
                        score,
                        float(prop["line"]),
                        fair_probs[side],
                        "bovada",
                        bankroll_unit_mxn,
                        tier_stakes_u,
                        tier_stakes_mxn,
                    )
                )
                continue
            games_started = _float_stat(stats, "gamesStarted", _float_stat(stats, "gamesPlayed", 0.0))
            signed_edge = _edge_for_side(projection, float(prop["line"]), side)
            model_prob = _model_probability(fair_probs[side], signed_edge, float(prop["line"]), games_started)
            ev_pct = expected_value_pct(model_prob, int(prop["odds_american"]))
            score_input = ScoreInput(
                projection_edge_pts=_projection_edge_pts(signed_edge, float(prop["line"])),
                pitcher_skill_pts=_skill_pts(str(prop["prop_type"]), side, stats),
                matchup_pts=_pitcher_matchup_pts(str(prop["prop_type"]), opp_team_splits, pitch_hand, side),
                role_pts=_role_pts(stats),
                recent_form_pts=_recent_form_pts(stats),
                price_pts=_price_pts(ev_pct),
                movement_pts=0.0,
                environment_pts=0.0,
                news_pts=0.0,
                timing_pts=0.0,
                ev_pct=ev_pct,
                prop_type=str(prop["prop_type"]),
                player=str(prop["player"]),
            )
            score = score_prop(score_input, coverage)
            score = _calibrate_score(score, str(prop["prop_type"]), side, stats, signed_edge)
            matchup_label = f"vs {opponent} active lineup" if opp_active_lineup_splits else f"vs {opponent} lineup"
            matchup_note = _matchup_note(
                _pitcher_matchup_multiplier(str(prop["prop_type"]), opp_team_splits, pitch_hand),
                matchup_label,
            )
            source_coverage = "bovada,mlb_stats,active_lineup" if opp_active_lineup_splits else "bovada,mlb_stats"
            candidates.append(
                _candidate_from_prop(
                    prop,
                    model_prob,
                    ev_pct,
                    score,
                    projection,
                    fair_probs[side],
                    source_coverage,
                    bankroll_unit_mxn,
                    tier_stakes_u,
                    tier_stakes_mxn,
                    matchup_note,
                )
            )
    return apply_candidate_caps(
        candidates,
        daily_cap_u,
        player_cap_u,
        game_cap_u=game_cap_u,
        team_cap_u=team_cap_u,
        correlated_cluster_cap_u=correlated_cluster_cap_u,
        batter_beta_daily_pct=batter_beta_daily_pct,
        pitcher_daily_cap_u=pitcher_daily_cap_u,
        batter_daily_cap_u=batter_daily_cap_u,
        pitcher_daily_cap_mxn=pitcher_daily_cap_mxn,
        batter_daily_cap_mxn=batter_daily_cap_mxn,
    )
