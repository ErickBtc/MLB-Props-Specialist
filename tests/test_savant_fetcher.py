from pathlib import Path

import pandas as pd

from src.fetchers.savant import build_statcast_csv_url, summarize_pitcher_statcast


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
