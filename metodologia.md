# Metodologia

## Bankroll

- Bankroll inicial: 100u = $10,000 MXN.
- Unidad base: 1u = $100 MXN.
- Riesgo maximo diario: 12u.
- Riesgo maximo por jugador: 3u.
- No aumentar stake para recuperar perdidas.

## Tiers

PRIME:

- Edge claro, datos completos y mercado liquido.
- Alta conviccion del modelo y contexto sin alertas mayores.
- Stake sugerido: 1.5u a 3u.

STRONG:

- EV positivo con buena cobertura, pero menor margen o una alerta controlada.
- Stake sugerido: 0.75u a 1.5u.

LEAN:

- EV moderado o cobertura parcial.
- Solo se juega si no rompe caps y no desplaza mejores edges.
- Stake sugerido: 0.25u a 0.75u.

## Caps

- Maximo 12u por dia.
- Maximo 3u por jugador.
- Props de bateadores usan los caps core de dia, jugador, juego, equipo y correlacion.
- No apilar picks altamente correlacionados sin ajustar stake.
- HR y stolen bases de bateadores quedan limitados a LEAN por varianza.
- Mercados one-sided de bateadores quedan limitados a STRONG.

## Reglas de Muestra y Ajuste

- Muestras pequenas no deben dominar el modelo.
- Splits recientes ayudan como ajuste, no como base unica.
- Cambios de rol, lesiones, pitch count y bullpen usage pueden justificar reducciones.
- Si el lineup, pitcher abridor o clima no esta confirmado, baja score o espera.
- Si el mercado se mueve contra el pick antes de apostar, recalcula EV y CLV esperado.

## Priorizacion

El modelo cuantitativo define candidatos. El contexto externo valida o reduce confianza. Ninguna narrativa supera una linea sin EV.
