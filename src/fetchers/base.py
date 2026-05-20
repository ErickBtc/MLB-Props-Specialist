from __future__ import annotations

import json
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import Any
from zoneinfo import ZoneInfo

import requests

from src.models import SourceRecord


@dataclass(frozen=True)
class FetchResult:
    source: str
    url: str
    status: str
    payload: Any
    notes: str


class FetchCache:
    def __init__(self, root: Path, date: str, timezone: str = "America/Monterrey") -> None:
        self.root = Path(root)
        self.date = date
        self.timezone = timezone

    def _timestamp(self) -> str:
        return datetime.now(ZoneInfo(self.timezone)).isoformat(timespec="seconds")

    def _raw_dir(self, source: str) -> Path:
        path = self.root / "raw" / source
        path.mkdir(parents=True, exist_ok=True)
        return path

    def _processed_dir(self) -> Path:
        path = self.root / "processed"
        path.mkdir(parents=True, exist_ok=True)
        return path

    def write_json(self, result: FetchResult, name: str) -> SourceRecord:
        path = self._raw_dir(result.source) / f"{self.date}-{name}.json"
        path.write_text(json.dumps(result.payload, indent=2, sort_keys=True), encoding="utf-8")
        return SourceRecord(result.source, result.url, self._timestamp(), result.status, str(path), result.notes)

    def write_text(self, result: FetchResult, name: str, suffix: str = "txt") -> SourceRecord:
        path = self._raw_dir(result.source) / f"{self.date}-{name}.{suffix}"
        path.write_text(str(result.payload), encoding="utf-8")
        return SourceRecord(result.source, result.url, self._timestamp(), result.status, str(path), result.notes)

    def write_processed_json(self, payload: Any, name: str) -> Path:
        path = self._processed_dir() / f"{self.date}-{name}.json"
        path.write_text(json.dumps(payload, indent=2, sort_keys=True), encoding="utf-8")
        return path

    def write_source_log(self, records: list[SourceRecord]) -> Path:
        path = self._processed_dir() / f"{self.date}-source-log.json"
        path.write_text(json.dumps([record.to_dict() for record in records], indent=2), encoding="utf-8")
        return path


def fetch_json(url: str, source: str, timeout: int = 20) -> FetchResult:
    try:
        response = requests.get(url, timeout=timeout, headers={"User-Agent": "MLB Props Specialist/1.0"})
        response.raise_for_status()
        return FetchResult(source=source, url=url, status="ok", payload=response.json(), notes="HTTP JSON fetched")
    except Exception as exc:
        return FetchResult(source=source, url=url, status="error", payload={"error": str(exc)}, notes="HTTP JSON fetch failed")


def fetch_text(url: str, source: str, timeout: int = 20) -> FetchResult:
    try:
        response = requests.get(url, timeout=timeout, headers={"User-Agent": "MLB Props Specialist/1.0"})
        response.raise_for_status()
        return FetchResult(source=source, url=url, status="ok", payload=response.text, notes="HTTP text fetched")
    except Exception as exc:
        return FetchResult(source=source, url=url, status="error", payload=str(exc), notes="HTTP text fetch failed")
