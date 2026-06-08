# Pitcher Prop Model

The pitcher model prices strikeouts, outs/IP, hits allowed, walks, and earned runs using current Bovada lines plus pitcher, opponent, park, weather, role, and market context.

## Opponent Lineup Matchup Adjustment

The pitcher projection is adjusted for the **opposing lineup**, split by the
pitcher's throwing hand. The model now prefers an active-roster lineup profile
built from the opponent hitters with the most plate appearances, then falls back
to the opponent team split versus LHP or RHP when player-level context is not
available:

- A bounded multiplier (±15%, centered on league average) scales the projection by
  opponent lineup K% for strikeouts, opponent AVG for hits allowed, opponent BB%
  for walks, and opponent OPS for earned runs. Outs/IP use a mild inverse of
  opponent OPS (a strong lineup trims expected outs).
- The active lineup profile uses batter splits versus the starter's throwing hand
  when sample size is sufficient; otherwise it uses the hitter's season row.
- Missing opponent context falls back to neutral (no adjustment), so the model
  behaves exactly as before when splits are unavailable.

The adjustment can lower as well as raise the projection. It flows into model
probability, EV and tier, also feeds the matchup component of the quant score, and
the applied multiplier is recorded in the candidate notes (e.g.
`vs STL active lineup x1.08` or `vs STL lineup x1.08` when using the team fallback).

## Strikeouts

Core inputs:

- Pitcher K rate, swinging strike rate and called strike plus whiff profile.
- Opponent K rate by handedness.
- Projected pitch count and innings ceiling.
- Umpire and park context when available.
- Recent velocity, pitch mix and injury alerts.

Adjust down for pitch count limits, tough contact profile, low chase opponents, weather delays or early bullpen plans.

## Outs / Innings Pitched

Core inputs:

- Projected pitch count.
- Manager tendencies.
- Bullpen availability.
- Opponent run environment.
- Pitcher efficiency, walk rate and contact profile.

Avoid overs when blowup risk, strict limits or delay risk are material.

## Hits Allowed

Core inputs:

- Pitcher contact quality allowed.
- Opponent batting average, xBA and contact profile by handedness.
- Park hit factors.
- Defensive context where available.

Treat hits allowed as volatile and reduce stake when batted-ball variance is high.

## Walks

Core inputs:

- Pitcher BB rate and zone rate.
- Opponent walk rate and chase rate.
- Umpire zone context when available.
- Recent command indicators.

Walk props require clear edge because single-event variance is high.

## Earned Runs

Core inputs:

- Pitcher run prevention metrics.
- Opponent power and run environment.
- Park and weather factors.
- Bullpen inheritance risk.

Earned runs are noisy. Require stronger EV or smaller stake.

## Output

Every priced pitcher prop must include model probability, fair odds, EV, quant score, external score, total score, tier, stake and notes.
