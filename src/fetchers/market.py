from __future__ import annotations


def market_score_from_price_gap(book_odds: int, consensus_odds: int | None) -> int:
    if consensus_odds is None:
        return 0
    gap = book_odds - consensus_odds
    if book_odds < 0 and consensus_odds < 0:
        gap = abs(consensus_odds) - abs(book_odds)
    if gap >= 15:
        return 6
    if gap >= 5:
        return 4
    if gap >= -10:
        return 2
    return 1
