# Avance relevante para RELIC — ciclo único

**Fecha:** 2026-12-23 (America/Bogota)  
**Área:** D2 — presupuesto de razonamiento local  
**Estado:** candidato accionable; **NO VERIFICADO en RELIC ni en el hardware objetivo**.

## Hallazgo

**When To Solve, When To Verify: Compute-Optimal Problem Solving and Generative Verification for LLM Reasoning** (Singhi et al., COLM 2025; arXiv v2, 19-oct-2025) estudia un presupuesto fijo de inferencia comparando Self-Consistency (SC: generar varias soluciones y votar) contra verificación generativa (GenRM). En sus experimentos, SC fue más eficiente para la mayoría de presupuestos prácticos; GenRM necesitó hasta ~8× más cómputo para igualar a SC y el escalado óptimo favoreció generar soluciones más agresivamente que aumentar verificaciones.

Fuentes verificadas: [paper/arXiv](https://arxiv.org/abs/2504.01005) y [código oficial Apache-2.0](https://github.com/nishadsinghi/sc-genrm-scaling). El código usa vLLM y datasets de razonamiento; por tanto, la evidencia externa no demuestra rendimiento de RELIC.

## Aplicación concreta a D2

Cambiar la política D2 de “verificar primero o escalar de forma fija” a una política de presupuesto **candidate-first**:

1. generar candidatos independientes hasta consumir una fracción `g` del presupuesto;
2. agrupar/votar respuestas (SC) y usar el verificador determinista ya disponible;
3. reservar GenRM o verificaciones caras solo si la confianza/voto queda bajo un umbral;
4. registrar tokens, tiempo, número de candidatos, verificaciones y exactitud por caso.

Esto es compatible con CPU modesta porque no exige entrenar un modelo nuevo ni GPU; el coste adicional es inferencia local repetida y el verificador existente. No implica que GenRM deba eliminarse: su uso queda condicionado a incertidumbre.

## Experimento mínimo falsable (un solo siguiente ensayo)

Sobre el taskset D2 canónico ya existente, con el mismo modelo, semillas, `max_tokens` y presupuesto total:

- **B0:** política actual/fija.
- **B1:** SC candidate-first con `g ∈ {0.75, 0.90}` del presupuesto y verificación cara solo en casos ambiguos.
- comparar exactitud, abstención correcta, tokens, latencia p50/p95 y coste de verificación.
- criterio: B1 solo es mejora si mantiene o aumenta exactitud y reduce coste/latencia total; si no, se descarta.

La medición queda **pendiente/bloqueada**: el ciclo-0 reporta simulaciones/replays, no inferencia real con servidor y modelo en el hardware objetivo. No se ejecutó ningún ensayo adicional en este ciclo.

## Veredicto

**Sí hay avance relevante:** una regla de asignación de presupuesto directamente transferible a D2 y con una prueba pequeña, falsable y de bajo coste. **No hay avance validado para RELIC todavía.**
