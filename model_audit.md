# Model Audit

## Active Rules

- Bovada is the official book.
- Fetch-first before any recommendation.
- No fabricated data.
- Quant-first scoring.
- Bankroll: $10,000 MXN.
- Fixed stakes: PRIME $1,000 MXN, STRONG $500 MXN, LEAN $300 MXN.
- Daily cap: $3,000 MXN for pitcher props and $900 MXN for batter props.
- Active volume cap: maximum 4 BET per day, with maximum 2 pitcher BET and 2 batter BET.
- Player cap: internal model control to avoid overexposure.
- Batter props are core candidates only for `batter_hits` and `batter_total_bases` when paired markets, Savant coverage and at least 100 PA are available.
- Track CLV, W/L/P, profit, error labels and source coverage.
- Keep executed `BET` rows in `props_tracker.csv`; keep zero-stake `WATCH` results in `watch_props_tracker.csv` for recalibration only.
- Strikeout overs with fewer than 8 pitcher starts are capped below PRIME/STRONG until role and pitch-count stability are better confirmed.
- Hits allowed unders need at least 0.75 projected hits of cushion to remain PRIME/STRONG; smaller gaps are capped to LEAN even when season contact stats look strong.
- Displaced positive-EV candidates should stay in WATCH at 0u for calibration data.
- PRIME is temporarily disabled until the executed BET sample reaches at least 50 rows and score buckets show monotonic calibration.
- Model probability is conservatively adjusted for EV, fair odds and staking; raw model probability remains in notes when a haircut is applied.
- Missing-context broad market rows are OBSERVE, not WATCH, so they do not pollute calibration.
- WATCH is reserved for candidates near bet threshold with usable context or cap displacement; OBSERVE is for longshots, missing context, HR/SB lotto and unvalidated single-sided markets.
- Batter same player/game exposure is capped at 1 active BET.
- Batter runs, RBI and H+R+RBI are WATCH-only until lineup/team-total context is available.
- Batter HR and stolen base props are OBSERVE-only.
- Single-sided batter props are OBSERVE-only until validated against paired over/under markets.
- Low-PA batter props are WATCH-only below 100 PA.
- Pitcher strikeout overs with limited starter sample are WATCH; stable-sample strikeout overs are capped to LEAN while pitch-count, role and matchup guardrails are rebuilt.
- LEAN bet threshold is temporarily hardened to EV >= 6% while weekly Brier remains above 0.28.
- Daily reports include a pre-bet audit with player/game counts, risk tags and cap displacements.

## Audit Queue

- Validate pitcher prop calibration by market type.
- Separate batter core results from pitcher core results.
- Recalibrate WATCH versus OBSERVE volume after the new split is populated.
- Review stale-line rejection decisions.
- Review source coverage impact on performance.
