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

## Optimización survivor

Para cada candidato se estiman:

- probabilidad inmediata de `>=1 SoT`;
- popularidad del pick en el campo;
- valor futuro según tasa de tiro y partidos esperados restantes;
- supervivientes rivales después de la jornada.

El optimizador ejecuta por defecto 10,000 simulaciones reproducibles. La utilidad penaliza
gastar hoy un jugador de alto valor futuro y premia sobrevivir con una selección menos popular.
El tamaño inicial es 200 y se actualiza con el porcentaje real de sobrevivientes.

La popularidad es estimada, no observada por jugador. Debe interpretarse como herramienta de
estrategia y no como dato factual.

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
Brier score y log-loss crudos y calibrados. El review diario acumula las mismas métricas para
picks reales.
