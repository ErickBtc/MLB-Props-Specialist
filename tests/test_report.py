from src.models import PropCandidate, SourceRecord
from src.report import render_daily_report


def _candidate(player: str, prop_type: str, status: str = "BET", stake_u: float = 2.0) -> PropCandidate:
    return PropCandidate(
        date="2026-05-20",
        game="NYY@BOS",
        player=player,
        team="BOS",
        opponent="NYY",
        prop_type=prop_type,
        side="over",
        line=1.5,
        odds_american=-110,
        book="bovada",
        model_prob=0.6,
        fair_odds_decimal=1.6667,
        fair_odds_american=-150,
        ev_pct=9.09,
        quant_score=64,
        market_external_score=16,
        total_score=80,
        tier="STRONG PROP" if status == "BET" else "WATCH",
        stake_u=stake_u if status == "BET" else 0,
        stake_mxn=500 if status == "BET" else 0,
        status=status,
        source_coverage="bovada,savant,mlb_stats",
        notes="Tier thresholds passed; projection=2.40 vs line=1.5; no_vig_prob=0.520",
    )


def test_render_daily_report_contains_required_sections():
    candidate = PropCandidate(
        date="2026-05-20",
        game="NYY@BOS",
        player="Home Pitcher",
        team="BOS",
        opponent="NYY",
        prop_type="pitcher_strikeouts",
        side="over",
        line=5.5,
        odds_american=-110,
        book="bovada",
        model_prob=0.6,
        fair_odds_decimal=1.6667,
        fair_odds_american=-150,
        ev_pct=9.09,
        quant_score=64,
        market_external_score=16,
        total_score=80,
        tier="PRIME PROP",
        stake_u=3,
        stake_mxn=1000,
        status="BET",
        source_coverage="bovada,savant,mlb_stats",
        notes="Strong K matchup",
    )
    source = SourceRecord(
        "bovada",
        "https://bovada.test",
        "2026-05-20T12:00:00-06:00",
        "ok",
        "data/raw/bovada.json",
        "page fetched",
    )

    report = render_daily_report("2026-05-20", [candidate], [source], slate_games=1, warnings=["Bovada snapshot is stale"])

    assert "# MLB Props Report - 2026-05-20" in report
    assert "## Best Bets" in report
    assert "## Props Ranking" in report
    assert "Home Pitcher" in report
    assert "$1,000 MXN" in report
    assert "## Warnings" in report
    assert "Bovada snapshot is stale" in report
    assert "## Source Log" in report


def test_render_daily_report_splits_pitcher_and_batter_best_bets_and_rankings():
    pitcher = _candidate("Home Pitcher", "pitcher_strikeouts")
    batter = _candidate("Home Batter", "batter_total_bases")

    report = render_daily_report("2026-05-20", [pitcher, batter], [], slate_games=1)

    assert "- Pitcher best bets: 1" in report
    assert "- Batter best bets: 1" in report
    assert "- Pitcher exposure: $500 MXN / $3,000 MXN" in report
    assert "- Batter exposure: $500 MXN / $900 MXN" in report
    assert "## Pitcher Props Ranking" in report
    assert "## Batter Props Ranking" in report
    assert "### Pitcher Props Best Bets" in report
    assert "### Batter Props Best Bets" in report
    assert "Home Pitcher" in report
    assert "Home Batter" in report
    assert "u / $" not in report


def test_best_bets_include_selection_rationale():
    candidate = PropCandidate(
        date="2026-05-20",
        game="NYY@BOS",
        player="Home Pitcher",
        team="BOS",
        opponent="NYY",
        prop_type="pitcher_strikeouts",
        side="over",
        line=5.5,
        odds_american=-110,
        book="bovada",
        model_prob=0.6,
        fair_odds_decimal=1.6667,
        fair_odds_american=-150,
        ev_pct=9.09,
        quant_score=64,
        market_external_score=16,
        total_score=80,
        tier="PRIME PROP",
        stake_u=3,
        stake_mxn=1000,
        status="BET",
        source_coverage="bovada,savant,mlb_stats",
        notes="Tier thresholds passed; projection=6.40 vs line=5.5; no_vig_prob=0.520",
    )

    report = render_daily_report("2026-05-20", [candidate], [], slate_games=1)

    assert "## Best Bets" in report
    assert "Rationale:" in report
    assert "model_prob=0.600" in report
    assert "EV=9.09%" in report
    assert "total_score=80.0" in report
    assert "Source coverage: bovada,savant,mlb_stats" in report
    assert "projection=6.40 vs line=5.5" in report
    assert "3.00u" not in report


def test_render_daily_report_separates_observe_rows_from_watchlist():
    watch = _candidate("Watch Pitcher", "pitcher_hits_allowed", status="WATCH")
    observe = _candidate("Unknown Batter", "batter_hits", status="OBSERVE")
    observe = PropCandidate(
        **{
            **observe.__dict__,
            "tier": "OBSERVE",
            "status": "OBSERVE",
            "notes": "missing batter context; observe_reason=missing_context",
        }
    )

    report = render_daily_report("2026-05-20", [watch, observe], [], slate_games=1)

    assert "## Watchlist" in report
    assert "- Watch Pitcher pitcher_hits_allowed" in report
    assert "## Observations" in report
    assert "- Unknown Batter batter_hits: missing batter context; observe_reason=missing_context" in report


def test_render_daily_report_includes_pre_bet_audit():
    bet = _candidate("Home Batter", "batter_total_bases")
    same_player_watch = PropCandidate(
        **{
            **bet.__dict__,
            "prop_type": "batter_hits",
            "status": "WATCH",
            "tier": "WATCH",
            "stake_u": 0.0,
            "stake_mxn": 0.0,
            "notes": "Tier thresholds passed; low_pa_sample_cap; Batter player-game cap reached; watch_reason=cap",
        }
    )
    pitcher_watch = _candidate("Away Pitcher", "pitcher_strikeouts", status="WATCH")
    pitcher_watch = PropCandidate(
        **{
            **pitcher_watch.__dict__,
            "notes": "Tier thresholds passed; starter_sample_cap; watch_reason=manual_watch",
        }
    )

    report = render_daily_report("2026-05-20", [bet, same_player_watch, pitcher_watch], [], slate_games=1)

    assert "## Pre-Bet Audit" in report
    assert "- Active BET count: 1 total / 0 pitcher / 1 batter" in report
    assert "- NYY@BOS / Home Batter: 1 BET" in report
    assert "- low_pa_sample_cap: 1" in report
    assert "- starter_sample_cap: 1" in report
    assert "- Displaced by caps: 1" in report
