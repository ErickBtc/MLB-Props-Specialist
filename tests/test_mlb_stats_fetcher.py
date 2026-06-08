import json
from pathlib import Path

from src.fetchers.mlb_stats import (
    build_people_hitting_stats_url,
    build_schedule_url,
    build_team_hitting_splits_url,
    normalize_hitter_season_stats,
    normalize_pitcher_splits,
    normalize_roster_players,
    normalize_schedule,
    normalize_team_hitting_splits,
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


def test_build_people_hitting_stats_url_requests_handedness_splits():
    url = build_people_hitting_stats_url([592450], "2026")

    assert "type=[season,statSplits]" in url
    assert "sitCodes=[vl,vr]" in url


def test_normalize_hitter_season_stats_captures_bat_side_and_splits():
    payload = {
        "people": [
            {
                "id": 592450,
                "fullName": "Aaron Judge",
                "batSide": {"code": "R"},
                "stats": [
                    {
                        "group": {"displayName": "hitting"},
                        "type": {"displayName": "season"},
                        "splits": [
                            {
                                "stat": {
                                    "plateAppearances": 261,
                                    "atBats": 220,
                                    "hits": 53,
                                    "totalBases": 114,
                                    "homeRuns": 17,
                                    "rbi": 40,
                                    "runs": 38,
                                    "stolenBases": 5,
                                    "ops": "1.000",
                                    "slg": ".600",
                                }
                            }
                        ],
                    },
                    {
                        "group": {"displayName": "hitting"},
                        "type": {"displayName": "statSplits"},
                        "splits": [
                            {"split": {"code": "vl"}, "stat": {"plateAppearances": 76, "atBats": 65, "hits": 14, "totalBases": 30, "homeRuns": 5, "rbi": 10, "strikeOuts": 18, "baseOnBalls": 8, "ops": ".850"}},
                            {"split": {"code": "vr"}, "stat": {"plateAppearances": 185, "atBats": 155, "hits": 39, "totalBases": 84, "homeRuns": 12, "rbi": 30, "strikeOuts": 45, "baseOnBalls": 20, "ops": ".920"}},
                        ],
                    },
                ],
            }
        ]
    }

    stats = normalize_hitter_season_stats(payload)
    row = stats[592450]

    assert row["bat_side"] == "R"
    assert row["plate_appearances"] == 261.0
    assert row["split_vl"]["pa"] == 76.0
    assert row["split_vl"]["at_bats"] == 65.0
    assert row["split_vr"]["hits"] == 39.0
    assert row["split_vr"]["total_bases"] == 84.0
    assert row["split_vr"]["strikeouts"] == 45.0
    assert row["split_vr"]["walks"] == 20.0
    assert row["split_vr"]["ops"] == 0.920


def test_normalize_pitcher_splits_parses_hand_and_rates():
    payload = {
        "people": [
            {
                "id": 682243,
                "fullName": "Bryce Miller",
                "pitchHand": {"code": "R"},
                "stats": [
                    {
                        "group": {"displayName": "pitching"},
                        "type": {"displayName": "statSplits"},
                        "splits": [
                            {"split": {"code": "vl"}, "stat": {"atBats": 37, "battersFaced": 39, "avg": ".162", "slg": ".216", "ops": ".421", "strikeOuts": 9, "baseOnBalls": 2, "homeRuns": 0}},
                            {"split": {"code": "vr"}, "stat": {"atBats": 38, "battersFaced": 40, "avg": ".237", "slg": ".421", "ops": ".677", "strikeOuts": 11, "baseOnBalls": 1, "homeRuns": 2}},
                        ],
                    }
                ],
            }
        ]
    }

    splits = normalize_pitcher_splits(payload)

    assert splits[682243]["pitch_hand"] == "R"
    assert splits[682243]["split_vl"]["avg"] == 0.162
    assert splits[682243]["split_vr"]["bf"] == 40.0
    assert splits[682243]["split_vr"]["hr"] == 2.0


def test_normalize_team_hitting_splits_computes_rates():
    payload = {
        "stats": [
            {
                "splits": [
                    {"split": {"code": "vl"}, "stat": {"plateAppearances": 800, "strikeOuts": 160, "baseOnBalls": 80, "homeRuns": 32, "avg": ".250", "obp": ".330", "slg": ".440", "ops": ".770"}},
                    {"split": {"code": "vr"}, "stat": {"plateAppearances": 1600, "strikeOuts": 400, "baseOnBalls": 160, "homeRuns": 60, "avg": ".240", "obp": ".320", "slg": ".420", "ops": ".740"}},
                ]
            }
        ]
    }

    splits = normalize_team_hitting_splits(payload)

    assert round(splits["vl"]["k_pct"], 3) == 0.200
    assert round(splits["vr"]["bb_pct"], 3) == 0.100
    assert splits["vl"]["ops"] == 0.770


def test_build_team_hitting_splits_url():
    url = build_team_hitting_splits_url(147, "2026")

    assert "teams/147/stats" in url
    assert "stats=statSplits" in url
    assert "sitCodes=vl,vr" in url
    assert "group=hitting" in url
