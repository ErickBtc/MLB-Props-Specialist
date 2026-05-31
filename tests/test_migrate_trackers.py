import pandas as pd
import pytest

from src.migrate_trackers import migrate_trackers
from src.models import TRACKER_COLUMNS


def _row(status: str, player: str, *, wlp: str = "", notes: str = "") -> dict:
    row = {column: "" for column in TRACKER_COLUMNS}
    row.update(
        {
            "date": "2026-05-20",
            "game": "NYY@BOS",
            "player": player,
            "team": "BOS",
            "opponent": "NYY",
            "prop_type": "pitcher_strikeouts",
            "side": "over",
            "line": 5.5,
            "odds_american": -110,
            "book": "bovada",
            "stake_u": 3.0 if status == "BET" else 0.0,
            "stake_mxn": 300.0 if status == "BET" else 0.0,
            "status": status,
            "wlp": wlp,
            "notes": notes,
        }
    )
    return row


def test_migrate_trackers_splits_statuses_and_deduplicates(tmp_path):
    bet = _row("BET", "Bet Pitcher")
    open_watch = _row("WATCH", "Watch Pitcher", notes="open")
    graded_watch = _row("WATCH", "Watch Pitcher", wlp="L", notes="graded")
    graded_watch["result"] = 3.0
    pd.DataFrame([bet, open_watch, graded_watch], columns=TRACKER_COLUMNS).to_csv(
        tmp_path / "props_tracker.csv", index=False
    )

    result = migrate_trackers(tmp_path)

    bets = pd.read_csv(tmp_path / "props_tracker.csv", keep_default_na=False)
    watch = pd.read_csv(tmp_path / "watch_props_tracker.csv", keep_default_na=False)
    assert result.input_rows == 3
    assert result.bet_rows == 1
    assert result.watch_rows == 1
    assert result.duplicates_removed == 1
    assert set(bets["status"]) == {"BET"}
    assert set(watch["status"]) == {"WATCH"}
    assert watch.iloc[0]["wlp"] == "L"
    assert watch.iloc[0]["notes"] == "graded"


def test_migrate_trackers_rejects_unsupported_status_before_writing(tmp_path):
    source = pd.DataFrame(
        [_row("BET", "Bet Pitcher"), _row("NO BET", "No Bet Pitcher")],
        columns=TRACKER_COLUMNS,
    )
    source.to_csv(tmp_path / "props_tracker.csv", index=False)

    with pytest.raises(ValueError, match="Unsupported tracker statuses"):
        migrate_trackers(tmp_path)

    unchanged = pd.read_csv(tmp_path / "props_tracker.csv", keep_default_na=False)
    assert list(unchanged["status"]) == ["BET", "NO BET"]
    assert not (tmp_path / "watch_props_tracker.csv").exists()


def test_migrate_trackers_preserves_watch_rows_when_rerun(tmp_path):
    pd.DataFrame(
        [_row("BET", "Bet Pitcher"), _row("WATCH", "Watch Pitcher")],
        columns=TRACKER_COLUMNS,
    ).to_csv(tmp_path / "props_tracker.csv", index=False)

    migrate_trackers(tmp_path)
    result = migrate_trackers(tmp_path)

    watch = pd.read_csv(tmp_path / "watch_props_tracker.csv", keep_default_na=False)
    assert result.input_rows == 2
    assert result.bet_rows == 1
    assert result.watch_rows == 1
    assert list(watch["player"]) == ["Watch Pitcher"]
