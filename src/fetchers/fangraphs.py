from __future__ import annotations


def build_fangraphs_pitcher_url(player_id: int) -> str:
    return f"https://www.fangraphs.com/players/{player_id}/stats?position=P"
