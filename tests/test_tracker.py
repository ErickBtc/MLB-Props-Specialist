import pandas as pd

from src.models import PropCandidate, TRACKER_COLUMNS
from src.tracker import append_tracker_rows, tracker_key


def _candidate(player: str = "Example Pitcher", status: str = "BET") -> PropCandidate:
    return PropCandidate(
        date="2026-05-20",
        game="NYY@BOS",
        player=player,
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
        stake_u=3.0 if status == "BET" else 0.0,
        stake_mxn=300.0 if status == "BET" else 0.0,
        status=status,
        source_coverage="bovada,mlb_stats",
        notes="Strong K matchup",
    )


def test_tracker_key_uses_stable_pick_identity():
    candidate = _candidate()

    assert tracker_key(candidate.to_tracker_row()) == "2026-05-20|bovada|NYY@BOS|Example Pitcher|pitcher_strikeouts|over|5.5"


def test_append_tracker_rows_deduplicates_existing_picks(tmp_path):
    tracker_path = tmp_path / "props_tracker.csv"
    pd.DataFrame(columns=TRACKER_COLUMNS).to_csv(tracker_path, index=False)
    candidate = _candidate()

    first = append_tracker_rows(tracker_path, [candidate])
    second = append_tracker_rows(tracker_path, [candidate, _candidate("Other Pitcher", "WATCH")])
    frame = pd.read_csv(tracker_path)

    assert first.appended == 1
    assert first.skipped_existing == 0
    assert second.appended == 1
    assert second.skipped_existing == 1
    assert list(frame["player"]) == ["Example Pitcher", "Other Pitcher"]
    assert list(frame["status"]) == ["BET", "WATCH"]
