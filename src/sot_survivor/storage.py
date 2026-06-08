from __future__ import annotations

import hashlib
import json
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from sot_survivor.models import SourceRecord


def now_iso() -> str:
    return datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ")


def payload_hash(payload: Any) -> str:
    raw = json.dumps(payload, ensure_ascii=False, sort_keys=True, default=str)
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()


def write_json(path: Path, payload: Any) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        json.dumps(payload, ensure_ascii=False, indent=2, default=str),
        encoding="utf-8",
    )
    return path


def read_json(path: Path, default: Any = None) -> Any:
    if not path.exists():
        return default
    return json.loads(path.read_text(encoding="utf-8"))


class SnapshotStore:
    def __init__(self, data_dir: Path) -> None:
        self.data_dir = data_dir

    def write_snapshot(
        self,
        *,
        source: str,
        url: str,
        raw_payload: Any,
        normalized_payload: Any,
        notes: str = "",
        status: str = "ok",
    ) -> SourceRecord:
        digest = payload_hash(raw_payload)
        raw_relative = Path("raw") / source / f"{digest}.json"
        normalized_relative = Path("normalized") / source / "latest.json"
        write_json(self.data_dir / raw_relative, raw_payload)
        write_json(self.data_dir / normalized_relative, normalized_payload)
        record = SourceRecord(
            source=source,
            url=url,
            fetched_at=now_iso(),
            status=status,
            raw_path=str(raw_relative),
            notes=notes,
            payload_hash=digest,
        )
        write_json(
            self.data_dir / "processed" / "source_records" / f"{source}.json",
            record.to_dict(),
        )
        return record

