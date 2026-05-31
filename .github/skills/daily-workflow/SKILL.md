---
name: daily-workflow
description: Run the MLB Props Specialist daily slate workflow for an explicit date, including fetch/report, optional confirmed tracker append, post-game grade, and daily review.
argument-hint: "--date YYYY-MM-DD [fetch|track|grade|review]"
---

# Daily MLB Props Workflow

Use this skill to execute or explain the operational slate sequence. Require a date in `YYYY-MM-DD` format and use `.venv/bin/python` from the workspace root.

## Rules

- Read `config.json` before quoting current stakes, caps, bankroll unit, or freshness settings.
- Fetch Bovada data before evaluating a current slate. Bovada is the official source for available lines and odds.
- Do not invent unavailable lines, outcomes, injuries, weather, or source coverage.
- Treat missing or stale data as a reported limitation, not as permission to fill a gap.
- Confirm with the user immediately before a command that includes `--append-tracker`.
- Run grading and daily review only after games are final or when the user explicitly requests a result check.

## Pre-Game: Fetch And Report

Run a current fetch and create candidate snapshots and the daily report without updating tracked bets:

```bash
.venv/bin/python src/main.py --date YYYY-MM-DD --fetch --book bovada
```

Expected artifacts:

- `outputs/YYYY-MM-DD-props-report.md`
- `data/processed/YYYY-MM-DD-candidate-snapshots.json`

Explain candidates, `WATCH` decisions, stale-source warnings, and coverage gaps from the generated report.

## Optional: Persist Selected Bets

Only after the user explicitly confirms writing selected bets and associated `WATCH` calibration observations, run:

```bash
.venv/bin/python src/main.py --date YYYY-MM-DD --fetch --book bovada --append-tracker
```

This workflow may modify `props_tracker.csv` with `BET` rows and `watch_props_tracker.csv` with zero-stake `WATCH` rows. State that before executing it.

## Post-Game: Grade

Once game results are final, or when explicitly asked to check available results, run:

```bash
.venv/bin/python src/grade.py --date YYYY-MM-DD --auto
```

This may update eligible rows in both `props_tracker.csv` and `watch_props_tracker.csv`.

## Post-Grade: Daily Review

After grading, run:

```bash
.venv/bin/python src/review.py --daily YYYY-MM-DD
```

Expected artifact:

- `reports/daily_reviews/YYYY-MM-DD-review.md`

## Failure Handling

- If Bovada returns no usable current markets, report that no slate recommendation can be produced from current book data.
- If source coverage is incomplete or stale, expose the warning in the summary and do not silently compensate.
- If a command reveals a code defect, stop the operational workflow and use the `MLB Developer` agent for an isolated fix and test pass.
