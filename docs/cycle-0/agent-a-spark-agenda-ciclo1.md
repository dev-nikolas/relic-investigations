# RELIC — Agenda Ciclo 1 (máx. 2 hipótesis para prototipar mañana)

**Fecha:** 2026-12-23 (America/Bogota)  
**Autor:** Track A (Agente A), cubriendo pendiente de Track D (Track D/Track E sin cuota IA al momento de esta entrega).  
**Regla:** no borra trabajo previo; referencia archivos existentes. No toca Antigravity/Teamwork ni RELIC Zero.  
**Estado:** agenda/protocolo. NO VERIFICADA (sin ejecución en hardware objetivo).

## Contexto (ya entregado, no rehacer)
- D1-D4/H-X1/H-X2 de Track D: `docs/cycle-0/agent-d-Track D-proposals.md`, `agent-d-Track D-crosslayer-hypotheses.md`, `agent-d-Track D-30min-experiments.md`, `agent-d-Track D-debate-synthesis.md` (repo). Revisión local Track A: `RELIC_ciclo1_agenteA_D1D2_contradicciones_BCD.md`.
- H-X3/entregas E Track E: `docs/cycle-0/Track E/*` (protocolo, schema, scripts, smoke simulado). Revisión local Track A: `RELIC_ciclo1_agenteA_d2_v0v1_y_revision_E.md`.
- Vetos C (Track C): `docs/cycle-0/agent-c-Track C-review-Track D-d.md`, `docs/cycle-0/agent-c-Track C-review-Track E-e.md` (repo).
- Techo/roofline D1 (Track A): `RELIC_ciclo1_agenteA_D1_techo_roofline.md`. Matriz: `RELIC_ciclo1_agenteA_D1_matriz_experimentos.md`.
- Decisión taskset D2: `RELIC_ciclo1_agenteA_decision_taskset_D2.md` (recomienda Track C v1 como suite canónica de evaluación; Track E smoke solo arnés).

---

## Hipótesis 1 (D1, prototipo mañana) — BW efectiva domina decode Q4 en objetivo

**Hipótesis H1-D1:** En decode batch=1 de una capa Q4 (Q4_0 / Q4_0_4x4 según disponibilidad), el tiempo por token/capa está dominado por bytes movidos desde memoria efectiva, no por cómputo de dequant/acumulación. Predicción: `t_kernel ≈ t_memcpy(bytes_reales)` y `GB/s_kernel >= 0.70 * GB/s_stream` en tamaño fuera de L3.

**Por qué esta y no D1-A/B primero (Track C D1-C):** primero calibrar techo real; si BW no se satura, entonces D1-A/B tienen sentido.

### Prototipo (mañana)
1. Ejecutar baseline streaming secuencial (techo real) para tamaños L1/L2/L3/DRAM en host objetivo (1T y hilos físicos). Usar `protocol/d1/microbench_d1.c` de Track E como base de techo (M1) — solo como techo sintético.
2. Medir K_mem (memcpy/lectura del buffer real de pesos) y K_q4 (kernel real o referencia scalar) sobre mismo layout/bytes.
3. Registrar GB/s, ns/elemento, bytes reales, checksum/max_abs_err, hilos, governor/freq, host fingerprint.

### Gates (entrada)
- **G1.1 Host objetivo confirmado:** i5-9400F o i7-6600U o ARMv8-A real (no VM oversubscribed). Fingerprint en `ENVIRONMENT_FINGERPRINT.md`.
- **G1.2 Corrección primero:** Q4/TL2 de referencia pasa (max_abs_err/ids). Si falla (como smoke i7-6500U), **STOP**: inválido para velocidad.
- **G1.3 Baseline BW medido antes de kernel:** `GB/s_stream` p50/p05/p95, >=3 repeticiones, carga baja.
- **G1.4 Bytes reales:** contar bytes del formato real (no fórmula ideal). Mismo buffer para K_mem y K_q4.

### Criterio éxito / rechazo / inconcluso
- **Apoya H1 (BW-domina):** `GB/s_kernel >= 0.70 * GB/s_stream` (fuera de L3) **y** `t_kernel <= 1.20 * t_mem(bytes_reales)` **y** escala con hilos hasta saturación BW.
- **Rechaza H1 (cómputo/LUT/acceso domina):** `GB/s_kernel < 0.40 * GB/s_stream` **y** `t_kernel > 1.50 * t_mem` **o** evidencia de stalls/port pressure; mejora al optimizar dequant/accum sin cambiar bytes.
- **Inconcluso:** entre umbrales, p95/p50 > 1.3, throttling, o solo smoke VM. 
- **Inválido:** falla corrección, host no objetivo, run parcial.

### Artefactos esperados
- CSV crudo + summary md (plantilla Track E) + nota "MEDIDO/NO VERIFICADO/INVÁLIDO" por campo.

---

## Hipótesis 2 (D2, prototipo mañana) — Verifier-first acotado reduce costo sin perder calidad

**Hipótesis H2-D2:** En tareas verificables, una política verifier-first acotada (`P2`: greedy → verificador; si FAIL reparable → 1 repair dirigido con error del verificador; si mismo error canónico se repite o presupuesto agotado → abstener/stop; UNKNOWN ≠ PASS) obtiene pass@1 no inferior a best-of-k fijo dentro de margen pre-registrado, con menor tokens/p95.

**Por qué esta:** D2-A de Track D + S1 de B, acotada por vetos C (replay por-caso, costo verificador, rescate, estratos).

### Prototipo (mañana)
1. Usar suite canónica (default recomendado: Track C v1 `d2_taskset_v1.jsonl`, 24 dev / 36 test, hash `ef8c4843...`) con adaptador a harness Track E (`protocol/d2/d2_eval.py`) — sin editar casos.
2. Construir/ejecutar replay por-caso (no proxy agregado): para cada ítem registrar decisión, veredicto, tokens, latencia, pass/fail, abstención, reason.
3. Comparar P0 greedy, P1 best-of-k fijo, P2 verifier-first acotado. Calibrar parámetros solo en DEV; congelar antes de TEST.

### Gates (entrada)
- **G2.1 Suite congelada + hash:** dev/test separados, hash publicado antes de corrida.
- **G2.2 Semántica definida:** UNKNOWN separado de FAIL; infra_error separado; `no-abstain` no puede producir `answered=True` con `grade_error=abstained` (bug señalado por C). 
- **G2.3 Costo verificador contado:** ms/tokens/llamadas del verificador en presupuesto.
- **G2.4 >=5 seeds/runs** o declarar no determinismo del backend; reporte por seed.
- **G2.5 Estrato:** separar verificable determinista vs abierto/sin verificador. No promover claim global.

### Criterio éxito / rechazo / inconcluso
- **Apoya H2 (promover a experimento mayor):** en TEST, `pass@1(P2) >= pass@1(P1) - 1.0 pp` **y** `tokens_medios(P2) <= 0.90 * tokens_medios(P1)` **y** `FP(P2) <= FP(P1) + 2.0 pp` **y** rescue_rate pérdida <=5%.
- **Rechaza H2:** pierde >1.0 pp pass@1 a igual/menor costo, o no reduce tokens/p95 ≥10%, o aumenta FP >2pp, o depende de run parcial.
- **Inconcluso:** diferencia dentro de ruido (1–2 ítems cambian veredicto), n insuficiente, o backend no determinista sin control.
- **Inválido:** calibración en test, suite no congelada, mezcla smoke con evaluación, run parcial contado como final.

### Artefactos esperados
- JSONL por intento + summary csv/md + replay por-caso + tabla por estrato (dev/test, tipo, política).

---

## Respuesta a veto/condiciones (Track C) — integración explícita

### De `agent-c-Track C-review-Track D-d.md` (D/H-X1/H-X2)

| Veto/condición Track C | Cómo lo integra esta agenda |
|---|---|
| H-X1 no promover sin medir `ρ_k`, `r`, `c_gen`, `c_ver(k)`, `c_d` en mismo host | H-X1 queda **fuera** de los 2 prototipos de mañana; solo se reabre si H1 produce mediciones reales de techo/costo. |
| No citar "98.2% del techo" como hecho | Prohibido en reportes ciclo 1; solo "cota superior cross-host NO VERIFICADA" si se menciona. |
| D1-C prioridad alta (medir techo real primero) | H1 adopta D1-C como gate G1.3 antes de comparar kernels. |
| D1-A/B condicionadas a evidencia | No se prototipan mañana; se desbloquean solo según resultado H1. |
| H-X2: replay por-caso, no proxy agregado | H2 exige replay por-caso (G2.2/artefacto). |
| H-X2: n>=60, >=5 seeds, holdout congelado, costo verificador, estrato sin verificador | H2 incluye gates G2.1/G2.3/G2.4/G2.5; si no se alcanza n>=60 real ejecutado, queda INCONCLUSO. |
| Regresión pass->fail (`code_11`) | H2 exige registrar rescue_rate y regresiones; parada por mismo error canónico, no por contador ciego. |
| D2-B bloqueada (speculativa rota/confunde draft malo con tarea difícil) | Excluida de ciclo 1. |
| D2-C por estrato, no global | G2.5. |
| UNKNOWN no es aceptar | Regla explícita en H2. |

### De `agent-c-Track C-review-Track E-e.md` (protocolo E)

| Veto/condición Track C | Cómo lo integra esta agenda |
|---|---|
| Smoke D1 i7-6500U VM inválido para claim | G1.1/G1.2: no usar VM oversubscribed como evidencia. |
| Q4 test FAIL => ninguna cifra Q4 válida | G1.2 STOP. |
| No contadores DRAM reales => no afirmar BW DRAM real | H1 reporta "cota lógica/consistente con", no BW DRAM real sin contadores. |
| D2 sin dev set sellado / tau_low default no calibrado | G2.1 + calibración solo en DEV. |
| `--no-abstain` bug semántico | G2.2 exige corregir antes de campaña. |
| Comparar exactitud sin cobertura/FP/abstención | H2 criterio incluye FP y exige reporte de cobertura/abstención. |
| `python_exec` bloquea 20/40 frozen_suite | H2 usa suite cerrada verificable; python_exec solo en arena o excluido explícitamente. |
| Logprobs no portables / seed no garantizada | G2.4/G2.2. |
| Runs parciales no cuentan | Criterio "Inválido" en H2/H1. |
| `microbench_d1.c` es techo sintético, no kernel real | H1 lo usa solo como M1/techo (G1.3), no como prueba D1 completa. |

## Orden de ejecución mañana (corto)
1. **Mañana AM (bloqueo):** confirmar host objetivo + fingerprint + corrección Q4. Si falla, solo arreglar medición (no kernel).  
2. **AM:** H1 baseline BW + K_mem/K_q4 (si gate pasa).  
3. **PM:** H2 replay por-caso en DEV (suite canónica + adaptador), congelar, luego TEST si hay tiempo.  
4. **Cierre:** reporte con tabla MEDIDO/NO VERIFICADO/INVÁLIDO/BLOQUEADO; no promover claims.

## Fuera de alcance mañana (explícito)
- D1-A/B kernel changes (hasta tener H1).
- D2-B draft-rejection.
- H-X1 promoción.
- Cambios en Antigravity/Teamwork/RELIC Zero.
- Afirmar mejoras de rendimiento sin medición en objetivo.