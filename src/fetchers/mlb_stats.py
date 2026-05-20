from __future__ import annotations

from src.fetchers.base import FetchCache, fetch_json


def build_schedule_url(date: str) -> str:
    hydrate = "probablePitcher"
    return f"https://statsapi.mlb.com/api/v1/schedule?sportId=1&date={date}&hydrate={hydrate}"


def normalize_schedule(payload: dict) -> list[dict]:
    games: list[dict] = []
    for date_block in payload.get("dates", []):
        date = date_block.get("date", "")
        for game in date_block.get("games", []):
            away = game.get("teams", {}).get("away", {})
            home = game.get("teams", {}).get("home", {})
            away_team = away.get("team", {}).get("abbreviation", "")
            home_team = home.get("team", {}).get("abbreviation", "")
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
