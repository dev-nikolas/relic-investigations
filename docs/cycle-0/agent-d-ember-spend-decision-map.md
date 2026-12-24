# Ciclo 0 — Agente D (Track D), D3: mapa estático de decisiones de gasto de cómputo en RELIC

**Tipo:** inventario de código, solo lectura @ `3f3440e`. **Estado:** `[LEÍDO]`; ningún experimento ejecutado. Complementa H-X2 y la política D2: antes de proponer otra heurística, ver dónde vive ya cada decisión de gasto y qué señal usa.

## 1. Puntos de decisión encontrados

| # | Dónde (archivo:símbolo) | Señal y capa | Regla actual | Qué gasto decide | Telemetría / límite |
|---|---|---|---|---|---|
| G1 | `server_stream_decode.c:22-23` → `cognitive/governor_select.c:413` `relic_governor_select_reasoning_mode` | **Prefill / primer token**: `relic_logits_entropy(first_logits)`, `relic_logits_top2_margin` | `force_mode==1/2` fijo; si no: `h ≥ 2.2 bits` **o** `margin < 0.12` → DEEP; si `abcdisco_gate_enabled`: `z_x≥thr_x ∧ z_y≥thr_y` (escalares calibrados) | Modo REFLEX vs DEEP para todo el stream: en REFLEX se enmascara `think_start` en `step==0` (`relic_governor_apply_reflex_mask`); en DEEP se permite cadena de pensamiento (más tokens y latencia) | Sin contador de acierto; `h` y `margin` descartados (`NULL` en la llamada). Decisión fija durante todo el stream. `requires_reasoning` fuerza DEEP. JSON fuerza REFLEX. |
| G2 | `server_stream_decode.c:44-48` → `server_stream_decode_step.c:73` `srv_decode_maybe_escalate_cram` | **Decode / cada paso**: `top2_margin` tras máscaras+repetición; `probe_score` (`probe_weights·x+bias > 0.5`); `ramp_accum` EMA | `hard_trigger: margin < 0.08`; `margin_trigger = hard ∨ (ramp ≥ 1.0 ∧ margin < 0.35)`; `relic_governor_ramp_update(accum, margin, 0.35)` = `0.75·accum + max(0, 0.35/margin − 1)`; con ABC-DISCO activo exige `abc_trigger`; cooldown 4 pasos tras disparar | Escalado de precisión CRAM: si `(frontier && requires_reasoning && pos+2<max_pos)` llama `srv_apply_cram_stabilizer` (y re-enmascara/recalcula margen si `eff_eta>0`) | `precision_escalations < max_escalation_budget = max_gen_steps/16 + 2`; `cram_cooldown`; `ramp_accum *= 0.25` tras disparar; `telemetry.hallucinations_prevented`, `precision_escalations`. No cambia `reasoning_mode`. |
| G3 | `server_stream_decode.c:50-59` | **Decode / cada paso desde step≥8** (fuera de bloque de código): `relic_logits_entropy < 0.15 bits` | 3 pasos consecutivos con entropía <0.15 **y** `relic_grammar_fsm_can_stop(grammar)` **y** `srv_symbolic_verify_fast(rolling_buf)` → `break` | Parada temprana (ahorra tokens restantes); riesgo S9: corta casos que un intento posterior arreglaría, mitigado por verificación simbólica | `hit_max_tokens=0`; sin contador de acierto/error de la parada. |
| G4 | `server_stream_decode_step.c:7-22` `srv_decode_configure_probe` + `model/forward/model_forward_early_exit.c` | **Decode / logits parciales** (top-512 por logits previos; si no, fallback 512 ids) | Probe `RELIC_EARLY_EXIT_PROBE=1` (OFF por defecto): sale temprano solo si `top1−top2 > 4.5` en el subconjunto; en fallo no toca nada y sigue a logits completos | Evita la proyección completa de `lm_head` (151,936 filas) en pasos confiados | Suprimido en JSON/tool, `requires_reasoning`, `reflex_mode≠0`, `deterministic_strict`, `cram_decode_eta>0`. |
| G5 | `server_stream_decode_step.c:157-162` `srv_decode_project_logits` → `model/lm_head/model_lm_head_shortlist.c` | **Decode / proyección**: tokens recientes (`recent_tokens`) | `relic_model_lm_head_logits_shortlist(model, scratch, recent, num_recent, shortlist_base=4096, margin_threshold=2.0, V)`; si devuelve `≥0`, no recalcula logits completos | Ahorro de cómputo en `lm_head` (no es gasto extra, es evitarlo) | Si falla (`<0`), `relic_model_recompute_logits` completo. |
| G6 | `server_stream_direct_bok.c:14-140` `relic_direct_generate_best_of_k` | **Post-candidato**: `verify_fn` externo o `relic_agent_verify_code_block` (0 PASS / 1 UNKNOWN / negativo FAIL) | `k ≤ 4`; cand 0 greedy; cand k>0 con `temp = 0.35+0.15(k−1)` y semilla ortogonal; `vrc==0` → para y gana; `vrc==1` → **aborta y toma el actual**; otro → sigue; si nada verifica y `tried>1`: `relic_governor_select_effective_resistance` (auditoría: solve float `L+1e-6I` con cancelación `[AUDITORÍA]`) | Hasta 4 generaciones completas + verificaciones + buffers de candidatos/latentes | `out_verified`, `out_candidates_tried`, `out_first_ttft_ms`, `out_total_decode_tokens`, `out_prefill_reused`; `k_budget` 1..4. |
| G7 | `model/speculative/model_speculative.c` `relic_speculative_dynamic_k`; `model_speculative_stochastic.c` | **Prefill/entropía de logits**: `h<0.5` → `max_k` (4 alineado a 3), `h<1.5` → mitad, si no `k=1` | Draft + verificación batch `k+1` del target; estocástico con `accept_prob=px/qx` (auditoría: acepta con `p=0` si `u=0`; fallback top-k=40 no full-vocab; malloc `k×V` floats por paso `[AUDITORÍA]`) | Hasta `k` forwards del draft + 1 pasada batch del target | `out_drafted_count`; `≤2.0 GiB` target+draft (comentario de cabecera). |

## 2. Lo que el mapa revela (conecta con H-X2 y D2-C)

1. **Dos capas, dos varas, ninguna comparte presupuesto.** G1 decide el modo de razonamiento con logits del **primer token** (prefill) y queda fijo; G2 decide el escalado CRAM con el **margen del paso actual** (decode) solo si `frontier && requires_reasoning`; G3 decide la parada con **entropía por paso + verificador simbólico**; G6 decide reintentos con **veredicto del verificador**. Son cuatro mecanismos con umbrales independientes (2.2 / 0.12 / 0.08 / 0.35 / 0.15×3 / 4.5 / 0.35+0.15(k−1)) y sin contabilidad común de tokens/latencia gastados.
2. **La señal que sí es accionable ya está en la capa decode** (G2 margin, G3 symbolic verify, G6 veredicto), pero **no gobierna el modo de razonamiento** (G1). G1 usa la señal más temprana y más débil (primer token), tal como predice H-X2: en `real_logit_traces.jsonl` G1 abre DEEP en 1/40 y 0/20 en código.
3. **`UNKNOWN` no es neutro hoy (G6):** `vrc==1` corta los reintentos y devuelve el candidato actual con `out_verified=0` sin avisar en la respuesta. Coincide con D2-A y D2-C: `UNKNOWN` debe mapear a "no gastar **y** señalizar abstención/no verificado", no a "tomar el actual como si fuera bueno".
4. **El gasto no se contabiliza por resultado.** No hay telemetría que cruce `precision_escalations`, `verified`, `candidates_tried`, `low_entropy_streak` (G3 no guarda contador) con pass/fail del resultado; por tanto hoy no se puede calibrar ninguna política D2 sin añadir un libro de presupuesto (tokens, ms, verificaciones, resultado) por petición.
5. **La capa D1 fija el precio de todo esto.** G4 evita lm_head (131 MB de 868 MB activos), G5 shortlist también; G6/G7 gastan pases target completos (batch `k+1`) → su precio es `ρ_k` (H-X1). G2 en modo CRAM añade `srv_apply_cram_stabilizer` por paso con presupuesto `max_gen_steps/16 + 2` [BLOQUEADO: coste real de `srv_apply_cram_stabilizer` no leído aquí].

## 3. Diseño mínimo sugerido si el líder quiere una sola política (no implementar aún)

```
presupuesto = {tokens_restantes, ms_restantes, verificaciones_restantes, k_max}
candidato_0 = greedy()                       # coste c_gen
v = verificar(candidato_0)                   # PASS/FAIL/UNKNOWN; coste c_ver (contar)
if v == PASS:    aceptar y devolver verified=true
elif v == UNKNOWN: aceptar y devolver verified=false, abstain=true, sin más gasto   # G6 corregido
else:  # FAIL
    si presupuesto permite y ρ_k lo justifica (H-X1): reparar/reintentar con tope k≤k_max
    si no: aceptar con verified=false
modo_razonamiento: solo por petición explícita (force_mode) o por señal de decode (p.ej. FAIL repetido),
                   no por entropía del primer token salvo como pre-filtro de si invocar al verificador
```

**Estado:** propuesta de diseño, `NO VERIFICADA`. Requiere: (a) telemetría de presupuesto; (b) corregir la semántica de `UNKNOWN` y el solve de resistencia efectiva; (c) medir `c_ver`/`ρ_k` reales en host con pesos; (d) holdout congelado con veredicto determinista; (e) validación independiente de Track C/Track E.
