import json

from src.config import load_config


def test_load_config_uses_defaults_when_file_is_missing(tmp_path):
    config = load_config(tmp_path / "missing-config.json")

    assert config.bankroll_unit_mxn == 100.0
    assert config.tier_stakes_u["PRIME PROP"] == 3.0
    assert config.tier_stakes_mxn["PRIME PROP"] == 1000.0
    assert config.tier_stakes_mxn["STRONG PROP"] == 500.0
    assert config.tier_stakes_mxn["LEAN PROP"] == 300.0
    assert config.caps.daily_u == 8.0
    assert config.caps.pitcher_daily_u == 4.0
    assert config.caps.batter_daily_u == 4.0
    assert config.caps.pitcher_daily_mxn == 3000.0
    assert config.caps.batter_daily_mxn == 900.0
    assert config.caps.max_daily_bets == 4
    assert config.caps.max_pitcher_bets == 2
    assert config.caps.max_batter_bets == 2
    assert config.caps.batter_beta_daily_pct == 0.25
    assert config.freshness.stale_max_minutes == 90
    assert config.freshness.coverage_drop_pct == 0.25


def test_load_config_overrides_nested_defaults(tmp_path):
    path = tmp_path / "config.json"
    path.write_text(
        json.dumps(
            {
                "bankroll_unit_mxn": 125,
                "tier_stakes_u": {"LEAN PROP": 0.5},
                "tier_stakes_mxn": {"LEAN PROP": 350},
                "caps": {
                    "daily_u": 10,
                    "pitcher_daily_u": 6,
                    "batter_daily_u": 4,
                    "pitcher_daily_mxn": 2500,
                    "batter_daily_mxn": 1200,
                    "max_daily_bets": 5,
                    "max_pitcher_bets": 3,
                    "max_batter_bets": 2,
                    "game_u": 2.5,
                },
                "freshness": {"stale_max_minutes": 60},
            }
        ),
        encoding="utf-8",
    )

    config = load_config(path)

    assert config.bankroll_unit_mxn == 125.0
    assert config.tier_stakes_u["PRIME PROP"] == 3.0
    assert config.tier_stakes_u["LEAN PROP"] == 0.5
    assert config.tier_stakes_mxn["PRIME PROP"] == 1000.0
    assert config.tier_stakes_mxn["LEAN PROP"] == 350.0
    assert config.caps.daily_u == 10.0
    assert config.caps.pitcher_daily_u == 6.0
    assert config.caps.batter_daily_u == 4.0
    assert config.caps.pitcher_daily_mxn == 2500.0
    assert config.caps.batter_daily_mxn == 1200.0
    assert config.caps.max_daily_bets == 5
    assert config.caps.max_pitcher_bets == 3
    assert config.caps.max_batter_bets == 2
    assert config.caps.game_u == 2.5
    assert config.caps.player_u == 3.0
    assert config.freshness.stale_max_minutes == 60
    assert config.freshness.coverage_drop_pct == 0.25
