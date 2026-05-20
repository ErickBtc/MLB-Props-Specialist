import json
from pathlib import Path

from src.fetchers.mlb_stats import build_schedule_url, normalize_schedule


def test_build_schedule_url():
    url = build_schedule_url("2026-05-20")
    assert "statsapi.mlb.com/api/v1/schedule" in url
    assert "sportId=1" in url
    assert "date=2026-05-20" in url
    assert "probablePitcher" in url


def test_normalize_schedule():
    payload = json.loads(Path("tests/fixtures/mlb_schedule.json").read_text())
    games = normalize_schedule(payload)

    assert games == [
        {
            "date": "2026-05-20",
            "game_pk": 12345,
            "game": "NYY@BOS",
            "away_team": "NYY",
            "home_team": "BOS",
            "away_pitcher": "Away Pitcher",
            "away_pitcher_id": 111,
            "home_pitcher": "Home Pitcher",
            "home_pitcher_id": 222,
            "venue": "Fenway Park",
            "game_date_utc": "2026-05-20T23:10:00Z",
        }
    ]
