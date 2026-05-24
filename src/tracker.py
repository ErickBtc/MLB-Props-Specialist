from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Any

import pandas as pd

from src.models import PropCandidate, TRACKER_COLUMNS


@dataclass(frozen=True)
class TrackerAppendResult:
    appended: int
    skipped_existing: int
    path: Path


def tracker_key(row: dict[str, Any] | pd.Series) -> str:
    line = float(row["line"])
    return "|".join(
        [
            str(row["date"]),
            str(row["book"]).lower(),
            str(row["game"]),
            str(row["player"]),
            str(row["prop_type"]),
            str(row["side"]).lower(),
            f"{line:g}",
        ]
    )


def _read_tracker(path: Path) -> pd.DataFrame:
    if not path.exists():
        return pd.DataFrame(columns=TRACKER_COLUMNS)
    frame = pd.read_csv(path, keep_default_na=False)
    for column in TRACKER_COLUMNS:
        if column not in frame:
            frame[column] = ""
    return frame[TRACKER_COLUMNS]


def append_tracker_rows(path: str | Path, candidates: list[PropCandidate]) -> TrackerAppendResult:
    tracker_path = Path(path)
    tracker_path.parent.mkdir(parents=True, exist_ok=True)
    frame = _read_tracker(tracker_path)
    existing = {tracker_key(row) for row in frame.to_dict("records")}
    rows: list[dict[str, Any]] = []
    skipped = 0
    for candidate in candidates:
        row = candidate.to_tracker_row()
        key = tracker_key(row)
        if key in existing:
            skipped += 1
            continue
        existing.add(key)
        rows.append(row)

    if rows:
        new_rows = pd.DataFrame(rows, columns=TRACKER_COLUMNS)
        frame = new_rows if frame.empty else pd.concat([frame, new_rows], ignore_index=True)
    frame.to_csv(tracker_path, index=False)
    return TrackerAppendResult(appended=len(rows), skipped_existing=skipped, path=tracker_path)
