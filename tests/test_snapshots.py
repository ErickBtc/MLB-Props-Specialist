from src.fetchers.bovada import BovadaAudit
from src.models import PropCandidate, SourceRecord
from src.snapshots import build_candidate_snapshots


def test_build_candidate_snapshots_include_traceability_fields():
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
        book="bovada",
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
        source_coverage="bovada,mlb_stats",
        notes="Strong K matchup",
    )
    source = SourceRecord("bovada", "https://bovada.test", "2026-05-20T12:00:00-06:00", "ok", "raw.json", "ok")

    snapshots = build_candidate_snapshots([candidate], [source], BovadaAudit(10, 8, 4, 2, 0, 0), warnings=["warning"])

    assert len(snapshots) == 1
    assert snapshots[0]["candidate_id"]
    assert snapshots[0]["model_version"] == "mlb-props-v1"
    assert snapshots[0]["candidate"]["player"] == "Example Pitcher"
    assert snapshots[0]["source_timestamps"] == {"bovada": "2026-05-20T12:00:00-06:00"}
    assert snapshots[0]["coverage_metrics"]["props_parsed"] == 10
    assert snapshots[0]["warnings"] == ["warning"]
