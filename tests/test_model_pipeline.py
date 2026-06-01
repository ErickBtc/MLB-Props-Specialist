from src.models import SourceRecord
from src.models import PropCandidate
from src.pipeline import build_prop_candidates
from src.pipeline import apply_candidate_caps
from src.pipeline import build_batter_context
from src.pipeline import project_batter_prop
import src.pipeline as pipeline


def _bet_candidate(player: str, prop_type: str, total_score: float) -> PropCandidate:
    return PropCandidate(
        "2026-05-24",
        "NYY@BOS",
        player,
        "NYY",
        "BOS",
        prop_type,
        "over",
        1.5,
        110,
        "bovada",
        0.60,
        1.66,
        -150,
        20.0,
        65.0,
        8.0,
        total_score,
        "STRONG PROP",
        2.0,
        500.0,
        "BET",
        "bovada,mlb_stats",
        "Tier thresholds passed",
    )


def test_build_prop_candidates_scores_pitcher_edges():
    props = [
        {
            "date": "2026-05-20",
            "game": "PIT@STL",
            "player": "Carmen Mlodzinski",
            "team": "PIT",
            "opponent": "STL",
            "prop_type": "pitcher_strikeouts",
            "side": "over",
            "line": 4.5,
            "odds_american": 120,
            "book": "bovada",
        },
        {
            "date": "2026-05-20",
            "game": "PIT@STL",
            "player": "Carmen Mlodzinski",
            "team": "PIT",
            "opponent": "STL",
            "prop_type": "pitcher_strikeouts",
            "side": "under",
            "line": 4.5,
            "odds_american": -160,
            "book": "bovada",
        },
    ]
    schedule = [
        {
            "game": "PIT@STL",
            "away_team": "PIT",
            "home_team": "STL",
            "away_pitcher": "Carmen Mlodzinski",
            "away_pitcher_id": 669387,
            "home_pitcher": "Michael McGreevy",
            "home_pitcher_id": 700241,
        }
    ]
    pitcher_stats = {
        669387: {
            "gamesStarted": 7,
            "inningsPitched": "45.0",
            "strikeoutsPer9Inn": "8.60",
            "walksPer9Inn": "3.20",
            "hitsPer9Inn": "9.80",
            "runsScoredPer9": "4.60",
            "era": "4.40",
            "whip": "1.44",
        }
    }

    candidates = build_prop_candidates(props, schedule, pitcher_stats)

    assert len(candidates) == 2
    over = next(candidate for candidate in candidates if candidate.side == "over")
    assert over.status == "WATCH"
    assert over.tier == "WATCH"
    assert over.model_prob > 0.5
    assert over.ev_pct > 6
    assert over.fair_odds_american < over.odds_american
    assert over.stake_mxn == 0
    assert over.source_coverage == "bovada,mlb_stats"
    assert "projection=" in over.notes
    assert "starter_sample_cap" in over.notes


def test_limited_starter_sample_caps_strikeout_over_below_prime():
    props = [
        {
            "date": "2026-05-21",
            "game": "NYM@WSH",
            "player": "David Peterson",
            "team": "NYM",
            "opponent": "WSH",
            "prop_type": "pitcher_strikeouts",
            "side": "over",
            "line": 4.5,
            "odds_american": -115,
            "book": "bovada",
        },
        {
            "date": "2026-05-21",
            "game": "NYM@WSH",
            "player": "David Peterson",
            "team": "NYM",
            "opponent": "WSH",
            "prop_type": "pitcher_strikeouts",
            "side": "under",
            "line": 4.5,
            "odds_american": -115,
            "book": "bovada",
        },
    ]
    schedule = [
        {
            "game": "NYM@WSH",
            "away_team": "NYM",
            "home_team": "WSH",
            "away_pitcher": "David Peterson",
            "away_pitcher_id": 656849,
            "home_pitcher": "Cade Cavalli",
            "home_pitcher_id": 676917,
        }
    ]
    pitcher_stats = {
        656849: {
            "gamesStarted": 5,
            "inningsPitched": "43.1",
            "strikeoutsPer9Inn": "9.55",
            "walksPer9Inn": "3.53",
            "hitsPer9Inn": "10.59",
            "runsScoredPer9": "6.23",
            "era": "5.40",
            "whip": "1.57",
        }
    }

    candidates = build_prop_candidates(props, schedule, pitcher_stats)

    over = next(candidate for candidate in candidates if candidate.side == "over")
    assert over.status == "WATCH"
    assert over.tier == "WATCH"
    assert over.stake_u == 0.0
    assert "starter_sample_cap" in over.notes


def test_strikeout_overs_are_capped_to_lean_even_with_stable_sample():
    props = [
        {
            "date": "2026-05-21",
            "game": "NYM@WSH",
            "player": "Power Pitcher",
            "team": "NYM",
            "opponent": "WSH",
            "prop_type": "pitcher_strikeouts",
            "side": "over",
            "line": 4.5,
            "odds_american": 150,
            "book": "bovada",
        },
        {
            "date": "2026-05-21",
            "game": "NYM@WSH",
            "player": "Power Pitcher",
            "team": "NYM",
            "opponent": "WSH",
            "prop_type": "pitcher_strikeouts",
            "side": "under",
            "line": 4.5,
            "odds_american": -200,
            "book": "bovada",
        },
    ]
    schedule = [{"game": "NYM@WSH", "away_team": "NYM", "home_team": "WSH", "away_pitcher": "Power Pitcher", "away_pitcher_id": 1}]
    pitcher_stats = {1: {"gamesStarted": 12, "inningsPitched": "78.0", "strikeoutsPer9Inn": "12.00", "walksPer9Inn": "2.00", "hitsPer9Inn": "6.00", "runsScoredPer9": "3.00"}}

    candidates = build_prop_candidates(props, schedule, pitcher_stats)

    over = next(candidate for candidate in candidates if candidate.side == "over")
    assert over.tier == "LEAN PROP"
    assert over.stake_u == 1.0
    assert "strikeout_over_cap" in over.notes


def test_small_gap_hits_allowed_under_cannot_grade_above_lean():
    props = [
        {
            "date": "2026-05-21",
            "game": "TEST@HOME",
            "player": "Contact Manager",
            "team": "HOME",
            "opponent": "TEST",
            "prop_type": "pitcher_hits_allowed",
            "side": "over",
            "line": 4.5,
            "odds_american": -150,
            "book": "bovada",
        },
        {
            "date": "2026-05-21",
            "game": "TEST@HOME",
            "player": "Contact Manager",
            "team": "HOME",
            "opponent": "TEST",
            "prop_type": "pitcher_hits_allowed",
            "side": "under",
            "line": 4.5,
            "odds_american": 110,
            "book": "bovada",
        },
    ]
    schedule = [
        {
            "game": "TEST@HOME",
            "away_team": "TEST",
            "home_team": "HOME",
            "away_pitcher": "Other Pitcher",
            "away_pitcher_id": 1,
            "home_pitcher": "Contact Manager",
            "home_pitcher_id": 2,
        }
    ]
    pitcher_stats = {
        2: {
            "gamesStarted": 10,
            "inningsPitched": "70.0",
            "strikeoutsPer9Inn": "7.50",
            "walksPer9Inn": "2.00",
            "hitsPer9Inn": "5.00",
            "runsScoredPer9": "3.50",
            "era": "3.20",
            "whip": "1.05",
        }
    }

    candidates = build_prop_candidates(props, schedule, pitcher_stats)

    under = next(candidate for candidate in candidates if candidate.side == "under")
    assert under.tier in {"LEAN PROP", "NO BET"}
    assert under.stake_u <= 1.0
    if under.status == "BET":
        assert "hits_under_gap_cap" in under.notes


def test_game_team_and_cluster_caps_reduce_excess_to_watch():
    candidates = [
        PropCandidate("2026-05-20", "NYY@BOS", "Pitcher A", "NYY", "BOS", "pitcher_strikeouts", "over", 5.5, 100, "bovada", 0.6, 1.66, -150, 10, 70, 10, 80, "LEAN PROP", 1.0, 100, "BET", "bovada,mlb_stats", "ok"),
        PropCandidate("2026-05-20", "NYY@BOS", "Pitcher B", "NYY", "BOS", "pitcher_outs", "over", 16.5, 100, "bovada", 0.6, 1.66, -150, 10, 70, 10, 80, "LEAN PROP", 1.0, 100, "BET", "bovada,mlb_stats", "ok"),
        PropCandidate("2026-05-20", "NYY@BOS", "Pitcher A", "NYY", "BOS", "pitcher_walks", "under", 2.5, 100, "bovada", 0.6, 1.66, -150, 10, 70, 10, 80, "LEAN PROP", 1.0, 100, "BET", "bovada,mlb_stats", "ok"),
    ]

    capped = apply_candidate_caps(candidates, daily_cap_u=8.0, player_cap_u=3.0, game_cap_u=2.0, team_cap_u=2.0, correlated_cluster_cap_u=1.0, batter_beta_daily_pct=0.25)

    assert [candidate.status for candidate in capped].count("BET") == 2
    assert [candidate.status for candidate in capped].count("WATCH") == 1
    assert "Correlated cluster cap reached" in next(candidate.notes for candidate in capped if candidate.status == "WATCH")


def test_pitcher_and_batter_daily_mxn_caps_are_applied_independently():
    candidates = [
        _bet_candidate("Pitcher A", "pitcher_strikeouts", 90.0),
        _bet_candidate("Pitcher B", "pitcher_walks", 89.0),
        _bet_candidate("Pitcher C", "pitcher_outs", 88.0),
        _bet_candidate("Batter A", "batter_total_bases", 87.0),
        _bet_candidate("Batter B", "batter_hits_runs_rbis", 86.0),
        _bet_candidate("Batter C", "batter_hits", 85.0),
    ]

    capped = apply_candidate_caps(
        candidates,
        daily_cap_u=8.0,
        pitcher_daily_cap_u=4.0,
        batter_daily_cap_u=4.0,
        pitcher_daily_cap_mxn=1000.0,
        batter_daily_cap_mxn=1000.0,
        player_cap_u=10.0,
        game_cap_u=10.0,
        team_cap_u=10.0,
        correlated_cluster_cap_u=10.0,
    )

    pitcher_bets = [candidate for candidate in capped if candidate.status == "BET" and candidate.prop_type.startswith("pitcher_")]
    batter_bets = [candidate for candidate in capped if candidate.status == "BET" and candidate.prop_type.startswith("batter_")]
    pitcher_watch = [candidate for candidate in capped if candidate.status == "WATCH" and candidate.prop_type.startswith("pitcher_")]
    batter_watch = [candidate for candidate in capped if candidate.status == "WATCH" and candidate.prop_type.startswith("batter_")]

    assert sum(candidate.stake_mxn for candidate in pitcher_bets) == 1000.0
    assert sum(candidate.stake_mxn for candidate in batter_bets) == 1000.0
    assert len(pitcher_watch) == 1
    assert len(batter_watch) == 1
    assert "Pitcher daily stake cap reached" in pitcher_watch[0].notes
    assert "Batter daily stake cap reached" in batter_watch[0].notes


def test_daily_and_family_bet_count_caps_are_applied():
    candidates = [
        _bet_candidate("Pitcher A", "pitcher_strikeouts", 90.0),
        _bet_candidate("Pitcher B", "pitcher_walks", 89.0),
        _bet_candidate("Pitcher C", "pitcher_outs", 88.0),
        _bet_candidate("Batter A", "batter_total_bases", 87.0),
        _bet_candidate("Batter B", "batter_hits", 86.0),
        _bet_candidate("Batter C", "batter_total_bases", 85.0),
    ]

    capped = apply_candidate_caps(
        candidates,
        daily_cap_u=10.0,
        pitcher_daily_cap_mxn=5000.0,
        batter_daily_cap_mxn=5000.0,
        player_cap_u=10.0,
        game_cap_u=10.0,
        team_cap_u=10.0,
        correlated_cluster_cap_u=10.0,
        max_daily_bets=5,
        max_pitcher_bets=2,
        max_batter_bets=2,
    )

    bets = [candidate for candidate in capped if candidate.status == "BET"]
    watch = [candidate for candidate in capped if candidate.status == "WATCH"]
    assert len(bets) == 4
    assert len([candidate for candidate in bets if candidate.prop_type.startswith("pitcher_")]) == 2
    assert len([candidate for candidate in bets if candidate.prop_type.startswith("batter_")]) == 2
    assert any("Pitcher bet count cap reached" in candidate.notes for candidate in watch)
    assert any("Batter bet count cap reached" in candidate.notes for candidate in watch)


def test_batter_player_game_hard_cap_allows_only_one_bet():
    candidates = [
        _bet_candidate("Nelson Velazquez", "batter_total_bases", 90.0),
        _bet_candidate("Nelson Velazquez", "batter_hits", 89.0),
        _bet_candidate("Other Batter", "batter_total_bases", 88.0),
    ]

    capped = apply_candidate_caps(
        candidates,
        daily_cap_u=10.0,
        pitcher_daily_cap_mxn=5000.0,
        batter_daily_cap_mxn=5000.0,
        player_cap_u=10.0,
        game_cap_u=10.0,
        team_cap_u=10.0,
        correlated_cluster_cap_u=10.0,
        max_daily_bets=10,
        max_pitcher_bets=10,
        max_batter_bets=10,
    )

    nelson_bets = [candidate for candidate in capped if candidate.player == "Nelson Velazquez" and candidate.status == "BET"]
    nelson_watch = [candidate for candidate in capped if candidate.player == "Nelson Velazquez" and candidate.status == "WATCH"]
    assert len(nelson_bets) == 1
    assert len(nelson_watch) == 1
    assert "Batter player-game cap reached" in nelson_watch[0].notes


def test_batter_props_without_context_are_watch_and_never_prime():
    props = [
        {"date": "2026-05-20", "game": "TOR@NYY", "player": "Aaron Judge", "team": "NYY", "opponent": "TOR", "prop_type": "batter_total_bases", "side": "over", "line": 1.5, "odds_american": 110, "book": "bovada"},
        {"date": "2026-05-20", "game": "TOR@NYY", "player": "Aaron Judge", "team": "NYY", "opponent": "TOR", "prop_type": "batter_total_bases", "side": "under", "line": 1.5, "odds_american": -145, "book": "bovada"},
    ]

    candidates = build_prop_candidates(props, [], {})

    assert len(candidates) == 2
    assert {candidate.status for candidate in candidates} == {"OBSERVE"}
    assert all(candidate.tier != "PRIME PROP" for candidate in candidates)
    assert all(candidate.tier == "OBSERVE" for candidate in candidates)
    assert all("missing batter context" in candidate.notes for candidate in candidates)
    assert all("observe_reason=missing_context" in candidate.notes for candidate in candidates)


def test_project_batter_prop_uses_per_pa_rates():
    context = {
        "games_played": 50,
        "plate_appearances": 220,
        "hits": 60,
        "total_bases": 120,
        "home_runs": 18,
        "rbi": 45,
        "runs": 42,
        "stolen_bases": 4,
    }

    assert project_batter_prop("batter_hits", 0.5, context) == 1.2
    assert project_batter_prop("batter_total_bases", 1.5, context) == 2.4
    assert project_batter_prop("batter_hits_runs_rbis", 1.5, context) == 2.94


def test_build_batter_context_merges_roster_stats_and_savant_rows():
    rosters = {
        "NYY": {
            "aaron judge": {"player_id": 592450, "player": "Aaron Judge", "active_roster": True}
        }
    }
    hitter_stats = {
        592450: {
            "player": "Aaron Judge",
            "games_played": 50,
            "plate_appearances": 220,
            "hits": 60,
            "total_bases": 120,
            "home_runs": 18,
            "rbi": 45,
            "runs": 42,
            "stolen_bases": 4,
        }
    }
    savant_expected = {592450: {"est_woba": 0.43, "est_slg": 0.68}}
    savant_statcast = {592450: {"brl_percent": 18.4, "ev95percent": 56.0}}

    context = build_batter_context(rosters, hitter_stats, savant_expected, savant_statcast)

    judge = context[("NYY", "aaron judge")]
    assert judge["player_id"] == 592450
    assert judge["plate_appearances"] == 220
    assert judge["est_slg"] == 0.68
    assert judge["brl_percent"] == 18.4


def test_batter_total_bases_with_context_can_be_bet():
    props = [
        {"date": "2026-05-20", "game": "TOR@NYY", "player": "Aaron Judge", "team": "NYY", "opponent": "TOR", "prop_type": "batter_total_bases", "side": "over", "line": 1.5, "odds_american": 130, "book": "bovada"},
        {"date": "2026-05-20", "game": "TOR@NYY", "player": "Aaron Judge", "team": "NYY", "opponent": "TOR", "prop_type": "batter_total_bases", "side": "under", "line": 1.5, "odds_american": -170, "book": "bovada"},
    ]
    batter_context = {
        ("NYY", "aaron judge"): {
            "player_id": 592450,
            "active_roster": True,
            "games_played": 50,
            "plate_appearances": 220,
            "hits": 60,
            "total_bases": 120,
            "home_runs": 18,
            "rbi": 45,
            "runs": 42,
            "stolen_bases": 4,
            "est_woba": 0.43,
            "est_slg": 0.68,
            "brl_percent": 18.4,
            "ev95percent": 56.0,
        }
    }

    candidates = build_prop_candidates(props, [], {}, batter_context=batter_context)

    over = next(candidate for candidate in candidates if candidate.side == "over")
    assert over.status == "BET"
    assert over.tier == "LEAN PROP"
    assert "raw_model_prob=" in over.notes
    assert "adjusted_model_prob=" in over.notes
    assert over.ev_pct > 6
    assert over.source_coverage == "bovada,mlb_stats,baseball_savant"
    assert "projection=2.40 vs line=1.5" in over.notes
    assert "batter_prop_cap" in over.notes


def test_batter_hits_runs_rbis_is_watch_only_until_recalibrated():
    props = [
        {"date": "2026-05-20", "game": "TOR@NYY", "player": "Aaron Judge", "team": "NYY", "opponent": "TOR", "prop_type": "batter_hits_runs_rbis", "side": "over", "line": 1.5, "odds_american": 130, "book": "bovada"},
        {"date": "2026-05-20", "game": "TOR@NYY", "player": "Aaron Judge", "team": "NYY", "opponent": "TOR", "prop_type": "batter_hits_runs_rbis", "side": "under", "line": 1.5, "odds_american": -170, "book": "bovada"},
    ]
    batter_context = {
        ("NYY", "aaron judge"): {
            "player_id": 592450,
            "active_roster": True,
            "games_played": 50,
            "plate_appearances": 220,
            "hits": 60,
            "total_bases": 120,
            "home_runs": 18,
            "rbi": 45,
            "runs": 42,
            "stolen_bases": 4,
            "est_woba": 0.43,
            "est_slg": 0.68,
            "brl_percent": 18.4,
            "ev95percent": 56.0,
        }
    }

    candidates = build_prop_candidates(props, [], {}, batter_context=batter_context)

    over = next(candidate for candidate in candidates if candidate.side == "over")
    assert over.status == "WATCH"
    assert over.tier == "WATCH"
    assert "batter_hrr_watch_only" in over.notes


def test_batter_runs_and_rbis_are_watch_only_until_lineup_context_exists():
    props = [
        {"date": "2026-05-20", "game": "TOR@NYY", "player": "Aaron Judge", "team": "NYY", "opponent": "TOR", "prop_type": "batter_rbis", "side": "over", "line": 0.5, "odds_american": 180, "book": "bovada"},
        {"date": "2026-05-20", "game": "TOR@NYY", "player": "Aaron Judge", "team": "NYY", "opponent": "TOR", "prop_type": "batter_rbis", "side": "under", "line": 0.5, "odds_american": -230, "book": "bovada"},
        {"date": "2026-05-20", "game": "TOR@NYY", "player": "Aaron Judge", "team": "NYY", "opponent": "TOR", "prop_type": "batter_runs", "side": "over", "line": 0.5, "odds_american": 160, "book": "bovada"},
        {"date": "2026-05-20", "game": "TOR@NYY", "player": "Aaron Judge", "team": "NYY", "opponent": "TOR", "prop_type": "batter_runs", "side": "under", "line": 0.5, "odds_american": -210, "book": "bovada"},
    ]
    batter_context = {
        ("NYY", "aaron judge"): {
            "player_id": 592450,
            "active_roster": True,
            "games_played": 50,
            "plate_appearances": 220,
            "hits": 60,
            "total_bases": 120,
            "home_runs": 18,
            "rbi": 70,
            "runs": 72,
            "stolen_bases": 4,
            "est_woba": 0.43,
            "est_slg": 0.68,
            "brl_percent": 18.4,
            "ev95percent": 56.0,
        }
    }

    candidates = build_prop_candidates(props, [], {}, batter_context=batter_context)

    overs = [candidate for candidate in candidates if candidate.side == "over"]
    assert overs
    assert all(candidate.status == "WATCH" for candidate in overs)
    assert all("batter_context_market_watch_only" in candidate.notes for candidate in overs)


def test_2026_05_31_nelson_velazquez_cluster_moves_out_of_bet():
    props = [
        {"date": "2026-05-31", "game": "CHC@STL", "player": "Nelson Velazquez", "team": "STL", "opponent": "CHC", "prop_type": "batter_runs", "side": "over", "line": 0.5, "odds_american": 115, "book": "bovada"},
        {"date": "2026-05-31", "game": "CHC@STL", "player": "Nelson Velazquez", "team": "STL", "opponent": "CHC", "prop_type": "batter_rbis", "side": "over", "line": 0.5, "odds_american": 155, "book": "bovada"},
        {"date": "2026-05-31", "game": "CHC@STL", "player": "Nelson Velazquez", "team": "STL", "opponent": "CHC", "prop_type": "batter_rbis", "side": "over", "line": 1.5, "odds_american": 500, "book": "bovada"},
        {"date": "2026-05-31", "game": "CHC@STL", "player": "Nelson Velazquez", "team": "STL", "opponent": "CHC", "prop_type": "batter_hits_runs_rbis", "side": "over", "line": 1.5, "odds_american": 110, "book": "bovada"},
        {"date": "2026-05-31", "game": "CHC@STL", "player": "Nelson Velazquez", "team": "STL", "opponent": "CHC", "prop_type": "batter_hits_runs_rbis", "side": "under", "line": 1.5, "odds_american": -140, "book": "bovada"},
    ]
    batter_context = {
        ("STL", "nelson velazquez"): {
            "player_id": 676369,
            "active_roster": True,
            "games_played": 24,
            "plate_appearances": 80,
            "hits": 40,
            "total_bases": 80,
            "home_runs": 10,
            "rbi": 60,
            "runs": 40,
            "stolen_bases": 0,
        }
    }

    candidates = build_prop_candidates(props, [], {}, batter_context=batter_context)

    nelson = [candidate for candidate in candidates if candidate.player == "Nelson Velazquez"]
    assert nelson
    assert all(candidate.status != "BET" for candidate in nelson)
    assert all(candidate.stake_mxn == 0.0 for candidate in nelson)
    assert any(candidate.status == "WATCH" and "batter_hrr_watch_only" in candidate.notes for candidate in nelson)
    assert all(
        "single_sided_observe_only" in candidate.notes
        for candidate in nelson
        if candidate.prop_type in {"batter_runs", "batter_rbis"}
    )


def test_one_sided_batter_hits_are_observe_not_watch_or_bet():
    props = [
        {"date": "2026-05-20", "game": "TOR@NYY", "player": "Aaron Judge", "team": "NYY", "opponent": "TOR", "prop_type": "batter_hits", "side": "over", "line": 0.5, "odds_american": 105, "book": "bovada"},
    ]
    batter_context = {
        ("NYY", "aaron judge"): {
            "player_id": 592450,
            "active_roster": True,
            "games_played": 50,
            "plate_appearances": 220,
            "hits": 75,
            "total_bases": 130,
            "home_runs": 14,
            "rbi": 45,
            "runs": 42,
            "stolen_bases": 4,
            "est_woba": 0.42,
            "est_slg": 0.64,
            "brl_percent": 16.0,
            "ev95percent": 54.0,
        }
    }

    candidates = build_prop_candidates(props, [], {}, batter_context=batter_context)

    candidate = candidates[0]
    assert candidate.status == "OBSERVE"
    assert candidate.tier == "OBSERVE"
    assert "single_sided_observe_only" in candidate.notes


def test_high_variance_batter_markets_are_observe_only():
    props = [
        {"date": "2026-05-20", "game": "TOR@NYY", "player": "Aaron Judge", "team": "NYY", "opponent": "TOR", "prop_type": "batter_home_runs", "side": "over", "line": 0.5, "odds_american": 280, "book": "bovada"},
    ]
    batter_context = {
        ("NYY", "aaron judge"): {
            "player_id": 592450,
            "active_roster": True,
            "games_played": 50,
            "plate_appearances": 220,
            "hits": 60,
            "total_bases": 140,
            "home_runs": 24,
            "rbi": 55,
            "runs": 45,
            "stolen_bases": 4,
            "est_woba": 0.45,
            "est_slg": 0.72,
            "brl_percent": 24.0,
            "ev95percent": 60.0,
        }
    }

    candidates = build_prop_candidates(props, [], {}, batter_context=batter_context)

    candidate = candidates[0]
    assert candidate.status == "OBSERVE"
    assert candidate.tier == "OBSERVE"
    assert candidate.stake_u == 0.0
    assert "batter_high_variance_observe_only" in candidate.notes


def test_one_sided_batter_with_zero_projection_does_not_crash():
    props = [
        {"date": "2026-05-20", "game": "TOR@NYY", "player": "Bench Runner", "team": "NYY", "opponent": "TOR", "prop_type": "batter_stolen_bases", "side": "over", "line": 0.5, "odds_american": 900, "book": "bovada"},
    ]
    batter_context = {
        ("NYY", "bench runner"): {
            "player_id": 1,
            "active_roster": True,
            "games_played": 10,
            "plate_appearances": 20,
            "hits": 1,
            "total_bases": 1,
            "home_runs": 0,
            "rbi": 0,
            "runs": 1,
            "stolen_bases": 0,
        }
    }

    candidates = build_prop_candidates(props, [], {}, batter_context=batter_context)

    candidate = candidates[0]
    assert candidate.model_prob > 0.0
    assert candidate.status in {"NO BET", "OBSERVE"}


def test_batter_with_missing_context_stays_watch():
    props = [
        {"date": "2026-05-20", "game": "TOR@NYY", "player": "Unknown Batter", "team": "NYY", "opponent": "TOR", "prop_type": "batter_hits", "side": "over", "line": 0.5, "odds_american": 105, "book": "bovada"},
    ]

    candidates = build_prop_candidates(props, [], {}, batter_context={})

    candidate = candidates[0]
    assert candidate.status == "OBSERVE"
    assert candidate.tier == "OBSERVE"
    assert "missing batter context" in candidate.notes
    assert "observe_reason=missing_context" in candidate.notes


def test_calibrated_model_probability_applies_review_haircuts():
    assert pipeline.calibrated_model_probability(0.58) == 0.53
    assert pipeline.calibrated_model_probability(0.64) == 0.54
    assert pipeline.calibrated_model_probability(0.73) == 0.58


def test_candidate_notes_preserve_raw_and_adjusted_probability_for_staking():
    props = [
        {"date": "2026-05-20", "game": "NYY@BOS", "player": "Power Pitcher", "team": "NYY", "opponent": "BOS", "prop_type": "pitcher_hits_allowed", "side": "over", "line": 4.5, "odds_american": -105, "book": "bovada"},
        {"date": "2026-05-20", "game": "NYY@BOS", "player": "Power Pitcher", "team": "NYY", "opponent": "BOS", "prop_type": "pitcher_hits_allowed", "side": "under", "line": 4.5, "odds_american": -125, "book": "bovada"},
    ]
    schedule = [{"game": "NYY@BOS", "away_pitcher": "Power Pitcher", "away_pitcher_id": 1, "home_pitcher": "Other", "home_pitcher_id": 2}]
    pitcher_stats = {1: {"gamesStarted": 12, "inningsPitched": "78.0", "strikeoutsPer9Inn": "8.00", "walksPer9Inn": "2.00", "hitsPer9Inn": "10.00", "runsScoredPer9": "3.00"}}

    candidates = build_prop_candidates(props, schedule, pitcher_stats)

    over = next(candidate for candidate in candidates if candidate.side == "over")
    assert "raw_model_prob=" in over.notes
    assert "adjusted_model_prob=" in over.notes
    assert over.model_prob < 0.60


def test_low_sample_batter_is_watch_only():
    props = [
        {"date": "2026-05-20", "game": "TOR@NYY", "player": "Hot Rookie", "team": "NYY", "opponent": "TOR", "prop_type": "batter_total_bases", "side": "over", "line": 1.5, "odds_american": 180, "book": "bovada"},
        {"date": "2026-05-20", "game": "TOR@NYY", "player": "Hot Rookie", "team": "NYY", "opponent": "TOR", "prop_type": "batter_total_bases", "side": "under", "line": 1.5, "odds_american": -230, "book": "bovada"},
    ]
    batter_context = {
        ("NYY", "hot rookie"): {
            "player_id": 1,
            "active_roster": True,
            "games_played": 20,
            "plate_appearances": 80,
            "hits": 30,
            "total_bases": 70,
            "home_runs": 10,
            "rbi": 25,
            "runs": 24,
            "stolen_bases": 2,
            "est_woba": 0.48,
            "est_slg": 0.75,
            "brl_percent": 22.0,
            "ev95percent": 58.0,
        }
    }

    candidates = build_prop_candidates(props, [], {}, batter_context=batter_context)

    over = next(candidate for candidate in candidates if candidate.side == "over")
    assert over.status == "WATCH"
    assert over.tier == "WATCH"
    assert "low_pa_sample_cap" in over.notes


def test_missing_external_context_prevents_prime_even_with_large_pitcher_edge():
    props = [
        {"date": "2026-05-20", "game": "NYY@BOS", "player": "Power Pitcher", "team": "NYY", "opponent": "BOS", "prop_type": "pitcher_strikeouts", "side": "over", "line": 4.5, "odds_american": 150, "book": "bovada"},
        {"date": "2026-05-20", "game": "NYY@BOS", "player": "Power Pitcher", "team": "NYY", "opponent": "BOS", "prop_type": "pitcher_strikeouts", "side": "under", "line": 4.5, "odds_american": -200, "book": "bovada"},
    ]
    schedule = [{"game": "NYY@BOS", "away_pitcher": "Power Pitcher", "away_pitcher_id": 1, "home_pitcher": "Other", "home_pitcher_id": 2}]
    pitcher_stats = {1: {"gamesStarted": 12, "inningsPitched": "78.0", "strikeoutsPer9Inn": "12.00", "walksPer9Inn": "2.00", "hitsPer9Inn": "6.00", "runsScoredPer9": "3.00"}}

    candidates = build_prop_candidates(props, schedule, pitcher_stats)

    over = next(candidate for candidate in candidates if candidate.side == "over")
    assert over.tier != "PRIME PROP"
    assert "external_context_cap" in over.notes


def test_run_fetch_scores_props_with_fetched_sources(monkeypatch, tmp_path):
    from src import main

    schedule = [
        {
            "game": "PIT@STL",
            "away_team": "PIT",
            "home_team": "STL",
            "away_pitcher": "Carmen Mlodzinski",
            "away_pitcher_id": 669387,
            "home_pitcher": "Michael McGreevy",
            "home_pitcher_id": 700241,
        }
    ]
    props = [
        {
            "date": "2026-05-20",
            "game": "PIT@STL",
            "player": "Carmen Mlodzinski",
            "team": "PIT",
            "opponent": "STL",
            "prop_type": "pitcher_strikeouts",
            "side": "over",
            "line": 4.5,
            "odds_american": 120,
            "book": "bovada",
        },
        {
            "date": "2026-05-20",
            "game": "PIT@STL",
            "player": "Carmen Mlodzinski",
            "team": "PIT",
            "opponent": "STL",
            "prop_type": "pitcher_strikeouts",
            "side": "under",
            "line": 4.5,
            "odds_american": -160,
            "book": "bovada",
        },
    ]
    source = SourceRecord("test", "https://example.test", "2026-05-20T12:00:00-06:00", "ok", "raw.json", "ok")

    monkeypatch.setattr(main, "fetch_schedule", lambda date, cache: (schedule, source))
    monkeypatch.setattr(main, "fetch_bovada_props", lambda date, cache: (props, source))
    monkeypatch.setattr(
        main,
        "fetch_pitcher_season_stats",
        lambda schedule, cache, season: (
            {
                669387: {
                    "gamesStarted": 10,
                    "inningsPitched": "63.0",
                    "strikeoutsPer9Inn": "8.60",
                    "walksPer9Inn": "3.20",
                    "hitsPer9Inn": "9.80",
                    "runsScoredPer9": "4.60",
                    "era": "4.40",
                    "whip": "1.44",
                }
            },
            [source],
        ),
    )

    exit_code = main.run(["--date", "2026-05-20", "--fetch", "--book", "bovada", "--project-root", str(tmp_path)])

    report = (tmp_path / "outputs" / "2026-05-20-props-report.md").read_text()
    assert exit_code == 0
    assert "- Props scored: 2" in report
    assert "Carmen Mlodzinski" in report
    assert "## Best Bets" in report


def test_run_fetch_appends_tracker_and_writes_snapshots(monkeypatch, tmp_path):
    from src import main

    schedule = [
        {
            "game": "PIT@STL",
            "away_team": "PIT",
            "home_team": "STL",
            "away_pitcher": "Carmen Mlodzinski",
            "away_pitcher_id": 669387,
            "home_pitcher": "Michael McGreevy",
            "home_pitcher_id": 700241,
        }
    ]
    props = [
        {
            "date": "2026-05-20",
            "game": "PIT@STL",
            "player": "Carmen Mlodzinski",
            "team": "PIT",
            "opponent": "STL",
            "prop_type": "pitcher_strikeouts",
            "side": "over",
            "line": 4.5,
            "odds_american": 120,
            "book": "bovada",
        },
        {
            "date": "2026-05-20",
            "game": "PIT@STL",
            "player": "Carmen Mlodzinski",
            "team": "PIT",
            "opponent": "STL",
            "prop_type": "pitcher_strikeouts",
            "side": "under",
            "line": 4.5,
            "odds_american": -160,
            "book": "bovada",
        },
    ]
    source = SourceRecord("bovada", "https://example.test", "2026-05-20T12:00:00-06:00", "ok", "raw.json", "ok")

    monkeypatch.setattr(main, "fetch_schedule", lambda date, cache: (schedule, source))
    monkeypatch.setattr(main, "fetch_bovada_props", lambda date, cache: (props, source))
    monkeypatch.setattr(
        main,
        "fetch_pitcher_season_stats",
        lambda schedule, cache, season: (
            {
                669387: {
                    "gamesStarted": 10,
                    "inningsPitched": "63.0",
                    "strikeoutsPer9Inn": "8.60",
                    "walksPer9Inn": "3.20",
                    "hitsPer9Inn": "9.80",
                    "runsScoredPer9": "4.60",
                }
            },
            [source],
        ),
    )

    exit_code = main.run(["--date", "2026-05-20", "--fetch", "--append-tracker", "--project-root", str(tmp_path)])

    tracker = (tmp_path / "props_tracker.csv").read_text()
    snapshots = (tmp_path / "data" / "processed" / "2026-05-20-candidate-snapshots.json").read_text()
    assert exit_code == 0
    assert "Carmen Mlodzinski" in tracker
    assert "candidate_id" in snapshots


def test_run_fetch_scores_batter_props_with_fetched_context(monkeypatch, tmp_path):
    from src import main

    schedule = [
        {
            "game": "TOR@NYY",
            "away_team": "TOR",
            "home_team": "NYY",
            "away_pitcher": "Away Pitcher",
            "away_pitcher_id": 1,
            "home_pitcher": "Home Pitcher",
            "home_pitcher_id": 2,
        }
    ]
    props = [
        {"date": "2026-05-20", "game": "TOR@NYY", "player": "Aaron Judge", "team": "NYY", "opponent": "TOR", "prop_type": "batter_total_bases", "side": "over", "line": 1.5, "odds_american": 130, "book": "bovada"},
        {"date": "2026-05-20", "game": "TOR@NYY", "player": "Aaron Judge", "team": "NYY", "opponent": "TOR", "prop_type": "batter_total_bases", "side": "under", "line": 1.5, "odds_american": -170, "book": "bovada"},
    ]
    source = SourceRecord("test", "https://example.test", "2026-05-20T12:00:00-06:00", "ok", "raw.json", "ok")

    monkeypatch.setattr(main, "fetch_schedule", lambda date, cache: (schedule, source))
    monkeypatch.setattr(main, "fetch_bovada_props", lambda date, cache: (props, source))
    monkeypatch.setattr(main, "fetch_pitcher_season_stats", lambda schedule, cache, season: ({}, [source]))
    monkeypatch.setattr(
        main,
        "fetch_active_rosters",
        lambda season, teams, cache: (
            {"NYY": {"aaron judge": {"player_id": 592450, "player": "Aaron Judge", "active_roster": True}}},
            [source],
        ),
    )
    monkeypatch.setattr(
        main,
        "fetch_hitter_season_stats",
        lambda player_ids, cache, season: (
            {
                592450: {
                    "player": "Aaron Judge",
                    "games_played": 50,
                    "plate_appearances": 220,
                    "hits": 60,
                    "total_bases": 120,
                    "home_runs": 18,
                    "rbi": 45,
                    "runs": 42,
                    "stolen_bases": 4,
                }
            },
            [source],
        ),
    )
    monkeypatch.setattr(
        main,
        "fetch_batter_savant_metrics",
        lambda season, cache: (
            {
                "batting_expected": {592450: {"est_woba": 0.43, "est_slg": 0.68}},
                "batting_statcast": {592450: {"brl_percent": 18.4, "ev95percent": 56.0}},
            },
            [source],
        ),
    )

    exit_code = main.run(["--date", "2026-05-20", "--fetch", "--book", "bovada", "--project-root", str(tmp_path)])

    report = (tmp_path / "outputs" / "2026-05-20-props-report.md").read_text()
    assert exit_code == 0
    assert "Aaron Judge" in report
    assert "bovada,mlb_stats,baseball_savant" in report
