---
name: Instrucciones para Código - MLB Props
description: "Guidance para editar/entender código en src/ - patterns, testing, imports, data structures"
type: file-instructions
applyTo: "src/**/*.py"
---

# Instrucciones para Código - src/

Cuando trabajes con código en `src/`, ten en cuenta estos patterns y convenciones.

## Estructura de Módulos

- **`config.py`** - Carga `config.json`, retorna objeto `Config` con bankroll, stakes, caps, freshness
- **`models/`** - Pitcher model (`PitcherModel`), scoring logic, probability calculations
- **`fetchers/`** - Bovada fetcher, MLB Stats fetcher, market data, base cache class
- **`pipeline.py`** - `build_prop_candidates()` - toma props, games, pitcher_stats; retorna list de candidates
- **`report.py`** - `render_daily_report()` - genera markdown report
- **`grade.py`** - Grading logic para bets (win/loss/push)
- **`review.py`** - Daily/weekly review generation
- **`snapshots.py`** - `build_candidate_snapshots()` - JSON serialization de candidates
- **`tracker.py`** - `append_tracker_rows()` - Manejo de `props_tracker.csv`
- **`freshness.py`** - Warnings para stale data

## Tipos de Datos Importantes

### Candidate
```python
{
    "status": "BET" | "WATCH" | "PASS",
    "date": "2026-05-20",
    "player_name": "...",
    "prop_type": "pitcher_strikeouts | batter_hits | ...",
    "line": 6.5,
    "projection": 7.2,
    "model_probability": 0.68,
    "fair_odds": -210,
    "ev": 0.12,  # EV pct
    "tier": "PRIME" | "STRONG" | "LEAN",
    "stake_u": 10,  # Units
    "exposure": {...},  # Exposure check
    "rationale": "...",
    "source_coverage": {...}
}
```

### SourceRecord
```python
{
    "type": "bovada" | "mlb_stats" | "schedule" | ...",
    "timestamp": "2026-05-20T14:30:00Z",
    "fresh_minutes": 15,
    "record": {...}  # Raw data
}
```

## Patterns

1. **Config loading** - Siempre carga `config.json` con `load_config()` para acceder a stakes, caps, bankroll
2. **Caching** - Usa `FetchCache` para almacenar fetches; no hagas refetch de datos ya cached
3. **Dates** - Usa strings `YYYY-MM-DD`, no datetime objects
4. **MXN vs Units** - `tier_stakes_mxn` está en dinero real; `stake_u` está en unidades; `bankroll_unit_mxn` es el factor de conversión
5. **Candidate filtering** - `candidates` con status BET/WATCH van a tracker; PASS se descarta
6. **Exposure tracking** - El pipeline valida caps de exposure antes de marcar como BET

## Testing

- Tests viven en `tests/`
- Fixtures en `tests/fixtures/` (JSON samples, CSVs)
- Pattern: `test_*.py` con `def test_*():`
- Usa `pytest` para correr: `.venv/bin/pytest tests/`
- Importa tipos y funciones del src/ normalmente (pytest agrega src/ al path)

Ejemplo:
```python
def test_build_prop_candidates():
    candidates = build_prop_candidates(
        props=[...],
        games=[...],
        pitcher_stats=[...],
        bankroll_unit_mxn=1000,
        # ... otros params
    )
    assert len(candidates) > 0
    assert candidates[0]["status"] in {"BET", "WATCH", "PASS"}
```

## Error Handling

- **Stale data**: Log warning, no crash. Snapshot captureswarning text para reportar al user.
- **Missing props**: Return empty list, log en freshness audit
- **Invalid line/projection**: Skip candidate con rationale "invalid data"
- **Config missing**: Falla early con mensaje claro del required field

## Output Paths

- Reports: `outputs/{date}-props-report.md`
- Snapshots: `data/processed/{date}-candidate-snapshots.json`
- Daily reviews: `reports/daily_reviews/{date}-review.md`
- Weekly reviews: `reports/weekly_reviews/`

Siempre crea parent directories si no existen.

## Imports

El proyecto NO tiene dependencias externas além de stdlib y requests. No imports:
- `numpy`, `pandas`, `sklearn`
- `asyncio` (todo es sync)
- Custom modules de afuera

Mantén simple: json, pathlib, argparse, dataclasses.

## Comentarios

- Sin comentarios a menos que el WHY sea no-obvio (hidden constraint, workaround, subtle invariant)
- Nombres de función/variable deben ser self-documenting
- No documentes QUÉ hace el código, documenta POR QUÉ si es sorprendente
