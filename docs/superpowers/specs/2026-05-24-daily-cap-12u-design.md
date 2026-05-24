# Daily Cap 12u Design

## Goal

Increase MLB Props Specialist's daily exposure cap from 8u to 12u.

## Scope

The change must keep runtime behavior, default configuration, tests, and public project documentation aligned around a 12u daily cap.

## Design

- Set `caps.daily_u` in `config.json` to `12`.
- Update default daily cap values in `src/config.py` and `src/pipeline.py` from `8.0` to `12.0`.
- Update tests that assert the default daily cap so regressions are caught.
- Update documentation references in `model_audit.md` and `metodologia.md` from 8u to 12u.

## Risk Controls

All other caps remain unchanged:

- Player cap remains 3u.
- Game cap remains 4u.
- Team cap remains 4u.
- Correlated cluster cap remains 3u.
- Batter beta remains capped at 25% of daily exposure, which makes the derived batter beta cap 3u under a 12u daily cap.

## Verification

Run the focused config and cap-related tests first, then run the full test suite if feasible.
