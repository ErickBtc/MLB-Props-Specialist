# MLB Props Specialist Workspace Instructions

## Project Context

- This repository is a Python application for fetching Bovada MLB player props, scoring candidates, tracking placed bets, grading outcomes, and producing reviews.
- Run project commands with `.venv/bin/python` and tests with `.venv/bin/pytest`.
- Use `config.json` as the active source for stakes, exposure caps, bankroll unit, and freshness settings.
- Keep user-facing communication in Spanish when practical; preserve established English field names and generated report terminology.

## Data And Betting Safety

- Bovada is the official source for available betting lines and odds.
- Fetch current data before interpreting a daily slate or presenting betting candidates.
- Do not invent lines, odds, model inputs, source coverage, results, injuries, weather, or missing context.
- Mark missing or stale information explicitly and reduce confidence rather than filling gaps with assumptions.
- Respect exposure and guardrail logic implemented in `src/pipeline.py` and configured in `config.json`.

## Repository Boundaries

- `src/` contains application code; `tests/` contains its automated test coverage.
- `outputs/`, `reports/`, and `data/` contain operational or generated artifacts.
- `props_tracker.csv` is operational betting history and must contain only `BET` rows.
- `watch_props_tracker.csv` is the zero-stake `WATCH` recalibration ledger and must not be counted as betting P&L.
- Write to either tracker only when the requested workflow requires tracker changes and the user has authorized that action.
- Do not change model policy, stake settings, tracked bets, or generated slate artifacts as a side effect of unrelated development work.

## Development Practice

- Inspect existing implementation and tests before changing behavior.
- Keep edits narrowly scoped and update relevant tests when application behavior changes.
- Do not treat generated reports, cached fetch data, or tracker history as source code to rewrite during routine engineering work.
