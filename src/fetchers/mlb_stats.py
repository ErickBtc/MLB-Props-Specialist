from __future__ import annotations

from typing import Any

from src.fetchers.base import FetchCache, fetch_json


TEAM_ID_TO_ABBR = {
    108: "LAA",
    109: "ARI",
    110: "BAL",
    111: "BOS",
    112: "CHC",
    113: "CIN",
    114: "CLE",
    115: "COL",
    116: "DET",
    117: "HOU",
    118: "KC",
    119: "LAD",
    120: "WSH",
    121: "NYM",
    133: "ATH",
    134: "PIT",
    135: "SD",
    136: "SEA",
    137: "SF",
    138: "STL",
    139: "TB",
    140: "TEX",
    141: "TOR",
    142: "MIN",
    143: "PHI",
    144: "ATL",
    145: "CHW",
    146: "MIA",
    147: "NYY",
    158: "MIL",
}


def build_schedule_url(date: str) -> str:
    hydrate = "probablePitcher"
    return f"https://statsapi.mlb.com/api/v1/schedule?sportId=1&date={date}&hydrate={hydrate}"


def build_pitcher_season_stats_url(pitcher_id: int, season: str) -> str:
    return f"https://statsapi.mlb.com/api/v1/people/{pitcher_id}/stats?stats=season&group=pitching&season={season}"


def team_abbreviation(team: dict) -> str:
    if team.get("abbreviation"):
        return str(team["abbreviation"])
    team_id = team.get("id")
    if team_id in TEAM_ID_TO_ABBR:
        return TEAM_ID_TO_ABBR[team_id]
    return str(team.get("name", ""))


def normalize_schedule(payload: dict) -> list[dict]:
    games: list[dict] = []
    for date_block in payload.get("dates", []):
        date = date_block.get("date", "")
        for game in date_block.get("games", []):
            away = game.get("teams", {}).get("away", {})
            home = game.get("teams", {}).get("home", {})
            away_team = team_abbreviation(away.get("team", {}))
            home_team = team_abbreviation(home.get("team", {}))
            away_pitcher = away.get("probablePitcher", {})
            home_pitcher = home.get("probablePitcher", {})
            games.append(
                {
                    "date": date,
                    "game_pk": game.get("gamePk"),
                    "game": f"{away_team}@{home_team}",
                    "away_team": away_team,
                    "home_team": home_team,
                    "away_pitcher": away_pitcher.get("fullName", ""),
                    "away_pitcher_id": away_pitcher.get("id"),
                    "home_pitcher": home_pitcher.get("fullName", ""),
                    "home_pitcher_id": home_pitcher.get("id"),
                    "venue": game.get("venue", {}).get("name", ""),
                    "game_date_utc": game.get("gameDate", ""),
                }
            )
    return games


def fetch_schedule(date: str, cache: FetchCache) -> tuple[list[dict], object]:
    url = build_schedule_url(date)
    result = fetch_json(url, source="mlb_stats")
    record = cache.write_json(result, "schedule")
    games = normalize_schedule(result.payload) if result.status == "ok" else []
    cache.write_processed_json(games, "schedule")
    return games, record


def _probable_pitcher_ids(schedule: list[dict[str, Any]]) -> dict[int, str]:
    pitchers: dict[int, str] = {}
    for game in schedule:
        for side in ("away", "home"):
            pitcher_id = game.get(f"{side}_pitcher_id")
            pitcher_name = game.get(f"{side}_pitcher")
            if pitcher_id and pitcher_name:
                pitchers[int(pitcher_id)] = str(pitcher_name)
    return pitchers


def normalize_pitcher_season_stats(payload: dict[str, Any]) -> dict[str, Any]:
    stats = payload.get("stats", [])
    if not stats:
        return {}
    splits = stats[0].get("splits", [])
    if not splits:
        return {}
    return dict(splits[0].get("stat", {}))


def fetch_pitcher_season_stats(schedule: list[dict[str, Any]], cache: FetchCache, season: str) -> tuple[dict[int, dict[str, Any]], list[object]]:
    pitcher_stats: dict[int, dict[str, Any]] = {}
    records: list[object] = []
    for pitcher_id in sorted(_probable_pitcher_ids(schedule)):
        url = build_pitcher_season_stats_url(pitcher_id, season)
        result = fetch_json(url, source="mlb_stats", timeout=20)
        record = cache.write_json(result, f"pitcher-{pitcher_id}-season")
        records.append(record)
        if result.status == "ok":
            normalized = normalize_pitcher_season_stats(result.payload)
            if normalized:
                pitcher_stats[pitcher_id] = normalized
    cache.write_processed_json(pitcher_stats, "pitcher-season-stats")
    return pitcher_stats, records
