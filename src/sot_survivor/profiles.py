from __future__ import annotations

from sot_survivor.identity import slugify
from sot_survivor.models import PlayerProfile


def _keys(name: str, aliases: list[str] | tuple[str, ...] = ()) -> set[str]:
    return {slugify(value) for value in (name, *aliases) if value}


def merge_squads_and_profiles(
    squads: list[dict[str, object]],
    profiles: list[PlayerProfile],
    *,
    team_code_map: dict[str, str],
) -> list[PlayerProfile]:
    by_team: dict[str, list[PlayerProfile]] = {}
    for profile in profiles:
        by_team.setdefault(profile.team, []).append(profile)
    merged: list[PlayerProfile] = []
    for row in squads:
        team_code = str(row.get("team_code", ""))
        team = team_code_map.get(team_code, str(row.get("team", "")))
        official_name = str(row.get("name", ""))
        aliases = tuple(str(value) for value in row.get("aliases", ()) or ())
        official_keys = _keys(official_name, aliases)
        candidates = [
            profile
            for profile in by_team.get(team, [])
            if slugify(profile.name) in official_keys
        ]
        source = max(candidates, key=lambda item: item.nineties) if candidates else None
        if source is None:
            merged.append(
                PlayerProfile(
                    player_id=str(row["player_id"]),
                    name=official_name,
                    team=team,
                    position=str(row.get("position", "MF")),
                    club=str(row.get("club", "")),
                    nineties=0.0,
                    shots=0.0,
                    shots_on_target=0.0,
                    seasons=(),
                    source_health="missing",
                )
            )
            continue
        merged.append(
            PlayerProfile(
                player_id=str(row["player_id"]),
                name=official_name,
                team=team,
                position=str(row.get("position") or source.position),
                club=str(row.get("club") or source.club),
                nineties=source.nineties,
                shots=source.shots,
                shots_on_target=source.shots_on_target,
                seasons=source.seasons,
                source_health=source.source_health,
                penalties=source.penalties,
                set_pieces=source.set_pieces,
                international_nineties=source.international_nineties,
                international_shots_on_target=source.international_shots_on_target,
            )
        )
    return merged


def team_code_map(teams: dict[str, dict[str, object]]) -> dict[str, str]:
    result: dict[str, str] = {}
    for canonical, row in teams.items():
        for alias in row.get("aliases", []) or []:
            value = str(alias).strip().upper()
            if len(value) == 3:
                result[value] = canonical
    return result

