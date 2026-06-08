from __future__ import annotations

from datetime import datetime
from zoneinfo import ZoneInfo

import pytest

from sot_survivor.identity import IdentityConflictError, IdentityResolver, slugify
from sot_survivor.models import Match
from sot_survivor.schedule import eligible_matches


def test_slugify_removes_accents_and_punctuation() -> None:
    assert slugify("  Kylian Mbappé Lottin ") == "kylian-mbappe-lottin"


def test_identity_resolver_accepts_unique_alias_and_rejects_conflict() -> None:
    resolver = IdentityResolver()
    resolver.add("Kylian Mbappé", aliases=["K. Mbappe", "Mbappé"])

    assert resolver.resolve("K Mbappe") == "kylian-mbappe"
    with pytest.raises(IdentityConflictError):
        resolver.add("Kylian Mbappe Jr", aliases=["Mbappé"])


def test_eligible_matches_use_monterrey_day_and_exclude_started_matches() -> None:
    matches = [
        Match(
            match_id=1,
            date="2026-06-11",
            home="Mexico",
            away="South Africa",
            venue="azteca",
            kickoff_utc="2026-06-11T19:00:00Z",
            stage="groups",
        ),
        Match(
            match_id=2,
            date="2026-06-11",
            home="South Korea",
            away="Denmark",
            venue="akron",
            kickoff_utc="2026-06-12T02:00:00Z",
            stage="groups",
        ),
    ]
    as_of = datetime(2026, 6, 11, 14, 0, tzinfo=ZoneInfo("America/Monterrey"))

    assert [match.match_id for match in eligible_matches(matches, "2026-06-11", as_of)] == [2]


def test_eligible_matches_reject_naive_as_of() -> None:
    with pytest.raises(ValueError, match="timezone"):
        eligible_matches([], "2026-06-11", datetime(2026, 6, 11, 12, 0))

