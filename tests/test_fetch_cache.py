import json

from src.fetchers.base import FetchCache, FetchResult


def test_cache_writes_raw_json_and_source_log(tmp_path):
    cache = FetchCache(root=tmp_path, date="2026-05-20")
    result = FetchResult(
        source="mlb_stats",
        url="https://example.test/schedule",
        status="ok",
        payload={"games": []},
        notes="fetched schedule",
    )

    record = cache.write_json(result, "schedule")
    log_path = cache.write_source_log([record])

    assert (tmp_path / "raw" / "mlb_stats" / "2026-05-20-schedule.json").exists()
    assert log_path.exists()
    log = json.loads(log_path.read_text())
    assert log[0]["source"] == "mlb_stats"
    assert log[0]["status"] == "ok"


def test_cache_writes_raw_text(tmp_path):
    cache = FetchCache(root=tmp_path, date="2026-05-20")
    result = FetchResult(
        source="sample_source",
        url="https://example.test",
        status="ok",
        payload="<html>props</html>",
        notes="browser page",
    )

    record = cache.write_text(result, "props", suffix="html")

    assert record.raw_path.endswith("2026-05-20-props.html")
    assert (tmp_path / "raw" / "sample_source" / "2026-05-20-props.html").read_text() == "<html>props</html>"


def test_cache_writes_candidate_snapshots(tmp_path):
    cache = FetchCache(root=tmp_path, date="2026-05-20")

    path = cache.write_processed_json([{"candidate_id": "abc123", "model_version": "v1"}], "candidate-snapshots")

    assert path.name == "2026-05-20-candidate-snapshots.json"
    assert json.loads(path.read_text())[0]["candidate_id"] == "abc123"
