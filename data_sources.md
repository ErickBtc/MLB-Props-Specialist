# Data Sources

## Source Hierarchy

1. Bovada: book oficial para lineas, cuotas y disponibilidad.
2. MLB official data: schedule, probable pitchers, box scores, player stats and game status.
3. Public market references: alternate books or odds screens for movement context only.
4. Team and beat sources: lineup, injury and role context.
5. Weather sources: game environment, wind, temperature and postponement risk.

## Fetchers

Fetcher modules belong in `src/fetchers/`.

Expected fetcher categories:

- Bovada props and odds.
- MLB schedule and game metadata.
- Probable pitchers and lineups.
- Player and team stat context.
- Weather and park context.
- Market comparison snapshots.

## Opponent / Matchup Context

The prop model is matchup-aware: every projection is adjusted by who the player
faces, split by handedness (L/R), from MLB Stats API season `statSplits`:

- Batter L/R hitting splits and `batSide` — batched in the hitter `people` fetch
  (`type=[season,statSplits], sitCodes=[vl,vr]`).
- Probable pitcher L/R splits and `pitchHand` — `fetch_pitcher_splits` (the
  schedule probable-pitcher hydrate does not carry `pitchHand`, so this fetch is
  required).
- Active-roster hitter stats for all slate teams — used to build the preferred
  opponent lineup profile for pitcher props, weighted toward the top plate
  appearance hitters on the active roster.
- Opponent team L/R hitting splits — `fetch_team_hitting_splits` for every team
  on the slate, used as the fallback when player-level lineup context is missing.

Selection respects split semantics: a hitter/team `vl` split is vs left-handed
*pitchers*, while a pitcher `vl` split is vs left-handed *batters*. Switch
hitters resolve to the side opposite the pitcher's throwing hand. Missing or
small-sample splits fall back to neutral (no adjustment).

## Source Coverage

Each slate should record source coverage as complete, partial, or missing. Missing coverage must reduce confidence and be reflected in notes.

## Data Rules

- Save raw snapshots in `data/raw/`.
- Save normalized datasets in `data/processed/`.
- Do not overwrite raw data without a dated or traceable replacement.
- Do not fabricate unavailable fields.
- Preserve source timestamps when available.
