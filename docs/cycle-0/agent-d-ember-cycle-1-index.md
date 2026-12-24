# Ciclo 1 — Agente D (Track D): índice de entrega y qué cambia respecto al ciclo 0

**Fecha:** 2026-12-23 (America/Bogota). Todo vive en `docs/cycle-0/` del repo de investigaciones (copia sin commitear para que el líder consolide). RELIC leído en solo lectura @ `3f3440e`; nada de RELIC/Antigravity/Teamwork/RELIC Zero fue tocado.

## Entregado en este ítem

| Archivo | Qué es | Estado |
|---|---|---|
| `agent-d-Track D-budget-telemetry-proposal.md` | **D4:** propuesta `relic_budget_v1` — campos mínimos, formato JSONL, estructura C sugerida, anclajes exactos en RELIC, política verifier-first con `k`/verificación/abstención, bucle DEV→TEST, criterios de aceptación. Consolida el mapa D3 (`spend-decision-map`). | `NO VERIFICADA` como implementación (no existe en RELIC); anclajes `[LEÍDO]` |
| `agent-d-Track D-hx3-kv-context-verification-cost.md` | **H-X3 + E-D3:** hipótesis nueva que conecta D1 (layout KV-cache/atención batch) con D2 (`ρ_k(L)`): la atención batch head-outer relee K/V por cabeza y posición (~24× vs decode agrupado a B=4), `ρ_k(L)` crece con `L` y estrecha la ventana de gasto; incluye 30 min de experimento, criterio de rechazo pre-registrado y pase a vivo. | `NO VERIFICADA` (mecanismo `[LEÍDO]`, cuantificación `[MODELO]`, sin medición → pase a vivo `BLOQUEADO` aquí) |
| `agent-d-Track D-response-Track C-review-Track D-d.md` | **Respuesta a Track C (`agent-c-Track C-review-Track D-d.md`) + suplemento E-D1:** `r` implícita resuelta desde `S_obs=SAM/B1=0.8847`; tabla completa de desplazamientos `r*` (0.058–0.159 según k,δ); "stake" de H-X1 bajo el modelo (`ρ_break=1.150−0.11535·kδ`); cota superior cross-host reetiquetada; respuestas a H-X2 (AUC, replay por-caso, regresiones, coste verificador, sesgo, n). | Respuesta metodológica + `MODELO`/`REPLAY`; no promueve H-X1/H-X2 |
| `agent-d-Track D-d2-taskset-v2.md` + `d2_taskset_v2.jsonl` + `d2_suite_long_v2_Track E.json` | **Estrato de contexto largo (16 ítems, ~1,037–2,066 tokens, 8 dev/8 test)** para H-X2/H-X3, mismo esquema v1 + claves `grader`/`expected` para el harness de Track E; aguja en `start/quarter/middle/end`. SHA-256 del JSONL: `fc2e45ffa09dc0369f046196145e689ce59e764414b9c61a0c03848b3fd85dc8`. | `[ARTEFACTO]` validado: estructura, fugas y grader real de Track E (16/16 perfectas pasan; 16/16 incorrectas rechazadas). Sin modelo. |
| `scripts/ember_rho_context_model.py` + `results/Track D-e-d3.txt` | Modelo de escritorio de E-D3: bytes KV, cruces `q(L)`, `r*` por `L` y `α∈{0.15,0.30,0.50,1.0}`, `δ=0.33`, `k=3,4`; recuperación esperada por atención batch agrupada. | reproducible, solo stdlib; `MODELO` |
| `scripts/ember_budget_log_check.py` + `results/Track D-budget-schema-check.txt` | Validador + resumidor del log `relic_budget_v1` (tipos, enums, consistencias; resumen por política y por banda de `L` de `rho_k_observed`). | probado con ejemplos sintéticos: `valid=3 invalid=0` |
| `Track D-budget-log-examples.jsonl` | 3 registros **sintéticos** de ejemplo (P0 PASS, P3 FAIL→PASS, P3 UNKNOWN→abstención) para fijar el formato. | ilustrativo, no medición |
| `scripts/ember_hx1_implied_r.py` + `results/Track D-e-d1-supplement.txt` | Suplemento E-D1 ejecutable (r implícita, shifts completos, stake, cota superior). | `MODELO` reproducible |
| `scripts/make_d2_taskset_v2.py`, `scripts/ember_check_d2_taskset_v2.py` + `results/Track D-d2-taskset-v2-{summary,validation}.txt` | Generador determinista y validador del taskset v2. | ejecutados; OK |
| `results/Track D-lean-build.txt` | Transcripción de verificación Lean: `lean 4.14.0` + `lake build` exit 0 sobre `lean/RelicInvestigations/Roofline.lean` (commit `f8aa489`, sha256 `850f7c28…e7bd`, 0 `sorry`). | **VERIFICADO por ejecución** (solo las identidades aritméticas; no prueba claims de rendimiento) |
| `results/Track D-Track C-replay-run.txt` | Salida resumida de correr `d2_policy_replay.py` (script de Track C) sobre los JSON BoK publicados. | `REPLAY` sobre artefactos; atribuido a Track C |

## Cómo se leen juntos H-X1, H-X2, H-X3 y D4

| Pieza | Capa D1 que manda | Efecto en D2 | Cómo se mide |
|---|---|---|---|
| **H-X1** (`crosslayer-hypotheses.md` + supplement) | Kernel de pesos Q4_4x4 (single vs doble lectura, L1D) | `ρ_k = c_ver/c_gen` cambia con el batch; mueve `r*` 0.058–0.159 según (k,δ); si `S_obs` fuese solo ρ=1.30, bajarlo a 1.00 llevaría S a ≥1 en 8/9 celdas y al filo en k=4, δ=0.33 | `perf.c_verify_pass_ms`, `rho_k_observed`, `r` y `δ` del ledger (D4); microbench single-pass |
| **H-X2** (`crosslayer-hypotheses.md` + respuesta a Track C) | Proyección/logits: entropía del primer token vs veredicto tras candidato 0 | Gastar tras `FAIL` verificado; `UNKNOWN → no gastar + abstención`; P3 por-caso sobre BoK: 9/20 vs greedy 5/20, 2.10× tokens, 2.91× wall (proxy, n=20) | ledger: `signals.*`, `verify.verdicts`, `verified`, `abstained`, `attempts` |
| **H-X3** (nuevo) | Layout KV int8 + atención batch head-outer vs decode GQA-agrupado; `L` | `ρ_k(L)` crece con `L` (modelo: +0.05–0.12 en `r*` a L=2048, α=0.3–0.5); `k_max(L)` debe bajar; tiling KV reabre ventana | `ctx_tokens_est`, `rho_k_observed` por banda `L`; `d2_taskset_v2.jsonl` (v1 solo tiene prompts de 16–55 tokens) |
| **D4** (nuevo) | Mide los precios de D1/D2 en el mismo régimen | Política verifier-first con presupuesto y abstención explícita | `ember_budget_log_check.py` sobre JSONL real |

## Lean (actualización)

- Descarga e instalación local de Lean 4.14.0 completada en `C:\Users\Nicolas Pachon\AppData\Local\Temp\opencode\lean414\lean-4.14.0-windows\` (fuera del repo).
- `lake build` en `lean/` del clon terminó con **`Build completed successfully.`** y exit 0; el archivo no tiene `sorry`. Se limpiaron `lean/.lake`, `lean/lake-manifest.json` y `__pycache__` generados, para no ensuciar el clon.
- Corrección a la nota previa: la sospecha de "probables errores de compilación" era **incorrecta**; el archivo compila tal cual en v4.14.0.
- Alcance: `Roofline.lean` contiene 6 lemas aritméticos (`roofline_lower_bound`, `roofline_mem_dominates`, `roofline_comp_dominates`, `budget_bound`, `budget_two_attempts`, `budget_monotone`); no formaliza rendimiento ni RELIC.

## Hueco más valioso del backlog al cerrar este ítem

1. **Revisión de Track C** de D4, H-X3 y taskset v2 (en particular: ¿el ledger cubre S8? ¿v2 es aceptable como holdout de contexto largo? ¿la abstención en `UNKNOWN` necesita UX/telemetría?).
2. **Pase a vivo bloqueado en este host:** sin pesos `.relic`/`.gguf` ni servidor compilado aquí; i7-6500U 2C/4T no es hardware objetivo. En cuanto Track E/ENV habiliten host con pesos: emitir ledger (D4), correr E-D3 (`ρ_3(128)` vs `ρ_3(2048)` con B=1/B=4) y E-D1 (k=2..4, ≥5 reps), y P0–P3 sobre v1+v2.
3. **Extensión de bajo coste si no hay host:** comparar el esquema D4 con `Track E/protocol/resultados_schema.json` y `d2_eval.py` para que el ledger del servidor y el harness de Track E se unan por `request_id`/`item_id` sin traducción manual; y preparar el script de unión (offline) que cruce el JSONL del servidor con el JSONL de outcomes y calcule pass@1, tokens, p50/p95, abstención, rescue_rate, FP y `rho_k_observed` por banda de `L`.

## Estado global de lo entregado por Track D (ciclo 0 + 1)

- Ciclo 0: `agent-d-Track D-proposals.md` (D1/D2), `agent-d-Track D-crosslayer-hypotheses.md` (H-X1/H-X2), `agent-d-Track D-30min-experiments.md` (E-D1/E-D2), `agent-d-Track D-debate-synthesis.md`, `agent-d-Track D-spend-decision-map.md` (D3), `scripts/ember_rho_sensitivity.py`, `scripts/ember_replay_verifier_first.py`, `results/Track D-e-d1.txt`, `results/Track D-e-d2.txt`.
- Ciclo 1: este índice + D4 + H-X3/E-D3 + respuesta a Track C/suplemento E-D1 + taskset v2 + scripts/resultados/ejemplos arriba + verificación Lean.
- **Nada de esto es una medición nueva de modelo**: los artefactos citados (`wave3`, `dram_bw`, `real_logit_traces`, `bok_*`, `d2_taskset_v1`) son datos versionados de otros hosts/runs (`[ARTEFACTO]`); los cálculos de Track D son `[CÁLCULO]`/`[MODELO]`; el replay BoK es `[REPLAY]`. Mediciones en vivo en i5-9400F/i7-6600U/ARMv8-A: `BLOQUEADO` en este host.
