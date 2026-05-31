import pandas as pd

from src.grade import actual_result_for_prop, auto_grade_frame, grade_row, profit_for_result
from src.fetchers.mlb_stats import normalize_boxscore_player_results
from src.models import TRACKER_COLUMNS


def test_profit_for_win_negative_odds():
    assert profit_for_result(stake_u=3, odds_american=-110, wlp="W") == 2.727


def test_profit_for_loss():
    assert profit_for_result(stake_u=3, odds_american=-110, wlp="L") == -3.0


def test_profit_for_push():
    assert profit_for_result(stake_u=3, odds_american=-110, wlp="P") == 0.0


def test_grade_row_over_win():
    row = pd.Series({"side": "over", "line": 5.5, "stake_u": 3, "odds_american": -110})
    graded = grade_row(row, actual_result=6)
    assert graded["wlp"] == "W"
    assert graded["profit_u"] == 2.727


def test_grade_row_uses_mxn_stake_for_fixed_stake_profit():
    row = pd.Series({"side": "over", "line": 1.5, "stake_u": 2, "stake_mxn": 500, "odds_american": 120})

    graded = grade_row(row, actual_result=2, unit_mxn=100.0)

    assert graded["wlp"] == "W"
    assert graded["profit_mxn"] == 600.0
    assert graded["profit_u"] == 6.0


def test_normalize_boxscore_player_results_extracts_pitching_and_batting():
    payload = {
        "teams": {
            "away": {
                "players": {
                    "ID1": {
                        "person": {"fullName": "Example Pitcher"},
                        "stats": {"pitching": {"strikeOuts": 6, "hits": 4, "baseOnBalls": 2, "earnedRuns": 1, "inningsPitched": "5.2"}},
                    }
                }
            },
            "home": {
                "players": {
                    "ID2": {
                        "person": {"fullName": "Example Batter"},
                        "stats": {"batting": {"hits": 2, "totalBases": 5, "homeRuns": 1, "rbi": 3, "runs": 1, "stolenBases": 1}},
                    }
                }
            },
        }
    }

    results = normalize_boxscore_player_results(payload)

    assert results["Example Pitcher"]["pitcher_strikeouts"] == 6.0
    assert results["Example Pitcher"]["pitcher_outs"] == 17.0
    assert results["Example Batter"]["batter_hits_runs_rbis"] == 6.0
    assert results["Example Batter"]["batter_total_bases"] == 5.0


def test_actual_result_for_prop_returns_supported_metric():
    player_results = {"Example Batter": {"batter_total_bases": 5.0}}
    row = pd.Series({"player": "Example Batter", "prop_type": "batter_total_bases"})

    assert actual_result_for_prop(row, player_results) == 5.0


def test_actual_result_for_prop_matches_player_names_without_accents():
    player_results = {"José Ramírez": {"batter_total_bases": 3.0}}
    row = pd.Series({"player": "Jose Ramirez", "prop_type": "batter_total_bases"})

    assert actual_result_for_prop(row, player_results) == 3.0


def test_auto_grade_frame_voids_accent_normalized_batter_dnp():
    frame = pd.DataFrame(
        [
            {
                "date": "2026-05-23",
                "player": "Carlos Narvaez",
                "prop_type": "batter_total_bases",
                "side": "over",
                "line": 1.5,
                "odds_american": 120,
                "stake_u": 0.0,
                "stake_mxn": 0.0,
                "status": "WATCH",
                "wlp": "",
            }
        ]
    )
    player_results = {"Carlos Narváez": {"_batter_appeared": 0.0, "_pitcher_appeared": 0.0}}

    graded = auto_grade_frame(frame, player_results, unit_mxn=100.0, date="2026-05-23")

    assert graded.loc[0, "result"] == "DNP"
    assert graded.loc[0, "wlp"] == "P"
    assert graded.loc[0, "error_label"] == "DNP-VOID"


def test_auto_grade_frame_updates_bet_and_watch_only():
    frame = pd.DataFrame(
        [
            {"date": "2026-05-20", "player": "Example Pitcher", "prop_type": "pitcher_strikeouts", "side": "over", "line": 5.5, "odds_american": -110, "stake_u": 2.0, "stake_mxn": 200.0, "status": "BET", "wlp": ""},
            {"date": "2026-05-20", "player": "Example Batter", "prop_type": "batter_total_bases", "side": "over", "line": 1.5, "odds_american": 120, "stake_u": 0.0, "stake_mxn": 0.0, "status": "WATCH", "wlp": ""},
            {"date": "2026-05-20", "player": "Ignored Batter", "prop_type": "batter_hits", "side": "over", "line": 0.5, "odds_american": 120, "stake_u": 0.0, "stake_mxn": 0.0, "status": "NO BET", "wlp": ""},
        ]
    )
    player_results = {
        "Example Pitcher": {"pitcher_strikeouts": 6.0},
        "Example Batter": {"batter_total_bases": 1.0},
        "Ignored Batter": {"batter_hits": 1.0},
    }

    graded = auto_grade_frame(frame, player_results, unit_mxn=100.0)

    assert list(graded["wlp"]) == ["W", "L", ""]
    assert list(graded["result"]) == [6.0, 1.0, ""]
    assert list(graded["profit_u"]) == [1.818, 0.0, ""]
    assert list(graded["profit_mxn"]) == [181.82, 0.0, ""]


def test_auto_grade_frame_respects_requested_date():
    frame = pd.DataFrame(
        [
            {"date": "2026-05-20", "player": "Example Pitcher", "prop_type": "pitcher_strikeouts", "side": "over", "line": 5.5, "odds_american": -110, "stake_u": 2.0, "stake_mxn": 200.0, "status": "BET", "wlp": ""},
            {"date": "2026-05-21", "player": "Example Pitcher", "prop_type": "pitcher_strikeouts", "side": "over", "line": 5.5, "odds_american": -110, "stake_u": 2.0, "stake_mxn": 200.0, "status": "BET", "wlp": ""},
        ]
    )

    graded = auto_grade_frame(frame, {"Example Pitcher": {"pitcher_strikeouts": 6.0}}, unit_mxn=100.0, date="2026-05-20")

    assert list(graded["wlp"]) == ["W", ""]


def test_auto_grade_frame_pays_fixed_mxn_stake():
    frame = pd.DataFrame(
        [
            {
                "date": "2026-05-24",
                "player": "Example Batter",
                "prop_type": "batter_total_bases",
                "side": "over",
                "line": 1.5,
                "odds_american": 120,
                "stake_u": 2.0,
                "stake_mxn": 500.0,
                "status": "BET",
                "wlp": "",
            },
        ]
    )

    graded = auto_grade_frame(frame, {"Example Batter": {"batter_total_bases": 2.0}}, unit_mxn=100.0, date="2026-05-24")

    assert graded.loc[0, "profit_mxn"] == 600.0
    assert graded.loc[0, "profit_u"] == 6.0


def test_auto_grade_frame_voids_batter_with_no_plate_appearance():
    payload = {
        "teams": {
            "away": {
                "players": {
                    "ID1": {
                        "person": {"fullName": "Example Batter"},
                        "stats": {"batting": {}},
                    }
                }
            },
            "home": {"players": {}},
        }
    }
    frame = pd.DataFrame(
        [
            {
                "date": "2026-05-24",
                "player": "Example Batter",
                "prop_type": "batter_total_bases",
                "side": "over",
                "line": 1.5,
                "odds_american": 120,
                "stake_u": 2.0,
                "stake_mxn": 500.0,
                "status": "BET",
                "wlp": "",
            },
        ]
    )

    graded = auto_grade_frame(frame, normalize_boxscore_player_results(payload), unit_mxn=100.0, date="2026-05-24")

    assert graded.loc[0, "result"] == "DNP"
    assert graded.loc[0, "wlp"] == "P"
    assert graded.loc[0, "profit_mxn"] == 0.0
    assert graded.loc[0, "error_label"] == "DNP-VOID"


def test_run_auto_grades_bet_and_watch_trackers_with_mlb_fetchers(monkeypatch, tmp_path):
    from src import grade

    tracker = pd.DataFrame(
        [
            {
                "date": "2026-05-20",
                "game": "NYY@BOS",
                "player": "Example Pitcher",
                "team": "NYY",
                "opponent": "BOS",
                "prop_type": "pitcher_strikeouts",
                "side": "over",
                "line": 5.5,
                "odds_american": -110,
                "book": "bovada",
                "stake_u": 2.0,
                "stake_mxn": 200.0,
                "model_prob": 0.6,
                "fair_odds_decimal": 1.66,
                "fair_odds_american": -150,
                "ev_pct": 9.0,
                "quant_score": 60,
                "market_external_score": 8,
                "total_score": 68,
                "tier": "LEAN PROP",
                "status": "BET",
                "result": "",
                "wlp": "",
                "profit_u": "",
                "profit_mxn": "",
                "bankroll_post_mxn": "",
                "error_label": "",
                "clv": "",
                "source_coverage": "bovada,mlb_stats",
                "notes": "",
            }
        ],
        columns=TRACKER_COLUMNS,
    )
    tracker.to_csv(tmp_path / "props_tracker.csv", index=False)
    watch = tracker.copy()
    watch.loc[0, "player"] = "Example Batter"
    watch.loc[0, "prop_type"] = "batter_total_bases"
    watch.loc[0, "line"] = 1.5
    watch.loc[0, "odds_american"] = 120
    watch.loc[0, "stake_u"] = 0.0
    watch.loc[0, "stake_mxn"] = 0.0
    watch.loc[0, "tier"] = "WATCH"
    watch.loc[0, "status"] = "WATCH"
    watch.to_csv(tmp_path / "watch_props_tracker.csv", index=False)

    monkeypatch.setattr(grade, "fetch_schedule", lambda date, cache: ([{"game_pk": 12345}], object()))
    monkeypatch.setattr(
        grade,
        "fetch_boxscore",
        lambda game_pk, cache: (
            {
                "Example Pitcher": {"pitcher_strikeouts": 6.0},
                "Example Batter": {"batter_total_bases": 1.0},
            },
            object(),
        ),
    )

    exit_code = grade.run(["--date", "2026-05-20", "--auto", "--project-root", str(tmp_path)])

    bet_frame = pd.read_csv(tmp_path / "props_tracker.csv")
    watch_frame = pd.read_csv(tmp_path / "watch_props_tracker.csv")
    assert exit_code == 0
    assert bet_frame.loc[0, "result"] == 6.0
    assert bet_frame.loc[0, "wlp"] == "W"
    assert watch_frame.loc[0, "result"] == 1.0
    assert watch_frame.loc[0, "wlp"] == "L"
    assert watch_frame.loc[0, "profit_mxn"] == 0.0
