# MLB Props + WATCH Model Review - 2026-05-28

## Scope

- Data source: `props_tracker.csv` and `watch_props_tracker.csv`.
- Executed BET sample: graded real-stake BET rows only.
- WATCH sample: zero-stake calibration rows only.
- WATCH rows are split into:
  - Full WATCH ledger: all zero-stake observations.
  - Actionable WATCH: rows with `model_prob >= 0.50` or `total_score >= 50`.
  - Low-signal WATCH: rows with `model_prob = 0` and `total_score = 0`; these are data-quality/pipeline observations, not probability calibration evidence.
- Open rows excluded from performance math: 13 WATCH rows from 2026-05-28, because today's slate is not fully graded yet.
- This is a model review, not a bankroll reset. No staking changes should be backfilled into historical rows.

## Executive Summary

The model is not yet earning the right to scale. Across 27 executed bets, it is 12-13-2 with -$2,317.21 MXN, -15.15% ROI, and a 0.2765 Brier score. The model projected 15.64 wins from the 25 non-push decisions but realized 12, a shortfall of 3.64 wins. Expected model P&L was +$2,659.80 MXN; realized P&L is -$2,317.21 MXN, a -$4,977.01 MXN gap.

The WATCH tracker confirms the same issue. The actionable WATCH pool is 23-23-0 with average model probability 61.29%, meaning the model expected 28.19 wins but got 23. Combining executed BETs plus actionable WATCH gives a 35-36-2 decision pool with average model probability 61.74%; the model expected 43.84 wins and realized 35. The issue is not just staking variance; the probability layer is overconfident.

The largest immediate problem is not volume; it is confidence ranking. PRIME and 80+ score picks are underperforming badly, while STRONG and 70-79 score picks are the only executed segments showing positive realized P&L. That means the model can find usable candidates, but its top-end tier assignment is too aggressive.

Do not make broad formula changes from n=27. Do make immediate risk-control changes: suspend PRIME, keep all batter props at WATCH or LEAN until more evidence, and cap strikeout overs unless the edge is supported by role stability and recent pitch-count evidence.

## Executed BET Results

| Segment | N | Record | Win Rate | Risked | Profit | ROI | Avg Model Prob | Brier |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| All BETs | 27 | 12-13-2 | 48.00% | $15,300.00 | -$2,317.21 | -15.15% | 62.57% | 0.2765 |
| Pitcher | 21 | 11-10-0 | 52.38% | $12,300.00 | -$1,251.99 | -10.18% | 62.96% | 0.2658 |
| Batter | 6 | 1-3-2 | 25.00% | $3,000.00 | -$1,065.22 | -35.51% | 60.56% | 0.2974 |

## WATCH Tracker Review

The WATCH tracker has 2,806 rows:

| WATCH Bucket | Rows | Use In Review | Read |
|---|---:|---|---|
| Graded WATCH rows | 2,793 | Yes, for outcome ledger | Full zero-stake result history. |
| Played WATCH rows | 2,494 | Yes, after filtering | Excludes DNP/push rows. |
| Open WATCH rows | 13 | No | 2026-05-28 rows still open. |
| `model_prob=0`, `total_score=0` played rows | 2,448 | No for calibration | Mostly `missing stat context`; these are data-quality flags. |
| Actionable WATCH rows | 46 | Yes | Valid model signal: `model_prob >= 0.50` or `total_score >= 50`. |

The full WATCH ledger should not be read as "model was 666-1828." Most of that volume is low-signal batter market coverage with no resolved stat context. It is useful for telling us the data pipeline is too permissive, not for judging model probability.

Actionable WATCH is the useful calibration set:

| Segment | N | Record | Win Rate | Avg Model Prob | Expected Wins | Win Gap | Brier |
|---|---:|---:|---:|---:|---:|---:|---:|
| All actionable WATCH | 46 | 23-23-0 | 50.00% | 61.29% | 28.19 | -5.19 | 0.2849 |
| Pitcher actionable WATCH | 43 | 23-20-0 | 53.49% | 61.15% | 26.29 | -3.29 | 0.2792 |
| Batter actionable WATCH | 3 | 0-3-0 | 0.00% | 63.32% | 1.90 | -1.90 | 0.4019 |

Actionable WATCH by reason:

| WATCH Reason | N | Record | Win Rate | Avg Model Prob | Read |
|---|---:|---:|---:|---:|---|
| Below bet threshold | 17 | 10-7-0 | 58.82% | 58.17% | These are the healthiest WATCH rows; keep tracking. |
| Stake/cap displaced | 10 | 6-4-0 | 60.00% | 60.76% | Caps are not obviously discarding bad plays. |
| Other | 19 | 7-12-0 | 36.84% | 64.36% | Needs better tagging; likely mixed risk reasons. |

Actionable WATCH by date:

| Date | N | Record | Win Rate | Avg Model Prob | Read |
|---|---:|---:|---:|---:|---|
| 2026-05-21 | 6 | 3-3-0 | 50.00% | 55.95% | Slight overconfidence. |
| 2026-05-23 | 21 | 13-8-0 | 61.90% | 60.04% | WATCH behaved well that day. |
| 2026-05-25 | 8 | 4-4-0 | 50.00% | 64.00% | Overconfidence. |
| 2026-05-26 | 11 | 3-8-0 | 27.27% | 64.63% | Severe miss; review source/context that day. |

## Combined Decision Pool

The combined decision pool is executed BETs plus actionable WATCH rows. There is no overlap by tracker key between those sets.

| Pool | N | Record | Win Rate | Avg Model Prob | Expected Wins | Win Gap | Brier |
|---|---:|---:|---:|---:|---:|---:|---:|
| Executed BET | 27 | 12-13-2 | 48.00% | 62.57% | 15.64 | -3.64 | 0.2765 |
| Actionable WATCH | 46 | 23-23-0 | 50.00% | 61.29% | 28.19 | -5.19 | 0.2849 |
| Combined | 73 | 35-36-2 | 49.30% | 61.74% | 43.84 | -8.84 | 0.2819 |

Combined by core:

| Core | N | Record | Win Rate | Profit From BET Rows | Avg Model Prob | Win Gap | Read |
|---|---:|---:|---:|---:|---:|---:|---|
| Pitcher | 64 | 34-30-0 | 53.12% | -$1,251.99 | 61.74% | -5.52 | Usable, but still overconfident. |
| Batter | 9 | 1-6-2 | 14.29% | -$1,065.22 | 61.74% | -3.32 | Do not stake yet. |

Combined by prop type:

| Prop Type | N | Record | Win Rate | Profit From BET Rows | Read |
|---|---:|---:|---:|---:|---|
| pitcher_walks | 7 | 6-1-0 | 85.71% | $496.82 | Promising, but small sample. |
| pitcher_outs | 7 | 5-2-0 | 71.43% | -$45.45 | Promising signal; needs pitch-count guardrails. |
| pitcher_hits_allowed | 20 | 11-9-0 | 55.00% | $46.11 | Best scalable pitcher market so far. |
| pitcher_strikeouts | 27 | 11-16-0 | 40.74% | -$1,449.47 | Main leak. Cap or pause K overs. |
| batter_total_bases | 6 | 1-3-2 | 25.00% | -$65.22 | Not ready for stake. |
| batter_hits_runs_rbis | 3 | 0-3-0 | 0.00% | -$1,000.00 | WATCH only. |
| pitcher_earned_runs | 3 | 1-2-0 | 33.33% | -$300.00 | Insufficient; do not scale. |

Combined probability calibration:

| Model Prob Bucket | N | Record | Actual Win Rate | Avg Model Prob | Win Gap | Read |
|---|---:|---:|---:|---:|---:|---|
| <0.50 | 4 | 3-1-0 | 75.00% | 47.89% | +1.08 | Tiny sample; do not infer much. |
| 0.50-0.59 | 28 | 15-12-1 | 55.56% | 56.30% | -0.20 | Best-calibrated bucket. |
| 0.60-0.69 | 28 | 10-17-1 | 37.04% | 63.91% | -7.25 | Severe overconfidence. |
| 0.70-0.79 | 13 | 7-6-0 | 53.85% | 72.82% | -2.47 | Overconfidence. |

The 0.60+ model probability range should be treated as uncalibrated until fixed.

## Tier Review

| Tier | N | Record | Win Rate | Risked | Profit | ROI | Read |
|---|---:|---:|---:|---:|---:|---:|---|
| PRIME PROP | 6 | 2-4-0 | 33.33% | $6,000.00 | -$2,440.77 | -40.68% | Fail. Suspend until recalibrated. |
| STRONG PROP | 15 | 7-6-2 | 53.85% | $7,500.00 | $265.87 | 3.54% | Only profitable tier. Keep, but do not promote to PRIME. |
| LEAN PROP | 6 | 3-3-0 | 50.00% | $1,800.00 | -$142.31 | -7.91% | Fine as small-risk evaluation tier. |

PRIME is the clearest leak. It is not just losing; it is losing with high conviction. The current tier logic overweights score/projection confidence and is not pricing enough uncertainty around pitcher volatility, opponent contact profile, and role/pitch-count stability.

## Score Calibration

| Total Score Bucket | N | Record | Win Rate | Risked | Profit | ROI |
|---|---:|---:|---:|---:|---:|---:|
| 60-69 | 6 | 3-3-0 | 50.00% | $1,800.00 | -$142.31 | -7.91% |
| 70-79 | 15 | 7-6-2 | 53.85% | $8,000.00 | $750.82 | 9.39% |
| 80-89 | 6 | 2-4-0 | 33.33% | $5,500.00 | -$2,925.72 | -53.19% |

The score is not monotonic. The 80-89 bucket should not exist as an automatic high-stake bucket right now. A score above 80 is acting more like overconfidence than stronger signal.

## Prop Type Review

| Prop Type | N | Record | Profit | ROI | Read |
|---|---:|---:|---:|---:|---|
| pitcher_walks | 2 | 2-0-0 | $496.82 | 82.80% | Positive, but tiny sample. Keep WATCH/LEAN only. |
| pitcher_hits_allowed | 7 | 4-3-0 | $46.11 | 1.02% | Best core market so far. Keep eligible, but not PRIME. |
| pitcher_outs | 2 | 1-1-0 | -$45.45 | -4.54% | Neutral. Needs pitch-count/news guardrails. |
| batter_total_bases | 4 | 1-1-2 | -$65.22 | -3.26% | Not broken, but no edge proven. |
| pitcher_earned_runs | 1 | 0-1-0 | -$300.00 | -100.00% | No conclusion from one row. |
| batter_hits_runs_rbis | 2 | 0-2-0 | -$1,000.00 | -100.00% | Pause as BET market. Use WATCH only. |
| pitcher_strikeouts | 9 | 4-5-0 | -$1,449.47 | -24.57% | Main recurring leak by dollars. |

Strikeout props are not calibrated enough for top-tier staking. The model had several K overs with good projected edges that missed materially. The existing starter-sample cap helps but is not enough; strikeout projections need a role/pitch-count and matchup-contact dampener before they can be STRONG/PRIME.

## Probability Calibration

| Model Prob Bucket | N | Record | Actual Win Rate | Avg Model Prob | Read |
|---|---:|---:|---:|---:|---|
| 0.50-0.59 | 11 | 5-5-1 | 50.00% | 57.64% | Slight overestimate, but manageable. |
| 0.60-0.69 | 12 | 5-6-1 | 45.45% | 63.43% | Material overconfidence. |
| 0.70-0.79 | 4 | 2-2-0 | 50.00% | 72.55% | Overconfidence, tiny sample. |

The model probability layer is too optimistic above 60%. Until this is fixed, probability should drive candidate ordering but not stake escalation.

## WATCH Calibration

High-signal WATCH rows, defined as `model_prob >= 0.50` or `total_score >= 50`, are 23-23-0 with average model probability 61.29%. This reinforces the same issue: the model finds plausible candidates, but model probability is inflated by roughly 10-12 percentage points in the upper signal range.

| WATCH High-Signal Segment | N | Record | Win Rate | Avg Model Prob | Read |
|---|---:|---:|---:|---:|---|
| All high-signal WATCH | 46 | 23-23-0 | 50.00% | 61.29% | Overconfident. |
| Pitcher WATCH | 43 | 23-20-0 | 53.49% | 61.15% | Usable calibration pool. |
| Batter WATCH | 3 | 0-3-0 | 0.00% | 63.32% | Too small, but directionally bad. |

Large low-signal WATCH pools are not useful for model probability calibration because many rows carry zero/near-zero probability from broad scraped markets. Keep using WATCH, but evaluate only rows with valid model probability and total score.

## Root-Cause Hypotheses

1. Top-score inflation: Total score and tier thresholds are granting PRIME status before there is enough empirical proof that score is monotonic.
2. Pitcher K over bias: Season K-rate projections appear too slow to adjust for pitch count, role changes, matchup contact profile, and game environment.
3. Batter volatility underpriced: Batter total bases and H+R+RBI can look attractive from season rates but are still lineup-slot, handedness, and game-script sensitive.
4. Source coverage is not enough: Rows with `bovada,mlb_stats` and rows with `bovada,mlb_stats,baseball_savant` both underperform; coverage alone is not a sufficient confidence upgrade.
5. Expected-value optimism: Average model EV is strongly positive, but realized results do not validate that edge yet.
6. WATCH data hygiene: 2,448 played WATCH rows have `model_prob=0` and `total_score=0`, usually from missing stat context. They should not live in the same calibration pool as real model candidates.
7. WATCH reason taxonomy is too loose: 19 actionable WATCH rows are classified as "other" and went 7-12 despite average model probability 64.36%. The tracker needs an explicit reason field so reviews can separate cap displacement from risk rejection.

## Immediate Rules

- Suspend PRIME PROP staking. Highest allowed tier should be STRONG until executed BET sample reaches at least 50 and top-score buckets show monotonic performance.
- Cap all batter props at WATCH or LEAN. Do not stake batter H+R+RBI until it has at least 20 graded high-signal WATCH rows with acceptable calibration.
- Cap pitcher strikeout overs at LEAN unless all are true: projected edge >= 1.5 K, probable starter confirmed, role stable, recent pitch count supports the projection, and opponent contact/K context agrees.
- Keep pitcher hits allowed eligible, but do not promote to PRIME. It is the only executed core market near breakeven/profit so far.
- Treat model_prob above 0.60 as uncalibrated. For reporting, show both raw model probability and a conservative adjusted probability until calibration improves.
- Keep displaced picks in WATCH, but tag why they were displaced: cap, correlation, sample, role risk, one-sided market, or stale line.
- Do not use `model_prob=0` / `total_score=0` WATCH rows in calibration reports. Keep them only as data-quality observations.
- Add a separate classification for broad market observations, e.g. `OBSERVE`, so `WATCH` remains a model-calibration ledger.

## Change Queue

1. Add a conservative probability adjustment layer for reporting/staking:
   - 0.50-0.59 bucket: subtract 5 percentage points.
   - 0.60-0.69 bucket: subtract 10 percentage points.
   - 0.70+ bucket: subtract 15 percentage points.
   - Use raw probability for sorting only; use adjusted probability for tier and stake decisions.
2. Add a `PRIME_DISABLED` guardrail in scoring/config until review criteria are met.
3. Add prop-specific caps:
   - `pitcher_strikeouts`: max LEAN unless role and matchup confirmations pass.
   - `batter_hits_runs_rbis`: WATCH only until n >= 20 with positive calibration.
   - `batter_total_bases`: max LEAN until n >= 20 with positive calibration.
4. Add a model review report command that separates executed BET P&L from WATCH calibration and filters WATCH to valid high-signal rows.
5. Add an accent-insensitive player match to auto-grading, because 2026-05-23 required manual cleanup for names like Jose Ramirez/Jose Ramírez and Jeremy Pena/Jeremy Peña.
6. Add `watch_reason` or equivalent metadata to tracker rows. Required values should include `stake_cap`, `daily_cap`, `correlation_cap`, `below_threshold`, `sample_cap`, `role_risk`, `missing_context`, `one_sided_market`, and `manual_watch`.
7. Prevent missing-context batter rows from being appended as normal WATCH candidates unless the user explicitly asks for a broad market audit.

## Decision

The model should stay live only in reduced-risk mode. It can continue generating candidates and WATCH observations, but staking should be conservative:

- No PRIME.
- STRONG only for pitcher markets with robust context.
- LEAN for experimental or volatile markets.
- WATCH for batter props and any high-variance or weak-context line.

The next review trigger should be either 50 executed BET rows or a confirmed grading/scoring bug, whichever comes first.
