# World Cup SOT Survivor

Sistema personal para elegir diariamente un jugador que registre al menos un tiro a puerta
en la Copa Mundial 2026. Cada jugador solo puede utilizarse una vez.

El recomendador combina tasas de tiro de clubes, eventos internacionales, alineaciones,
ratings de selección, dificultad del rival, valor futuro del jugador y popularidad estimada
en un survivor de aproximadamente 200 participantes.

## Reglas operativas

- Zona de la jornada: `America/Monterrey`.
- Solo participan partidos que no hayan iniciado al momento de la solicitud.
- Cuenta el tiempo reglamentario y la compensación. No cuenta prórroga ni penales.
- Un jugador registrado no puede volver a utilizarse.
- `rank` recomienda, pero no bloquea al jugador. Solo `record-pick` modifica el estado.
- Datos ausentes reducen la confianza; no se inventan estadísticas.

## Instalación

La ruta del proyecto contiene espacios. En este entorno macOS, usa instalación normal en vez
de editable:

```bash
cd "/Users/erickbtc/Documents/7. Proyectos/World Cup SOT Survivor"
python3 -m venv .venv
.venv/bin/pip install ".[data,dev]"
```

## Preparación inicial

```bash
.venv/bin/sot-survivor bootstrap \
  --wc-repo "/Users/erickbtc/Documents/12. WC"

.venv/bin/sot-survivor refresh-stats
```

`bootstrap` importa en modo de solo lectura:

- calendario y kickoffs oficiales;
- sedes, ratings y simulaciones del proyecto `12. WC`;
- los 1,248 jugadores de las listas oficiales FIFA.

`refresh-stats` incorpora:

- FBref 2025-26 mediante `soccerdata`;
- el mirror público Kaggle del dataset FBref 2024-25 cuando FBref bloquea automatización;
- StatsBomb Open Data para Mundial 2018/2022, Euro 2024, Copa América 2024 y AFCON 2023.

Para una actualización rápida sin historial internacional:

```bash
.venv/bin/sot-survivor refresh-stats --skip-statsbomb
```

## Flujo diario

1. Generar la plantilla:

```bash
.venv/bin/sot-survivor context-template --date 2026-06-11
```

2. Completar `data/context/2026-06-11.json` con alineaciones, lesiones, roles, noticias y
fuentes. Los estados permitidos son:

```text
confirmed_starter | probable | uncertain | bench | unavailable
```

Los campos `injury_factor`, `penalty_taker` y `set_piece_taker` registran explícitamente
disponibilidad física y responsabilidades ofensivas. Todo cambio debe acompañarse de URLs en
`sources` y un `source_health` coherente.

3. Generar el ranking usando la hora real de solicitud:

```bash
.venv/bin/sot-survivor rank \
  --date 2026-06-11 \
  --as-of 2026-06-11T08:00:00-06:00
```

El ranking completo queda en `data/reports/daily/` como JSON, CSV y Markdown.

4. Registrar el pick enviado:

```bash
.venv/bin/sot-survivor record-pick \
  --date 2026-06-11 \
  --player mex-santiago-gimenez
```

5. Liquidar y actualizar el campo:

```bash
.venv/bin/sot-survivor grade \
  --date 2026-06-11 \
  --regulation-sot 1 \
  --extra-time-sot 0 \
  --provider fifa_match_centre

.venv/bin/sot-survivor update-field \
  --date 2026-06-11 \
  --survival-pct 62.5

.venv/bin/sot-survivor review --date 2026-06-11
```

6. Recalibrar el modelo con los resultados reales acumulados del torneo:

```bash
.venv/bin/sot-survivor recalibrate
```

Combina el histórico de StatsBomb con los picks ya liquidados (`GRADED`) y actualiza
`data/processed/model_calibration.json`. Ejecútalo después de cada `grade` para que el
calibrador incorpore la evidencia real del Mundial 2026.

## Backtest

```bash
.venv/bin/sot-survivor backtest \
  --input data/normalized/statsbomb/historical.json
```

El backtest es walk-forward: la observación de un partido solo entra al historial después de
haber generado su probabilidad. Reporta métricas crudas y calibradas, y guarda el ajuste
logístico final en `data/processed/model_calibration.json`. Los rankings posteriores cargan
ese calibrador automáticamente.

## Verificación

```bash
make test
make lint
make verify
```

Consulta [metodologia.md](metodologia.md) para las fórmulas, supuestos y limitaciones.
