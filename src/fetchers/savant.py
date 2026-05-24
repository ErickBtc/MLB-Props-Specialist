from __future__ import annotations

from io import StringIO
from typing import Any

import pandas as pd
import requests

from src.fetchers.base import FetchCache, FetchResult


def build_expected_stats_url(player_type: str, season: str) -> str:
    return f"https://baseballsavant.mlb.com/leaderboard/expected_statistics?type={player_type}&year={season}&csv=true"


def build_statcast_leaderboard_url(player_type: str, season: str) -> str:
    return f"https://baseballsavant.mlb.com/leaderboard/statcast?type={player_type}&year={season}&csv=true"


def _clean_column(column: str) -> str:
    return column.replace("\ufeff", "").strip().strip('"')


def _normalize_value(value: Any) -> Any:
    if pd.isna(value):
        return ""
    if isinstance(value, str):
        text = value.strip()
        if text == "":
            return ""
        try:
            number = float(text)
        except ValueError:
            return text
    else:
        try:
            number = float(value)
        except (TypeError, ValueError):
            return value
    if number.is_integer():
        return int(number)
    return number


def parse_savant_csv_rows(csv_text: str) -> list[dict[str, Any]]:
    if not csv_text.strip():
        return []
    frame = pd.read_csv(StringIO(csv_text))
    frame = frame.rename(columns={column: _clean_column(str(column)) for column in frame.columns})
    rows: list[dict[str, Any]] = []
    for payload in frame.to_dict(orient="records"):
        row = {_clean_column(str(key)): _normalize_value(value) for key, value in payload.items()}
        if "player_id" in row and row["player_id"] != "":
            row["player_id"] = int(row["player_id"])
        rows.append(row)
    return rows


def index_savant_rows(rows: list[dict[str, Any]]) -> dict[int, dict[str, Any]]:
    indexed: dict[int, dict[str, Any]] = {}
    for row in rows:
        player_id = row.get("player_id")
        if player_id in (None, ""):
            continue
        indexed[int(player_id)] = row
    return indexed


def _fetch_csv_rows(cache: FetchCache, url: str, name: str) -> tuple[list[dict[str, Any]], object]:
    try:
        response = requests.get(url, timeout=20, headers={"User-Agent": "MLB Props Specialist/1.0"})
        response.raise_for_status()
        text = response.text
        result = FetchResult("baseball_savant", url, "ok", text, f"Baseball Savant CSV fetched")
        record = cache.write_text(result, name, suffix="csv")
        return parse_savant_csv_rows(text), record
    except Exception as exc:
        result = FetchResult("baseball_savant", url, "error", str(exc), f"Baseball Savant CSV fetch failed: {exc}")
        record = cache.write_text(result, f"{name}-error", suffix="txt")
        return [], record


def fetch_batter_savant_metrics(season: str, cache: FetchCache) -> tuple[dict[str, dict[int, dict[str, Any]]], list[object]]:
    records: list[object] = []
    payloads: dict[str, dict[int, dict[str, Any]]] = {}
    fetches = {
        "batting_expected": build_expected_stats_url("batter", season),
        "batting_statcast": build_statcast_leaderboard_url("batter", season),
    }
    for name, url in fetches.items():
        rows, record = _fetch_csv_rows(cache, url, name)
        records.append(record)
        payloads[name] = index_savant_rows(rows)
    return payloads, records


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
