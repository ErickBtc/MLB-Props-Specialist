# Split Prop Pools Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Implement conservative split daily caps so pitcher props and batter props each have an independent 4u pool.

**Architecture:** Add explicit split-cap fields to config, classify candidates by prop family in the pipeline, and apply daily/player/game/team/correlation caps within each family. Reports will render pitcher and batter best bets/rankings separately while preserving tracker row fields.

**Tech Stack:** Python dataclasses, pytest, existing report markdown renderer.

---

### Task 1: Config Split Caps

**Files:**
- Modify: `src/config.py`
- Modify: `config.json`
- Test: `tests/test_config.py`

- [ ] Add failing tests that defaults are `daily_u=8`, `pitcher_daily_u=4`, `batter_daily_u=4`, and nested config overrides both split caps.
- [ ] Run `python -m pytest tests/test_config.py -q` and verify the split-cap assertions fail.
- [ ] Add `pitcher_daily_u` and `batter_daily_u` to `CapConfig`, `load_config`, and `config.json`.
- [ ] Re-run `python -m pytest tests/test_config.py -q` and verify it passes.

### Task 2: Pipeline Split Selection

**Files:**
- Modify: `src/pipeline.py`
- Test: `tests/test_model_pipeline.py`

- [ ] Add failing tests for independent pitcher/batter daily caps: three 2u pitcher BETs plus three 2u batter BETs with 4u/4u caps should leave two BETs in each family.
- [ ] Add a failing assertion that a capped pitcher says `Pitcher daily stake cap reached` and a capped batter says `Batter daily stake cap reached`.
- [ ] Run the focused pipeline tests and verify they fail.
- [ ] Implement prop-family classification and family-scoped cap accounting.
- [ ] Pass `pitcher_daily_cap_u` and `batter_daily_cap_u` through `build_prop_candidates`.
- [ ] Re-run focused pipeline tests and verify they pass.

### Task 3: Main Wiring and Report Split

**Files:**
- Modify: `src/main.py`
- Modify: `src/report.py`
- Test: `tests/test_main_cli.py`
- Test: `tests/test_report.py`

- [ ] Add failing tests that `main.run` passes split cap kwargs into `build_prop_candidates`.
- [ ] Add failing report tests for `Pitcher Props Best Bets`, `Batter Props Best Bets`, `Pitcher Props Ranking`, `Batter Props Ranking`, and per-pool exposure lines.
- [ ] Run focused tests and verify they fail.
- [ ] Wire config split caps into `main.py`.
- [ ] Split report sections by prop family and add exposure summary.
- [ ] Re-run focused tests and verify they pass.

### Task 4: Verification and Model Run

**Files:**
- Verify all changed code.
- Generate: `outputs/2026-05-24-props-report.md`

- [ ] Run `python -m pytest -q`.
- [ ] Run `.venv/bin/python src/main.py --date 2026-05-24 --fetch --book bovada`.
- [ ] Read the report summary and best-bet sections.
- [ ] Confirm no tracker append was performed.

