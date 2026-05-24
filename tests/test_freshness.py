from src.fetchers.bovada import BovadaAudit
from src.freshness import coverage_drop_warnings, stale_source_warnings
from src.models import SourceRecord


def test_stale_source_warnings_flag_old_bovada_snapshot():
    source = SourceRecord(
        source="bovada",
        url="https://bovada.test",
        fetched_at="2026-05-20T10:00:00-06:00",
        status="ok",
        raw_path="data/raw/bovada/props.json",
        notes="ok",
    )

    warnings = stale_source_warnings([source], stale_max_minutes=90, now_iso="2026-05-20T12:00:01-06:00")

    assert warnings == ["Bovada snapshot is stale: 120 minutes old"]


def test_coverage_drop_warnings_flag_large_prop_count_drop():
    previous = BovadaAudit(100, 60, 30, 40, 0, 0)
    current = BovadaAudit(70, 40, 20, 30, 0, 0)

    warnings = coverage_drop_warnings(current, previous, coverage_drop_pct=0.25)

    assert warnings == ["Bovada coverage dropped 30.0% vs previous snapshot: 70 props parsed after 100"]
