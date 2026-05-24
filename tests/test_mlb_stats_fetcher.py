import json
from pathlib import Path

from src.fetchers.mlb_stats import (
    build_people_hitting_stats_url,
    build_schedule_url,
    normalize_hitter_season_stats,
    normalize_roster_players,
    normalize_schedule,
    team_abbreviation,
)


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


def test_team_abbreviation_falls_back_to_team_id():
    assert team_abbreviation({"id": 113, "name": "Cincinnati Reds"}) == "CIN"
    assert team_abbreviation({"id": 143, "name": "Philadelphia Phillies"}) == "PHI"


def test_normalize_roster_players_keys_names_without_accents():
    payload = {
        "roster": [
            {"person": {"id": 665742, "fullName": "Jeremy Peña"}},
            {"person": {"id": 592450, "fullName": "Aaron Judge"}},
        ]
    }

    players = normalize_roster_players(payload)

    assert players["jeremy pena"] == {"player_id": 665742, "player": "Jeremy Peña", "active_roster": True}
    assert players["aaron judge"]["player_id"] == 592450


def test_build_people_hitting_stats_url_batches_ids():
    url = build_people_hitting_stats_url([592450, 665742], "2026")

    assert "statsapi.mlb.com/api/v1/people" in url
    assert "personIds=592450,665742" in url
    assert "group=[hitting]" in url
    assert "season=2026" in url


def test_normalize_hitter_season_stats_extracts_core_counts():
    payload = {
        "people": [
            {
                "id": 592450,
                "fullName": "Aaron Judge",
                "stats": [
                    {
                        "group": {"displayName": "hitting"},
                        "splits": [
                            {
                                "stat": {
                                    "gamesPlayed": 50,
                                    "plateAppearances": 220,
                                    "atBats": 180,
                                    "hits": 60,
                                    "totalBases": 120,
                                    "homeRuns": 18,
                                    "rbi": 45,
                                    "runs": 42,
                                    "stolenBases": 4,
                                    "ops": "1.050",
                                    "slg": ".667",
                                }
                            }
                        ],
                    }
                ],
            }
        ]
    }

    stats = normalize_hitter_season_stats(payload)

    assert stats[592450]["player"] == "Aaron Judge"
    assert stats[592450]["plate_appearances"] == 220.0
    assert stats[592450]["total_bases"] == 120.0
    assert stats[592450]["home_runs"] == 18.0
    assert stats[592450]["slugging"] == 0.667
