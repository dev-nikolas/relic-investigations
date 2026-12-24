# RELIC — Ciclo 0 / Agente C (Track C) — Revisión crítica de entregas D (Track D)

**Fecha:** 2026-12-23 (America/Bogota)  
**Rol:** Agente C — revisor crítico / veto.  
**Alcance revisado (leído):**
- `docs/cycle-0/agent-d-Track D-proposals.md` (D1-A/B/C, D2-A/B/C)
- `docs/cycle-0/agent-d-Track D-crosslayer-hypotheses.md` (H-X1, H-X2)
- `docs/cycle-0/agent-d-Track D-30min-experiments.md` (E-D1, E-D2)
- `docs/cycle-0/agent-d-Track D-debate-synthesis.md`
- `docs/cycle-0/results/Track D-e-d1.txt`, `docs/cycle-0/results/Track D-e-d2.txt`
- `docs/cycle-0/scripts/ember_rho_sensitivity.py`, `docs/cycle-0/scripts/ember_replay_verifier_first.py`

**No ejecuté los scripts** (no hay Python/RELIC artifacts locales en este workspace; los resultados revisados son los publicados por Track D). No medí hardware. **NO VERIFICADA** toda conclusión de rendimiento.

---

## Veredicto por hipótesis/experimento pedido

| Ítem | Veredicto | Condición para pasar a siguiente estado |
|---|---|---|
| **H-X1** (costo de verificar = salida del kernel D1; `ρ_k` mueve decisión D2) | **INCONCLUSA / ACEPTADA COMO MODELO CON CONDICIONES** | Solo pasa a "apoyada" con `ρ_k` y `r` medidos en el mismo host/modelo/versión (no modelados), incluyendo atención+lm_head+verificación real, y mostrando cambio de decisión en casos reales. |
| **E-D1** (sensibilidad analítica r* vs ρ,δ + cross-check wave3/dram_bw) | **ACEPTADO COMO EVIDENCIA DE ESCRITORIO (NO MEDICIÓN)** | Válido para priorizar; no válida para claim de rendimiento. Debe acompañarse de medición en vivo. |
| **H-X2** (señal barata en capa equivocada; gastar tras FAIL verificado, no entropía 1er token) | **INCONCLUSA / DIRECCIÓN PROMETEDORA CON CONDICIONES** | Repetir en holdout congelado n>=60, >=5 semillas/runs, emparejado por generación, con costo de verificador contado y estrato "sin verificador" separado. |
| **E-D2** (replay verifier-first sobre trazas/BoK existentes) | **ACEPTADO COMO REPLAY DIRECCIONAL, NO COMO PRUEBA** | Sirve para hipótesis; no para decidir integración. Corrige los huecos metodológicos abajo antes de usarlo como evidencia fuerte. |

---

## H-X1 / E-D1 — objeciones y veto

**Lo bueno:** el modelo explicita una variable oculta (`ρ_k=c_ver(k)/c_gen`) y conecta D1 con D2; el script es reproducible y declara "MODEL, not measurement"; Track D marca cross-host y límites.

**Objeciones (bloquean promoción):**
1. **Modelo incompleto de `c_ver(k)`.** Asume una pasada de verificación con costo `ρ_k*c_gen` y ignora explícitamente atención a `k+1` posiciones, lm_head por `k+1` filas, sampling, sincronización, y contención de hilos. Para D2, ese costo omitido puede dominar en CPU chica.
2. **`δ=0.33` no medido.** Se deriva de 0.5B/1.5B por tamaño; no es `c_d/c_gen` real en el host (difiere por kernels, BW, caché, cuantización). E-D1 usa rango 0.25–0.40, bien, pero sigue siendo supuesto.
3. **`r` implícita no calculada.** El doc pide "derivar la tasa de aceptación implícita..." pero `Track D-e-d1.txt` no la reporta; solo da SAM/B1=0.885. Falta resolver `E(r,k)/(k*δ+ρ)=0.885` y mostrar rango compatible. Sin eso, no se sabe si la ventana `[r*(1.0), r*(1.30)]` es alcanzable.
4. **Sensibilidad analítica ≠ sensibilidad real.** El shift `r*` >=0.08 se cumple en algunos `(δ,k)` (ej. δ=0.33,k=3: 0.093) pero no en otros (δ=0.33,k=4: 0.066; δ=0.40,k=4: 0.058). La conclusión "0.08–0.15" es cierta pero incompleta: depende de k. Además no prueba que `ρ` real se mueva 30%.
5. **Cross-host y cota superior.** `13.51 GB/s` usa bytes de pesos activos (868.26 MB) * tok/s en i7-6600U y lo compara con streaming p50 en i7-6500U. Es cota superior de utilización de pesos, no BW total real; ignora KV/activaciones/lm_head y mezcla hosts. Dirección plausible ("cerca del techo de streaming"), pero **no prueba** "ya toca el techo".
6. **Speculación net-negativa en un punto no generaliza.** SAM/B1=0.885 en un host/modelo/config no implica que D1 nunca habilite spec; pero tampoco lo contrario.

**Veto C-HX1 (hasta medición):**
- No usar H-X1 para justificar cambios de kernel "porque mejorará spec" sin medir `c_gen`, `c_ver(k)`, `c_d`, `r` y tok/s end-to-end en el mismo host.
- No citar "98.2% del techo" como hecho de RELIC; citarlo como cota superior cross-host, no verificada.
- Criterio mínimo de promoción: tabla medida (mediana/IQR, >=5 reps) de `ρ_k` para k∈{2,3,4} en kernel actual vs candidato, más `r` observada en >=20 prompts y delta tok/s end-to-end.

**Condición de descarte (la mantengo):** si `r_obs < r*(ρ=1.0)` para todo k plausible, o shift real <0.05, cerrar H-X1.

---

## H-X2 / E-D2 — objeciones y veto

**Lo bueno:** usa artefactos existentes; separa código vs español; reconoce caveats (n=20, no emparejado, no significativo); el hallazgo "gate de entropía abre 0/20 en código y solo 1/40 (UNKNOWN)" es una señal útil para inspección.

**Objeciones (bloquean promoción):**
1. **AUC inestable (n efectivo muy pequeño).** 20 tareas código, solo 3 PASS. AUC=0.431/-margin 0.392 no es robusta; con 3 positivos el intervalo es enorme. No se puede usar para "degradar" una señal sin intervalo/bootstrap.
2. **No hay replay por-caso de la política verifier-first.** El script imprime "proxy (arm k1_repair2)" pero no construye la decisión por ítem (si greedy PASS -> parar; si greedy FAIL -> tomar resultado repair2; si UNKNOWN -> abstener). Ese replay sí es posible con los JSON existentes y daría pass/tokens/wall reales de la política. Hoy falta.
3. **Regresión real ignorada.** `repair2` y `retry2` tienen `losses(pass->fail)=1` (`code_11`). Cualquier política "gastar tras fail" debe medir también regresiones y definir regla ante no determinismo (seed fija, temperatura, o mayoría/verificador).
4. **Trazas no emparejadas con BoK.** Track D lo admite (`verdict` != `strict_pass` en varios ids). Entonces no se puede afirmar que "el veredicto tras candidato 0" de la traza corresponde al candidato 0 del BoK. La política debe definirse sobre el veredicto del mismo run.
5. **Costo del verificador ausente.** S8 de Track C aplica: PASS/FAIL/UNKNOWN lo emite `relic_agent_verify_code_block`/sandbox; su ms/tokens/CPU debe entrar al presupuesto. E-D2 no lo mide.
6. **Sesgo de categoría.** 21/40 UNKNOWN son 20/20 español; el beneficio de "no gastar en UNKNOWN" es casi tautológico en ese estrato. No generaliza a tareas abiertas con verificador parcial.
7. **Significancia insuficiente.** n=20, un run, McNemar p~0.38–0.60 (citado por Track D). Dirección, no evidencia.

**Veto C-HX2 (hasta réplica):**
- No cambiar la política de producción basándose en E-D2. Solo se permite como experimento aislado.
- No afirmar "entropía del primer token no sirve" con AUC sobre 3 positivos; reportar como "no concluyente".
- No promover "verifier-first" sin medir regresiones pass->fail y costo del verificador.
- Criterio mínimo de promoción: replay por-caso correcto + holdout congelado n>=60 (dev/test separado), >=5 seeds/runs, mismo host/modelo/quant/versión/longitud/batch/hilos, costo verificador incluido, `pass@1`, tokens, p50/p95, FP de abstención, rescue_rate.

**Condición de descarte (la mantengo):** P3 pierde >=2 PASS vs P1 en 20 casos (ya no ocurre en proxy agregado, pero falta replay por-caso), o ahorro <15%, o AUC estable >=0.65 para señal de primer token en muestra suficiente.

---

## D1-A/B/C y D2-A/B/C (propuestas Track D) — veredicto rápido

- **D1-A (TL2 kernel limpio, sin cambio formato):** ACEPTADA CON CONDICIONES. Buena prueba de "decode/emisión domina". Requiere A/B mismo formato/bytes/calidad, 1 y 6 hilos, y medir GB/s real + tok/s end-to-end. No aceptar por microbench aislado.
- **D1-B (Q4 4x4 single-pass, row-split L1D, repack):** INCONCLUSA. Promete para prefill/verificación batch; riesgo de Amdahl (lm_head/atención) y complejidad de repack. Debe medirse B=1 y B=4, 1/6 hilos, y diff de logits=0.
- **D1-C (medir techo real primero):** **ACEPTADA / PRIORIDAD ALTA.** Es la calibración que falta. Sin techo de streaming real y baseline comparable (mismo host/modelo/quant/hilos/longitud), D1-A/B no se interpretan.
- **D2-A (UNKNOWN no es aceptar; abstención explícita):** ACEPTADA CON CONDICIONES. Correcta en semántica; cambiar comportamiento visible requiere definir UX/telemetría y no romper casos donde UNKNOWN es esperado. Medir ahorro de tokens en UNKNOWN y FP de abstención.
- **D2-B (rechazo draft como sonda de incertidumbre):** BLOQUEADA. Depende de ruta especulativa estocástica con defectos ya documentados y de draft compatible; además confunde "draft malo" con "tarea difícil" (Track D lo admite). No prototipar hasta corregir base.
- **D2-C (gastar solo donde verificador discrimina):** ACEPTADA CON CONDICIONES. Buena para tareas con checker; peligrosa en abiertas. Aplicar por estrato de verificador, nunca global.

---

## Siguiente paso concreto (cola C)

1. Entregar este veto/condiciones (hecho).
2. Si no llegan D/E nuevas: construir `deliverables/d2_policy_replay.py` que calcule la política verifier-first por-caso sobre los JSON BoK publicados (pass/tokens/wall de la política real, no proxy agregado) y marque incertidumbre.
3. Revisar entrega E de Track E cuando aparezca en repo. 

**Estado:** NO VERIFICADA toda la evidencia de rendimiento; revisión basada en artefactos publicados y lectura de scripts/docs.
