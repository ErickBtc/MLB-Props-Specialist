# Model Audit

## Active Rules

- Bovada is the official book.
- Fetch-first before any recommendation.
- No fabricated data.
- Quant-first scoring.
- Bankroll: $10,000 MXN.
- Fixed stakes: PRIME $1,000 MXN, STRONG $500 MXN, LEAN $300 MXN.
- Daily cap: $3,000 MXN for pitcher props and $1,500 MXN for batter props.
- Player cap: internal model control to avoid overexposure.
- Batter props are core candidates with sample-size, single-sided-market and high-variance guardrails.
- Track CLV, W/L/P, profit, error labels and source coverage.
- Keep executed `BET` rows in `props_tracker.csv`; keep zero-stake `WATCH` results in `watch_props_tracker.csv` for recalibration only.
- Strikeout overs with fewer than 8 pitcher starts are capped below PRIME/STRONG until role and pitch-count stability are better confirmed.
- Hits allowed unders need at least 0.75 projected hits of cushion to remain PRIME/STRONG; smaller gaps are capped to LEAN even when season contact stats look strong.
- Displaced positive-EV candidates should stay in WATCH at 0u for calibration data.
- PRIME is temporarily disabled until the executed BET sample reaches at least 50 rows and score buckets show monotonic calibration.
- Model probability is conservatively adjusted for EV, fair odds and staking; raw model probability remains in notes when a haircut is applied.
- Missing-context broad market rows are OBSERVE, not WATCH, so they do not pollute calibration.
- Batter H+R+RBI is WATCH-only until recalibrated; other batter props are capped to LEAN.
- Pitcher strikeout overs are capped to LEAN while pitch-count, role and matchup guardrails are rebuilt.

## Audit Queue

- Validate pitcher prop calibration by market type.
- Separate batter core results from pitcher core results.
- Review stale-line rejection decisions.
- Review source coverage impact on performance.
