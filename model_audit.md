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
- Strikeout overs with fewer than 8 pitcher starts are capped below PRIME/STRONG until role and pitch-count stability are better confirmed.
- Hits allowed unders need at least 0.75 projected hits of cushion to remain PRIME/STRONG; smaller gaps are capped to LEAN even when season contact stats look strong.
- Displaced positive-EV candidates should stay in WATCH at 0u for calibration data.

## Audit Queue

- Validate pitcher prop calibration by market type.
- Separate batter core results from pitcher core results.
- Review stale-line rejection decisions.
- Review source coverage impact on performance.
