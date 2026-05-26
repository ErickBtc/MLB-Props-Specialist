# Separate Watch Tracker Design

**Date:** 2026-05-26
**Project:** MLB Props Specialist
**Decision:** Keep executed bets and model-calibration watch observations in separate CSV trackers.

## Context

`props_tracker.csv` currently mixes operational betting history with zero-stake `WATCH` observations. The audit on 2026-05-26 found 2,809 rows: 27 `BET` rows and 2,782 `WATCH` rows. All 2,809 rows are already unique under the application's existing pick identity:

```text
date|book|game|player|prop_type|side|line
```

There are therefore no current duplicate records to delete. The required cleanup is to enforce uniqueness while moving watch-only observations away from the betting P&L ledger.

## Goals

- Make `props_tracker.csv` an executed-bets-only ledger.
- Create `watch_props_tracker.csv` as the zero-stake observation ledger used only for calibration.
- Preserve existing graded `WATCH` outcomes during migration.
- Deduplicate both ledgers by the existing stable pick identity.
- Route newly tracked `BET` and `WATCH` candidates to their respective files.
- Grade both ledgers after completed games while keeping bankroll reporting based only on executed bets.
- Surface watch outcomes as separate recalibration evidence in daily and weekly reviews.

## Non-Goals

- Changing scoring, selection thresholds, tier stakes, exposure caps, or model probabilities.
- Adding `NO BET` rows to either tracker.
- Automatically declaring or executing new bets.
- Changing historic results, P&L, source coverage, or error labels.

## Tracker Contracts

### Executed Bet Ledger

`props_tracker.csv` retains the existing `TRACKER_COLUMNS` schema and contains only rows with `status == "BET"`. It is the sole input for bankroll, risked amount, net profit, ROI, and executed-pick calibration metrics.

### Watch Calibration Ledger

`watch_props_tracker.csv` uses the same `TRACKER_COLUMNS` schema and contains only rows with `status == "WATCH"`. Each row has zero stake and may contain an actual result and W/L/P classification after grading. It must not contribute to bankroll, exposure, profit, ROI, or executed-bet performance.

### Unsupported Statuses

The migration accepts only `BET` and `WATCH` rows. If the source tracker contains another status, migration fails before overwriting either output so records cannot be silently discarded or misclassified.

## Deduplication Rule

Both trackers use the existing `tracker_key()` identity:

```text
date|book|game|player|prop_type|side|line
```

For duplicate rows with the same identity and same destination tracker:

1. Prefer a row with a graded `wlp` value of `W`, `L`, or `P` over an ungraded row.
2. If both rows have the same graded state, retain the later occurrence because it is most likely to carry the latest result or notes.
3. Preserve source row order among the retained records.

The migration report records input row count, deduplicated count, BET count, WATCH count, and removed duplicate count. For the currently audited input the expected removed duplicate count is zero.

## Application Changes

### Tracker Utilities And Migration

`src/tracker.py` will own reusable CSV loading, status-filtered append, and deduplication behavior. A small migration CLI will split the current tracker into the two destinations through those utilities, rather than performing an unaudited manual CSV rewrite.

The migration must read the current `props_tracker.csv`, build both output frames completely, validate their statuses and unique keys, and only then write `props_tracker.csv` and `watch_props_tracker.csv`.

### Daily Candidate Persistence

When the operator explicitly chooses `--append-tracker`, `src/main.py` will:

- append candidates with `status == "BET"` to `props_tracker.csv`;
- append candidates with `status == "WATCH"` to `watch_props_tracker.csv`;
- continue excluding `NO BET` candidates from persistent tracking.

Both appends use identical stable-key deduplication, so rerunning a slate does not add repeat observations.

### Grading

`src/grade.py --date YYYY-MM-DD --auto` continues to fetch MLB results once, then applies results independently to each existing tracker:

- BET rows in `props_tracker.csv`;
- WATCH rows in `watch_props_tracker.csv`.

If the watch tracker has not yet been created, grading the bets ledger still works. The command output identifies which existing ledgers were updated.

### Reviews And Recalibration

`src/review.py` loads `props_tracker.csv` for all financial and executed-bet sections. It optionally loads `watch_props_tracker.csv` and adds a separate `Watch Recalibration` section for the requested date or week containing:

- number of graded WATCH observations;
- W/L/P record;
- calibration buckets for rows with non-zero model probabilities;
- source coverage counts where available.

WATCH observations are no longer reported as excluded betting rows, because they no longer enter the executed-bet input frame.

## Documentation Changes

Update the user-facing workflow documentation and local agent instructions to state:

- `props_tracker.csv` contains executed bets only;
- `watch_props_tracker.csv` contains zero-stake calibration observations;
- confirmed tracker persistence writes to both files based on candidate status;
- grading processes both ledgers, while P&L review excludes the watch ledger.

## Test Strategy

Add focused tests before implementation for:

- deduplication preference for graded and latest rows;
- migration output containing only BET rows in `props_tracker.csv` and only WATCH rows in `watch_props_tracker.csv`;
- migration aborting for unsupported statuses;
- `src/main.py --append-tracker` writing BET and WATCH candidates to separate files;
- `src/grade.py --auto` grading both existing ledgers;
- `src/review.py` using bet rows for P&L and watch rows only in `Watch Recalibration`.

After focused tests pass, run the full test suite, execute migration on the current tracker, and validate:

- `props_tracker.csv` has 27 unique BET rows;
- `watch_props_tracker.csv` has 2,782 unique WATCH rows;
- neither tracker contains a duplicate key;
- all existing graded values are preserved in their destination ledger.

## Operational Safety

- The current `props_tracker.csv` modification contains graded results and is part of the authorized migration input; it must not be reverted.
- The specification commit will contain this document only, leaving operational data unstaged until the implementation and migration are verified.
- The migration creates no recommendations and does not append the unplaced slate generated for 2026-05-26.
