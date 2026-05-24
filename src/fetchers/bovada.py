from __future__ import annotations

import os
import re
from dataclasses import asdict, dataclass
from typing import Any

from src.fetchers.base import FetchCache, FetchResult, fetch_json


DEFAULT_BOVADA_MLB_URL = "https://www.bovada.lv/services/sports/event/v2/events/A/description/baseball/mlb"

TEAM_NAME_TO_ABBR = {
    "Arizona Diamondbacks": "ARI",
    "Athletics": "ATH",
    "Atlanta Braves": "ATL",
    "Baltimore Orioles": "BAL",
    "Boston Red Sox": "BOS",
    "Chicago Cubs": "CHC",
    "Chicago White Sox": "CHW",
    "Cincinnati Reds": "CIN",
    "Cleveland Guardians": "CLE",
    "Colorado Rockies": "COL",
    "Detroit Tigers": "DET",
    "Houston Astros": "HOU",
    "Kansas City Royals": "KC",
    "Los Angeles Angels": "LAA",
    "Los Angeles Dodgers": "LAD",
    "Miami Marlins": "MIA",
    "Milwaukee Brewers": "MIL",
    "Minnesota Twins": "MIN",
    "New York Mets": "NYM",
    "New York Yankees": "NYY",
    "Philadelphia Phillies": "PHI",
    "Pittsburgh Pirates": "PIT",
    "San Diego Padres": "SD",
    "San Francisco Giants": "SF",
    "Seattle Mariners": "SEA",
    "St. Louis Cardinals": "STL",
    "Tampa Bay Rays": "TB",
    "Texas Rangers": "TEX",
    "Toronto Blue Jays": "TOR",
    "Washington Nationals": "WSH",
}

TOTAL_MARKETS = {
    "Total Pitcher Strikeouts": "pitcher_strikeouts",
    "Total Strikeouts": "pitcher_strikeouts",
    "Total Hits Allowed": "pitcher_hits_allowed",
    "Total Pitcher Walks": "pitcher_walks",
    "Total Pitcher Outs": "pitcher_outs",
    "Total Pitcher Earned Runs": "pitcher_earned_runs",
    "Total Earned Runs": "pitcher_earned_runs",
    "Total Hits, Runs and RBIs": "batter_hits_runs_rbis",
    "Total Bases": "batter_total_bases",
}

RESULT_MARKETS = {
    "Player to hit a Home Run": ("batter_home_runs", 0.5),
    "Player to hit 2+ Home Runs": ("batter_home_runs", 1.5),
    "Player to record a Hit": ("batter_hits", 0.5),
    "Player to record 2+ Hits": ("batter_hits", 1.5),
    "Player to record a RBI": ("batter_rbis", 0.5),
    "Player to record 2+ RBIs": ("batter_rbis", 1.5),
    "Player to record a Run": ("batter_runs", 0.5),
    "Player to record a Stolen Base": ("batter_stolen_bases", 0.5),
}

PLAYER_TEAM_RE = re.compile(r"^(?P<player>.+?)\s+\((?P<team>[A-Z]{2,3})\)$")


@dataclass(frozen=True)
class BovadaAudit:
    props_parsed: int
    pitcher_props: int
    pitcher_pairs: int
    batter_props: int
    unknown_open_markets: int
    skipped_outcomes: int

    def to_dict(self) -> dict[str, int]:
        return asdict(self)


def _iter_events(payload: Any) -> list[dict[str, Any]]:
    if isinstance(payload, dict):
        return list(payload.get("events", []))
    events: list[dict[str, Any]] = []
    if isinstance(payload, list):
        for block in payload:
            if isinstance(block, dict):
                events.extend(block.get("events", []))
    return events


def _normalize_game(description: str) -> str:
    if " @ " not in description:
        return description.strip()
    away_name, home_name = [part.strip() for part in description.split(" @ ", 1)]
    away = TEAM_NAME_TO_ABBR.get(away_name, away_name)
    home = TEAM_NAME_TO_ABBR.get(home_name, home_name)
    return f"{away}@{home}"


def _parse_player_team(text: str) -> tuple[str, str] | None:
    match = PLAYER_TEAM_RE.match(text.strip())
    if not match:
        return None
    return match.group("player").strip(), match.group("team").strip()


def _opponent(game: str, team: str) -> str:
    if "@" not in game:
        return ""
    away, home = game.split("@", 1)
    if team == away:
        return home
    if team == home:
        return away
    return ""


def _parse_american(value: Any) -> int | None:
    if value is None:
        return None
    text = str(value).strip().upper()
    if text in {"EVEN", "EV"}:
        return 100
    try:
        return int(text.replace("+", ""))
    except ValueError:
        return None


def _base_prop(date: str, game: str, player: str, team: str, prop_type: str, side: str, line: float, odds: int) -> dict[str, Any]:
    return {
        "date": date,
        "game": game,
        "player": player,
        "team": team,
        "opponent": _opponent(game, team),
        "prop_type": prop_type,
        "side": side,
        "line": line,
        "odds_american": odds,
        "book": "bovada",
    }


def _total_market_subject(description: str) -> tuple[str, str, str] | None:
    for label, prop_type in sorted(TOTAL_MARKETS.items(), key=lambda item: len(item[0]), reverse=True):
        prefix = f"{label} - "
        if description.startswith(prefix):
            parsed = _parse_player_team(description[len(prefix) :])
            if parsed is None:
                return None
            player, team = parsed
            return player, team, prop_type
    return None


def _parse_total_market(date: str, game: str, market: dict[str, Any]) -> list[dict[str, Any]]:
    subject = _total_market_subject(str(market.get("description", "")))
    if subject is None:
        return []
    player, team, prop_type = subject
    props: list[dict[str, Any]] = []
    for outcome in market.get("outcomes", []):
        if outcome.get("status") != "O":
            continue
        side = str(outcome.get("description", "")).lower()
        if side not in {"over", "under"}:
            continue
        price = outcome.get("price", {})
        handicap = price.get("handicap")
        odds = _parse_american(price.get("american"))
        if handicap is None or odds is None:
            continue
        props.append(_base_prop(date, game, player, team, prop_type, side, float(handicap), odds))
    return props


def _parse_result_market(date: str, game: str, market: dict[str, Any]) -> list[dict[str, Any]]:
    market_type = RESULT_MARKETS.get(str(market.get("description", "")))
    if market_type is None:
        return []
    prop_type, line = market_type
    props: list[dict[str, Any]] = []
    for outcome in market.get("outcomes", []):
        if outcome.get("status") != "O":
            continue
        parsed = _parse_player_team(str(outcome.get("description", "")))
        price = outcome.get("price", {})
        odds = _parse_american(price.get("american"))
        if parsed is None or odds is None:
            continue
        player, team = parsed
        props.append(_base_prop(date, game, player, team, prop_type, "over", line, odds))
    return props


def parse_bovada_props(payload: Any, date: str) -> list[dict[str, Any]]:
    props: list[dict[str, Any]] = []
    for event in _iter_events(payload):
        game = _normalize_game(str(event.get("description", "")))
        for display_group in event.get("displayGroups", []):
            for market in display_group.get("markets", []):
                if market.get("status") != "O":
                    continue
                props.extend(_parse_total_market(date, game, market))
                props.extend(_parse_result_market(date, game, market))
    return props


def audit_bovada_payload(payload: Any, date: str) -> BovadaAudit:
    props = parse_bovada_props(payload, date)
    pitcher_props = [prop for prop in props if str(prop.get("prop_type", "")).startswith("pitcher_")]
    batter_props = [prop for prop in props if str(prop.get("prop_type", "")).startswith("batter_")]
    pitcher_pair_keys = {
        (prop["game"], prop["player"], prop["prop_type"], prop["line"])
        for prop in pitcher_props
        if prop.get("side") in {"over", "under"}
    }
    unknown_open_markets = 0
    skipped_outcomes = 0
    for event in _iter_events(payload):
        game = _normalize_game(str(event.get("description", "")))
        for display_group in event.get("displayGroups", []):
            for market in display_group.get("markets", []):
                if market.get("status") != "O":
                    continue
                parsed = _parse_total_market(date, game, market) + _parse_result_market(date, game, market)
                if not parsed:
                    unknown_open_markets += 1
                    continue
                open_outcomes = [outcome for outcome in market.get("outcomes", []) if outcome.get("status") == "O"]
                skipped_outcomes += max(len(open_outcomes) - len(parsed), 0)
    return BovadaAudit(
        props_parsed=len(props),
        pitcher_props=len(pitcher_props),
        pitcher_pairs=len(pitcher_pair_keys),
        batter_props=len(batter_props),
        unknown_open_markets=unknown_open_markets,
        skipped_outcomes=skipped_outcomes,
    )


def fetch_bovada_props(date: str, cache: FetchCache) -> tuple[list[dict[str, Any]], object]:
    url = os.environ.get("BOVADA_MLB_URL", DEFAULT_BOVADA_MLB_URL)
    result = fetch_json(url, source="bovada", timeout=30)
    props = parse_bovada_props(result.payload, date) if result.status == "ok" else []
    audit = audit_bovada_payload(result.payload, date) if result.status == "ok" else BovadaAudit(0, 0, 0, 0, 0, 0)
    notes = f"Bovada JSON fetched; {len(props)} props parsed" if result.status == "ok" else result.notes
    record = cache.write_json(FetchResult(result.source, result.url, result.status, result.payload, notes), "props")
    cache.write_processed_json(props, "bovada-props")
    cache.write_processed_json(audit.to_dict(), "bovada-audit")
    return props, record
