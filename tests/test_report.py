from src.models import PropCandidate, SourceRecord
from src.report import render_daily_report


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

    report = render_daily_report("2026-05-20", [candidate], [source], slate_games=1)

    assert "# MLB Props Report - 2026-05-20" in report
    assert "## Best Bets" in report
    assert "Home Pitcher" in report
    assert "$1,000 MXN" in report
    assert "## Source Log" in report
