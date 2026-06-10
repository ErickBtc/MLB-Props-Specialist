# Metodología

Este documento define el comportamiento vinculante del recomendador.

## Probabilidad individual

La tasa de tiros a puerta por 90 minutos usa un posterior Gamma-Poisson:

```text
alpha = prior_posicion * fuerza_prior
        + SoT_club
        + 0.75 * SoT_internacional

beta  = fuerza_prior
        + 90s_club
        + 0.75 * 90s_internacional
```

Los priors iniciales son `FW=0.55`, `MF=0.30`, `DF=0.12` y `GK=0.01` SoT/90, con fuerza
equivalente a ocho partidos completos.

La probabilidad predictiva de cero tiros con exposición `e` es:

```text
P(0) = (beta / (beta + e)) ** alpha
P(>=1) = 1 - P(0)
```

La exposición combina minutos esperados y factores acotados de ataque, rival, rol, descanso,
sede, lesión y táctica. Los roles de cobrador principal de penales y balón parado aplican
ajustes explícitos y auditables desde el contexto diario.

## Minutos esperados

| Estado | Minutos |
|---|---:|
| `confirmed_starter` | 82 |
| `probable` | 72 |
| `uncertain` | 54 |
| `bench` | 24 |
| `unavailable` | 0 |

Un jugador `unavailable` no aparece en el ranking. Si falta contexto verificable, su
probabilidad se limita y se marca `context_missing`.

## Factores de contexto manuales

`attack_factor` y `opponent_defense_factor` se derivan automáticamente del Elo del proyecto
`12. WC` (`_with_rating_factors`); el valor manual en el contexto diario los multiplica, así
que normalmente debe quedar en `1.0` salvo evidencia adicional no capturada por el rating.

Los siguientes factores son responsabilidad exclusiva del contexto diario. Todos parten de
`1.0` y deben ajustarse dentro de los rangos orientativos siguientes, citando la fuente en
`sources`:

| Factor | Rango orientativo | Cuándo aplicarlo |
|---|---:|---|
| `rest_factor` | 0.92 - 1.00 | Penaliza si el equipo jugó su partido anterior con <4 días de descanso o viajó largas distancias entre sedes. |
| `venue_factor` | 0.90 - 1.05 | Penaliza partidos a gran altitud o clima adverso para el equipo visitante; premia condiciones de localía favorables. |
| `tactical_factor` | 0.90 - 1.10 | Refleja cambios de sistema/rol que aumenten o reduzcan los disparos esperados del jugador (ej. nuevo entrenador, lesión de un compañero que libera minutos de remate). |
| `role_factor` | 0.95 - 1.10 | Ajustes específicos de rol no cubiertos por `penalty_taker`/`set_piece_taker` (ej. jugador adelantado a una posición más ofensiva). |
| `injury_factor` | 0.50 - 1.00 | Reduce la probabilidad si el jugador arrastra una molestia física que no lo deja `unavailable` pero limita su intensidad o minutos de remate. |

El producto de todos los factores se acota a `[0.55, 1.60]`. Si no hay evidencia verificable
para un factor, debe quedar en `1.0`; no se inventan ajustes.

## Optimización survivor

Para cada candidato se estiman:

- probabilidad inmediata de `>=1 SoT`;
- popularidad del pick en el campo;
- valor futuro según tasa de tiro y partidos esperados restantes;
- supervivientes rivales después de la jornada.

El optimizador ejecuta por defecto 10,000 simulaciones reproducibles. La utilidad penaliza
gastar hoy un jugador de alto valor futuro y premia sobrevivir con una selección menos popular.
El tamaño inicial es 200 y se actualiza con el porcentaje real de sobrevivientes.

La supervivencia diaria del campo (`field_daily_survival`) usada en la simulación ya no es una
constante fija: se calcula como el promedio de `survival_pct` registrado en
`field_history` mediante `update-field`, acotado a `[0.05, 0.95]`. Antes de la primera
actualización de campo se usa el prior `0.58`.

La popularidad es estimada, no observada por jugador. Debe interpretarse como herramienta de
estrategia y no como dato factual. Cada `rank` evalúa, para los 5 mejores candidatos, cómo
cambiaría la recomendación si la popularidad estimada fuera la mitad o 1.5 veces la calculada.
Si el top-1 cambiaría en cualquiera de esos escenarios, el ranking incluye la advertencia
`popularity_sensitive_recommendation` para señalar que la elección depende fuertemente de un
supuesto no observado.

## Fuentes

- FIFA: planteles y Match Centre.
- Proyecto local `12. WC`: calendario, kickoffs, ratings, sedes y probabilidades de avance.
- FBref/soccerdata: tiros de clubes 2025-26.
- Kaggle `hubertsidorowicz/football-players-stats-2024-2025`: mirror público de datos FBref
  2024-25 usado cuando la protección anti-bot impide obtenerlos directamente.
- StatsBomb Open Data: eventos internacionales históricos.
- Contexto diario manual: alineaciones, lesiones, penales, balón parado, táctica y noticias.

Cada snapshot registra URL, timestamp, hash, estado y procedencia. El importador de `12. WC`
también registra commit y si su worktree tenía cambios locales.

## Liquidación

Solo cuentan tiros a puerta en periodos reglamentarios, incluyendo compensación. Los eventos
de prórroga y tanda de penales se conservan para auditoría, pero no determinan supervivencia.
Mientras no exista proveedor oficial del concurso, se usa `fifa_match_centre` y cualquier
discrepancia debe revisarse manualmente.

## Validación

El backtest recorre partidos en orden cronológico. Para cada jugador calcula su probabilidad
usando exclusivamente observaciones anteriores y después incorpora el resultado actual.
La calibración logística de cada fecha se ajusta solo con fechas anteriores; el ajuste final,
entrenado con todo el histórico disponible, se persiste para las predicciones futuras. Reporta
Brier score y log-loss crudos y calibrados, además de un desglose `by_position` (FW/MF/DF/GK)
para detectar sesgos sistemáticos de un grupo posicional. El review diario acumula las mismas
métricas para picks reales.

## Recalibración con resultados del torneo

`sot-survivor recalibrate` combina el histórico de StatsBomb con los picks ya `GRADED` del
Mundial 2026 (usando `raw_probability_at_least_one`, la probabilidad antes de calibrar y antes
del tope `context_missing`). Con ese conjunto combinado reajusta la calibración logística final
y la persiste en `model_calibration.json`, y vuelve a escribir
`data/reports/backtests/latest.json` con las métricas crudas, calibradas y por posición. Debe
ejecutarse después de cada `grade` (o periódicamente) para que el calibrador incorpore la
evidencia real del torneo en curso, no solo los torneos históricos usados en el `backtest`
inicial.

## Limitaciones conocidas

- Los datos internacionales (StatsBomb) cubren hasta AFCON 2023 / Euro y Copa América 2024; no
  incluyen amistosos o eliminatorias de 2025-2026, por lo que la forma reciente de un jugador
  en los meses previos al Mundial no está representada en `international_*`.
- La popularidad sigue siendo una estimación heurística; la advertencia
  `popularity_sensitive_recommendation` señala cuándo el ranking depende fuertemente de ese
  supuesto, pero no la corrige.
