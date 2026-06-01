# Pitcher Prop Model

The pitcher model prices strikeouts, outs/IP, hits allowed, walks, and earned runs using current Bovada lines plus pitcher, opponent, park, weather, role, and market context.

## Strikeouts

Core inputs:

- Pitcher K rate, swinging strike rate and called strike plus whiff profile.
- Opponent K rate by handedness.
- Projected pitch count and innings ceiling.
- Umpire and park context when available.
- Recent velocity, pitch mix and injury alerts.

Adjust down for pitch count limits, tough contact profile, low chase opponents, weather delays or early bullpen plans.

Strikeout overs are temporarily restricted: limited starter samples move to WATCH, and stable starter samples are capped at LEAN while role, pitch-count and matchup guardrails are rebuilt.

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
