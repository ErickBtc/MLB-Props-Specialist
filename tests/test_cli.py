from __future__ import annotations

import json
from pathlib import Path

from sot_survivor.cli import main
from sot_survivor.models import PlayerProfile
from sot_survivor.storage import write_json


def seed_data(data_dir: Path) -> None:
    write_json(
        data_dir / "normalized" / "wc_repo" / "latest.json",
        {
            "source": {"repo": "/tmp/WC", "commit": "abc123", "dirty": False},
            "matches": [
                {
                    "match_id": 1,
                    "date": "2026-06-11",
                    "home": "England",
                    "away": "Croatia",
                    "venue": "metlife",
                    "kickoff_utc": "2026-06-11T19:00:00Z",
                    "stage": "groups",
                }
            ],
            "teams": {
                "England": {"elo": 2000, "aliases": ["ENG"]},
                "Croatia": {"elo": 1900, "aliases": ["CRO"]},
            },
            "venues": {"metlife": {"alt_m": 10}},
        },
    )
    profile = PlayerProfile(
        player_id="eng-bukayo-saka",
        name="Bukayo Saka",
        team="England",
        position="FW",
        club="Arsenal",
        nineties=30.0,
        shots=90.0,
        shots_on_target=34.0,
        seasons=("2024-2025", "2025-2026"),
        source_health="ok",
    )
    write_json(
        data_dir / "processed" / "player_profiles.json",
        [profile.to_dict()],
    )


def test_cli_context_rank_record_grade_update_and_review(tmp_path: Path) -> None:
    data_dir = tmp_path / "data"
    seed_data(data_dir)

    assert main(["--data-dir", str(data_dir), "context-template", "--date", "2026-06-11"]) == 0
    context_path = data_dir / "context" / "2026-06-11.json"
    payload = json.loads(context_path.read_text())
    payload["players"][0].update(
        {
            "lineup_status": "confirmed_starter",
            "source_health": "ok",
            "sources": ["https://example.test/lineup"],
        }
    )
    context_path.write_text(json.dumps(payload), encoding="utf-8")

    assert (
        main(
            [
                "--data-dir",
                str(data_dir),
                "rank",
                "--date",
                "2026-06-11",
                "--as-of",
                "2026-06-11T08:00:00-06:00",
                "--simulations",
                "200",
                "--seed",
                "7",
            ]
        )
        == 0
    )
    ranking_path = data_dir / "reports" / "daily" / "2026-06-11-ranking.json"
    first_ranking = json.loads(ranking_path.read_text())
    assert first_ranking["recommended_player_id"] == "eng-bukayo-saka"
    assert (
        main(
            [
                "--data-dir",
                str(data_dir),
                "rank",
                "--date",
                "2026-06-11",
                "--as-of",
                "2026-06-11T08:00:00-06:00",
                "--simulations",
                "200",
                "--seed",
                "7",
            ]
        )
        == 0
    )
    assert json.loads(ranking_path.read_text()) == first_ranking

    assert (
        main(
            [
                "--data-dir",
                str(data_dir),
                "record-pick",
                "--date",
                "2026-06-11",
                "--player",
                "eng-bukayo-saka",
            ]
        )
        == 0
    )
    assert (
        main(
            [
                "--data-dir",
                str(data_dir),
                "grade",
                "--date",
                "2026-06-11",
                "--regulation-sot",
                "1",
                "--extra-time-sot",
                "2",
                "--provider",
                "fifa_match_centre",
            ]
        )
        == 0
    )
    assert (
        main(
            [
                "--data-dir",
                str(data_dir),
                "update-field",
                "--date",
                "2026-06-11",
                "--survival-pct",
                "60",
            ]
        )
        == 0
    )
    assert main(["--data-dir", str(data_dir), "review", "--date", "2026-06-11"]) == 0

    state = json.loads((data_dir / "processed" / "survivor_state.json").read_text())
    assert state["current_field_size"] == 120
    assert state["picks"][0]["result"] == "SURVIVED"
    review = json.loads((data_dir / "reports" / "reviews" / "2026-06-11-review.json").read_text())
    assert review["recorded_pick"]["counted_sot"] == 1
    assert review["calibration"]["observations"] == 1
    assert 0 <= review["calibration"]["brier"] <= 1

    assert main(["--data-dir", str(data_dir), "recalibrate"]) == 0
    backtest = json.loads((data_dir / "reports" / "backtests" / "latest.json").read_text())
    calibration = json.loads(
        (data_dir / "processed" / "model_calibration.json").read_text()
    )
    assert backtest["historical_observations"] == 0
    assert backtest["live_observations"] == 1
    assert calibration["observations"] == 1
    assert "FW" in backtest["by_position"]


def test_rank_after_kickoff_returns_explicit_no_candidates(tmp_path: Path) -> None:
    data_dir = tmp_path / "data"
    seed_data(data_dir)
    main(["--data-dir", str(data_dir), "context-template", "--date", "2026-06-11"])

    exit_code = main(
        [
            "--data-dir",
            str(data_dir),
            "rank",
            "--date",
            "2026-06-11",
            "--as-of",
            "2026-06-11T14:00:00-06:00",
            "--simulations",
            "100",
        ]
    )

    assert exit_code == 2
    ranking = json.loads(
        (data_dir / "reports" / "daily" / "2026-06-11-ranking.json").read_text()
    )
    assert ranking["recommended_player_id"] is None
    assert "no_eligible_matches" in ranking["warnings"]


def test_cli_backtest_writes_metrics(tmp_path: Path) -> None:
    data_dir = tmp_path / "data"
    input_path = tmp_path / "historical.json"
    input_path.write_text(
        json.dumps(
            [
                {
                    "date": "2022-11-20",
                    "player_id": "p1",
                    "position": "FW",
                    "minutes": 90,
                    "sot": 1,
                },
                {
                    "date": "2022-11-24",
                    "player_id": "p1",
                    "position": "FW",
                    "minutes": 90,
                    "sot": 0,
                },
            ]
        ),
        encoding="utf-8",
    )

    assert (
        main(
            [
                "--data-dir",
                str(data_dir),
                "backtest",
                "--input",
                str(input_path),
            ]
        )
        == 0
    )
    metrics = json.loads((data_dir / "reports" / "backtests" / "latest.json").read_text())
    calibration = json.loads(
        (data_dir / "processed" / "model_calibration.json").read_text()
    )
    assert metrics["observations"] == 2
    assert 0 <= metrics["brier"] <= 1
    assert metrics["calibration"] == calibration
    assert calibration["observations"] == 2
