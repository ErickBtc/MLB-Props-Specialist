from __future__ import annotations

import csv
import io
import zipfile
from collections import defaultdict
from collections.abc import Iterable
from typing import Any

import requests

from sot_survivor.identity import slugify
from sot_survivor.models import PlayerProfile

KAGGLE_2425_URL = (
    "https://www.kaggle.com/api/v1/datasets/download/"
    "hubertsidorowicz/football-players-stats-2024-2025"
)


def normalize_fbref_rows(
    rows: Iterable[dict[str, Any]],
    *,
    nation_to_team: dict[str, str],
) -> list[PlayerProfile]:
    aggregate: dict[tuple[str, str], dict[str, Any]] = defaultdict(
        lambda: {
            "nineties": 0.0,
            "shots": 0.0,
            "shots_on_target": 0.0,
            "seasons": set(),
        }
    )
    for row in rows:
        nation_parts = str(row.get("nation", "")).split()
        if not nation_parts:
            continue
        nation = nation_parts[-1]
        team = nation_to_team.get(nation)
        player = str(row.get("player", "")).strip()
        if not team or not player:
            continue
        key = (team, player)
        bucket = aggregate[key]
        bucket["team"] = team
        bucket["player"] = player
        bucket["club"] = str(row.get("team", ""))
        bucket["position"] = str(row.get("position", "MF"))
        bucket["nineties"] += float(row.get("nineties", 0.0) or 0.0)
        bucket["shots"] += float(row.get("shots", 0.0) or 0.0)
        bucket["shots_on_target"] += float(row.get("shots_on_target", 0.0) or 0.0)
        bucket["seasons"].add(str(row.get("season", "")))
    profiles = []
    for bucket in aggregate.values():
        nineties = float(bucket["nineties"])
        health = "ok" if nineties >= 8 else "partial" if nineties > 0 else "missing"
        profiles.append(
            PlayerProfile(
                player_id=f"{slugify(bucket['team'])}-{slugify(bucket['player'])}",
                name=bucket["player"],
                team=bucket["team"],
                position=bucket["position"],
                club=bucket["club"],
                nineties=round(nineties, 3),
                shots=round(float(bucket["shots"]), 3),
                shots_on_target=round(float(bucket["shots_on_target"]), 3),
                seasons=tuple(sorted(season for season in bucket["seasons"] if season)),
                source_health=health,
            )
        )
    return sorted(profiles, key=lambda profile: (profile.team, profile.name))


def _column(frame: Any, *needles: str) -> Any:
    for column in frame.columns:
        flat = " ".join(str(part) for part in (column if isinstance(column, tuple) else (column,))).lower()
        if any(needle in flat for needle in needles):
            return column
    return None


def parse_kaggle_fbref_csv(content: bytes, *, season: str) -> list[dict[str, Any]]:
    rows = []
    text = content.decode("utf-8-sig")
    for row in csv.DictReader(io.StringIO(text)):
        rows.append(
            {
                "season": season,
                "player": row.get("Player", ""),
                "team": row.get("Squad", ""),
                "nation": row.get("Nation", ""),
                "position": row.get("Pos", ""),
                "nineties": float(row.get("90s", 0.0) or 0.0),
                "shots": float(row.get("Sh", 0.0) or 0.0),
                "shots_on_target": float(row.get("SoT", 0.0) or 0.0),
                "source_url": (
                    "kaggle:hubertsidorowicz/"
                    "football-players-stats-2024-2025"
                ),
            }
        )
    return rows


def fetch_kaggle_2425_rows(timeout: int = 30) -> list[dict[str, Any]]:
    response = requests.get(KAGGLE_2425_URL, timeout=timeout)
    response.raise_for_status()
    with zipfile.ZipFile(io.BytesIO(response.content)) as archive:
        content = archive.read("players_data_light-2024_2025.csv")
    return parse_kaggle_fbref_csv(content, season="2024-2025")


def _fetch_soccerdata_season(season: str) -> list[dict[str, Any]]:
    try:
        import soccerdata as sd
    except ImportError as exc:
        raise RuntimeError("Install the 'data' optional dependencies to fetch FBref") from exc
    frame = sd.FBref(
        leagues="Big 5 European Leagues Combined",
        seasons=season,
    ).read_player_season_stats(stat_type="shooting").reset_index()
    player_col = _column(frame, "player")
    team_col = _column(frame, "team")
    nation_col = _column(frame, "nation")
    position_col = _column(frame, "pos")
    nineties_col = _column(frame, "90s")
    shots_col = _column(frame, "standard sh")
    sot_col = _column(frame, "standard sot")
    required = [player_col, team_col, nation_col, position_col, nineties_col, shots_col, sot_col]
    if any(column is None for column in required):
        raise ValueError("FBref shooting schema is missing required columns")
    return [
        {
            "season": season,
            "player": row[player_col],
            "team": row[team_col],
            "nation": row[nation_col],
            "position": row[position_col],
            "nineties": row[nineties_col],
            "shots": row[shots_col],
            "shots_on_target": row[sot_col],
            "source_url": "FBref via soccerdata",
        }
        for _, row in frame.iterrows()
    ]


def fetch_fbref_rows(seasons: tuple[str, ...] = ("2024-2025", "2025-2026")) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    for season in seasons:
        if season == "2024-2025":
            rows.extend(fetch_kaggle_2425_rows())
        else:
            rows.extend(_fetch_soccerdata_season(season))
    return rows
