# MLB Props Specialist

Isolated Python workspace for MLB player prop fetching, quant-first evaluation, tracking, grading, and review.

## Setup

```bash
cd "MLB Props Specialist"
python3 -m venv .venv
. .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
```

Dependencies are pinned in `requirements.txt`. Do not install or upgrade packages outside the virtual environment.

Runtime bankroll, stake, exposure and freshness defaults live in `config.json`.
Default bet sizes are explicit by tier: PRIME $1,000 MXN, STRONG $500 MXN, LEAN $300 MXN.

## Daily Flow

1. Update bankroll and open the BET and WATCH trackers.
2. Fetch Bovada lines first.
3. Load supporting market and player context sources.
4. Score props with pitcher and batter core model guardrails.
5. Place only qualifying bets within tier and exposure caps.
6. Save the report, candidate snapshots and optional BET/WATCH tracker rows.
7. Auto-grade rows in both ledgers after games finish.
8. Run the daily review and append lessons.

## Commands

These commands are available in the project CLI.

```bash
.venv/bin/python src/main.py --date 2026-05-20 --fetch --book bovada --append-tracker
.venv/bin/python src/grade.py --date 2026-05-20 --auto
.venv/bin/python src/review.py --daily 2026-05-20
```

To split or re-normalize legacy combined tracker rows:

```bash
.venv/bin/python -m src.migrate_trackers --project-root .
```

VS Code tasks are configured for the same flow.

## Report Paths

Daily reviews: `reports/daily_reviews/`

Weekly reviews: `reports/weekly_reviews/`

Generated outputs: `outputs/`

Candidate snapshots: `data/processed/YYYY-MM-DD-candidate-snapshots.json`

Betting history: `props_tracker.csv`

WATCH recalibration observations: `watch_props_tracker.csv`

## Core Rules

- Bovada is the official book for available lines and bet placement decisions.
- Fetch first. Do not price stale, guessed, or manually invented lines.
- Quant signal leads the process; narrative context is secondary.
- Never fabricate data, lines, odds, results, injuries, weather, or source coverage.
- Every best bet must show its rationale: projection vs line, model probability, fair odds, EV, scores, source coverage and risk notes.
- Track every bet in `props_tracker.csv`.
- Store zero-stake `WATCH` observations only in `watch_props_tracker.csv`; they are calibration evidence, not betting P&L.
- Respect bankroll, daily exposure, player exposure, game/team exposure, correlation caps and active bet count caps.
- Active volume is temporarily capped at 4 BET per day, with max 2 pitcher and 2 batter.
- Batter exposure is temporarily capped at $900 MXN per day.
- Batter active BETs are limited to paired `batter_hits` and `batter_total_bases` with at least 100 PA and Savant coverage.
- Batter runs, RBI and H+R+RBI stay WATCH-only; HR, stolen base and unvalidated single-sided markets stay OBSERVE-only.
- Stale Bovada snapshots warn in the report; they do not block recommendations.
- Batter props are core candidates with volatility and sample-size guardrails, and are separated from pitcher core performance in reviews.

## Reviews

Run a daily review after grading:

```bash
.venv/bin/python src/review.py --daily 2026-05-20
```

Weekly review artifacts belong in `reports/weekly_reviews/`.
