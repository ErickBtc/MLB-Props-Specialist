from pathlib import Path

from src.fetchers.playdoit import is_unusable_playdoit_html, parse_playdoit_props


def test_parse_playdoit_props_fixture():
    html = Path("tests/fixtures/playdoit_props.html").read_text()
    props = parse_playdoit_props(html, date="2026-05-20")

    assert props == [
        {
            "date": "2026-05-20",
            "game": "NYY@BOS",
            "player": "Home Pitcher",
            "prop_type": "pitcher_strikeouts",
            "side": "over",
            "line": 5.5,
            "odds_american": -110,
            "book": "playdoit",
        },
        {
            "date": "2026-05-20",
            "game": "NYY@BOS",
            "player": "Home Pitcher",
            "prop_type": "pitcher_strikeouts",
            "side": "under",
            "line": 5.5,
            "odds_american": -120,
            "book": "playdoit",
        },
        {
            "date": "2026-05-20",
            "game": "NYY@BOS",
            "player": "Home Pitcher",
            "prop_type": "pitcher_outs",
            "side": "over",
            "line": 17.5,
            "odds_american": 105,
            "book": "playdoit",
        },
        {
            "date": "2026-05-20",
            "game": "NYY@BOS",
            "player": "Home Pitcher",
            "prop_type": "pitcher_outs",
            "side": "under",
            "line": 17.5,
            "odds_american": -135,
            "book": "playdoit",
        },
    ]


def test_detects_unusable_cloudflare_html():
    html = "<html><title>Cloudflare</title><body>5xx error Click to reveal</body></html>"
    assert is_unusable_playdoit_html(html) is True
