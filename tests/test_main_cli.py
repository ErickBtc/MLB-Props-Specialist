import pandas as pd

from src.main import build_arg_parser, run
from src.models import PropCandidate, SourceRecord


def _candidate(player: str, status: str) -> PropCandidate:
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
        tier="STRONG PROP" if status == "BET" else "WATCH",
        stake_u=2.0 if status == "BET" else 0.0,
        stake_mxn=500.0 if status == "BET" else 0.0,
        status=status,
        source_coverage="bovada,mlb_stats",
        notes="test candidate",
    )


def test_arg_parser():
    parser = build_arg_parser()
    args = parser.parse_args(["--date", "2026-05-20", "--book", "bovada"])
    assert args.date == "2026-05-20"
    assert args.book == "bovada"


def test_arg_parser_defaults_to_bovada():
    parser = build_arg_parser()
    args = parser.parse_args(["--date", "2026-05-20"])
    assert args.book == "bovada"


def test_run_without_fetch_creates_report(tmp_path):
    exit_code = run(["--date", "2026-05-20", "--book", "bovada", "--project-root", str(tmp_path)])
    report_path = tmp_path / "outputs" / "2026-05-20-props-report.md"

    assert exit_code == 0
    assert report_path.exists()
    assert "MLB Props Report - 2026-05-20" in report_path.read_text()


def test_run_fetch_reports_coverage_drop_warning(monkeypatch, tmp_path):
    from src import main

    previous_audit = tmp_path / "data" / "processed" / "2026-05-20-bovada-audit.json"
    previous_audit.parent.mkdir(parents=True)
    previous_audit.write_text('{"props_parsed": 10, "pitcher_props": 8, "pitcher_pairs": 4, "batter_props": 2, "unknown_open_markets": 0, "skipped_outcomes": 0}')
    source = SourceRecord("bovada", "https://example.test", "2026-05-20T12:00:00-06:00", "ok", "raw.json", "ok")
    props = [
        {"date": "2026-05-20", "game": "A@B", "player": f"Player {idx}", "team": "A", "opponent": "B", "prop_type": "batter_hits", "side": "over", "line": 0.5, "odds_american": 100, "book": "bovada"}
        for idx in range(7)
    ]

    monkeypatch.setattr(main, "fetch_schedule", lambda date, cache: ([], source))
    monkeypatch.setattr(main, "fetch_bovada_props", lambda date, cache: (props, source))
    monkeypatch.setattr(main, "fetch_pitcher_season_stats", lambda schedule, cache, season: ({}, []))

    exit_code = run(["--date", "2026-05-20", "--fetch", "--project-root", str(tmp_path)])

    report = (tmp_path / "outputs" / "2026-05-20-props-report.md").read_text()
    assert exit_code == 0
    assert "Bovada coverage dropped 30.0%" in report


def test_run_append_tracker_routes_bet_and_watch_candidates(monkeypatch, tmp_path):
    from src import main

    source = SourceRecord("bovada", "https://example.test", "2026-05-20T12:00:00-06:00", "ok", "raw.json", "ok")
    candidates = [_candidate("Bet Pitcher", "BET"), _candidate("Watch Pitcher", "WATCH")]

    monkeypatch.setattr(main, "fetch_schedule", lambda date, cache: ([], source))
    monkeypatch.setattr(main, "fetch_bovada_props", lambda date, cache: ([], source))
    monkeypatch.setattr(main, "fetch_pitcher_season_stats", lambda schedule, cache, season: ({}, []))
    monkeypatch.setattr(main, "build_prop_candidates", lambda *args, **kwargs: candidates)

    exit_code = run(["--date", "2026-05-20", "--fetch", "--append-tracker", "--project-root", str(tmp_path)])
    bet_frame = pd.read_csv(tmp_path / "props_tracker.csv")
    watch_frame = pd.read_csv(tmp_path / "watch_props_tracker.csv")

    assert exit_code == 0
    assert list(bet_frame["player"]) == ["Bet Pitcher"]
    assert list(bet_frame["status"]) == ["BET"]
    assert list(watch_frame["player"]) == ["Watch Pitcher"]
    assert list(watch_frame["status"]) == ["WATCH"]


def test_run_fetch_wires_split_pool_caps(monkeypatch, tmp_path):
    from src import main

    source = SourceRecord("bovada", "https://example.test", "2026-05-20T12:00:00-06:00", "ok", "raw.json", "ok")
    captured_kwargs = {}

    def capture_build(*args, **kwargs):
        captured_kwargs.update(kwargs)
        return []

    monkeypatch.setattr(main, "fetch_schedule", lambda date, cache: ([], source))
    monkeypatch.setattr(main, "fetch_bovada_props", lambda date, cache: ([], source))
    monkeypatch.setattr(main, "fetch_pitcher_season_stats", lambda schedule, cache, season: ({}, []))
    monkeypatch.setattr(main, "build_prop_candidates", capture_build)

    exit_code = run(["--date", "2026-05-20", "--fetch", "--project-root", str(tmp_path)])

    assert exit_code == 0
    assert captured_kwargs["daily_cap_u"] == 8.0
    assert captured_kwargs["pitcher_daily_cap_u"] == 4.0
    assert captured_kwargs["batter_daily_cap_u"] == 4.0
    assert captured_kwargs["pitcher_daily_cap_mxn"] == 3000.0
    assert captured_kwargs["batter_daily_cap_mxn"] == 900.0
    assert captured_kwargs["max_daily_bets"] == 4
    assert captured_kwargs["max_pitcher_bets"] == 2
    assert captured_kwargs["max_batter_bets"] == 2
