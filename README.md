# MLB Props Specialist

Isolated Python workspace for MLB player prop fetching, quant-first evaluation, tracking, grading, and review.

## Setup

```bash
cd "MLB Props Specialist"
python3 -m venv .venv
. .venv/bin/activate
pip install -r requirements.txt
python -m playwright install
cp .env.example .env
```

Dependencies are pinned in `requirements.txt`. Do not install or upgrade packages outside the virtual environment.

## Daily Flow

1. Update bankroll and open props tracker.
2. Fetch PlayDoIt lines first.
3. Load supporting market and player context sources.
4. Score props with the pitcher model and batter beta constraints.
5. Place only qualifying bets within tier and exposure caps.
6. Save outputs and daily notes.
7. Grade results after games finish.
8. Run the daily review and append lessons.

## Commands

These are the intended workflow commands after the implementation tasks add the entrypoints. The Task 1 scaffold creates the VS Code tasks and documents the target flow, but `src/main.py`, `src/grade.py`, and `src/review.py` are not expected to exist or run immediately after scaffold.

```bash
.venv/bin/python src/main.py --date 2026-05-20 --fetch --book playdoit
.venv/bin/python src/grade.py --date 2026-05-20
.venv/bin/python src/review.py --daily 2026-05-20
```

VS Code tasks are configured for the same future flow.

## Report Paths

Daily reviews: `reports/daily_reviews/`

Weekly reviews: `reports/weekly_reviews/`

Generated outputs: `outputs/`

## Core Rules

- PlayDoIt is the official book for available lines and bet placement decisions.
- Fetch first. Do not price stale, guessed, or manually invented lines.
- Quant signal leads the process; narrative context is secondary.
- Never fabricate data, lines, odds, results, injuries, weather, or source coverage.
- Track every bet in `props_tracker.csv`.
- Respect bankroll, daily exposure, player exposure, and batter beta caps.

## Reviews

After the review entrypoint is implemented, run a daily review after grading:

```bash
.venv/bin/python src/review.py --daily 2026-05-20
```

Weekly review artifacts belong in `reports/weekly_reviews/`.
