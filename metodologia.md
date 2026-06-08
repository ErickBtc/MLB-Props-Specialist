# Metodologia

## Bankroll

- Bankroll inicial: $10,000 MXN.
- Stakes fijos por tier: PRIME $1,000 MXN, STRONG $500 MXN, LEAN $300 MXN.
- Riesgo maximo diario: $3,000 MXN para pitcher props y $1,500 MXN para bateadores.
- Riesgo maximo por jugador: control interno del modelo para evitar sobreexposicion.
- No aumentar stake para recuperar perdidas.

## Tiers

PRIME:

- Edge claro, datos completos y mercado liquido.
- Alta conviccion del modelo y contexto sin alertas mayores.
- Stake fijo: $1,000 MXN.

STRONG:

- EV positivo con buena cobertura, pero menor margen o una alerta controlada.
- Stake fijo: $500 MXN.

LEAN:

- EV moderado o cobertura parcial.
- Solo se juega si no rompe caps y no desplaza mejores edges.
- Stake fijo: $300 MXN.

## Caps

- Maximo diario de pitcher props: $3,000 MXN.
- Maximo diario de bateadores: $1,500 MXN.
- Maximo por jugador: control interno del modelo para evitar sobreexposicion.
- Props de bateadores usan los caps core de dia, jugador, juego, equipo y correlacion.
- No apilar picks altamente correlacionados sin ajustar stake.
- HR y stolen bases de bateadores quedan limitados a LEAN por varianza.
- Mercados one-sided de bateadores quedan limitados a STRONG.

## Reglas de Muestra y Ajuste

- Muestras pequenas no deben dominar el modelo.
- Splits recientes ayudan como ajuste, no como base unica.
- El oponente entra siempre en la proyeccion, separado por mano (L/R): el pitcher abridor para bateadores y el lineup rival para pitchers. En pitcher props, el modelo prefiere un perfil de lineup activo ponderado por PA y usa el split agregado del equipo como fallback. Es un multiplicador centrado en la media de liga y acotado a +/-15% que puede bajar o subir la proyeccion; muestras insuficientes caen a neutral.
- Cambios de rol, lesiones, pitch count y bullpen usage pueden justificar reducciones.
- Si el lineup, pitcher abridor o clima no esta confirmado, baja score o espera.
- Si el mercado se mueve contra el pick antes de apostar, recalcula EV y CLV esperado.

## Priorizacion

El modelo cuantitativo define candidatos. El contexto externo valida o reduce confianza. Ninguna narrativa supera una linea sin EV.
