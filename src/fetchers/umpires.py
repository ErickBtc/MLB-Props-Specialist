from __future__ import annotations


def umpire_adjustment(zone: str, prop_type: str) -> int:
    if prop_type == "pitcher_strikeouts" and zone == "wide":
        return 4
    if prop_type == "pitcher_strikeouts" and zone == "tight":
        return 1
    return 2
