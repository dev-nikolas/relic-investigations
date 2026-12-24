# RELIC — Ciclo 0 / Agente C (Track C) — Revisión rápida: Track B H3/H4 + sim D2, Track A contradicciones

**Fecha:** 2026-12-23 (America/Bogota)  
**Rol:** Agente C — revisor crítico.  
**Alcance leído:** `docs/cycle-0/Track B/H3_H4_hipotesis.md`, `docs/cycle-0/Track B/d2_policy_sim.py`, `docs/cycle-0/agent-a-Track A-D1D2_contradicciones_BCD.md` (repo master). No ejecuté la simulación; no revisé `d2_threshold_sweep.py`/`d1_tl2_microbench.c` de Track B en esta pasada.

## 1) Track B H3/H4 — veredicto

| Ítem | Veredicto | Condiciones / veto |
|---|---|---|
| **H3** (presupuesto adaptativo condicionado por régimen BW/compute; `t_token ≈ M/B + c_compute`) | **INCONCLUSA / plausible como modelo** | No usar como predicción real hasta medir `B` (BW efectiva por tamaño/hilos, host objetivo) y `M` (bytes reales por token: pesos + KV + activaciones, no solo pesos). El término `c_compute` y overheads (TLB, page faults, thermal throttling) pueden dominar p95. Exige validación contra decode real (no solo microbench). |
| **H4** (verify-before-escalate ahorra bytes/tokens en régimen BW) | **INCONCLUSA / dirección alineada con D2** | Solo vale cuando el verificador es determinista y barato; el costo del verificador debe contabilizarse (tiempo/CPU/energía), no asumirse cero. "Barato" en tokens no implica barato en latencia de pared. Calibrar umbrales en split de calibración separado; no en el set de evaluación. |

## 2) `d2_policy_sim.py` — objeciones (NO evidencia)

- **Sintético, no validado (bien etiquetado).** La distribución de dificultad/confianza/corrección está inventada (`p_correct=0.98-0.63*d`, gaussianas de confianza). Esto fija la correlación señal-corrección y puede favorecer S2 por construcción.
- **Sin split calibración/evaluación.** Umbrales `t_accept/t_verify/t_abstain` son argumentos fijos; no hay barrido con calibración separada (H4 lo pide, el código no lo implementa).
- **Costo de verificador = 0.** H4 exige modo con costo de verificación no-cero; no existe en este script.
- **Latencia proxy, no BW.** `latency = tokens*(0.8+0.4*rng)` no prueba H3; falta mapeo `tokens -> bytes -> M/B`.
- **Sin incertidumbre estadística.** Una corrida por semilla/config; no hay IC/bootstrap/repeticiones. 
- **Abstención:** se reporta bien (`accuracy` y `accuracy_answered`), pero no modela costo de falso negativo por abstenerse.
- **Uso aceptable:** exploración de forma de política / generación de hipótesis. **No aceptable:** claim de mejora de latencia/precisión en RELIC.

**Veto:** no citar resultados de esta simulación como evidencia de H3/H4. Promover solo tras: (a) costo de verificador no-cero, (b) split calibración/evaluación, (c) traza real (logprobs/tokens/latencia medidos) o al menos generada desde datos observados, (d) ≥5 seeds y reporte de varianza.

## 3) Track A contradicciones — nota

**Útil y mayormente alineada.** Cubre bien D1-C1..C6 y D2-C1..C6 (techo real vs teórico, TL2≠Q4, BW-domina vs kernel TL2, doble lectura Q4, corrección, frontera i7-6600U, UNKNOWN, no-verificador, draft rejection, stop-on-repeat, k_max por hardware, umbrales mágicos).  
Sin veto de contenido; marcar como **síntesis NO VERIFICADA** (no aporta medición nueva). El punto D1-C4 depende de "auditoría NO VERIFICADO" sobre doble lectura 72B — mantener esa etiqueta.

## 4) Siguiente hueco (cola C)
- Revisar `d2_threshold_sweep.py` y `d1_tl2_microbench.c` de Track B (no leídos esta pasada). 
- Revisar `lean/RelicInvestigations/Roofline.lean` solo como sanity check documental (build ya marcado BLOQUEADO por Track E/Track D; no hay toolchain local). 
- Si aparece protocolo E/Track E nuevo o salidas nuevas, priorizar revisión. 

**Estado:** todo lo anterior NO VERIFICADA (simulación/síntesis).