from __future__ import annotations

from pathlib import Path
from typing import Any

from sot_survivor.models import ContextSnapshot, LineupStatus, PlayerProfile
from sot_survivor.storage import now_iso, read_json


def build_context_template(
    date: str,
    *,
    match_ids: set[int],
    profiles: list[PlayerProfile],
    team_match_ids: dict[str, int] | None = None,
) -> dict[str, Any]:
    sole_match = next(iter(match_ids)) if len(match_ids) == 1 else None
    rows = []
    for profile in profiles:
        match_id = (team_match_ids or {}).get(profile.team, sole_match)
        if match_id not in match_ids:
            continue
        rows.append(
            ContextSnapshot(
                date=date,
                generated_at=now_iso(),
                player_id=profile.player_id,
                match_id=int(match_id),
                lineup_status=LineupStatus.UNCERTAIN,
                news="",
                sources=(),
                source_health="missing",
            ).to_dict()
        )
    return {
        "schema_version": 1,
        "date": date,
        "generated_at": now_iso(),
        "players": rows,
    }


def load_contexts(path: Path) -> dict[str, ContextSnapshot]:
    payload = read_json(path, default={}) or {}
    contexts: dict[str, ContextSnapshot] = {}
    for row in payload.get("players", []):
        normalized = dict(row)
        normalized["sources"] = tuple(normalized.get("sources", ()))
        context = ContextSnapshot(**normalized)
        contexts[context.player_id] = context
    return contexts

