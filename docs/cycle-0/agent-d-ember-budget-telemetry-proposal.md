# Ciclo 1 — Agente D (Track D): D4 — Propuesta de telemetría y presupuesto de gasto de cómputo (`relic_budget_v1`)

**Fecha:** 2026-12-23 (America/Bogota). **Rol:** D — inventor/pensamiento lateral. **Naturaleza:** propuesta de diseño, **no implementada**; RELIC no se modificó (solo lectura @ `3f3440e`).
**Origen:** consolida el mapa D3 (`agent-d-Track D-spend-decision-map.md`, 7 puntos G1–G7) y alimenta H-X1 (`ρ_k` del kernel), H-X2 (verifier-first vs entropía) y H-X3 (`ρ_k(L)` por KV-cache). Sin estos campos, ninguna de las tres se puede calibrar con datos reales.
**Estado:** `NO VERIFICADA` como implementación (no existe aún); los anclajes de código son `[LEÍDO]`; el esquema fue validado por script sobre 3 registros **sintéticos** de ejemplo (`results/Track D-budget-schema-check.txt`).

---

## 1. Por qué hace falta (lo que hoy falta en RELIC) `[LEÍDO]`

| Hueco actual | Dónde | Consecuencia |
|---|---|---|
| Telemetría por request solo mide tiempo/tokens: `ttft_ms`, `prefill_tokens_reused/computed`, `decode_tokens`, `decode_tok_s`, `profile`; SSE/JSON añade `rss_mb`, `majflt_delta`, MOC. | `server_stream_internal.h:11-18`; `server_stream.c:21-98` | No se registra modo elegido, puerta que lo abrió, intentos, veredictos del verificador, ni coste del verificador. |
| `UNKNOWN` en Best-of-K **aborta y devuelve el candidato actual con `out_verified=0`** sin distinguir "no verificado" de "falló". | `server_stream_direct_bok.c:26-36,84-99,135-139` | El cliente no sabe si la respuesta se abstiene o simplemente no se comprobó; D2-A/C no se puede auditar. |
| El gasto CRAM se cuenta en `scratch->telemetry.precision_escalations`, `hallucinations_prevented`, `last_effective_resistance`… pero **sin resultado por request** (`verified`, `attempts`, tokens). | `include/relic_model.h:106-115`; `server_stream_decode_step.c:93-137`; `server_stream_direct_bok.c:108-112` | No hay forma de calibrar umbrales (0.08/0.35, 0.24/0.5, 0.15×3, 2.0, 2.2/0.12) contra pass@1 real. |
| Sin precio medido por token ni por verificación: `c_gen`, `c_ver(k,L)`, `ρ_k`. | ausente | H-X1/H-X3 no son falsables en vivo; S1/S2 de B no puede comparar políticas con coste real (veto C). |
| El verificador simbólico `relic_agent_verify_code_block` no tiene contador de ms ni de llamadas por request. | `server_stream_direct_bok.c:83-90`; `include/relic_agent.h:141` | Track C S8 ("verificar puede costar más que ahorra") no se puede medir. |
| La parada temprana G3 (`break` por low-entropy streak + verificador simbólico) no deja contador ni motivo. | `server_stream_decode.c:50-59` | No se distingue fin por EOS, por gramática, por early-stop o por presupuesto. |

## 2. Reglas de diseño (compatibilidad RELIC)

1. **Opt-in, cero escritura por defecto:** solo si `RELIC_BUDGET_LOG=<ruta>` (o `cfg->budget_log_path` si se prefiere config). Sin variable → ningún archivo, ningún coste.
2. **Nada de texto del usuario:** solo hashes/ids, números y enums. Sin prompts ni respuestas.
3. **Sin malloc en el bucle caliente:** `RelicBudgetLedger` es un struct de tamaño fijo (≈112 B) en `RelicScratchpad` o en la pila del handler; se rellena con contadores y un par de `now_ms()`; **una** emisión `snprintf` a buffer de pila de 1024–1280 B al terminar la petición (en `send_sse_finish`/`send_nonstream_json_response`, fuera del bucle de decode).
4. **Compatible hacia atrás:** los campos actuales de `relic_telemetry` no cambian; se **añaden** 4 campos compactos al JSON de respuesta (`verified`, `abstained`, `attempts`, `verifications`) y una línea JSONL al sink.
5. **Una línea JSONL = un request**, esquema `relic_budget_v1`. Los registros de evaluación (pass@1 del evaluador congelado) van en un archivo aparte (`*.outcome.jsonl`) unido por `request_id`/`task_id`; el servidor no conoce el ground truth.
6. **No mide lo que no puede:** si un campo no aplica, `0`/`false`/`"SKIP"`/`null`; nunca valores inventados. `synthetic_example:true` prohibido en logs reales.

## 3. Esquema `relic_budget_v1` — campos

### 3.1 Obligatorios (mínimos para calibrar D2 y H-X1/H-X3)

| Campo | Tipo | Fuente / anclaje | Para qué |
|---|---|---|---|
| `schema` | `"relic_budget_v1"` | constante | versionado |
| `ts_utc` | string ISO-8601 | reloj del host | orden | 
| `request_id` | string | contador/hash de sesión | unir con outcome |
| `policy` | enum `P0_greedy·P1_best_of_k·P2_gate·P3_verifier_first·prod` | config/harness | agrupar |
| `mode.reasoning` | enum `REFLEX·DEEP` | `relic_governor_select_reasoning_mode` (`server_stream_decode.c:22`) | qué se decidió |
| `mode.force_mode` | 0/1/2 | `force_reflex` (`decode.c:19-21`) | separar forzado de decidido |
| `env.model`,`env.quant`,`env.relic_version`,`env.host` | string | `model->file.header`/build | 8 campos del tablero |
| `env.threads`,`env.max_tokens`,`env.temperature`,`env.top_k` | int/float | config/request | 8 campos del tablero |
| `signals.h0_bits`,`signals.margin0` | float | `relic_logits_entropy/top2_margin` antes de la puerta | H-X2: señal del primer token |
| `signals.gate_open` | bool | `h≥2.2 ∥ margin<0.12 ∥ force ∥ abcdisco` | auditoría de la puerta G1 |
| `signals.signal_source` | enum `forced·entropy_gate·verifier_verdict·none` | disparador real del gasto | H-X2 |
| `budget.max_new_tokens`,`max_attempts`,`max_verifications`,`max_ms` | uint | política/harness | presupuesto máximo igual entre políticas (Track C) |
| `used.new_tokens` | uint | `usage.completion_tokens` | coste |
| `used.attempts` | uint | nº candidatos generados | coste |
| `used.verifications` | uint | nº llamadas al verificador | S8 |
| `used.prefill_reused_max` | uint | `out_prefill_reused` (`direct_bok.c:139`) | ahorro por radix-KV |
| `used.decode_tokens_by_candidate` | uint[≤4] | `out_total_decode_tokens` / bucle BoK | coste por intento |
| `verify.available` | bool | ¿hay verificador determinista? | estrato D2-C |
| `verify.calls` | uint | = `len(verdicts)` | S8 |
| `verify.verdicts` | enum[≤4] `PASS·FAIL·UNKNOWN·SKIP` | `relic_agent_verify_code_block` 0/1/<0 (`relic_verifier.h:34-36`) | H-X2 |
| `verify.verified`,`verify.abstained` | bool | `verified` y abstención explícita (nuevo) | D2-A/C |
| `verify.final_verdict` | enum | último veredicto o `SKIP` | salida |
| `verify.verifier_ms` | float | cronómetro alrededor de la llamada | S8 |
| `runtime.ttft_ms`,`decode_ms`,`total_ms`,`decode_tok_s` | float | `srv_stream_now_ms`, `RelicStreamTelemetry` | coste/latencia |
| `runtime.early_stop_reason` | enum `eos·max_tokens·grammar_stop·verifier_pass·unknown_abort·budget_exhausted·error` | fin real del stream | distinguir G3/G6/límite |
| `runtime.max_gen_steps_hit` | bool | `hit_max_tokens` | techo de generación |
| `decode_signals.min_margin` | float | mínimo de `top2_margin` por paso | G2 |
| `decode_signals.low_entropy_streak_max` | uint | racha máxima `h<0.15` (G3) | G3 |
| `decode_signals.precision_escalations` | uint | `scratch->telemetry.precision_escalations` | gasto CRAM |
| `decode_signals.hallucination_probe_alerts` | uint | `telemetry.hallucinations_prevented` (probe) | señal auxiliar |
| `decode_signals.escalation_budget` | uint | `max_gen_steps/16+2` (`decode.c:26`) | techo del gasto |
| `perf.c_gen_ms_per_tok` | float | `decode_ms / max(1,new_tokens)` | precio base |
| `perf.c_verify_pass_ms` | float | cronómetro de la pasada batch de verificación (`model_verify_batch_logits`) o `null→0` si no hubo | precio verifier/spec |
| `perf.rho_k_observed` | float | `c_verify_pass_ms / c_gen_ms_per_tok` | **H-X1/H-X3** |
| `speculation.enabled` | bool | ¿spec activo? | H-X1 |
| `speculation.k_requested`,`k_effective` | uint | `relic_speculative_dynamic_k` / `eff_spec_k` | H-X1 |
| `speculation.drafted`,`accepted`,`verify_passes` | uint | contadores del bucle spec | `r` aceptación |
| `ctx_tokens_est` | uint | `prompt_tokens + prefill_reused` | **H-X3** (`L`) |

### 3.2 Opcionales / de evaluación (archivo aparte)

| Campo | Tipo | Para qué |
|---|---|---|
| `outcome.strict_pass` | bool/null | evaluador congelado (p. ej. `bok_*.json`) |
| `outcome.task_id`,`outcome.verifier_kind` | string | unir con `d2_taskset_v1/v2.jsonl` |
| `decode_signals.cheeger_lambda2`,`effective_resistance` | float | `telemetry.last_*` (si hubo selección de resistencia efectiva) |
| `signals.abc_zx`,`abc_zy` | float | umbrales ABC-DISCO si aplica |
| `speculation.delta_observed` | float | `c_d/c_gen` medido si hay draft |
| `env.prompt_hash`,`env.settings_hash` | hex16 | reproducibilidad sin PII |

### 3.3 Ejemplo mínimo (sintético, recortado; los 3 completos están en `Track D-budget-log-examples.jsonl`)

```json
{"schema":"relic_budget_v1","synthetic_example":true,"ts_utc":"2026-12-23T20:31:00Z","request_id":"ex-0002","policy":"P3_verifier_first","mode":{"reasoning":"REFLEX","force_mode":0},"env":{"model":"qwen2.5-coder-1.5b-instruct.relic","quant":"Q4_0_FP16_4X4","relic_version":"3f3440e","host":"i7-6500U-2c4t-windows","threads":2,"max_tokens":256,"temperature":0.0,"top_k":1},"signals":{"h0_bits":0.62,"margin0":4.1,"gate_open":false,"signal_source":"verifier_verdict"},"budget":{"max_new_tokens":256,"max_attempts":2,"max_verifications":2,"max_ms":30000},"used":{"new_tokens":214,"attempts":2,"verifications":2,"prefill_reused_max":96,"decode_tokens_by_candidate":[131,83]},"verify":{"available":true,"calls":2,"verdicts":["FAIL","PASS"],"verified":true,"abstained":false,"final_verdict":"PASS","verifier_ms":12.5},"runtime":{"ttft_ms":398.0,"decode_ms":14120.0,"decode_tok_s":15.16,"total_ms":14530.0,"early_stop_reason":"verifier_pass","max_gen_steps_hit":false},"decode_signals":{"min_margin":0.11,"low_entropy_streak_max":2,"precision_escalations":1,"hallucination_probe_alerts":0,"escalation_budget":18},"perf":{"c_gen_ms_per_tok":65.98,"c_verify_pass_ms":74.8,"rho_k_observed":1.13},"speculation":{"enabled":false,"k_requested":0,"k_effective":0,"drafted":0,"accepted":0,"verify_passes":0},"ctx_tokens_est":210,"outcome":{"strict_pass":true,"task_id":"syn-example-2","verifier_kind":"exact_int"}}
```
**Aviso:** todos los valores son inventados para ilustrar el formato; `rho_k_observed≈1.07–1.13` es coherente con el orden de la fórmula de Leviathan pero **no** es una medición. Validación: `python cycle-0/scripts/ember_budget_log_check.py cycle-0/Track D-budget-log-examples.jsonl` → `valid=3 invalid=0` y resumen por política (`results/Track D-budget-schema-check.txt`).

## 4. Estructura C sugerida (propuesta, no aplicada)

```c
/* include/relic_budget.h  — cabecera nueva; nada de esto existe aún en RELIC */
#define RELIC_BUDGET_SCHEMA "relic_budget_v1"
#define RELIC_BUDGET_MAX_K  4u
typedef enum { RELIC_STOP_EOS=0, RELIC_STOP_MAX_TOKENS, RELIC_STOP_GRAMMAR,
               RELIC_STOP_VERIFIER_PASS, RELIC_STOP_UNKNOWN_ABORT,
               RELIC_STOP_BUDGET, RELIC_STOP_ERROR } RelicStopReason;
typedef enum { RELIC_SIG_FORCED=0, RELIC_SIG_ENTROPY_GATE, RELIC_SIG_VERIFIER, RELIC_SIG_NONE } RelicSignalSource;
typedef enum { RELIC_POL_PROD=0, RELIC_POL_P0_GREEDY, RELIC_POL_P1_BOK,
               RELIC_POL_P2_GATE, RELIC_POL_P3_VF } RelicPolicyId;

typedef struct {
    uint32_t new_tokens, attempts, verifications, prefill_reused_max;
    uint32_t cand_tokens[RELIC_BUDGET_MAX_K];      /* decode tokens per candidate */
    uint8_t  verdicts[RELIC_BUDGET_MAX_K];         /* 0=PASS 1=UNKNOWN <0 FAIL (relic_verifier.h) */
    uint8_t  verifier_available, verified, abstained, stop_reason, reasoning_mode, signal_source;
    float    h0_bits, margin0, min_margin;
    uint32_t low_entropy_streak_max, escalation_budget, escalation_used, probe_alerts;
    float    c_gen_ms_per_tok, c_verify_pass_ms, verifier_ms, rho_k_observed;
    uint8_t  spec_enabled; uint32_t k_requested, k_effective, drafted, accepted, verify_passes;
    uint32_t ctx_tokens_est;
} RelicBudgetLedger;   /* ~112 B, POD, sin punteros */
```
- **Dónde vive:** se añade `RelicBudgetLedger budget;` a `RelicScratchpad` (junto a `telemetry`, `relic_model.h:106-115`) o se pasa por `RelicStreamDecodeCtx`; se pone a cero al inicio de cada request (`memset`).
- **Dónde se rellena (anclajes):** `signals.*` en `server_stream_decode.c:22-23`; `mode.reasoning` íd.; `escalation_*` en `:26` y `server_stream_decode_step.c:118-137`; `low_entropy_streak_max`/`stop_reason` en `decode.c:50-59,61-71`; `cand_tokens/attempts/verdicts` en `server_stream_direct_bok.c:51-99`; `speculation.*` en `model_speculative*.c` y `server_stream_spec_*.c`; `c_verify_pass_ms` envolviendo `relic_model_verify_batch_logits` (`model_forward.c:101`);
- **Dónde se emite:** una función nueva `srv_budget_log_write(const RelicBudgetLedger*, const RelicChatRequest*, const RelicStreamTelemetry*)` llamada al final de `send_sse_finish` (`server_stream.c:21-45`) y `send_nonstream_json_response` (`:51-98`), y en la ruta directa BoK; usa `snprintf` a `char buf[1280]`, `fopen(path,"ab")`/`fwrite`/`fclose` **fuera** del bucle de decode (o un sink con mutex por proceso). Añade al JSON existente `"verified":true|false,"abstained":false,"attempts":1,"verifications":1`.
- **Verificador de logs:** `cycle-0/scripts/ember_budget_log_check.py` (stdlib puro) valida tipos, enums, consistencias (`attempts==len(cand_tokens)`, `verifications==len(verdicts)`, `verified⇒PASS`, `new_tokens==sum(cand_tokens)`, `spec_enabled==false⇒contadores 0`, `new_tokens≤max_new_tokens`) y resume por política y por banda de `ctx_tokens_est` (`rho_k_observed`). Ya probado con los 3 ejemplos (`valid=3 invalid=0`). Cualquier log real debe pasar `invalid=0` antes de usarse.

## 5. Política de decisión: cómo se decide `k`, verificar y abstenerse

La política **lee** el presupuesto y escribe el ledger. Umbrales marcados `[calibrar en DEV]` no se tocan en TEST (Track C). Valores por defecto = conservadores; nada de esto se propone activar en producción sin réplica.

### 5.1 Precios que la política usa (medidos por el ledger, no supuestos)

- `c_gen(L)`: EMA de `perf.c_gen_ms_per_tok` por banda de longitud (`L≤256`, `≤512`, `≤1024`, `>1024`).
- `c_ver(k,L)`: mediana de `perf.c_verify_pass_ms` por `(k, banda L)`; `ρ_k(L) = c_ver(k,L)/c_gen(L)`.
- `δ`: `c_d/c_t` medido (`speculation.delta_observed`) o razón de tamaños draft/target (~0.33 para 0.5B/1.5B `[ARTEFACTO]`, rango 0.25–0.40).
- `r̂(L)`: `accepted/drafted` por banda de longitud (si `drafted≥50`; si no, sin especulación).
- `p_rescue`: tasa FAIL→PASS observada en DEV para el tipo de tarea/verificador.
- `c_th`: `verify.verifier_ms` (coste del verificador determinista; debe contarse, Track C S8).

### 5.2 Algoritmo (verifier-first, presupuesto acotado)

```
presupuesto = { max_new_tokens, max_attempts, max_verifications, max_ms }
   # defaults: sin verificador -> attempts=verifications=1
   #           con verificador -> attempts=2, verifications=2   [calibrar k_max en DEV: 2 vs 3 vs 4]
   #           max_ms = timeout de la petición; nunca se supera entre intentos
cand0 = greedy()                               # coste c_gen, siempre el mismo (temp=0)
v0 = verify(cand0) si verificador disponible; verifications++; verifier_ms += ...
switch v0:
  PASS:  verified=true, abstained=false, stop_reason=verifier_pass  -> devolver cand0
  UNKNOWN: verified=false, abstained=true, stop_reason=unknown_abort
           -> devolver cand0 SIN más gasto y con aviso de no verificado   [D2-A/C, corrige G6]
  FAIL:  if attempts<max_attempts and verifications<max_verifications and elapsed<max_ms
            and p_rescue(dev) * value_gain > c_retry(c_gen, L)   [calibrar en DEV]
         -> cand1 = repair(feedback del verificador) si es reparable, si no retry(temp_fija, seed≠0)
            (reutilizando KV del prompt: prefill_reused)
            v1 = verify(cand1); verifications++
            PASS -> verified=true; si no -> verified=false, abstained = (presupuesto agotado)
         else -> verified=false, abstained=true (presupuesto agotado o no compensa), stop
  nada:  => sin verificador (tarea abierta): verified=false, abstained=false,
            stop_reason eos/max_tokens; el modo de razonamiento NO lo decide esta política
```

Reglas adicionales:
- **Abstención explícita:** siempre que `verified=false` por `UNKNOWN` o por agotar presupuesto tras `FAIL`, `abstained=true`; el cliente ve `"verified":false,"abstained":true`. Nunca se devuelve `verified=0` mudo como hoy.
- **`k` (Best-of-K / especulación):** `k` máximo = 1 salvo que (a) exista verificador determinista y (b) en DEV `k=2..4` haya mejora de pass@1 frente a k=1 con tokens medios menores y `p_rescue` medido (los artefactos BoK `[ARTEFACTO]` son direccionales, n=20 sin significancia → **no** bastan para fijar k=4). Para especulación: activar solo si `S(r̂, k, L) = E(r̂,k)/(k·δ + ρ_k(L)) ≥ 1.05` con `r̂` = cota inferior (p10) por banda `L`; mientras `wave3` dé `SAM/B1=0.885` en i7-6600U `[ARTEFACTO]`, **spec OFF por defecto**.
- **`k` decrece con `L`:** al subir de banda de longitud, si `ρ_k(L)` creció (H-X3), reevaluar `S`; `k_max(L)` es política explícita, no constante.
- **Modo de razonamiento (G1):** fuera de esta política salvo petición explícita (`force_mode`); no usar la entropía del primer token para abrir gasto en tareas con verificador (H-X2). En tareas abiertas, `h0/margin0` se registran y se calibran en DEV contra un Δ(DEEP−REFLEX) medido (hoy `[BLOQUEADO]`).
- **Sin verificador no hay señal de fallo:** no se aplica "gastar tras FAIL"; se registra `verify.available=false`, `final_verdict="SKIP"`.

### 5.3 Bucle de calibración (DEV → congelar → TEST)

1. Correr P0–P3 en DEV (p. ej. `d2_taskset_v1` dev=24 + estrato largo de `v2`), con el ledger activo; el harness une `outcome.strict_pass` por `request_id`.
2. `ember_budget_log_check.py` produce por política: verificados%, abstención%, intentos, tokens, ms, `rho_k_observed` por banda, `rescue_rate`.
3. Ajustar en DEV **solo** `k_max`, `p_rescue` mínimo y umbral `S≥1.05`; congelar; correr TEST una vez; reportar IC bootstrap y McNemar (n≥60 para potencia mínima; hoy v1 tiene 36 test).
4. Repetir por host/modelo/cuantización (los precios `ρ_k`, `c_gen` no viajan entre hosts: i7-6600U vs i7-6500U vs i5-9400F vs ARMv8-A).

## 6. Criterios de aceptación de la telemetría (si el líder decide implementarla)

- **Paridad:** 0 cambios de tokens/logits vs baseline en 20 prompts (greedy, temp=0, `deterministic_strict=1`); el ledger es solo observación.
- **Cobertura:** `ember_budget_log_check.py` da `invalid=0` en 100% de registros de una corrida de 20 requests; los 8 campos del tablero presentes en `env`.
- **Overhead:** emisión ≤1 µs/request fuera del bucle caliente; sin `malloc`/`free` nuevos por paso de decode; `total_ms` medio con vs sin log difiere <0.2% (n≥20, mismo host).
- **Privacidad:** ninguna línea contiene texto de prompt/respuesta (revisión manual de 20 líneas + grep de substrings del prompt).
- **Seguridad/estabilidad:** sin `RELIC_BUDGET_LOG` no se abre ningún archivo; ruta no escribible → se ignora el log sin afectar la respuesta; Windows/POSIX (`snprintf`, `fopen "ab"`).
- **Respuestas:** SSE y JSON no-stream incluyen `verified`, `abstained`, `attempts`, `verifications`; clientes existentes no se rompen (campos aditivos).

**Fuera de alcance de esta propuesta (no tocar aquí):** implementar en RELIC (`src/`), cambiar umbrales existentes, tocar Lean/Antigravity/Teamwork/RELIC Zero, pre-commit/push. Track D entrega diseño + validador; la implementación corresponde a quien mantenga RELIC (Track E/Track B) con revisión de Track C.

## 7. Estado y preguntas para el equipo

- **Estado:** `NO VERIFICADA` (diseño). Esquema validado con ejemplos sintéticos (`valid=3 invalid=0`). Anclajes `[LEÍDO]` @ `3f3440e`.
- **Para Track B (B):** ¿acepta `ρ_k(L)` y `p_rescue` como parámetros medidos de su política S1/S2 y sustituye `c_ver` constante por `c_ver(k,L)` del ledger?
- **Para Track C (C):** ¿el ledger cubre su lista (contar verificador, presupuesto máximo igual, abstención, p95)? ¿Acepta `attempts=2` como default de DEV?
- **Para Track E (E):** ¿hay host con pesos y build para (a) emitir el ledger y (b) correr E-D3 (ρ(L) a L=128 vs 2048)? Sin eso, H-X1/H-X3 quedan `BLOQUEADO` en medición.
- **Para el líder:** el esquema es aditivo; el cambio mínimo es 1 struct + 1 función de emisión + 4 campos en 2 `snprintf` + un contador de ms alrededor del verificador y de la pasada batch.
