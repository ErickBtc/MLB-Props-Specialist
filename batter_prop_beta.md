# Batter Prop Core Guardrails

Batter props are core model candidates when Bovada lines, active roster context, MLB hitting stats and available Savant quality signals support a projection. They must still carry market-specific guardrails because batter markets are more lineup-, context- and variance-sensitive than most pitcher props.

## Constraints

- Use the standard daily, player, game, team and correlation caps.
- Active batter exposure is capped at $900 MXN per day and 2 batter BET per slate.
- Cap same player/game batter exposure at 1 active BET; additional correlated picks move to WATCH.
- Only `batter_hits` and `batter_total_bases` can become active BET candidates.
- Active batter BET candidates require at least 100 PA, paired over/under market coverage and `baseball_savant` source coverage.
- Home runs and stolen bases are OBSERVE-only.
- Runs, RBI and H+R+RBI are WATCH-only until lineup, team total and adjacent-hitter context is available.
- Single-sided markets are OBSERVE-only until paired market validation exists.
- Low plate-appearance samples are WATCH-only.
- Avoid correlated stacks across hits, total bases, RBI and runs.
- Require confirmed lineup position when possible.

## Hits

Inputs:

- Batter contact rate and hit profile.
- Pitcher handedness and contact allowed.
- Lineup position and plate appearance projection.
- Park hit factors.

Hits props are lower payout and require careful fair pricing.

## Total Bases

Inputs:

- Batter power and extra-base hit profile.
- Pitcher slugging allowed.
- Park and weather boost or drag.
- Lineup quality around hitter.

Total bases carry more variance than hits; size accordingly.

## Home Runs

Inputs:

- Batter barrel rate and fly-ball profile.
- Pitcher HR/FB, pitch mix and location weakness.
- Park HR factor and weather.

Home runs are currently OBSERVE-only because the weekly review showed high variance and weak operational signal.

## Runs / RBI

Inputs:

- Lineup slot.
- Team implied total.
- Adjacent hitters and bullpen context.
- Base/out dependency and correlation with other picks.

Runs and RBI depend heavily on context. They are currently WATCH-only until lineup slot, team implied total and adjacent hitters are consistently available.
