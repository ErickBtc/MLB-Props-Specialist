# Batter Prop Core Guardrails

Batter props are core model candidates when Bovada lines, active roster context, MLB hitting stats and available Savant quality signals support a projection. They must still carry market-specific guardrails because batter markets are more lineup-, context- and variance-sensitive than most pitcher props.

## Opponent Matchup Adjustment

The batter projection is not a raw season rate. It is adjusted for the **opposing
starting pitcher**, split by handedness:

- Base rate uses the batter's split versus the starter's throwing hand (vs LHP or
  vs RHP) when that split has enough plate appearances; otherwise it falls back to
  the season rate. Switch hitters use the side opposite the pitcher's hand.
- A bounded multiplier (±15%, centered on league average) then scales the
  projection by how the starter suppresses the batter's side: opponent-AVG for
  hits, opponent-SLG for total bases, HR rate for home runs, and opponent-OPS for
  RBI / runs / hits+runs+RBI.

The adjustment can lower as well as raise the projection, so it sharpens the
estimate rather than inflating it. It flows into model probability, EV and tier,
and the applied multiplier is recorded in the candidate notes (e.g. `vs LHP x0.91`).

## Constraints

- Use the standard daily, player, game, team and correlation caps.
- Prefer LEAN sizing unless edge, sample size and data quality justify STRONG or PRIME.
- Home runs and stolen bases are max LEAN.
- Single-sided markets are max STRONG.
- Low plate-appearance samples are max LEAN.
- Avoid correlated stacks across hits, total bases, RBI and runs unless exposure is reduced.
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

Home runs require small stakes and clear price edge.

## Runs / RBI

Inputs:

- Lineup slot.
- Team implied total.
- Adjacent hitters and bullpen context.
- Base/out dependency and correlation with other picks.

Runs and RBI depend heavily on context. Do not overfit small samples.
