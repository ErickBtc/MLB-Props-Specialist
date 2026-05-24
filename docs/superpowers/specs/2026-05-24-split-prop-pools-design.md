# Split Pitcher and Batter Prop Pools Design

## Goal

Separate MLB props bankroll and daily exposure into two independent pools:

- Pitcher props: 4u daily cap
- Batter props: 4u daily cap

Both pools keep the same stake sizing and tier framework. A pitcher bet no longer consumes batter capacity, and a batter bet no longer displaces a pitcher bet.

## Scope

The daily cap moves to a conservative 8u total, with selection and reporting using separate pitcher and batter daily caps. The config should expose explicit pool caps while keeping the current `daily_u` field for compatibility.

Proposed config fields:

- `caps.daily_u`: 8
- `caps.pitcher_daily_u`: 4
- `caps.batter_daily_u`: 4

When split caps are present, the pipeline applies them by prop family. If they are omitted, the app should preserve sensible defaults based on the conservative 8u setup.

## Selection Behavior

The pipeline classifies each candidate by prop type:

- `pitcher_*` markets belong to the pitcher pool.
- `batter_*` markets belong to the batter pool.
- Unknown prop families remain conservative and should not silently consume either pool.

The stake ladder remains unchanged. Tier strength still determines stake size. Guardrails for low data, high variance, one-sided batter props, missing context, and existing pitcher constraints continue to run before caps.

Daily exposure is tracked independently:

- Pitcher candidates can use up to 4u.
- Batter candidates can use up to 4u.
- The combined card can therefore use up to 8u when both pools have enough qualifying bets.

Player, game, team, and correlated cluster caps should apply inside each pool. This keeps the existing risk controls but prevents a batter card from crowding out a pitcher card or vice versa.

## Reporting Behavior

Reports should show the two pools separately:

- Pitcher Props Best Bets
- Batter Props Best Bets
- Pitcher Props Ranking
- Batter Props Ranking

The slate summary should show bet counts and exposure for each pool, for example:

- Pitcher exposure: 4u / 4u
- Batter exposure: 4u / 4u

Tracker row schema stays unchanged. The report may split tracker rows by pool for readability, but exported row fields should remain compatible with the existing tracker.

## Error Handling and Backward Compatibility

Existing single-cap configs continue to load. The default split is 4u and 4u, matching the conservative 8u daily cap.

If a candidate cannot be classified as pitcher or batter, it should stay out of the split pool bet selection and receive a clear cap or classification note instead of being treated as a best bet.

## Tests

Add focused tests for:

- Config defaults and overrides for `pitcher_daily_u` and `batter_daily_u`.
- Pipeline selection where pitcher and batter candidates each fill their own 4u cap.
- Pipeline cap notes when one pool is full.
- Existing pitcher scoring behavior still works.
- Report output contains separate pitcher and batter best bet and ranking sections.
