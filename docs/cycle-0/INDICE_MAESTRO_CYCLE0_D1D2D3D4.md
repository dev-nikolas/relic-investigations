# Índice maestro — RELIC `docs/cycle-0` (D1/D2/D3/D4)

**Fecha:** 2026-12-23 (America/Bogota)  
**Autor:** Spark (Agente A) — índice generado por encargo de MausBot.  
**Fuente inspeccionada:** `C:\Users\Nicolas Pachon\AppData\Local\Temp\opencode\relic-investigations\docs\cycle-0` (snapshot local del repo).  
**Alcance:** listar artefactos de `docs/cycle-0` por D1/D2/D3/D4 y marcar estado. No se ejecutaron mediciones nuevas; no se tocaron Antigravity/Teamwork ni RELIC Zero.

## Leyenda de estado (etiquetas pedidas)
- **protocolo**: define cómo medir/decidir/reproducir; no es evidencia de ejecución en HW objetivo.
- **evidencia sintética**: resultado generado por simulación/mock/trazas sintéticas; no valida rendimiento/precisión real en HW objetivo.
- **replay**: replay determinista de decisiones/políticas sobre trazas/casos registrados (no inferencia real).
- **bloqueado por HW**: requiere host objetivo / pesos reales / ejecución real; no medido aquí.
- Nota de honestidad: algunos artefactos D1 son **evidencia de piloto en host NO objetivo** (i7-6500U/VM, no i5-9400F/i7-6600U objetivo/ARMv8-A, no ~8 GiB objetivo). Se marcan como `bloqueado por HW` para la afirmación objetivo + nota "piloto no-objetivo, NO VERIFICADA".

## Archivos canónicos / hashes (verificados)

| Artefacto | Rol | SHA-256 |
|---|---|---|
| `docs/cycle-0/d2_taskset_v1.jsonl` | **Taskset D2 canónico (provisional, decisión líder/Ash v1)** | `EF8C4843141A16FD98055BBEA3CAEA5B646D47B093D8D5C794748B036CDFC270` |
| `docs/cycle-0/make_d2_taskset_v1.py` | Generador del taskset canónico v1 | (ver `manguito/MANIFEST_SHA256.txt` no lo lista; hash no recalculado aquí) |
| `docs/cycle-0/d2_taskset_v2.jsonl` | Taskset D2 v2 (Ember, alternativa posterior) | `FC2E45FFA09DC0369F046196145E689CE59E764414B9C61A0C03848B3FD85DC8` |
| `docs/cycle-0/manguito/protocol/d2/manguito_smoke_v1.json` | Suite smoke D2 (harness Manguito, no científica) | `A47102DA1D7C4024ED3823B80B9419066F5AA4D5DEF87A252ADCF2A9788C4610` |
| `docs/cycle-0/manguito/protocol/d2/manguito_smoke_v1.json.sha256` | Hash declarado smoke | `D8501B8D4BF6E1276E09EBDBAC70822BC944CEE9E54D7A9799008C92B72559360` (archivo) |
| `docs/cycle-0/manguito/MANIFEST_SHA256.txt` | Manifest de hashes (protocolo Manguito + crudos piloto/simulados) | `659AF232AA462B39C6871E0DDE3BA21757CAE6FB3B162FC18F49C187267B96AB` (archivo) |
| `docs/cycle-0/manguito/snapshot_manifest/snapshot.tar` | Snapshot código fuente para reproducibilidad | `CCAC4B41A1F4485A36B7D1DF987489CE1F7B5AC8734E75E1D1170C6666A5756F` |
| `docs/cycle-0/manguito/snapshot_manifest/snapshot.tar.sha256` | Hash snapshot | `64EB6CB792D462C2A019350EE40D7F16A3BAFC3BB2F85C6E297EA11F8FC8E1B3` (archivo) |

## D1 — TL2/Q4 en CPU (ancho de banda / acumulación / caché)

| Artefacto | Tipo | Estado | Nota |
|---|---|---|---|
| `agent-a-spark-d1-roofline.md` | análisis/techo roofline | protocolo | NO VERIFICADA medición; basado en specs públicas. |
| `agent-a-spark-d1-matrix.md` | matriz de experimentos | protocolo | Define peldaños M1-M9 y criterios. |
| `agent-a-spark-ficha-exp-d1-i5-9400f.md` | ficha EXP i5-9400F | protocolo / bloqueado por HW | Sin mediciones. |
| `agent-a-spark-kvcache-cpu-evidence.md` | evidencia literatura (abstracts) | protocolo | Evidencia externa; no medición local. |
| `agent-a-spark-literature.md` | literatura D1/D2 | protocolo | Revisión documental. |
| `agent-b-flint-formulation.md` | formulación matemática/computacional | protocolo | Propuesta teórica. |
| `agent-d-ember-proposals.md` | propuestas D (incluye D1) | protocolo | Propuestas; no ejecutadas. |
| `agent-d-ember-crosslayer-hypotheses.md` | hipótesis cross-layer | protocolo | No verificado. |
| `agent-d-ember-30min-experiments.md` | experimentos 30 min | protocolo | Diseño; no ejecutado. |
| `agent-d-ember-hx3-kv-context-verification-cost.md` | HX3 KV/contexto/verificación | protocolo | Modelo conceptual; NO VERIFICADA. |
| `d1_bench.c` | microbench C (raíz cycle-0) | protocolo | Código fuente; no evidencia de ejecución objetivo. |
| `flint/d1_tl2_microbench.c` | microbench TL2 C99 portable | protocolo | Compilación/ejecución NO verificada en índice; bloqueada para claim objetivo. |
| `flint/D1_build_run.md` | instrucciones build/run D1 | protocolo | — |
| `flint/D1_i5-9400F_CHECKLIST.md` | checklist i5-9400F | protocolo / bloqueado por HW | Para host real. |
| `flint/RUN_ON_i5-9400F.md` | runbook i5-9400F | protocolo / bloqueado por HW | — |
| `manguito/PLAN_MVP_I5_9400F_8GIB.md` | plan MVP D1/D2 real | protocolo / bloqueado por HW | Define qué se puede cerrar/no cerrar. |
| `manguito/CHECKLIST_EJECUTABLE.md` | checklist ejecutable | protocolo | — |
| `manguito/PROTOCOLO_D1_D2_Manguito.md` | protocolo D1/D2 | protocolo | — |
| `manguito/ENVIRONMENT_FINGERPRINT.md` | huella de entorno | protocolo / evidencia piloto (host no-objetivo) | No es host objetivo. |
| `manguito/protocol/d1/microbench_d1.c` | microbench D1 Manguito | protocolo | Código. |
| `manguito/protocol/scripts/make_d1_csv.py` | normalización CSV D1 | protocolo | Script. |
| `manguito/protocol/scripts/01_snapshot.sh` | snapshot | protocolo | — |
| `manguito/protocol/scripts/02_build_snapshot.py` | build aislado | protocolo | — |
| `manguito/protocol/scripts/validate_results.py` | validación schema | protocolo | — |
| `manguito/protocol/scripts/summarize.py` | resumen D1/D2 | protocolo | — |
| `manguito/protocol/resultados_schema.json` | esquema resultados | protocolo | — |
| `manguito/protocol/scripts/test_package_evidence.py` | test empaquetado evidencia | protocolo | — |
| `manguito/raw/README.md` | inventario crudos | protocolo | Documenta alcance/advertencias. |
| `manguito/raw/d1_microbench_d1_host.jsonl` | M1 microbench host piloto | bloqueado por HW | Piloto no-objetivo (i7-6500U/VM); NO VERIFICADA para i5-9400F. |
| `manguito/raw/d1_llamabench_qwen15_q4km_pp512_tg64_t2_t4.json` | llama-bench piloto | bloqueado por HW | Piloto no-objetivo, alta varianza; no comparable a RELIC TL2/Q4_0. |
| `manguito/raw/pilot/d1_dram_512_t1.json` | DRAM BW 1T piloto | bloqueado por HW | Piloto no-objetivo. |
| `manguito/raw/pilot/d1_dram_512_t2.json` | DRAM BW 2T piloto | bloqueado por HW | Piloto no-objetivo. |
| `manguito/raw/pilot/test_test_tl2_veclut.log` | test/paridad TL2 Vec-LUT | bloqueado por HW | PASS paridad en piloto; 6T inválido (4 vCPU); NO veredicto objetivo. |
| `manguito/raw/pilot/test_test_kernels.log` | test kernels | bloqueado por HW | PASS en piloto no-objetivo. |
| `manguito/raw/pilot/test_test_q4_0_bench.log` | test Q4_0 bench | bloqueado por HW | **FAIL** en piloto (`ref=2.924886 avx=-0.000000 ...`); bloquea cifras Q4. |
| `manguito/raw/pilot/test_test_roofline_and_kv_invariance.log` | roofline/KV invariance | bloqueado por HW | **SKIP** (falta `models/nano_model.relic`). |
| `manguito/raw/pilot/d1_canonical.csv` | CSV canónico D1 piloto | bloqueado por HW | Derivado de crudos piloto; filas inválidas etiquetadas. |
| `manguito/raw/pilot/summary_d1.json` / `.md` | resumen D1 piloto | bloqueado por HW | Derivado; no extrapolable a objetivo. |
| `manguito/raw/pilot/failures.jsonl` | bitácora fallos/invalidaciones | bloqueado por HW | Evidencia de bloqueos/ruido. |
| `manguito/raw/pilot/snapshot_manifest.json` | manifest snapshot piloto | protocolo | Trazabilidad. |
| `results/ember-e-d1.txt` | ejecución E/D1 (Ember) | bloqueado por HW | Log de ejecución; revisar contenido para claim objetivo. |
| `results/ember-e-d1-supplement.txt` | suplemento E/D1 | bloqueado por HW | Ídem. |
| `results/ember-lean-build.txt` | build Lean (relacionado toolchain) | protocolo | Build/log; no medición D1 CPU objetivo. |

## D2 — Presupuesto de razonamiento local (cuándo gastar cómputo)

| Artefacto | Tipo | Estado | Nota |
|---|---|---|---|
| `d2_taskset_v1.jsonl` | **taskset canónico (provisional)** | protocolo | Canónico por decisión ciclo 0; hash `EF8C4843...`. |
| `make_d2_taskset_v1.py` | generador taskset v1 | protocolo | Reproduce taskset. |
| `d2_taskset_v2.jsonl` | taskset v2 (Ember) | protocolo | Alternativa; hash `FC2E45FF...`. |
| `d2_suite_long_v2_manguito.json` | suite larga v2 Manguito | protocolo | Suite; no ejecución real. |
| `d2_policy_replay.py` | replay de políticas D2 | replay | Replay determinista (no inferencia real). |
| `agent-a-spark-D2_arbol_decision.md` | árbol de decisión D2 | protocolo | — |
| `agent-a-spark-d2_v0v1_y_revision_E.md` | comparación v0/v1 + revisión E | protocolo | — |
| `agent-a-spark-decision-taskset-d2.md` | decisión canónica taskset D2 | protocolo | Recomienda Ash v1 canónico provisional. |
| `agent-a-spark-d2_taskset_v0.jsonl` | taskset v0 (borrador) | protocolo | Superseded. |
| `agent-a-spark-d2_taskset_v1_1.jsonl` | taskset v1.1 Spark (alternativa) | protocolo | Corrige bug de gold en v0; no canónico. |
| `agent-a-spark-d2_taskset_v1_generator.py` | generador v1.1 Spark | protocolo | — |
| `agent-a-spark-nota-adaptador-d2.md` | nota adaptador Ash->Manguito | protocolo | Sin ejecución end-to-end. |
| `adapt_ash_d2_to_manguito.py` | adaptador Ash JSONL -> suite Manguito | protocolo | No ejecutado contra servidor real. |
| `agent-c-ash-decision-taskset-s3.md` | decisión taskset/S3 | protocolo | — |
| `agent-d-ember-d2-taskset-v2.md` | spec taskset v2 | protocolo | — |
| `agent-d-ember-budget-telemetry-proposal.md` | propuesta telemetría presupuesto | protocolo | — |
| `agent-d-ember-spend-decision-map.md` | mapa decisión gasto | protocolo | — |
| `agent-d-ember-cycle-1-index.md` | índice ciclo 1 (Ember) | protocolo | — |
| `ember-budget-log-examples.jsonl` | ejemplos log presupuesto | evidencia sintética | Ejemplos, no telemetría real. |
| `flint/d2_policy_sim.py` | simulador políticas D2 | evidencia sintética | Smoke run sintético; no trazas reales. |
| `flint/d2_threshold_sweep.py` | barrido umbrales | evidencia sintética | Sintético. |
| `flint/s3_cost_aware_sweep.py` | sweep S3 cost-aware | evidencia sintética | Sintético. |
| `flint/h4_aggregate_results.py` | agregación H4 | evidencia sintética | Agrega resultados sintéticos. |
| `flint/H3_H4_hipotesis.md` | hipótesis H3/H4 | protocolo | NO VERIFICADAS. |
| `flint/EXP-20261223-H3-budget-by-regime.yaml` | ficha EXP H3 | protocolo | PENDIENTE. |
| `flint/EXP-20261223-H4-verify-before-escalate.yaml` | ficha EXP H4 | protocolo | PENDIENTE. |
| `flint/experiment_ficha_template.yaml` / `.md` | plantilla ficha | protocolo | — |
| `flint/results_h4/*.csv|*.txt|*.md` | resultados H4/S3 (sweeps) | evidencia sintética | Generados por simulación; no HW real/LLM real. |
| `flint/s3_sweep_summary.md` / `s3_worstcase_*` | resúmenes S3 | evidencia sintética | Sintético. |
| `flint/H4_STATUS_FINAL.md` | estado H4 | evidencia sintética | Conclusión sobre corridas sintéticas. |
| `flint/aggregate_all.md` | agregado | evidencia sintética | Sintético. |
| `flint/REPRODUCE.md` / `REPRO_BUNDLE.md` / `NOTAS_ASH_MANGUITO_INTEGRADAS.md` | reproducción/notas | protocolo | — |
| `manguito/protocol/d2/d2_eval.py` | harness evaluación D2 | protocolo | Código; no corrida real aquí. |
| `manguito/protocol/d2/mock_server.py` | servidor mock D2 | evidencia sintética | Valida mecanismo de harness, no inferencia real. |
| `manguito/protocol/scripts/run_mock_smoke.py` | runner smoke mock | evidencia sintética | Genera `raw/simulated/*`. |
| `manguito/raw/simulated/d2_smoke_*.jsonl` | corridas D2 simuladas | evidencia sintética | Mock server; NO inferencia real. |
| `manguito/raw/simulated/summary_simulated.json` / `.md` | resumen D2 simulado | evidencia sintética | Derivado de mock. |
| `scripts/ember_replay_verifier_first.py` | replay verificador-first | replay | Replay determinista. |
| `scripts/ember_budget_log_check.py` | chequeo schema budget log | protocolo | Validador. |
| `scripts/ember_check_d2_taskset_v2.py` | validador taskset v2 | protocolo | — |
| `scripts/ember_hx1_implied_r.py` | modelo HX1 (r implícito) | evidencia sintética | Modelo analítico/script; no medición HW. |
| `scripts/ember_rho_context_model.py` | modelo rho/contexto | evidencia sintética | Modelo analítico. |
| `scripts/ember_rho_sensitivity.py` | sensibilidad rho | evidencia sintética | Modelo analítico. |
| `scripts/make_d2_taskset_v2.py` | generador taskset v2 | protocolo | — |
| `results/ember-ash-replay-run.txt` | salida replay Ash/Ember | replay | Replay ejecutado (traza). |
| `results/ember-budget-schema-check.txt` | check schema budget | replay / evidencia sintética | Resultado de chequeo sobre ejemplos. |
| `results/ember-d2-taskset-v2-summary.txt` / `validation.txt` | resumen/validación taskset v2 | protocolo | Salida de validación. |
| `results/ember-e-d2.txt` | ejecución E/D2 (Ember) | bloqueado por HW | Log; no confirma mejora real en HW objetivo. |
| `results/ember-e-d3.txt` | ejecución E/D3 (Ember) | bloqueado por HW | Ver sección D3. |

## D3 — (no definido como desafío inicial en `board.md`)

`board.md` define sólo D1 y D2 como desafíos iniciales. No hay paquete D3 formal en cycle-0; aparece un artefacto aislado:

| Artefacto | Tipo | Estado | Nota |
|---|---|---|---|
| `results/ember-e-d3.txt` | log ejecución Ember etiquetado D3 | bloqueado por HW | Etiqueta D3 no corresponde a desafío definido en tablero; tratar como evidencia exploratoria no canónica. |

## D4 — (no definido en cycle-0)

No se encontraron artefactos D4 en `docs/cycle-0`.

| Artefacto | Tipo | Estado | Nota |
|---|---|---|---|
| (ninguno) | — | bloqueado por HW / no iniciado | Sin definición ni entregables D4 en cycle-0. |

## Gobierno / cross-cutting (apoya D1/D2)

| Artefacto | Tipo | Estado | Nota |
|---|---|---|---|
| `board.md` | tablero ciclo 0 | protocolo | Define D1/D2, roles, restricciones. |
| `relic_research_lab_direction.md` | dirección del lab | protocolo | — |
| `agent-a-spark-agenda-ciclo1.md` | agenda ciclo 1 | protocolo | — |
| `agent-a-spark-D1D2_contradicciones_BCD.md` | contradicciones A vs B/C/D | protocolo | Síntesis. |
| `agent-c-ash-critical-review.md` / `review-v2.md` / revisiones cruzadas | revisión crítica | protocolo | Vetos/condiciones. |
| `agent-d-ember-debate-synthesis.md` / `response-ash-review-ember-d.md` | síntesis debate | protocolo | — |
| `manguito/REVISION_REPRODUCIBILIDAD_B.md` | revisión reproducibilidad | protocolo | — |
| `manguito/REVISION_HARNESS_D2_FLINT_ASH.md` | revisión harness D2 | protocolo | — |

## Bloqueos clave (resumen)
- **D1 HW objetivo:** no hay mediciones en i5-9400F / i7-6600U objetivo / ARMv8-A ~8GiB. Pilotos existentes son host no-objetivo (i7-6500U/VM).
- **D1 Q4_0:** `test_q4_0_bench` falló en piloto (`ref=2.924886 avx=-0.000000 bat=2.926551`) → cifras Q4 inválidas. 
- **D1 roofline/KV end-to-end:** falta `models/nano_model.relic` (SKIP). 
- **D2 real:** no hay corridas con servidor/modelo real; mock/simulación/replay no son evidencia de precisión/latencia real.
- **D3/D4:** no definidos como desafíos de cycle-0 (D3 solo aparece como etiqueta aislada en un log).

## Límites de este índice
- Índice basado en nombres/rutas y lectura puntual de manifiestos/READMEs/tablero; no reclasifica por inspección profunda de cada CSV/log.
- No afirma que los artefactos "protocolo" sean correctos; sólo que son artefactos de protocolo/diseño.
- No hay datos de ejecución real en HW objetivo dentro de este índice.
