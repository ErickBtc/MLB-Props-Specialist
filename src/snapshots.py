from __future__ import annotations

import hashlib
from typing import Any

from src.fetchers.bovada import BovadaAudit
from src.models import PropCandidate, SourceRecord
from src.tracker import tracker_key


MODEL_VERSION = "mlb-props-v1"


def candidate_id(candidate: PropCandidate) -> str:
    digest = hashlib.sha1(tracker_key(candidate.to_tracker_row()).encode("utf-8")).hexdigest()
    return digest[:12]


def build_candidate_snapshots(
    candidates: list[PropCandidate],
    sources: list[SourceRecord],
    bovada_audit: BovadaAudit,
    warnings: list[str] | None = None,
) -> list[dict[str, Any]]:
    source_timestamps = {source.source: source.fetched_at for source in sources if source.fetched_at}
    coverage_metrics = bovada_audit.to_dict()
    return [
        {
            "candidate_id": candidate_id(candidate),
            "model_version": MODEL_VERSION,
            "candidate": candidate.to_tracker_row(),
            "source_timestamps": source_timestamps,
            "coverage_metrics": coverage_metrics,
            "warnings": list(warnings or []),
            "model_inputs": {
                "source_coverage": candidate.source_coverage,
                "notes": candidate.notes,
                "quant_score": candidate.quant_score,
                "market_external_score": candidate.market_external_score,
                "total_score": candidate.total_score,
            },
        }
        for candidate in candidates
    ]
