from __future__ import annotations


def build_news_queries(player: str, team: str, date: str) -> list[str]:
    return [
        f"{player} pitch count {date}",
        f"{player} injury news {date}",
        f"{team} lineup scratches {date}",
    ]
