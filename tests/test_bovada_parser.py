import json
from pathlib import Path

from src.fetchers.bovada import parse_bovada_props


def test_parse_bovada_props_fixture():
    payload = json.loads(Path("tests/fixtures/bovada_mlb_props.json").read_text())

    props = parse_bovada_props(payload, date="2026-05-20")

    assert props == [
        {
            "date": "2026-05-20",
            "game": "TOR@NYY",
            "player": "Cam Schlittler",
            "team": "NYY",
            "opponent": "TOR",
            "prop_type": "pitcher_strikeouts",
            "side": "over",
            "line": 5.5,
            "odds_american": -150,
            "book": "bovada",
        },
        {
            "date": "2026-05-20",
            "game": "TOR@NYY",
            "player": "Cam Schlittler",
            "team": "NYY",
            "opponent": "TOR",
            "prop_type": "pitcher_strikeouts",
            "side": "under",
            "line": 5.5,
            "odds_american": 115,
            "book": "bovada",
        },
        {
            "date": "2026-05-20",
            "game": "TOR@NYY",
            "player": "Cam Schlittler",
            "team": "NYY",
            "opponent": "TOR",
            "prop_type": "pitcher_outs",
            "side": "over",
            "line": 16.5,
            "odds_american": 100,
            "book": "bovada",
        },
        {
            "date": "2026-05-20",
            "game": "TOR@NYY",
            "player": "Cam Schlittler",
            "team": "NYY",
            "opponent": "TOR",
            "prop_type": "pitcher_outs",
            "side": "under",
            "line": 16.5,
            "odds_american": -130,
            "book": "bovada",
        },
        {
            "date": "2026-05-20",
            "game": "TOR@NYY",
            "player": "Aaron Judge",
            "team": "NYY",
            "opponent": "TOR",
            "prop_type": "batter_home_runs",
            "side": "over",
            "line": 0.5,
            "odds_american": 240,
            "book": "bovada",
        },
        {
            "date": "2026-05-20",
            "game": "TOR@NYY",
            "player": "Aaron Judge",
            "team": "NYY",
            "opponent": "TOR",
            "prop_type": "batter_total_bases",
            "side": "over",
            "line": 1.5,
            "odds_american": 110,
            "book": "bovada",
        },
        {
            "date": "2026-05-20",
            "game": "TOR@NYY",
            "player": "Aaron Judge",
            "team": "NYY",
            "opponent": "TOR",
            "prop_type": "batter_total_bases",
            "side": "under",
            "line": 1.5,
            "odds_american": -145,
            "book": "bovada",
        },
    ]
