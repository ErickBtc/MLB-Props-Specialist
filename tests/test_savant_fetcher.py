from pathlib import Path

import pandas as pd

from src.fetchers.savant import (
    build_expected_stats_url,
    build_statcast_csv_url,
    index_savant_rows,
    parse_savant_csv_rows,
    summarize_pitcher_statcast,
)


def test_build_statcast_csv_url():
    url = build_statcast_csv_url(pitcher_id=222, start_date="2026-04-20", end_date="2026-05-20")
    assert "baseballsavant.mlb.com/statcast_search/csv" in url
    assert "pitchers_lookup%5B%5D=222" in url
    assert "player_type=pitcher" in url


def test_summarize_pitcher_statcast():
    frame = pd.read_csv(Path("tests/fixtures/statcast_pitcher.csv"))
    summary = summarize_pitcher_statcast(frame, pitcher_id=222, pitcher_name="Home Pitcher")

    assert summary["pitcher_id"] == 222
    assert summary["pitcher_name"] == "Home Pitcher"
    assert summary["pitches"] == 5
    assert summary["swstr_pct"] == 40.0
    assert summary["csw_pct"] == 60.0
    assert summary["avg_velocity"] == 95.42


def test_build_expected_stats_url_for_batters():
    url = build_expected_stats_url("batter", "2026")

    assert "baseballsavant.mlb.com/leaderboard/expected_statistics" in url
    assert "type=batter" in url
    assert "year=2026" in url
    assert "csv=true" in url


def test_parse_and_index_savant_rows_normalizes_batter_csv():
    csv_text = (
        '\ufeff"last_name, first_name","player_id","pa","est_woba","est_slg","brl_percent"\n'
        '"Judge, Aaron","592450","220","0.430","0.680","18.4"\n'
    )

    rows = parse_savant_csv_rows(csv_text)
    indexed = index_savant_rows(rows)

    assert rows[0]["player_id"] == 592450
    assert rows[0]["pa"] == 220
    assert rows[0]["est_woba"] == 0.43
    assert indexed[592450]["est_slg"] == 0.68
