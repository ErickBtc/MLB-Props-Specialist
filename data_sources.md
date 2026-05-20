# Data Sources

## Source Hierarchy

1. PlayDoIt: book oficial para lineas, cuotas y disponibilidad.
2. MLB official data: schedule, probable pitchers, box scores, player stats and game status.
3. Public market references: alternate books or odds screens for movement context only.
4. Team and beat sources: lineup, injury and role context.
5. Weather sources: game environment, wind, temperature and postponement risk.

## Fetchers

Fetcher modules belong in `src/fetchers/`.

Expected fetcher categories:

- PlayDoIt props and odds.
- MLB schedule and game metadata.
- Probable pitchers and lineups.
- Player and team stat context.
- Weather and park context.
- Market comparison snapshots.

## Source Coverage

Each slate should record source coverage as complete, partial, or missing. Missing coverage must reduce confidence and be reflected in notes.

## Data Rules

- Save raw snapshots in `data/raw/`.
- Save normalized datasets in `data/processed/`.
- Do not overwrite raw data without a dated or traceable replacement.
- Do not fabricate unavailable fields.
- Preserve source timestamps when available.
