# Metodologia

## Bankroll

- Bankroll inicial: $10,000 MXN.
- Stakes fijos por tier: PRIME $1,000 MXN, STRONG $500 MXN, LEAN $300 MXN.
- Riesgo maximo diario: $3,000 MXN para pitcher props y $900 MXN para bateadores.
- Volumen activo temporal: maximo 4 BET por dia, con maximo 2 pitcher y 2 batter.
- Riesgo maximo por jugador: control interno del modelo para evitar sobreexposicion.
- No aumentar stake para recuperar perdidas.

## Tiers

PRIME:

- Edge claro, datos completos y mercado liquido.
- Alta conviccion del modelo y contexto sin alertas mayores.
- Stake fijo: $1,000 MXN.
- Estado actual: desactivado temporalmente hasta que el modelo valide calibracion con muestra suficiente.

STRONG:

- EV positivo con buena cobertura, pero menor margen o una alerta controlada.
- Stake fijo: $500 MXN.

LEAN:

- EV moderado o cobertura parcial.
- Solo se juega si no rompe caps y no desplaza mejores edges.
- Stake fijo: $300 MXN.

## Caps

- Maximo diario de pitcher props: $3,000 MXN.
- Maximo diario de bateadores: $900 MXN.
- Maximo diario activo: 4 BET, con maximo 2 pitcher y 2 batter.
- Maximo por jugador: control interno del modelo para evitar sobreexposicion.
- Props de bateadores usan los caps core de dia, jugador, juego, equipo y correlacion.
- Cap duro de correlacion para bateadores: maximo 1 BET por jugador/juego; cualquier segundo candidato se desplaza a WATCH.
- Bateadores solo pueden quedar como BET en `batter_hits` y `batter_total_bases`.
- `batter_runs`, `batter_rbis` y `batter_hits_runs_rbis` quedan WATCH-only hasta tener mejor contexto de lineup, team total y correlacion.
- `batter_home_runs` y `batter_stolen_bases` quedan OBSERVE-only por varianza y perfil lotto.
- Mercados single-sided de bateadores quedan OBSERVE-only sin validacion pareada over/under.
- Bateadores con menos de 100 PA quedan WATCH-only.
- Bateadores sin cobertura `baseball_savant` quedan WATCH-only.
- Pitcher strikeout overs con muestra de starter insuficiente quedan WATCH; con muestra estable quedan como maximo LEAN mientras se reconstruyen guardrails de rol, pitch count y matchup.
- WATCH se reserva para candidatos cerca de bet threshold con contexto completo o caps recuperables; OBSERVE se usa para longshots, contexto faltante, HR/SB lotto y single-sided sin validacion.

## Reglas de Muestra y Ajuste

- Muestras pequenas no deben dominar el modelo; para bateadores el piso operativo de BET es 100 PA.
- Splits recientes ayudan como ajuste, no como base unica.
- Cambios de rol, lesiones, pitch count y bullpen usage pueden justificar reducciones.
- Si el lineup, pitcher abridor o clima no esta confirmado, baja score, manda a WATCH/OBSERVE o espera.
- Si el mercado se mueve contra el pick antes de apostar, recalcula EV y CLV esperado.

## Priorizacion

El modelo cuantitativo define candidatos. El contexto externo valida o reduce confianza. Ninguna narrativa supera una linea sin EV.
