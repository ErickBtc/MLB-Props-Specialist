from __future__ import annotations

from sot_survivor.models import DailyRanking, PlayerProjection, SourceRecord, SurvivorState


def test_public_models_round_trip_to_dict() -> None:
    source = SourceRecord(
        source="FBref",
        url="https://fbref.com",
        fetched_at="2026-06-05T00:00:00Z",
        status="ok",
        raw_path="data/raw/fbref.json",
        notes="",
    )
    projection = PlayerProjection(
        player_id="nor-erling-haaland",
        player_name="Erling Haaland",
        team="Norway",
        opponent="Iraq",
        match_id=44,
        kickoff_utc="2026-06-22T03:00:00Z",
        lineup_status="probable",
        expected_minutes=72.0,
        posterior_sot_per90=1.4,
        probability_at_least_one=0.68,
        estimated_popularity=0.21,
        future_value=0.52,
        win_score=0.61,
        source_health="ok",
        alerts=(),
        rationale="High shot volume.",
    )
    ranking = DailyRanking(
        date="2026-06-21",
        as_of="2026-06-21T12:00:00-06:00",
        recommended_player_id=projection.player_id,
        projections=(projection,),
        field_size=200,
        simulations=10_000,
    )
    state = SurvivorState(initial_field_size=200, current_field_size=200)

    assert source.to_dict()["source"] == "FBref"
    assert ranking.to_dict()["projections"][0]["player_name"] == "Erling Haaland"
    assert state.to_dict()["used_player_ids"] == []

