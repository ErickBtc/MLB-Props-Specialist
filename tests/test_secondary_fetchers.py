from src.fetchers.fangraphs import build_fangraphs_pitcher_url
from src.fetchers.market import market_score_from_price_gap
from src.fetchers.news import build_news_queries
from src.fetchers.umpires import umpire_adjustment
from src.fetchers.weather import weather_adjustment


def test_fangraphs_url():
    url = build_fangraphs_pitcher_url(123)
    assert "fangraphs.com/players" in url
    assert "123" in url


def test_market_score_from_price_gap():
    assert market_score_from_price_gap(playdoit_odds=-110, consensus_odds=-130) == 6
    assert market_score_from_price_gap(playdoit_odds=-140, consensus_odds=-110) == 1


def test_weather_adjustment():
    assert weather_adjustment(wind_mph=16, rain_pct=10, is_total_prop=False) == 2
    assert weather_adjustment(wind_mph=5, rain_pct=75, is_total_prop=False) == 0


def test_umpire_adjustment():
    assert umpire_adjustment(zone="wide", prop_type="pitcher_strikeouts") == 4
    assert umpire_adjustment(zone="tight", prop_type="pitcher_strikeouts") == 1


def test_news_queries():
    queries = build_news_queries("Home Pitcher", "BOS", "2026-05-20")
    assert "Home Pitcher pitch count 2026-05-20" in queries
    assert "BOS lineup scratches 2026-05-20" in queries
