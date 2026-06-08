from __future__ import annotations

from collections import defaultdict
from dataclasses import replace
from typing import Any

from sot_survivor.identity import slugify
from sot_survivor.models import PlayerProfile

OPEN_COMPETITIONS = (
    (43, 106, "FIFA World Cup 2022"),
    (43, 3, "FIFA World Cup 2018"),
    (55, 282, "UEFA Euro 2024"),
    (223, 282, "Copa America 2024"),
    (1267, 107, "African Cup of Nations 2023"),
)


def _seconds(value: str | None, fallback: float) -> float:
    if not value:
        return fallback
    minutes, seconds = str(value).split(":", 1)
    return float(minutes) * 60.0 + float(seconds)


def _position(value: str) -> str:
    lowered = value.lower()
    if "goalkeeper" in lowered:
        return "GK"
    if any(word in lowered for word in ("forward", "wing", "striker")):
        return "FW"
    if "midfield" in lowered:
        return "MF"
    if any(word in lowered for word in ("back", "defender")):
        return "DF"
    return "MF"


def _match_end_seconds(events: list[dict[str, Any]]) -> float:
    regulation = [
        float(row.get("minute", 0) or 0) * 60.0 + float(row.get("second", 0) or 0)
        for row in events
        if int(row.get("period", 0) or 0) in {1, 2}
    ]
    return max([90.0 * 60.0, *regulation])


def normalize_statsbomb_match(
    *,
    match_id: int,
    date: str,
    competition: str,
    events: list[dict[str, Any]],
    lineups: dict[str, list[dict[str, Any]]],
) -> list[dict[str, Any]]:
    end_seconds = _match_end_seconds(events)
    shots: dict[tuple[str, str], int] = defaultdict(int)
    for event in events:
        if int(event.get("period", 0) or 0) not in {1, 2}:
            continue
        if str(event.get("type", "")) != "Shot":
            continue
        outcome = str(event.get("shot_outcome", ""))
        if outcome != "Goal" and not outcome.startswith("Saved"):
            continue
        team = str(event.get("team", ""))
        player = str(event.get("player", ""))
        if team and player:
            shots[(team, player)] += 1
    rows: list[dict[str, Any]] = []
    for team, players in lineups.items():
        for player in players:
            name = str(player.get("player_name", "")).strip()
            if not name:
                continue
            intervals = player.get("positions", []) or []
            total_seconds = 0.0
            position = "MF"
            for index, interval in enumerate(intervals):
                if index == 0:
                    position = _position(str(interval.get("position", "")))
                start = _seconds(interval.get("from"), 0.0)
                end = _seconds(interval.get("to"), end_seconds)
                total_seconds += max(0.0, min(end, end_seconds) - min(start, end_seconds))
            if not intervals:
                continue
            rows.append(
                {
                    "date": date,
                    "competition": competition,
                    "match_id": match_id,
                    "player_id": f"{slugify(team)}-{slugify(name)}",
                    "player_name": name,
                    "team": team,
                    "position": position,
                    "minutes": round(total_seconds / 60.0, 3),
                    "sot": shots.get((team, name), 0),
                }
            )
    return rows


def _frame_records(frame: Any) -> list[dict[str, Any]]:
    return frame.where(frame.notna(), None).to_dict("records")


def fetch_statsbomb_history(
    *,
    competitions: tuple[tuple[int, int, str], ...] = OPEN_COMPETITIONS,
    max_matches_per_competition: int | None = None,
) -> list[dict[str, Any]]:
    try:
        from statsbombpy import sb
    except ImportError as exc:
        raise RuntimeError("Install the 'data' optional dependencies to fetch StatsBomb") from exc
    history: list[dict[str, Any]] = []
    for competition_id, season_id, competition_name in competitions:
        matches = sb.matches(
            competition_id=competition_id,
            season_id=season_id,
        )
        if max_matches_per_competition is not None:
            matches = matches.head(max_matches_per_competition)
        for match in matches.to_dict("records"):
            match_id = int(match["match_id"])
            events = _frame_records(sb.events(match_id=match_id))
            raw_lineups = sb.lineups(match_id=match_id)
            lineups = {
                team: _frame_records(frame)
                for team, frame in raw_lineups.items()
            }
            history.extend(
                normalize_statsbomb_match(
                    match_id=match_id,
                    date=str(match["match_date"]),
                    competition=competition_name,
                    events=events,
                    lineups=lineups,
                )
            )
    return history


def apply_international_history(
    profiles: list[PlayerProfile],
    history: list[dict[str, Any]],
    *,
    team_aliases: dict[str, str] | None = None,
) -> list[PlayerProfile]:
    totals: dict[tuple[str, str], dict[str, float]] = defaultdict(
        lambda: {"minutes": 0.0, "sot": 0.0}
    )
    for row in history:
        raw_team = str(row.get("team", ""))
        canonical_team = (team_aliases or {}).get(slugify(raw_team), raw_team)
        key = (slugify(canonical_team), slugify(str(row.get("player_name", ""))))
        totals[key]["minutes"] += float(row.get("minutes", 0.0) or 0.0)
        totals[key]["sot"] += float(row.get("sot", 0.0) or 0.0)
    enriched = []
    for profile in profiles:
        row = totals.get((slugify(profile.team), slugify(profile.name)))
        if not row:
            enriched.append(profile)
            continue
        enriched.append(
            replace(
                profile,
                international_nineties=round(row["minutes"] / 90.0, 3),
                international_shots_on_target=round(row["sot"], 3),
            )
        )
    return enriched
