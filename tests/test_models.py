from src.models import PropCandidate, SourceRecord


def test_prop_candidate_tracker_row():
    candidate = PropCandidate(
        date="2026-05-20",
        game="NYY@BOS",
        player="Example Pitcher",
        team="BOS",
        opponent="NYY",
        prop_type="pitcher_strikeouts",
        side="over",
        line=5.5,
        odds_american=-110,
        book="playdoit",
        model_prob=0.6,
        fair_odds_decimal=1.6667,
        fair_odds_american=-150,
        ev_pct=9.09,
        quant_score=64.0,
        market_external_score=16.0,
        total_score=80.0,
        tier="PRIME PROP",
        stake_u=3.0,
        stake_mxn=300.0,
        status="BET",
        source_coverage="playdoit,savant,mlb_stats",
        notes="Strong K matchup",
    )

    row = candidate.to_tracker_row()

    assert row["player"] == "Example Pitcher"
    assert row["prop_type"] == "pitcher_strikeouts"
    assert row["wlp"] == ""
    assert row["profit_mxn"] == ""
    assert row["source_coverage"] == "playdoit,savant,mlb_stats"


def test_source_record_dict():
    record = SourceRecord(
        source="mlb_stats",
        url="https://statsapi.mlb.com/api/v1/schedule?sportId=1",
        fetched_at="2026-05-20T12:00:00-06:00",
        status="ok",
        raw_path="data/raw/mlb_stats/2026-05-20-schedule.json",
        notes="schedule fetched",
    )

    assert record.to_dict()["status"] == "ok"
