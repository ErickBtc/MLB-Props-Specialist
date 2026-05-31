# Separate Watch Tracker Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Split executed bets and zero-stake watch observations into separate deduplicated trackers while retaining WATCH outcomes for model recalibration.

**Architecture:** Extend tracker utilities with deterministic frame deduplication and a migration command, then route persistence, grading, and review through the two ledger contracts. Execute the migration only after automated tests validate that BET rows remain financial data and WATCH rows contribute only calibration evidence.

**Tech Stack:** Python 3.12, pandas, argparse, pytest, CSV artifacts.

---

### Task 1: Tracker Deduplication And Migration

**Files:**
- Modify: `src/tracker.py`
- Create: `src/migrate_trackers.py`
- Modify: `tests/test_tracker.py`
- Create: `tests/test_migrate_trackers.py`

- [ ] **Step 1: Write failing tests for deterministic deduplication and status split**

Add tests requiring `deduplicate_tracker_rows(frame)` to keep a graded duplicate over an open row, keep the latest equally graded duplicate, and requiring:

```python
result = migrate_trackers(tmp_path)
assert result.bet_rows == 1
assert result.watch_rows == 1
assert result.duplicates_removed == 1
assert set(pd.read_csv(tmp_path / "props_tracker.csv")["status"]) == {"BET"}
assert set(pd.read_csv(tmp_path / "watch_props_tracker.csv")["status"]) == {"WATCH"}
```

Add a migration test whose input contains `status="NO BET"` and asserts `ValueError` is raised without creating `watch_props_tracker.csv`.

- [ ] **Step 2: Run focused tests to verify RED**

Run: `.venv/bin/python -m pytest tests/test_tracker.py tests/test_migrate_trackers.py -q`

Expected: FAIL because `deduplicate_tracker_rows` and `src.migrate_trackers` do not exist.

- [ ] **Step 3: Implement reusable deduplication and migration**

In `src/tracker.py`, expose tracker reading and add deduplication with the existing identity:

```python
GRADED_RESULTS = {"W", "L", "P"}

def read_tracker(path: str | Path) -> pd.DataFrame:
    ...

def deduplicate_tracker_rows(frame: pd.DataFrame) -> pd.DataFrame:
    working = frame.copy()
    working["_row_order"] = range(len(working))
    working["_key"] = working.apply(tracker_key, axis=1)
    working["_graded"] = working["wlp"].astype(str).isin(GRADED_RESULTS)
    retained = (
        working.sort_values(["_key", "_graded", "_row_order"])
        .drop_duplicates("_key", keep="last")
        .sort_values("_row_order")
    )
    return retained[TRACKER_COLUMNS].reset_index(drop=True)
```

In `src/migrate_trackers.py`, implement `migrate_trackers(root)` to load `props_tracker.csv`, reject statuses outside `{"BET", "WATCH"}`, deduplicate each split, validate keys/statuses, and write `props_tracker.csv` and `watch_props_tracker.csv` only after both outputs are prepared.

- [ ] **Step 4: Run focused tests to verify GREEN**

Run: `.venv/bin/python -m pytest tests/test_tracker.py tests/test_migrate_trackers.py -q`

Expected: PASS.

### Task 2: Route New Candidate Persistence

**Files:**
- Modify: `src/main.py`
- Modify: `tests/test_main_cli.py`

- [ ] **Step 1: Write failing test for distinct persisted trackers**

Update the tracker append test to require:

```python
bets = pd.read_csv(tmp_path / "props_tracker.csv")
watch = pd.read_csv(tmp_path / "watch_props_tracker.csv")
assert list(bets["player"]) == ["Bet Pitcher"]
assert list(watch["player"]) == ["Watch Pitcher"]
```

- [ ] **Step 2: Run test to verify RED**

Run: `.venv/bin/python -m pytest tests/test_main_cli.py::test_run_append_tracker_routes_bet_and_watch_candidates -q`

Expected: FAIL because the watch tracker is not written.

- [ ] **Step 3: Append status-filtered candidates to both ledgers**

Change the `--append-tracker` branch in `src/main.py` to:

```python
append_tracker_rows(root / "props_tracker.csv", [c for c in candidates if c.status == "BET"])
append_tracker_rows(root / "watch_props_tracker.csv", [c for c in candidates if c.status == "WATCH"])
```

Update the CLI help text to name both ledgers.

- [ ] **Step 4: Run test to verify GREEN**

Run: `.venv/bin/python -m pytest tests/test_main_cli.py -q`

Expected: PASS.

### Task 3: Grade Both Ledgers And Review WATCH Separately

**Files:**
- Modify: `src/grade.py`
- Modify: `src/review.py`
- Modify: `tests/test_grade.py`
- Modify: `tests/test_review.py`

- [ ] **Step 1: Write failing grading and review tests**

Extend the grading CLI fixture with `watch_props_tracker.csv` and require both ledger rows to receive results from one `--auto` run. Add daily and weekly review tests that call:

```python
review = render_daily_review("2026-05-20", bets, watch)
assert "## Watch Recalibration" in review
assert "- Graded WATCH observations: 1" in review
assert "- WATCH record: 0-1-0" in review
assert "- Risked: $100.00 MXN" in review
```

The watch outcome must not alter risk, profit, or ROI.

- [ ] **Step 2: Run focused tests to verify RED**

Run: `.venv/bin/python -m pytest tests/test_grade.py tests/test_review.py -q`

Expected: FAIL because grading reads one path and render functions do not accept a watch frame.

- [ ] **Step 3: Implement two-ledger grading and calibration rendering**

Make `grade.run()` iterate over existing paths:

```python
tracker_paths = [root / "props_tracker.csv", root / "watch_props_tracker.csv"]
for tracker_path in [path for path in tracker_paths if path.exists()]:
    frame = pd.read_csv(tracker_path)
    auto_grade_frame(frame, player_results, unit_mxn=config.bankroll_unit_mxn, date=args.date).to_csv(tracker_path, index=False)
```

Add an optional `watch_frame` argument to `render_daily_review()` and `render_weekly_review()`, render a `Watch Recalibration` section from graded `WATCH` observations only, and have `review.run()` load `watch_props_tracker.csv` when present.

- [ ] **Step 4: Run focused tests to verify GREEN**

Run: `.venv/bin/python -m pytest tests/test_grade.py tests/test_review.py -q`

Expected: PASS.

### Task 4: Documentation And Operational Migration

**Files:**
- Modify: `README.md`
- Modify: `system-prompt.md`
- Modify: `model_audit.md`
- Modify: `.github/copilot-instructions.md`
- Modify: `.github/instructions/src-code.instructions.md`
- Modify: `.github/skills/daily-workflow/SKILL.md`
- Modify: `.github/agents/mlb-daily-operator.agent.md`
- Modify: `.github/agents/mlb-developer.agent.md`
- Modify: `props_tracker.csv`
- Create: `watch_props_tracker.csv`

- [ ] **Step 1: Document ledger roles and workflow commands**

Update operational documentation to state that `props_tracker.csv` stores executed `BET` rows, `watch_props_tracker.csv` stores zero-stake `WATCH` observations for recalibration, `--append-tracker` routes both statuses, and grade/review process the appropriate ledgers.

- [ ] **Step 2: Run all automated tests**

Run: `.venv/bin/python -m pytest -q`

Expected: PASS with zero failures before operational migration.

- [ ] **Step 3: Migrate current CSV data through the tested CLI**

Run: `.venv/bin/python src/migrate_trackers.py --project-root .`

Expected output includes `input_rows=2809`, `bet_rows=27`, `watch_rows=2782`, and `duplicates_removed=0`.

- [ ] **Step 4: Validate split invariants and preserved results**

Run a structured validation that checks both CSVs use `TRACKER_COLUMNS`, that the BET ledger contains only `BET`, the WATCH ledger contains only `WATCH`, that keys are unique within both ledgers, and that the total retained rows are 2,809.

- [ ] **Step 5: Run final regression suite**

Run: `.venv/bin/python -m pytest -q`

Expected: PASS after migration.
