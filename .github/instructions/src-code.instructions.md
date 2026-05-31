---
name: MLB Props Python Code
description: Guidance for editing Python application modules in src/.
applyTo: "src/**/*.py"
---

# Python Application Instructions

## Module Responsibilities

- `src/config.py` loads `config.json` into configuration dataclasses for stakes, caps, and freshness.
- `src/models.py` defines `PropCandidate`, `SourceRecord`, and `TRACKER_COLUMNS`.
- `src/odds.py` and `src/scoring.py` contain odds conversion and score/tier logic.
- `src/pipeline.py` creates pitcher and batter candidates and applies exposure and market guardrails.
- `src/fetchers/` contains Bovada, MLB Stats, Savant, and supporting data fetching/cache integration.
- `src/main.py` coordinates fetching, snapshots, daily report generation, and the optional tracker append.
- `src/tracker.py`, `src/migrate_trackers.py`, `src/grade.py`, and `src/review.py` manage tracking, ledger migration, post-game grading, and review reporting.

## Current Contracts

- `PropCandidate` is a dataclass, not a dictionary. Use its named fields and `to_tracker_row()` for tracker serialization.
- `SourceRecord` records `source`, `url`, `fetched_at`, `status`, `raw_path`, and `notes`.
- Use `FetchCache` for fetched and processed data paths rather than introducing separate cache conventions.
- `src/main.py --append-tracker` appends `BET` candidates to `props_tracker.csv` and `WATCH` candidates to `watch_props_tracker.csv`; do not change tracker semantics incidentally.
- `WATCH` is used for zero-stake recalibration observations retained for visibility or restricted by guardrails/caps; it must not contribute to betting P&L.
- Pitcher and batter daily MXN caps can be applied independently through `config.json`.

## Dependencies And Style

- Existing declared dependencies include `pandas`, `requests`, `python-dateutil`, and `pytest`; use them only where they match existing project patterns.
- Preserve synchronous, typed Python patterns already present in `src/`.
- Keep comments limited to non-obvious constraints or policy reasons.
- Do not add external model inputs or relax data-quality and exposure guardrails without an explicit policy change.

## Verification

- For a localized change, run the directly relevant test module, for example `.venv/bin/pytest tests/test_tracker.py`.
- For pipeline, scoring, config, fetching, reporting, grading, or cross-module behavior changes, run `.venv/bin/pytest`.
- Development validation should use tests and fixtures; do not run a live fetch or modify either tracker CSV unless the task explicitly requires operational execution.
