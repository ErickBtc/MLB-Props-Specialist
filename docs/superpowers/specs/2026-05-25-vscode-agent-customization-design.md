# VS Code Agent Customization Design

**Date:** 2026-05-25
**Project:** MLB Props Specialist
**Decision:** Configure separate VS Code agents for software development and daily slate operations.

## Context

The repository is a Python application for fetching Bovada MLB props, scoring pitcher and batter candidates, tracking selected bets, grading results, and producing daily reviews. It already contains VS Code/Copilot customization files, but they currently mix global instructions with an attempted specialized agent and include facts that no longer match the codebase.

The customization must make agent behavior more reliable without changing model logic or executing the daily pipeline as part of setup.

## Goals

- Provide a development agent focused on code changes, debugging, and verification.
- Provide an operations agent focused on the daily `fetch -> report -> grade -> review` workflow.
- Keep shared repository facts in concise global instructions.
- Load file-scoped Python instructions only when working in `src/**/*.py`.
- Make the existing daily workflow skill discoverable and consistent with current commands.
- Protect operational artifacts from accidental modification during development work.

## Non-Goals

- Changing scoring, caps, bankroll policy, or model methodology.
- Running a live slate, grading bets, or updating `props_tracker.csv` during configuration.
- Adding prompt files for individual commands while the daily skill is sufficient.
- Adding external tools, MCP servers, or data-source integrations.

## Options Considered

### Selected: Two agents plus corrected shared instructions and one workflow skill

This separates coding work from stateful betting operations while keeping the number of maintained files small. The operating workflow remains reusable through one skill rather than duplicated prompts.

### Rejected: Two agents plus separate command prompts

Prompt files for fetch, grade, and review would provide additional shortcuts, but would duplicate command and safety guidance already covered by the operations agent and workflow skill.

### Rejected: Multi-agent suite with external tool restrictions

More specialized agents and tool configuration may become useful after external data integrations exist. They are unnecessary for the repository's current local Python workflow.

## Configuration Design

### Global Instructions

Update `.github/copilot-instructions.md` so it contains only rules that apply in every chat:

- The project is a Python application executed with `.venv/bin/python`.
- Tests run with `.venv/bin/pytest`.
- `src/`, `tests/`, `config.json`, `outputs/`, `reports/`, `data/processed/`, and `props_tracker.csv` have their real current roles.
- Bovada is the official source for lines and availability.
- The agent must not invent lines, odds, source coverage, outcomes, injuries, or weather.
- Operational writes to `props_tracker.csv`, generated output folders, or fetched data should happen only when the selected task calls for them.

The file must not claim to be a selectable agent and must not include obsolete absolute workspace paths.

### Python File Instructions

Update `.github/instructions/src-code.instructions.md` for `src/**/*.py`:

- Describe the actual module layout, including `src/models.py` rather than a nonexistent `src/models/` package.
- Identify `pandas`, `requests`, `pytest`, and `python-dateutil` as allowed project dependencies per `requirements.txt`.
- Describe `PropCandidate`, source records, cache behavior, output paths, and current cap behavior accurately.
- Require relevant tests for behavior changes and recommend focused tests first, followed by the full suite when shared pipeline behavior changes.

### Development Agent

Create `.github/agents/mlb-developer.agent.md`, shown in VS Code as the agent for engineering work.

Responsibilities:

- Inspect, edit, debug, refactor, and test Python code and repository documentation.
- Read model and data-flow documentation before changing decision logic.
- Use `.venv/bin/pytest` for verification.
- Keep changes scoped and preserve existing unrelated user data.

Restrictions:

- Do not perform live fetches as part of development validation unless explicitly requested.
- Do not append to or rewrite `props_tracker.csv` unless explicitly requested for a tested operational task.
- Do not represent generated reports as current betting recommendations without running the required current-data workflow.

### Daily Operator Agent

Create `.github/agents/mlb-daily-operator.agent.md`, shown in VS Code as the operational agent.

Responsibilities:

- Run and explain the slate workflow for an explicit `YYYY-MM-DD` date.
- Fetch Bovada lines before recommending or evaluating a daily slate.
- Read `config.json` before discussing stake and exposure limits.
- Produce or interpret reports, grade completed games, and create reviews when requested.
- Surface missing data, stale coverage, and cap-driven `WATCH` decisions without inventing replacements.

Restrictions:

- Before a command using `--append-tracker`, confirm that the user wants selected candidates written to `props_tracker.csv`.
- Do not run grade before results are expected to be final or the user explicitly requests a check.
- Do not edit scoring code while operating a slate; switch to the development agent for code changes.

### Daily Workflow Skill

Update `.github/skills/daily-workflow/SKILL.md`:

- Use `name: daily-workflow`, matching its containing directory.
- Describe the current commands:
  - Fetch and score: `.venv/bin/python src/main.py --date YYYY-MM-DD --fetch --book bovada`
  - Optional tracking only after confirmation: add `--append-tracker`.
  - Grade: `.venv/bin/python src/grade.py --date YYYY-MM-DD --auto`
  - Review: `.venv/bin/python src/review.py --daily YYYY-MM-DD`
- State that fetch and scoring can run before games, while grading and review are post-game activities.
- State that live data absence produces a reportable limitation, not fabricated recommendations.

## Workflow Boundaries

The user selects `MLB Developer` for source changes, tests, documentation, and debugging. That agent can inspect operational artifacts as fixtures or evidence but does not update live tracking state by default.

The user selects `MLB Daily Operator` for a slate date. That agent follows:

1. Confirm or obtain an explicit slate date.
2. Inspect active limits in `config.json` as needed.
3. Fetch current Bovada data and build the report.
4. Ask before persisting recommendations with `--append-tracker`.
5. After games are final, run auto-grade when requested.
6. Run the daily review after grading when requested.

If an operational run reveals a software defect, the agent reports the defect and moves code repair work to `MLB Developer`.

## Safety And Error Handling

- Configuration work must not modify the user's existing `props_tracker.csv` changes.
- The operator must label missing, stale, or incomplete data rather than infer values.
- The developer must not accidentally treat cached or generated outputs as source-of-truth code changes.
- An unavailable dependency or failed command must be reported with the failing command and no invented completion.

## Verification

After implementation:

1. Inspect changed Markdown frontmatter and paths for VS Code customization conventions.
2. Confirm `.github/agents/mlb-developer.agent.md` and `.github/agents/mlb-daily-operator.agent.md` exist.
3. Confirm the daily skill folder and frontmatter both use `daily-workflow`.
4. Search customization files for obsolete paths, nonexistent `src/models/` references, and the incorrect prohibition on `pandas`.
5. Use VS Code `Chat: Open Customizations` and the chat diagnostics view to confirm both agents, instructions, and the skill are discovered without configuration errors.
6. Do not run the slate pipeline solely to validate customization files.

## Files To Change

- Update `.github/copilot-instructions.md`.
- Update `.github/instructions/src-code.instructions.md`.
- Add `.github/agents/mlb-developer.agent.md`.
- Add `.github/agents/mlb-daily-operator.agent.md`.
- Update `.github/skills/daily-workflow/SKILL.md`.

No source-code, test, model-policy, configuration, or tracker changes are required for this customization task.
