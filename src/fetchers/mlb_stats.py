from __future__ import annotations

from typing import Any
import unicodedata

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


def build_team_roster_url(team_id: int, season: str) -> str:
    return f"https://statsapi.mlb.com/api/v1/teams/{team_id}/roster?rosterType=active&season={season}"


def build_people_hitting_stats_url(player_ids: list[int], season: str) -> str:
    ids = ",".join(str(player_id) for player_id in player_ids)
    return f"https://statsapi.mlb.com/api/v1/people?personIds={ids}&hydrate=stats(group=[hitting],type=[season],season={season})"


def build_boxscore_url(game_pk: int) -> str:
    return f"https://statsapi.mlb.com/api/v1/game/{game_pk}/boxscore"


def team_abbreviation(team: dict) -> str:
    if team.get("abbreviation"):
        return str(team["abbreviation"])
    team_id = team.get("id")
    if team_id in TEAM_ID_TO_ABBR:
        return TEAM_ID_TO_ABBR[team_id]
    return str(team.get("name", ""))


def _normalize_name(value: str) -> str:
    normalized = unicodedata.normalize("NFKD", value)
    return "".join(char for char in normalized if not unicodedata.combining(char)).lower().strip()


def _float_stat(stats: dict[str, Any], key: str, default: float = 0.0) -> float:
    value = stats.get(key, default)
    try:
        return float(str(value).replace("%", ""))
    except (TypeError, ValueError):
        return default


def normalize_roster_players(payload: dict[str, Any]) -> dict[str, dict[str, Any]]:
    players: dict[str, dict[str, Any]] = {}
    for entry in payload.get("roster", []):
        person = entry.get("person", {})
        player_id = person.get("id")
        name = person.get("fullName")
        if not player_id or not name:
            continue
        players[_normalize_name(str(name))] = {
            "player_id": int(player_id),
            "player": str(name),
            "active_roster": True,
        }
    return players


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


def _first_hitting_stat(person: dict[str, Any]) -> dict[str, Any]:
    for stats_block in person.get("stats", []):
        group = stats_block.get("group", {}).get("displayName", "")
        if group and str(group).lower() != "hitting":
            continue
        splits = stats_block.get("splits", [])
        if splits:
            return dict(splits[0].get("stat", {}))
    return {}


def normalize_hitter_season_stats(payload: dict[str, Any]) -> dict[int, dict[str, Any]]:
    hitters: dict[int, dict[str, Any]] = {}
    for person in payload.get("people", []):
        player_id = person.get("id")
        if not player_id:
            continue
        raw = _first_hitting_stat(person)
        if not raw:
            continue
        hitters[int(player_id)] = {
            "player": str(person.get("fullName", "")),
            "games_played": _float_stat(raw, "gamesPlayed"),
            "plate_appearances": _float_stat(raw, "plateAppearances"),
            "at_bats": _float_stat(raw, "atBats"),
            "hits": _float_stat(raw, "hits"),
            "total_bases": _float_stat(raw, "totalBases"),
            "home_runs": _float_stat(raw, "homeRuns"),
            "rbi": _float_stat(raw, "rbi"),
            "runs": _float_stat(raw, "runs"),
            "stolen_bases": _float_stat(raw, "stolenBases"),
            "ops": _float_stat(raw, "ops"),
            "slugging": _float_stat(raw, "slg"),
        }
    return hitters


def _parse_innings_to_outs(value: Any) -> float:
    if value in (None, ""):
        return 0.0
    whole, _, fraction = str(value).partition(".")
    outs = int(whole) * 3
    if fraction == "1":
        outs += 1
    elif fraction == "2":
        outs += 2
    return float(outs)


def _float_boxscore_stat(stats: dict[str, Any], key: str) -> float:
    try:
        return float(stats.get(key, 0) or 0)
    except (TypeError, ValueError):
        return 0.0


def normalize_boxscore_player_results(payload: dict[str, Any]) -> dict[str, dict[str, float]]:
    results: dict[str, dict[str, float]] = {}
    for side in ("away", "home"):
        players = payload.get("teams", {}).get(side, {}).get("players", {})
        for player in players.values():
            name = player.get("person", {}).get("fullName", "")
            if not name:
                continue
            stats = player.get("stats", {})
            pitching = stats.get("pitching", {})
            batting = stats.get("batting", {})
            metrics: dict[str, float] = {
                "_pitcher_appeared": 1.0 if pitching else 0.0,
                "_batter_appeared": 1.0 if batting else 0.0,
            }
            if pitching:
                metrics.update(
                    {
                        "pitcher_strikeouts": _float_boxscore_stat(pitching, "strikeOuts"),
                        "pitcher_hits_allowed": _float_boxscore_stat(pitching, "hits"),
                        "pitcher_walks": _float_boxscore_stat(pitching, "baseOnBalls"),
                        "pitcher_earned_runs": _float_boxscore_stat(pitching, "earnedRuns"),
                        "pitcher_outs": _parse_innings_to_outs(pitching.get("inningsPitched")),
                    }
                )
            if batting:
                hits = _float_boxscore_stat(batting, "hits")
                runs = _float_boxscore_stat(batting, "runs")
                rbi = _float_boxscore_stat(batting, "rbi")
                metrics.update(
                    {
                        "batter_hits": hits,
                        "batter_total_bases": _float_boxscore_stat(batting, "totalBases"),
                        "batter_home_runs": _float_boxscore_stat(batting, "homeRuns"),
                        "batter_rbis": rbi,
                        "batter_runs": runs,
                        "batter_stolen_bases": _float_boxscore_stat(batting, "stolenBases"),
                        "batter_hits_runs_rbis": hits + runs + rbi,
                    }
                )
            results[str(name)] = metrics
    return results


def fetch_boxscore(game_pk: int, cache: FetchCache) -> tuple[dict[str, dict[str, float]], object]:
    url = build_boxscore_url(game_pk)
    result = fetch_json(url, source="mlb_stats", timeout=20)
    record = cache.write_json(result, f"boxscore-{game_pk}")
    normalized = normalize_boxscore_player_results(result.payload) if result.status == "ok" else {}
    cache.write_processed_json(normalized, f"boxscore-{game_pk}-results")
    return normalized, record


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


def fetch_active_rosters(season: str, teams: set[str], cache: FetchCache) -> tuple[dict[str, dict[str, dict[str, Any]]], list[object]]:
    team_to_id = {abbr: team_id for team_id, abbr in TEAM_ID_TO_ABBR.items()}
    rosters: dict[str, dict[str, dict[str, Any]]] = {}
    records: list[object] = []
    for team in sorted(teams):
        team_id = team_to_id.get(team)
        if not team_id:
            continue
        url = build_team_roster_url(team_id, season)
        result = fetch_json(url, source="mlb_stats", timeout=20)
        records.append(cache.write_json(result, f"active-roster-{team}"))
        if result.status == "ok":
            rosters[team] = normalize_roster_players(result.payload)
    cache.write_processed_json(rosters, "active-rosters")
    return rosters, records


def fetch_hitter_season_stats(player_ids: set[int], cache: FetchCache, season: str, chunk_size: int = 75) -> tuple[dict[int, dict[str, Any]], list[object]]:
    hitter_stats: dict[int, dict[str, Any]] = {}
    records: list[object] = []
    ordered_ids = sorted(int(player_id) for player_id in player_ids)
    for index in range(0, len(ordered_ids), chunk_size):
        chunk = ordered_ids[index : index + chunk_size]
        if not chunk:
            continue
        url = build_people_hitting_stats_url(chunk, season)
        result = fetch_json(url, source="mlb_stats", timeout=30)
        records.append(cache.write_json(result, f"hitter-season-{index // chunk_size + 1}"))
        if result.status == "ok":
            hitter_stats.update(normalize_hitter_season_stats(result.payload))
    cache.write_processed_json(hitter_stats, "hitter-season-stats")
    return hitter_stats, records
