from src.models import SourceRecord
from src.pipeline import build_prop_candidates


def test_build_prop_candidates_scores_pitcher_edges():
    props = [
        {
            "date": "2026-05-20",
            "game": "PIT@STL",
            "player": "Carmen Mlodzinski",
            "team": "PIT",
            "opponent": "STL",
            "prop_type": "pitcher_strikeouts",
            "side": "over",
            "line": 4.5,
            "odds_american": 120,
            "book": "bovada",
        },
        {
            "date": "2026-05-20",
            "game": "PIT@STL",
            "player": "Carmen Mlodzinski",
            "team": "PIT",
            "opponent": "STL",
            "prop_type": "pitcher_strikeouts",
            "side": "under",
            "line": 4.5,
            "odds_american": -160,
            "book": "bovada",
        },
    ]
    schedule = [
        {
            "game": "PIT@STL",
            "away_team": "PIT",
            "home_team": "STL",
            "away_pitcher": "Carmen Mlodzinski",
            "away_pitcher_id": 669387,
            "home_pitcher": "Michael McGreevy",
            "home_pitcher_id": 700241,
        }
    ]
    pitcher_stats = {
        669387: {
            "gamesStarted": 7,
            "inningsPitched": "45.0",
            "strikeoutsPer9Inn": "8.60",
            "walksPer9Inn": "3.20",
            "hitsPer9Inn": "9.80",
            "runsScoredPer9": "4.60",
            "era": "4.40",
            "whip": "1.44",
        }
    }

    candidates = build_prop_candidates(props, schedule, pitcher_stats)

    assert len(candidates) == 2
    over = next(candidate for candidate in candidates if candidate.side == "over")
    assert over.status == "BET"
    assert over.tier in {"PRIME PROP", "STRONG PROP", "LEAN PROP"}
    assert over.model_prob > 0.5
    assert over.ev_pct > 4
    assert over.fair_odds_american < over.odds_american
    assert over.stake_mxn == 1000
    assert over.source_coverage == "bovada,mlb_stats"
    assert "projection=" in over.notes


def test_run_fetch_scores_props_with_fetched_sources(monkeypatch, tmp_path):
    from src import main

    schedule = [
        {
            "game": "PIT@STL",
            "away_team": "PIT",
            "home_team": "STL",
            "away_pitcher": "Carmen Mlodzinski",
            "away_pitcher_id": 669387,
            "home_pitcher": "Michael McGreevy",
            "home_pitcher_id": 700241,
        }
    ]
    props = [
        {
            "date": "2026-05-20",
            "game": "PIT@STL",
            "player": "Carmen Mlodzinski",
            "team": "PIT",
            "opponent": "STL",
            "prop_type": "pitcher_strikeouts",
            "side": "over",
            "line": 4.5,
            "odds_american": 120,
            "book": "bovada",
        },
        {
            "date": "2026-05-20",
            "game": "PIT@STL",
            "player": "Carmen Mlodzinski",
            "team": "PIT",
            "opponent": "STL",
            "prop_type": "pitcher_strikeouts",
            "side": "under",
            "line": 4.5,
            "odds_american": -160,
            "book": "bovada",
        },
    ]
    source = SourceRecord("test", "https://example.test", "2026-05-20T12:00:00-06:00", "ok", "raw.json", "ok")

    monkeypatch.setattr(main, "fetch_schedule", lambda date, cache: (schedule, source))
    monkeypatch.setattr(main, "fetch_bovada_props", lambda date, cache: (props, source))
    monkeypatch.setattr(
        main,
        "fetch_pitcher_season_stats",
        lambda schedule, cache, season: (
            {
                669387: {
                    "gamesStarted": 7,
                    "inningsPitched": "45.0",
                    "strikeoutsPer9Inn": "8.60",
                    "walksPer9Inn": "3.20",
                    "hitsPer9Inn": "9.80",
                    "runsScoredPer9": "4.60",
                    "era": "4.40",
                    "whip": "1.44",
                }
            },
            [source],
        ),
    )

    exit_code = main.run(["--date", "2026-05-20", "--fetch", "--book", "bovada", "--project-root", str(tmp_path)])

    report = (tmp_path / "outputs" / "2026-05-20-props-report.md").read_text()
    assert exit_code == 0
    assert "- Props scored: 2" in report
    assert "Carmen Mlodzinski" in report
    assert "## Best Bets" in report
