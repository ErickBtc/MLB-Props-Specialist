---
name: Flujo Diario de Props (Daily Props Workflow)
description: "Ejecuta el flujo completo del día: fetch de Bovada → scoring → tracking → grading → review"
type: skill
---

# Flujo Diario de Props - Skill

Use este skill para ejecutar el pipeline completo del día desde fetch hasta review.

## Sintaxis

```
/daily-props --date YYYY-MM-DD [--no-fetch] [--no-grade] [--no-review] [--no-append]
```

## Parámetros

- `--date` (requerido): Fecha en formato YYYY-MM-DD
- `--no-fetch`: Omitir fetch (usar cached data)
- `--no-grade`: Omitir auto-grading
- `--no-review`: Omitir daily review
- `--no-append`: No guardar candidates en props_tracker.csv

## Flujo Estándar

El flujo completo corre estos comandos en orden:

### 1. Fetch + Score
```bash
.venv/bin/python src/main.py --date 2026-05-20 --fetch --book bovada --append-tracker
```

Outputs:
- `outputs/{date}-props-report.md` - Daily report con candidates
- `data/processed/{date}-candidate-snapshots.json` - Snapshot de todos los candidates
- Updates `props_tracker.csv` con BET y WATCH rows

### 2. Auto-Grade (después de games)
```bash
.venv/bin/python src/grade.py --date 2026-05-20 --auto
```

Gradesall BET/WATCH rows con resultados finales.

### 3. Daily Review
```bash
.venv/bin/python src/review.py --daily 2026-05-20
```

Outputs:
- `reports/daily_reviews/{date}-review.md` - Daily review con lecciones

## Ejemplo Completo

```bash
# Día 1: Fetch y scoring
.venv/bin/python src/main.py --date 2026-05-20 --fetch --book bovada --append-tracker

# (Juegos terminan, resultado disponible)

# Día 1+: Grade + Review
.venv/bin/python src/grade.py --date 2026-05-20 --auto
.venv/bin/python src/review.py --daily 2026-05-20
```

## Archivos Generados

| Comando | Output | Propósito |
|---------|--------|-----------|
| main.py | `outputs/{date}-props-report.md` | Daily props report |
| main.py | `data/processed/{date}-candidate-snapshots.json` | Raw candidates + audit |
| main.py | `props_tracker.csv` | Bet tracking (append mode) |
| grade.py | `props_tracker.csv` | Update GRADE status y resultados |
| review.py | `reports/daily_reviews/{date}-review.md` | Daily review + lessons |

## Troubleshooting

- **"Module not found"**: Asegúrate de estar en `.venv` → `.venv/bin/activate`
- **"No props fetched"**: Bovada puede no tener slate para esa fecha
- **"Stale data warning"**: Fetch se hizo hace mucho; corre con `--fetch` de nuevo
- **Grade no actualiza**: Los resultados finales deben estar disponibles en MLB Stats

## Next Steps

Después del flujo diario:
- Revisar report en `outputs/{date}-props-report.md`
- Verificar props en `props_tracker.csv`
- Leer daily review en `reports/daily_reviews/{date}-review.md`
- Capturar lecciones para mejora continua
