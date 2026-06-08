from __future__ import annotations

from datetime import datetime
from zoneinfo import ZoneInfo

from sot_survivor.models import Match

CONTEST_TIMEZONE = ZoneInfo("America/Monterrey")


def parse_utc(value: str) -> datetime:
    normalized = value.replace("Z", "+00:00")
    parsed = datetime.fromisoformat(normalized)
    if parsed.tzinfo is None:
        raise ValueError("kickoff must include timezone")
    return parsed


def eligible_matches(
    matches: list[Match] | tuple[Match, ...],
    date: str,
    as_of: datetime,
) -> list[Match]:
    if as_of.tzinfo is None:
        raise ValueError("as_of must include timezone")
    local_as_of = as_of.astimezone(CONTEST_TIMEZONE)
    if local_as_of.date().isoformat() != date:
        raise ValueError("as_of must fall on the requested contest date")
    eligible = []
    for match in matches:
        kickoff = parse_utc(match.kickoff_utc)
        if kickoff.astimezone(CONTEST_TIMEZONE).date().isoformat() != date:
            continue
        if kickoff <= as_of:
            continue
        eligible.append(match)
    return sorted(eligible, key=lambda match: parse_utc(match.kickoff_utc))

