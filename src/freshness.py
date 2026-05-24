from __future__ import annotations

from datetime import datetime

from src.fetchers.bovada import BovadaAudit
from src.models import SourceRecord


def _parse_dt(value: str) -> datetime | None:
    if not value:
        return None
    try:
        return datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError:
        return None


def stale_source_warnings(sources: list[SourceRecord], stale_max_minutes: int, now_iso: str | None = None) -> list[str]:
    now = _parse_dt(now_iso) if now_iso else None
    warnings: list[str] = []
    for source in sources:
        if source.source != "bovada" or source.status != "ok":
            continue
        fetched_at = _parse_dt(source.fetched_at)
        if fetched_at is None:
            continue
        reference = now or datetime.now(fetched_at.tzinfo)
        age_minutes = int((reference - fetched_at).total_seconds() // 60)
        if age_minutes > stale_max_minutes:
            warnings.append(f"Bovada snapshot is stale: {age_minutes} minutes old")
    return warnings


def coverage_drop_warnings(current: BovadaAudit, previous: BovadaAudit | None, coverage_drop_pct: float) -> list[str]:
    if previous is None or previous.props_parsed <= 0:
        return []
    drop = (previous.props_parsed - current.props_parsed) / previous.props_parsed
    if drop <= coverage_drop_pct:
        return []
    return [
        f"Bovada coverage dropped {drop * 100:.1f}% vs previous snapshot: "
        f"{current.props_parsed} props parsed after {previous.props_parsed}"
    ]
