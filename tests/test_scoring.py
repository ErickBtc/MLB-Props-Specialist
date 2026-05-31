from src.scoring import (
    Coverage,
    ScoreInput,
    apply_daily_caps,
    classify_tier,
    score_prop,
)


def test_data_gate_blocks_missing_book_line():
    coverage = Coverage(has_book_line=False, has_pitcher_confirmed=True, has_stat_context=True, has_odds=True)
    result = score_prop(
        ScoreInput(
            projection_edge_pts=30,
            pitcher_skill_pts=20,
            matchup_pts=15,
            role_pts=10,
            recent_form_pts=5,
            price_pts=6,
            movement_pts=5,
            environment_pts=4,
            news_pts=3,
            timing_pts=2,
            ev_pct=12,
            prop_type="pitcher_strikeouts",
            player="Example Pitcher",
        ),
        coverage,
    )
    assert result.status == "NO BET"
    assert result.tier == "NO BET"
    assert "missing book line" in result.reason


def test_prime_prop_classification_is_temporarily_disabled():
    coverage = Coverage(has_book_line=True, has_pitcher_confirmed=True, has_stat_context=True, has_odds=True)
    result = score_prop(
        ScoreInput(
            projection_edge_pts=30,
            pitcher_skill_pts=18,
            matchup_pts=14,
            role_pts=8,
            recent_form_pts=4,
            price_pts=6,
            movement_pts=4,
            environment_pts=3,
            news_pts=2,
            timing_pts=2,
            ev_pct=9,
            prop_type="pitcher_strikeouts",
            player="Example Pitcher",
        ),
        coverage,
    )
    assert result.quant_score == 74
    assert result.market_external_score == 17
    assert result.total_score == 91
    assert result.tier == "STRONG PROP"
    assert result.stake_u == 2.0
    assert "prime_disabled" in result.reason


def test_low_quant_cannot_be_saved_by_market():
    coverage = Coverage(has_book_line=True, has_pitcher_confirmed=True, has_stat_context=True, has_odds=True)
    result = score_prop(
        ScoreInput(
            projection_edge_pts=30,
            pitcher_skill_pts=5,
            matchup_pts=5,
            role_pts=5,
            recent_form_pts=3,
            price_pts=6,
            movement_pts=5,
            environment_pts=4,
            news_pts=3,
            timing_pts=2,
            ev_pct=10,
            prop_type="pitcher_strikeouts",
            player="Example Pitcher",
        ),
        coverage,
    )
    assert result.tier == "NO BET"
    assert "Quant Score below tier floor" in result.reason


def test_data_gate_reports_missing_player_context_for_batter_props():
    coverage = Coverage(
        has_book_line=True,
        has_pitcher_confirmed=True,
        has_stat_context=True,
        has_odds=True,
        has_player_context=False,
    )
    result = score_prop(
        ScoreInput(
            projection_edge_pts=30,
            pitcher_skill_pts=20,
            matchup_pts=10,
            role_pts=8,
            recent_form_pts=5,
            price_pts=6,
            movement_pts=0,
            environment_pts=0,
            news_pts=0,
            timing_pts=0,
            ev_pct=12,
            prop_type="batter_total_bases",
            player="Example Batter",
        ),
        coverage,
    )
    assert result.status == "NO BET"
    assert "missing player context" in result.reason


def test_daily_caps_reduce_excess_to_watch():
    scored = [
        classify_tier(ev_pct=10, quant_score=70, market_external_score=15, prop_type="pitcher_strikeouts", player=f"P{i}")
        for i in range(4)
    ]
    capped = apply_daily_caps(scored, daily_cap_u=6.0, player_cap_u=3.0)
    assert sum(item.stake_u for item in capped) == 6.0
    assert capped[-1].tier == "WATCH"
