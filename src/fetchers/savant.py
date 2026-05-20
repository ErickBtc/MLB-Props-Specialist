from __future__ import annotations

from io import StringIO

import pandas as pd
import requests

from src.fetchers.base import FetchCache, FetchResult


def build_statcast_csv_url(pitcher_id: int, start_date: str, end_date: str) -> str:
    return (
        "https://baseballsavant.mlb.com/statcast_search/csv?"
        f"all=true&player_type=pitcher&hfPT=&hfAB=&hfGT=R%7CPO%7C&hfPR=&hfZ=&stadium=&hfBBL=&hfNewZones=&"
        f"hfPull=&hfC=&hfSea=2026%7C&hfSit=&player_event_sort=h_launch_speed&sort_col=pitches&"
        f"pitchers_lookup%5B%5D={pitcher_id}&hfOuts=&opponent=&pitcher_throws=&batter_stands=&"
        f"start_date={start_date}&end_date={end_date}"
    )


def summarize_pitcher_statcast(frame: pd.DataFrame, pitcher_id: int, pitcher_name: str) -> dict:
    pitcher_frame = frame[frame["pitcher"] == pitcher_id].copy()
    pitches = len(pitcher_frame)
    if pitches == 0:
        return {
            "pitcher_id": pitcher_id,
            "pitcher_name": pitcher_name,
            "pitches": 0,
            "swstr_pct": 0.0,
            "csw_pct": 0.0,
            "avg_velocity": 0.0,
        }
    descriptions = pitcher_frame["description"].fillna("")
    swinging = descriptions.str.contains("swinging_strike", regex=False).sum()
    called = descriptions.str.contains("called_strike", regex=False).sum()
    avg_velocity = pitcher_frame["release_speed"].dropna().mean()
    return {
        "pitcher_id": pitcher_id,
        "pitcher_name": pitcher_name,
        "pitches": int(pitches),
        "swstr_pct": round((swinging / pitches) * 100.0, 2),
        "csw_pct": round(((swinging + called) / pitches) * 100.0, 2),
        "avg_velocity": round(float(avg_velocity), 2),
    }


def fetch_pitcher_statcast(
    pitcher_id: int,
    pitcher_name: str,
    start_date: str,
    end_date: str,
    cache: FetchCache,
) -> tuple[dict, object]:
    url = build_statcast_csv_url(pitcher_id, start_date, end_date)
    try:
        response = requests.get(url, timeout=30, headers={"User-Agent": "MLB Props Specialist/1.0"})
        response.raise_for_status()
        csv_text = response.text
        result = FetchResult("savant", url, "ok", csv_text, "Statcast CSV fetched")
        record = cache.write_text(result, f"savant-{pitcher_id}", suffix="csv")
        frame = pd.read_csv(StringIO(csv_text))
        summary = summarize_pitcher_statcast(frame, pitcher_id, pitcher_name)
    except Exception as exc:
        result = FetchResult("savant", url, "error", str(exc), "Statcast CSV fetch failed")
        record = cache.write_text(result, f"savant-{pitcher_id}-error", suffix="txt")
        summary = {
            "pitcher_id": pitcher_id,
            "pitcher_name": pitcher_name,
            "pitches": 0,
            "swstr_pct": 0.0,
            "csw_pct": 0.0,
            "avg_velocity": 0.0,
        }
    return summary, record
