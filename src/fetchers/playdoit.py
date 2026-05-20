from __future__ import annotations

import os
import re
from typing import Any

from bs4 import BeautifulSoup

from src.fetchers.base import FetchCache, FetchResult


TEAM_NAME_TO_ABBR = {
    "New York Yankees": "NYY",
    "Boston Red Sox": "BOS",
}

PROP_NAME_TO_TYPE = {
    "Strikeouts": "pitcher_strikeouts",
    "Outs Recorded": "pitcher_outs",
    "Hits Allowed": "pitcher_hits_allowed",
    "Walks": "pitcher_walks",
    "Earned Runs": "pitcher_earned_runs",
}


def _normalize_game(text: str) -> str:
    if " @ " not in text:
        return text.strip()
    away_name, home_name = [part.strip() for part in text.split(" @ ", 1)]
    return f"{TEAM_NAME_TO_ABBR.get(away_name, away_name)}@{TEAM_NAME_TO_ABBR.get(home_name, home_name)}"


def _extract_market(market_text: str) -> tuple[str, str] | None:
    for label, prop_type in PROP_NAME_TO_TYPE.items():
        if market_text.endswith(label):
            player = market_text[: -len(label)].strip()
            return player, prop_type
    return None


def _parse_button(text: str) -> tuple[str, float, int] | None:
    match = re.match(r"^(Over|Under)\s+([0-9]+(?:\.[0-9]+)?)\s+([+-][0-9]+)$", text.strip(), re.IGNORECASE)
    if not match:
        return None
    side = match.group(1).lower()
    line = float(match.group(2))
    odds = int(match.group(3))
    return side, line, odds


def parse_playdoit_props(html: str, date: str) -> list[dict[str, Any]]:
    soup = BeautifulSoup(html, "html.parser")
    props: list[dict[str, Any]] = []
    for event in soup.select('[data-testid="event"]'):
        game_node = event.find("span")
        game = _normalize_game(game_node.get_text(" ", strip=True)) if game_node else ""
        market_nodes = event.select(".market")
        for market_node in market_nodes:
            market = _extract_market(market_node.get_text(" ", strip=True))
            if market is None:
                continue
            player, prop_type = market
            sibling = market_node.find_next_sibling()
            while sibling is not None and "market" not in sibling.get("class", []):
                if sibling.name == "button":
                    parsed = _parse_button(sibling.get_text(" ", strip=True))
                    if parsed is not None:
                        side, line, odds = parsed
                        props.append(
                            {
                                "date": date,
                                "game": game,
                                "player": player,
                                "prop_type": prop_type,
                                "side": side,
                                "line": line,
                                "odds_american": odds,
                                "book": "playdoit",
                            }
                        )
                sibling = sibling.find_next_sibling()
    return props


def is_unusable_playdoit_html(html: str) -> bool:
    lower = html.lower()
    cloudflare_block = "cloudflare" in lower and ("5xx" in lower or "click to reveal" in lower)
    missing_app_root = "playdoit.mx" in lower and "data-testid=\"event\"" not in lower and "strikeouts" not in lower
    return cloudflare_block or missing_app_root


def fetch_playdoit_props(date: str, cache: FetchCache) -> tuple[list[dict[str, Any]], object]:
    url = os.environ.get("PLAYDOIT_URL", "https://sportsbook.playdoit.mx/")
    try:
        from playwright.sync_api import sync_playwright

        headless = os.environ.get("PLAYDOIT_BROWSER_HEADLESS", "false").lower() == "true"
        with sync_playwright() as playwright:
            browser = playwright.chromium.launch(headless=headless)
            page = browser.new_page()
            page.goto(url, wait_until="networkidle", timeout=60000)
            html = page.content()
            browser.close()
        if is_unusable_playdoit_html(html):
            result = FetchResult("playdoit", url, "error", html, "PlayDoIt page fetched but no usable props board was exposed")
            record = cache.write_text(result, "props-error", suffix="html")
            cache.write_processed_json([], "playdoit-props")
            return [], record
        result = FetchResult("playdoit", url, "ok", html, "PlayDoIt browser page fetched")
        record = cache.write_text(result, "props", suffix="html")
        props = parse_playdoit_props(html, date)
        cache.write_processed_json(props, "playdoit-props")
        return props, record
    except Exception as exc:
        result = FetchResult("playdoit", url, "error", str(exc), "PlayDoIt browser fetch failed")
        record = cache.write_text(result, "props-error", suffix="txt")
        cache.write_processed_json([], "playdoit-props")
        return [], record
