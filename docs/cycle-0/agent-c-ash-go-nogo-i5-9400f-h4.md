# RELIC — Ciclo 0/1 / Agente C (Track C) — Go/No-Go i5-9400F (D1+D2) + veredicto H4

**Fecha:** 2026-12-23 (America/Bogota)  
**Rol:** Agente C — revisor crítico / veto (bug/security verifier; aquí aplicado a validez experimental).  
**Alcance revisado (artefactos nuevos solicitados):**
- Track B (repo): `docs/cycle-0/Track B/RUN_ON_i5-9400F.md`, `docs/cycle-0/Track B/EXP-20261223-H4-verify-before-escalate.yaml`, `docs/cycle-0/Track B/s3_worstcase_summary.md`, `docs/cycle-0/Track B/s3_worstcase_seed42-123-999.csv`, `docs/cycle-0/Track B/s3_worstcase_seed42-123-999_worstcase_summary.csv`, `docs/cycle-0/Track B/s3_sweep_summary.md` (commit `9822f2d` en `C:\Users\Nicolas Pachon\AppData\Local\Temp\opencode\relic-investigations`).
- Track E (repo): `docs/cycle-0/Track E/PLAN_MVP_I5_9400F_8GIB.md`, `docs/cycle-0/Track E/REVISION_HARNESS_D2_Track B_ASH.md`.
- Contexto de contraste (ya revisado): `docs/cycle-0/Track B/RESULTS_H4_synthetic.md`/`s3_sweep_summary.md` local previo, `docs/cycle-0/d2_policy_replay.py`, `docs/cycle-0/Track B/d2_policy_sim.py`/`d2_threshold_sweep.py`, revisión Track E E (`deliverables/RELIC_ciclo0_agenteC_ash_review_Track E_E.md`), decisión taskset/s3 (`deliverables/RELIC_ciclo0_agenteC_ash_decision_tasksetD2_y_s3sweep.md`).

**No ejecuté** benchmarks, harnesses, compilación ni validadores. Sin acceso a i5-9400F real, sin `.relic` real, sin contadores perf. Todo lo no medido en host objetivo real = **NO VERIFICADA / BLOQUEADA**.

---

## 1) Revisión por artefacto (veto / condiciones)

| Artefacto | Lo útil | Hallazgos / veto (C) | Estado |
|---|---|---|---|
| Track B `RUN_ON_i5-9400F.md` | Runbook mínimo concreto para D1 microbench (hw_info, compilar O2 `-march=native`, 3 corridas, CSV, criterio BW-vs-compute, pide M real/modelo real/perf/RELIC real). Reconoce bloqueo HW/compilador. | **No es go/no-go de H1/H3 completo**: solo memcpy/dot microbench, no decode RELIC real. Falta preregistrar: governor/performance, turbo/SMT policy, carga en segundo plano, afinidad (`taskset`), warmup, mediana/varianza/CV entre 3 runs, hash de binario/fuentes/flags, versión compilador, temperatura/limitación térmica. `--max-mb 64` puede caer en LLC en algunos hosts; debe registrarse vs L3. Sin perf counters el diagnóstico BW es indirecto. Criterio “cae al mismo techo” requiere definir techo (memcpy medido) y margen. | Aprobado como **runbook parcial D1-microbench**, NO suficiente para claim H1/H3. |
| Track B `EXP-20261223-H4-verify-before-escalate.yaml` | Preregistro explícito (hipótesis, S1/S2, criterio éxito/rechazo/inconcluso, cal/eval split, 3 semillas, modela `C_verif`). Honestidad: sintético, no extrapolar. | Veredicto propio = INCONCLUSA (correcto). Riesgos abiertos: sobreajuste al generador sintético; confianza sintética != logprobs reales; verificador no costeado de forma realista; sin gate de p95; S3 mejora tokens pero falla robustez accuracy por-seed. **Veto a usarlo como evidencia de H4 real.** | Preregistro válido para exploración sintética; **NO evidencia real**. |
| Track B `s3_sweep_summary.md` | Reporta setup completo (grid 126 configs, vcost=20, split cal/eval, no tocar umbrales en eval) y resultado negativo útil. | S3 (selección por seed en CAL): seed 42 pasa eval (+0.40pp), seed 123 falla (-1.35pp), seed 999 falla (-0.90pp) vs gate >0.5pp. Ahorro tokens grande (~-87 a -89 mean) pero **no-regresión de accuracy no robusta (2/3 fallan)**. Defaults `v_correct=120` degradan fuerte (acc ~0.74-0.77, abstención ~8-10%). Proxy de ganancia no calibrado. | **No promover**. Negativo útil, sintético, NO VERIFICADO. |
| Track B `s3_worstcase_summary.md` + CSVs | Añade selección peor-caso across-seeds (la debilidad correcta a probar). Datos: 66/126 factibles en CAL en todas las semillas; **30/126 robustas** en EVAL (worst_eval_acc_drop <=0.005). Mejor robusta por mean_tokens: `v_correct=1600,t_accept=0.78,t_verify=0.45,t_abstain=0.25`, worst drop 0.003 (0.30pp), mean tokens 165.11 vs ~194 (**~-15%**), pero p95 458-468 vs ~270 (peor). | Mejora la calibración/selección, **no cierra H4**: (1) ahorro se reduce a ~15%; (2) **p95 empeora sustancialmente** (tail-latency tradeoff) y no hay gate de p95; (3) sigue sintético (confianza gaussiana, no logprobs/latencia real); (4) “robusta” solo dentro de estas 3 semillas/generador; (5) sin verificador real/coste real por tipo de tarea. No generalizar a RELIC. | **Inconcluso/hipótesis plausible bajo calibración conservadora**, NO VERIFICADO. |
| Track E `PLAN_MVP_I5_9400F_8GIB.md` | El mejor plan operativo disponible: gates 0-5, artefactos por etapa, hashes, ventana silenciosa, criterio de honestidad, bloqueo Q4/roofline/RELIC real explícito, presupuesto de tiempo por tok/s. | **Veto a leerlo como cierre D2/RELIC/H4.** D2 propuesto corre sobre `llama.cpp + Qwen2.5-Coder-1.5B Q4_K_M` GGUF (no RELIC, no `.relic`) => evidencia de pila local genérica, no de RELIC. `d2_taskset_v1.jsonl` es público => “piloto no confirmatorio” (fuga/overfit posible). N test=36 => 1 ítem=2.78 pp, no resuelve criterio ±1pp. Requiere calibrar `tau_low` en DEV y congelar config antes de TEST (bien), pero depende de harness compatible. Ablaciones mencionadas incompletas frente a B (sin verificador, sin NLL, siempre/nunca escalar) y no define `tau_high`. 6 hilos en 6C físicos ok, pero debe registrar governor/termo/ruido; latencias D2 no limpias bajo presión de memoria. | Aprobado como **MVP de instrumentación** (con etiquetas PILOTO/NO VERIFICADO), NO como confirmación. |
| Track E `REVISION_HARNESS_D2_Track B_ASH.md` | Hallazgo crítico y reproducible: Track C `d2_policy_replay.py` subcuenta P3 (omite coste greedy cuando falla) => P3 reportado 257.85 tok/679.5 s/2.15 intentos vs aditivo correcto 353.25/858.93/2.90; con corrección P3 no gana en wall a k4 (842.45 s). También identifica que Track B S2 no tiene verificador real (decide por confianza sintética), y que `d2_taskset_v1` no entra directo en `d2_eval.py` (`exact_str_normalized` indefinido, formato JSONL/campos/grader). | **Veto bloqueante:** no usar tablas/claims basados en replay P3 de Track C ni en S2 de Track B como evidencia de H4. Cualquier decisión debe recalcular P3 aditivamente y separar SIMULADO/REPLAY/MEDIDO. La incompatibilidad de harness/taskset debe resolverse antes de corrida D2 real. | Revisión válida; sus bloqueos quedan como precondición de D2. |

---

## 2) Checklist Go/No-Go — corrida real i5-9400F

Formato: **GO** solo si todos los ítems obligatorios del bloque están PASS. Cualquier FAIL/UNKNOWN = **NO-GO** (o “GO solo microbench piloto” donde se indique).

### A. Pre-flight común (D1 y D2) — BLOQUEANTE

| # | Check | PASS requiere | Evidencia |
|---|---|---|---|
| A1 | Host real confirmado | `lscpu`/`Get-CimInstance` muestra i5-9400F (6C/6T físicos, AVX2/FMA, sin AVX-512), 8 GiB RAM; no VM compartida/no host ruidoso. | `env/lscpu.txt`, `env/free.txt`, `env/uname.txt`, foto/volcado del comando. |
| A2 | Ventana silenciosa | Carga baja (<~0.5/core), sin jobs pesados, sin swap activo creciendo; se registra `uptime/top/ps`. | `env/load.txt`, `env/governor.txt`. |
| A3 | Estado térmico/energía fijado | Governor/performance o plan alto rendimiento; turbo policy registrada; no throttling evidente (registrar temp/freq si disponible). | log governor/freq/temps. |
| A4 | Aislamiento de código | Snapshot/commit hash fijado; copia de trabajo aislada; no tocar Antigravity/Teamwork/RELIC Zero; no cambios de kernel durante corrida. | `snapshot.tar.sha256`/`git rev-parse`, manifest. |
| A5 | Toolchain capturada | Versiones `gcc/clang/python`, flags, binario hash. | `env/gcc.txt`, `binaries.sha256`. |
| A6 | Prerregistro congelado antes de correr | Hipótesis, métrica primaria, criterio pass/fail/inconcluso, stop rule, N, semillas, política de exclusión de outliers, firmado por hash/commit. | `config_d1.json`/`config_d2.json` + sha256. |
| A7 | Trazabilidad | `run_id`, fecha UTC, operador, comando exacto, stdout/stderr, CSV/JSONL crudo, resumen. | `raw/runs/<run_id>/...` |
| A8 | Seguridad/alcance | Sin datos cliente, sin servicios pagos/GPU remota, sin secretos en logs/paquete; `03_package_evidence.py --verify` OK antes de publicar. | manifest + sha256. |

**No-Go común si falta A1/A4/A6/A7.**

### B. Go/No-Go D1 (microbench techo BW / TL2 Vec-LUT) — i5-9400F

**B0. Objetivo permitido en MVP:** medir techo memcpy/DRAM secuencial y microbench TL2/Q4 (solo si pasan gates) en host objetivo. **No** permite claim H1/H3/RELIC end-to-end.

| # | Check | PASS (GO) | NO-GO / invalida |
|---|---|---|---|
| D1-1 | Build aislado reproducible | `02_build_snapshot.py` o comandos equivalentes completan; hashes de binarios guardados. | Build falla/no reproducible. |
| D1-2 | Gates de corrección | `test_test_tl2_veclut` PASS (max_diff=0); `test_test_kernels` PASS. | Cualquier FAIL en TL2/kernels. |
| D1-3 | Q4 gate | `test_test_q4_0_bench` PASS. **Si falla (como piloto previo: ref=2.924886 avx=-0.000000 bat=2.926551), Q4 queda BLOQUEADO: no publicar cifras Q4.** | Publicar Q4 con test fallido. |
| D1-4 | Roofline/KV | Solo si existe `models/nano_model.relic` (hash conocido). Si falta: SKIP marcado NO VERIFICADO (no PASS). | Tratar SKIP como evidencia. |
| D1-5 | Protocolo de corrida | 3 repeticiones por caso; misma config; fijar hilos (`taskset -c 0` 1T, `0-5` 6T); registrar `--iters/--max-mb`; warmup o descarte de primera corrida preregistrado. | 1 corrida, hilos variables, sin warmup/registro. |
| D1-6 | Métricas mínimas | Para cada caso: bytes, tiempo, GB/s, GOPS/ops/s, mediana/p50/p95/CV entre reps; tamaño working set vs L1/L2/L3. | Solo media sin dispersión; sin tamaño de working set. |
| D1-7 | Baselines comparables | Mismo host, mismo compilador/flags para baseline memcpy/dot y kernel; `-march=native` registrado; comparar contra techo memcpy medido en el mismo run. | Comparar contra números de otra máquina. |
| D1-8 | Interpretación H1/H3 | **NO afirmar “BW domina”** salvo que working set > L3 y se mida `K_mem` mismo layout + contadores (perf/PCM) o evidencia equivalente; shapes dentro de L3 (ej. 0.85/4.48 MiB bajo L3 9 MiB) solo permiten “no sigue techo DRAM / cabe en cache”. | Inferir H1 desde shapes que caben en LLC. |
| D1-9 | End-to-end RELIC | Bloqueado salvo `.relic` real + modelo/servidor + decode medido (pp/tg separados, TTFT/TPOT/RSS). | Claim end-to-end sin `.relic`/pesos. |

**Decisión D1:** GO solo para D1-1/2/5/6/7 (microbench + TL2). D1-3/4/8/9 quedan BLOQUEADOS hasta insumos.

### C. Go/No-Go D2 (política verify-then-escalate / H4) — i5-9400F

**C0. Objetivo máximo realista en este host (hoy):** piloto D2 con `llama.cpp + Qwen2.5-Coder-1.5B Q4_K_M` (GGUF), **no RELIC**. Esto puede informar harness/latencia local, pero **no confirma H4 en RELIC**.

| # | Check | PASS (GO) | NO-GO / invalida |
|---|---|---|---|
| D2-1 | Modelo/servidor real y fijado | Binario/modelo con hash/versión; endpoint local; `-ngl 0 -c 2048 -t 6` (o justificado); log de servidor. | Modelo sin hash; config cambiante; GPU oculta. |
| D2-2 | Suite sellada | Test sellado por líder con hash publicado antes de ejecutar; dev separado para calibración. `d2_taskset_v1.jsonl` público = solo piloto/exploratorio, no confirmatorio. | Calibrar en test; usar suite pública como “confirmación”. |
| D2-3 | Potencia estadística | Tamaño de test capaz de resolver el criterio (±1 pp requiere ~200-400 ítems; N=36 => 1 ítem=2.78 pp, solo direccional). Prerregistrar. | Declarar confirmación con N=36. |
| D2-4 | Harness compatible y corregido | Un solo harness canónico; corrige P3 de Track C (costo aditivo greedy+repair cuando falla); implementa verificador real (no confianza sintética); define/implementa `exact_str_normalized` si se usa; esquema de salida común (`resultados_schema.json` o conversor con campos equivalentes). | Usar `d2_policy_replay.py`/`d2_policy_sim.py` tal cual para claim. |
| D2-5 | Comparación justa | Igual presupuesto máximo B por ítem, mismas semillas, mismo modelo/config decoding, mismo set; reportar mean/p50/p95 tokens, latencia, FP, abstención, cobertura, rescates/regresiones. | Comparar brazos con presupuestos distintos o sin p95. |
| D2-6 | Semillas y repetición | >=3 semillas preregistradas (ideal 5 para piloto Track E); reportar por semilla y agregado; selección worst-case entre semillas para reglas adaptativas. | 1 semilla o selección post-hoc. |
| D2-7 | Calibración de umbrales | `tau_low`/`tau_*` calibrados solo en DEV; config congelada (`config_d2.json` hash) antes de tocar TEST. | Tunear en TEST/eval. |
| D2-8 | Verificador y coste | Verificador determinista con FP medido; `verification_cost_tokens/ms` incluido; modo `sin verificador`/ablación disponible o explícitamente bloqueado. | Aceptar por confianza proxy sin verificación. |
| D2-9 | Ablaciones mínimas | Mínimo: baseline fijo (Best-of-K), greedy, política adaptativa; ablaciones: sin NLL, sin abstención (si aplica), siempre-escalar/nunca-escalar o equivalente. | Solo una política “ganadora”. |
| D2-10 | Criterios de aceptación preregistrados | Éxito: no-regresión accuracy <=0.5 pp (o criterio preregistrado) **y** mejora tokens/latencia significativa **y** p95 no empeora más allá de gate preregistrado **y** FP no sube >2 pp. Rechazo si falla gate en >=2/3 semillas o en worst-case. | Declarar éxito por mean tokens ignorando p95/accuracy. |
| D2-11 | Etiqueta de evidencia | Todo resultado marcado SIMULADO / REPLAY / MEDIDO-LLAMA.CPP / MEDIDO-RELIC. No mezclar. | Presentar piloto GGUF como evidencia RELIC. |
| D2-12 | Ambiente D2 limpio | `MemAvailable >=3 GiB` antes de correr; sin swap pressure; servidor estable; `mean_nll`/logprobs disponibles o se desactiva brazo NLL explícitamente. | NLL null pero se interpreta como señal. |

**Decisión D2:** **NO-GO para confirmación H4/RELIC.** GO condicionado solo para **piloto D2 no confirmatorio** (llama.cpp+GGUF) si pasan A1-A8 y D2-1/2/4/5/6/7/8/10/11/12; aun así resultado = PILOTO, no cierre de hipótesis.

---

## 3) Criterios de invalidez (cualquier corrida D1/D2)

Marcar corrida **INVÁLIDA** (no usar para decisión) si ocurre cualquiera:
- Host no es el objetivo declarado / VM ruidosa / falta evidencia de hardware.
- Falta hash de snapshot/código/binario/config o no se puede reproducir el comando.
- Se cambiaron umbrales/config tras ver TEST/eval.
- Mezcla de semillas/configs no preregistradas (“solo quedó esta corrida”).
- D1: test de corrección FAIL pero se publican cifras del kernel afectado (especialmente Q4).
- D1: se infiere “BW domina” con working set dentro de LLC o sin baseline memcpy del mismo host.
- D2: suite de test usada para calibrar; o suite pública presentada como confirmatoria.
- D2: comparación con presupuestos desiguales; o se omite p95/FP/abstención.
- D2: harness con bug de contabilidad conocido (P3 Track C sin costo greedy) o S2 sin verificador real.
- D2: `mean_nll`/logprobs ausentes pero se usan decisiones NLL; o errores de red/parseo no contados.
- Cualquier evidencia etiquetada como real cuando es SIMULADO/REPLAY.
- Paquete incluye secretos/pesos no autorizados o no pasa `--verify`.

Invalidación parcial permitida: conservar filas crudas con etiqueta `INVALIDO_*`/`PILOTO_*` y excluirlas del resumen de decisión.

---

## 4) ¿Puede cerrarse H4 como NEGATIVO o INCONCLUSO con la evidencia sintética actual?

**Veredicto: INCONCLUSO (NO CERRABLE como POSITIVO; NO CERRABLE como NEGATIVO definitivo).**

**Por qué no POSITIVO (bloqueante):**
- Evidencia 100% sintética (`d2_policy_sim.py` / s3_sweep / worst-case). Confianza gaussiana != logprobs reales; latencia proxy != latencia real; sin trazas RELIC/llama.cpp reales.
- Track B S2 no implementa verificador real (acepta por confianza sintética) => no prueba “verify-then-escalate” real.
- Track C P3 replay tiene subestimación de costo (27% tokens / 20.9% wall / 25.9% intentos; corregido no gana en wall a k4). No usable como soporte.
- Selección por-seed (s3_sweep): falla no-regresión accuracy en 2/3 semillas eval (-1.35pp, -0.90pp).
- Selección worst-case across-seeds: pasa gate accuracy en 3/3 (30/126 configs) pero ahorro cae a ~-15% y **p95 empeora mucho** (458-468 vs ~270). No hay gate p95 aprobado.

**Por qué no NEGATIVO definitivo:**
- Existe señal sintética plausible bajo calibración conservadora: 30/126 configs robustas across-seeds cumplen no-regresión accuracy (worst drop 0.30pp) con ~15% menos mean tokens. Esto indica que el mecanismo no está refutado, solo no demostrado ni robusto en cola.

**Qué falta para cerrar H4:**
1. Harness canónico corregido (P3 aditivo, verificador real, esquema común, coste de verificador). 
2. Corrida MEDIDA (no simulada) en host objetivo con servidor/modelo fijado, suite sellada (dev/test), `tau` calibrado en dev y congelado.
3. Gates preregistrados: accuracy no-regresión, mean/p95 tokens, latencia, FP, abstención; worst-case across-seeds.
4. Ablaciones mínimas (sin NLL, sin verificador, siempre/nunca escalar, fixed-k).
5. Si el claim es sobre RELIC: repetir sobre RELIC+`.relic` real (el piloto llama.cpp+Qwen GGUF no basta).

**Etiqueta operativa:** `H4 = INCONCLUSO / BLOQUEADO PARA CONFIRMACIÓN REAL`.

---

## 5) Resumen ejecutivo (para MausBot)

- **Artefactos revisados:** los 8 solicitados (6 Track B + 2 Track E) existen en repo `master` (`9822f2d`).
- **D1 i5-9400F:** GO solo para microbench/TL2 piloto con gates A+D1-1/2/5/6/7. Q4, roofline/KV, H1 causal y end-to-end RELIC quedan BLOQUEADOS.
- **D2 i5-9400F:** NO-GO para confirmación H4/RELIC. Solo piloto no confirmatorio (llama.cpp+GGUF) bajo condiciones estrictas; N=36 no resuelve ±1pp.
- **H4:** INCONCLUSO. No promover. Evidencia sintética mixta (ahorro tokens sí, robustez accuracy/p95 no). No cerrar como NEGATIVO definitivo ni como POSITIVO.
- **Bloqueos críticos nuevos confirmados:** P3 Track C mal contabilizado (corregir antes de cualquier claim); S2 Track B sin verificador real; taskset/harness incompatibles (`exact_str_normalized`, formato/esquema).

*No se tocaron Antigravity/Teamwork/RELIC Zero. No se ejecutaron corridas reales.*