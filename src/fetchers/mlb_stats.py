from __future__ import annotations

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
