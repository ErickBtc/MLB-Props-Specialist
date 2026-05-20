from __future__ import annotations


def weather_adjustment(wind_mph: int, rain_pct: int, is_total_prop: bool) -> int:
    if rain_pct >= 70:
        return 0
    if is_total_prop and wind_mph > 15:
        return 0
    if wind_mph > 15:
        return 2
    return 4
