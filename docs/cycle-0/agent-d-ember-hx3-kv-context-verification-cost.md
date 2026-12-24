# Ciclo 1 — Agente D (Track D): H-X3 — "Verificar no cuesta lo mismo a cualquier contexto: la atención batch relee la KV-cache por cabeza y por posición"

**Fecha:** 2026-12-23 (America/Bogota). **Rol:** D — inventor / pensamiento lateral.
**Base:** RELIC leído en solo lectura @ `3f3440e`; repo `dev-nikolas/relic-investigations` @ `d60a902` (incluye A roofline/matriz, B formulación, C review v2 y `d2_taskset_v1.jsonl`).
**Etiquetas:** `[LEÍDO]` código RELIC · `[ARTEFACTO]` JSON del repo · `[MODELO]` aritmética/derivación de escritorio, **no medición** · `[BLOQUEADO]` sin medio local para medir.
**Relación con H-X1/H-X2:** H-X1 = el régimen batch del **kernel de pesos** fija `ρ_k` (constante con el contexto). H-X3 = el **layout de la KV-cache y de la atención batch** hace que `ρ_k` crezca con la longitud `L`; por tanto la ventana donde D2 decide gastar se estrecha con el contexto, y un arreglo D1 de layout la reabre. H-X2 = qué señal dispara el gasto (verificador tras fallo, no entropía del primer token). Las tres convergen en la misma política de presupuesto D4.

---

## 1. Hipótesis

En RELIC, `c_ver(k, L)` —el coste de una pasada de verificación de `k` tokens draft sobre contexto `L`— **no es una constante**: crece con `L` porque

1. **Asimetría de layout en la atención `[LEÍDO]`:** el decode de 1 token (`relic_attn_decode_heads_gqa_grouped`, `model_attn_gqa.c:22-114`, comentario "R6: GQA-grouped decode") lee cada fila K/V de la KV-cache **una vez por cabeza KV** y sirve a las `kv_mul=6` cabezas Q del grupo. La pasada batch de verificación (`relic_model_verify_batch_logits` → `relic_model_prefill_batch_impl` → `attn_prefill_heads_worker`, `model_prefill_attn.c:47-109`) tiene el bucle **por cabeza Q** (`for b` → `for h in heads` → `for ti in [0, seq_len)`), con lo que cada rebanada K/V se relee `num_heads` veces y por cada posición de query `b`. Resultado: con `B=k+1=4`, la verificación carga **~24× más bytes de KV que el decode agrupado** para las mismas posiciones.
2. **La KV-cache es int8 con una escala por (capa, posición) `[LEÍDO]`:** `k_cache`/`v_cache` `[layer][pos][kv_dim]` + `k_scales`/`v_scales` float (`model_attn.c:128-134`, `model_prefill_layer.c:112-118`, `model_buffers_os.c:99-105`). Con la arquitectura del manifiesto `[ARTEFACTO]` (`dram_bw_and_manifest_baseline.json`: 28 capas, `num_heads=12`, `num_kv_heads=2`, `head_dim=128`), cada token cuesta `2·256+8 = 520 B/capa` → **14,560 B/token** (14.2 KiB) en todas las capas. La capa cabe en L2 (256 KiB) hasta `L≈504`; la KV total supera el L3 de 4 MB (i7-6600U) a partir de `L≈288` y el de 9 MB (i5-9400F) a partir de `L≈648`.
3. **Consecuencia D2:** si `ρ_k(L) = c_ver(k,L)/c_gen(L)` sube con `L`, sube el umbral de aceptación crítica `r*_k` (fórmula Leviathan abajo). Casos que a `L≤512` pagaban especular/reintentar dejan de pagar a `L≥1024–2048`; **la política de gasto debe declinarse con `L`**, y un arreglo D1 de layout (atención batch agrupada por cabeza KV + por tile de posiciones) baja la pendiente y recupera la ventana D2. Sin ese arreglo, la ventana de `r` que gana con especulación se estrecha y, cerca de `kv->max_pos`, el batch ni siquiera aplica (`can_batch` exige `start_pos + num_tokens ≤ kv->max_pos`; si no, cae a `num_tokens` forwards secuenciales con lm_head completo, `model_prefill_batch.c:43-56` → `ρ_k ≈ k+1` y especular nunca paga).

`[LEÍDO]` es también el alcance exacto del batch: `relic_model_verify_batch_logits` (`model_forward.c:101-111`) usa `relic_model_prefill_batch_impl` tanto para prefill como para verificación especulativa (`model_speculative.c:98`, `model_speculative_stochastic.c:117`, `server_stream_spec_json.c:139`, `server_stream_spec_sam.c:30`), así que el mismo layout head-outer sirve a ambos.

### Fórmula (modelo estándar, no medición)

Con tasa de aceptación `r`, `k` drafts, `δ = c_d/c_gen`, `ρ_k = c_ver(k)/c_gen`:
- `E(r,k) = (1 − r^{k+1})/(1 − r)`, `E(1,k)=k+1`.
- `S = E(r,k) / (k·δ + ρ_k(L))`; especular paga si `S>1` ⟺ `E(r,k) > k·δ + ρ_k(L)`; `r*_k` = menor `r` que lo cumple.
- Modelo de `ρ_k(L)`: `ρ_k(L) = 1 + α·q(L,B)` con `q(L,B) = bytes_KV_batch(L,B) / bytes_pesos_activos` (`868,257,792 B` `[ARTEFACTO]`) y `α ∈ (0,1]` = coste de un byte de KV (L3/L2) relativo a un byte de peso (DRAM). `α` es parámetro libre del modelo.

---

## 2. Evidencia (escritorio; `scripts/ember_rho_context_model.py`, salida `results/Track D-e-d3.txt`)

### 2.1 Bytes de KV cargados por atención en una pasada `[MODELO]`

| `L` (contexto) | decode B=1 agrupado | verify B=4 layout actual | verify B=4 agrupado (hipótesis D1) | verify / pesos | actual / agrupado |
|---:|---:|---:|---:|---:|---:|
| 128 | 1.91 MB | 46.3 MB | 1.95 MB | 0.053 | 23.7× |
| 512 | 7.58 MB | 182.6 MB | 7.63 MB | 0.210 | 23.9× |
| 1024 | 15.2 MB | 364.2 MB | 15.2 MB | 0.419 | 24.0× |
| 2048 | 30.3 MB | 727.6 MB | 30.3 MB | 0.838 | 24.0× |
| 4096 | 60.6 MB | 1,454 MB | 60.6 MB | 1.675 | 24.0× |

Cruce `bytes_KV_batch(B=4) = q · bytes_pesos` con el layout actual: `q=0.10 → L≈242`; `0.25 → L≈609`; `0.50 → L≈1221`; `1.00 → L≈2445` tokens. (Con atención batch agrupada los mismos `q` exigirían `L≈5.9k / 14.7k / 29.4k / 58.7k`.) La KV por capa (`520·L` B) cabe en L3 hasta `L≈8.0k` (4 MB) / `18.1k` (9 MB), así que a `L≈1–2k` estos bytes se sirven de L3/L2, no de DRAM → `α<1` razonable; por eso la tabla siguiente barre `α`.

### 2.2 Efecto en el umbral `r*` (`δ=0.33`, `q(L,B=4)` del layout actual) `[MODELO]`

| `α` | k | `L=128` `r*` (ρ) | `L=512` | `L=1024` | `L=2048` | `L=4096` | Δ vs L=128 en 2048 / 4096 | recuperado por atención agrupada en 4096 |
|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 0.15 | 3 | 0.543 (1.008) | 0.551 | 0.561 | 0.581 | 0.620 | +0.038 / +0.077 | 0.076 |
| 0.15 | 4 | 0.605 (1.008) | 0.611 | 0.618 | 0.633 | 0.660 | +0.027 / +0.054 | 0.054 |
| 0.30 | 3 | 0.546 (1.016) | 0.561 | 0.581 | 0.620 | 0.689 | +0.074 / +0.144 | 0.142 |
| 0.30 | 4 | 0.607 (1.016) | 0.618 | 0.633 | 0.660 | 0.709 | +0.052 / +0.102 | 0.101 |
| 0.50 | 3 | 0.549 (1.027) | 0.575 | 0.607 | 0.667 | 0.772 | +0.118 / +0.223 | 0.220 |
| 0.50 | 4 | 0.610 (1.027) | 0.628 | 0.651 | 0.693 | 0.768 | +0.084 / +0.158 | 0.156 |
| 1.00 | 3 | 0.558 (1.053) | 0.607 | 0.667 | 0.772 | 0.942 | +0.214 / +0.384 | 0.378 |
| 1.00 | 4 | 0.616 (1.053) | 0.651 | 0.694 | 0.768 | 0.888 | +0.152 / +0.271 | 0.268 |

Lectura: con `α≈0.3–0.5` el umbral se desplaza **+0.05–0.12 a `L=2048`** y **+0.10–0.22 a `L=4096`**; el arreglo de layout D1 (agrupar cabezas KV y reutilizar la fila K/V entre las `B` posiciones de query en tiles) recuperaría casi todo el desplazamiento. `α=0.15` solo mueve ≥0.05 a `L=4096`; si en vivo `α` efectivo fuese ≤0.15 y el contexto de uso ≤2048, H-X3 sería marginal → por eso el criterio de rechazo es explícito.

### 2.3 Evidencia del lado D2: el taskset v1 no puede ver el efecto `[ARTEFACTO]`

`docs/cycle-0/d2_taskset_v1.jsonl` (60 ítems, congelado): prompts de **55–192 caracteres** (mediana 144) ≈ **16–55 tokens** (mediana ~41; estimación a 3.5 chars/token). Tipos: 15 `json_extract`, 15 `arith`, 15 `format`, 15 `factual_closed`; splits 24 dev / 36 test; verificadores `json_schema`, `exact_int`, `exact_str`, `exact_str_normalized`. A esos `L`, `q(L,4) ≤ 0.02` → `ρ` prácticamente constante. **Ningún ítem de v1 llega a `L>64`**, así que una corrida P0–P3 sobre v1 no distingue "gastar siempre" de "gastar según longitud". Propuesta concreta: `d2_taskset_v2.jsonl` añade un estrato largo (≈`L∈[1024,2048]`: respuesta dorada + contexto de relleno con hechos recuperables, mismo verificador determinista, ≈10–15 ítems; p.ej. "el pasaje relevante está al final" — también prueba Needle/atención, no solo coste). Sin ese estrato, H-X3 queda `BLOQUEADO` como medición D2.

---

## 3. Predicciones falsables (pre-registradas)

En el mismo host/modelo/cuantización/versión (registrar los 8 campos del tablero), con `B=k+1=4` y `k=3`, comparando `L=128` vs `L=2048` (al menos, p95 de latencia, 5 repeticiones, 1 y `num_threads` hilos):

- **P1 (coste):** `c_ver(k, L=2048) / c_ver(k, L=128) ≥ 1.10` (≥10% más caro verificar a contexto largo) y `ρ_3(2048) − ρ_3(128) ≥ 0.05`.
- **P2 (mecanismo/layout):** una variante agrupada de la atención batch (cargar cada fila K/V una vez por cabeza KV y tile de posiciones, sirviendo las `B` queries y las `kv_mul` cabezas Q del grupo) reduce los bytes cargados de KV ≥5× (modelo: 23.7× en bytes; en tiempo, ≥10% del tiempo de la pasada de verificación a `L=2048`) y baja `c_ver(k,2048)/c_ver(k,128)` a ≤1.05, **sin cambiar greedy** (paridad de tokens/logits: `max_abs_err` de logits ≤1e-4 y mismos ids con `deterministic_strict=1`).
- **P3 (política):** con `ρ_3(L)` medido, `r*_3(2048) − r*_3(128) ≥ 0.05` y el modelo `S = E(r,k)/(kδ+ρ_k(L))` predice `tok/s` por configuración (B=1 vs SAM) con error ≤5% usando `(r, δ, ρ_k(L))` medidos.

## 4. Cómo se refutaría (criterio de rechazo pre-registrado)

**H-X3 REFUTADA si se cumple cualquiera:**
1. `c_ver(3, L=2048) / c_ver(3, L=128) ≤ 1.05` en vivo (la atención/KV no pesa en la pasada de verificación);
2. o la atención batch agrupada recupera **<10%** del tiempo de verificación a `L=2048` frente al layout actual;
3. o `r*_3(2048) − r*_3(128) < 0.05` con el `ρ(L)` medido en `δ` plausible (`0.25–0.40`);
4. o la variante agrupada rompe paridad (cambia ids con `deterministic_strict=1` o `max_abs_err>1e-4`).
**H-X3 APOYADA (pasa a réplica con n≥5 semillas) si:** P1, P2 y P3 se cumplen simultáneamente. **BLOQUEADO** hoy: no hay pesos `.relic`/`.gguf` ni binario servidor en este host (`models/` solo metadatos; CPU local i7-6500U 2C/4T, no objetivo).

## 5. Experimento de 30 minutos E-D3 (escritorio + replay; pase a vivo aparte)

**Regla:** 30 min de reloj aquí; sin pesos → cero mediciones de modelo. **Pre-registro:** los umbrales de arriba quedan fijados antes de correr.

**Entradas (solo lectura):** `RELIC-project/benchmarks/results/dram_bw_and_manifest_baseline.json` (arquitectura 28/1536/12/2/128, 868,257,792 B activos, BW 13.762 GB/s i7-6500U), `wave3_speedup_and_roofline_audit.json` (B1 15.562 / SAM 13.767 / draft 10.164 tok/s i7-6600U), `docs/cycle-0/d2_taskset_v1.jsonl`; código `model_attn_gqa.c`, `model_prefill_attn.c`, `model_prefill_batch.c`, `model_attn.c`, `model_buffers_os.c`; `scripts/ember_rho_context_model.py`.

**Guion:**
- **0–3 min:** `python cycle-0/scripts/ember_rho_context_model.py > cycle-0/results/Track D-e-d3.txt` (ya ejecutado; guarda la tabla).
- **3–10 min:** verificar contra código los 4 hechos que sostienen el modelo: (a) `attn_prefill_heads_worker` itera `b→h→ti` y lee K/V por cabeza; (b) `relic_attn_decode_gqa_worker` itera `kv_h→ti` y sirve `kv_mul` cabezas; (c) KV int8 + 1 escala float por (capa,pos); (d) `verify_batch_logits` enruta a `prefill_batch_impl` y `can_batch` exige `start_pos+num_tokens≤max_pos`. Anotar discrepancias (si alguna cae, H-X3 se debilita).
- **10–18 min:** medir en `d2_taskset_v1.jsonl` el rango de longitudes (55–192 chars; mediana 144; ≈16–55 tokens) y comprobar si algún ítem entra en la zona donde `q(L,4)≥0.05` (L≳120): **ninguno** → v1 no discrimina; anotar el estrato largo propuesto para v2.
- **18–26 min:** con `α∈{0.15,0.30,0.50}` y `δ∈{0.25,0.33,0.40}`, escribir la ventana de `r` que se pierde al pasar `L=128→2048` (`Δr*=r*(2048)−r*(128)`) y la que recuperaría el layout agrupado; marcar qué celdas cruzan el umbral de 0.05.
- **26–30 min:** acta de 10 líneas + veredicto de escritorio: `¿Δr*≥0.05 para α≥0.30 y L≥2048?` y `¿el arreglo agrupado es ≥5× menos tráfico KV?`; si sí → listo para pase a vivo; si no → cerrar.

**Métricas:** `bytes_KV_decode(L)`, `bytes_KV_verify(L,B)`, `q(L,B)`, `ρ_k(L;α)`, `r*_k(δ,ρ)`, `Δr*`, `L` de cruce, longitud de prompts v1.

**Pase a vivo (1–2 h, host con pesos; p. ej. i5-9400F o i7-6600U):** mismo modelo/cuantización/versión/hilos; prompts largos sintéticos con `L∈{128, 512, 1024, 2048}` y `B=1` vs `B=4` (k=3); medir `c_gen(L)` (decode tok/s) y `c_ver(k,L)` (ms por pasada de verificación), 5 repeticiones, mediana/p95; calcular `ρ_3(L)`, `r` por `L` (aceptación del draft); probar variante agrupada de atención batch **fuera de RELIC** (o en fork del implementador; Track D no modifica RELIC); calidad = mismos ids en greedy/`deterministic_strict=1` + `max_abs_err` de logits. Coste: ~1–2 h. Reportar siempre los 8 campos: modelo, cuantización, hardware, versión, longitud, batch, hilos, calidad.

**Amenazas a la validez:**
- `α` es parámetro (no medido); los bytes de KV pueden salir de L3/L2 y no de DRAM. El experimento mide tiempo, no supone α.
- La atención no es el único término dependiente de `L`: `attn_scores_buf` se aloca por request si `max_seq>2048` (`model_prefill_batch.c:152-157`) y la pila `stack_scores[2048]` desborda a heap por tarea si `B·seq_len>2048`; medir con `L≤2048` y `L>2048` por separado.
- El decode de un solo token también tiene coste de atención ∝L (agrupado, ~30 MB a L=2048, ~3.5% de los pesos); el modelo lo trata como parte de `c_gen(L)` y solo modela el **exceso** del batch respecto a `B` decodes agrupados.
- `relic_model_verify_batch_logits` también make `lm_head` batch (`relic_parallel_matvec_batch`, `model_prefill_batch.c:196-204`), que ya es D1 de pesos (H-X1); no confundir ambos términos.
- GQA `num_kv_heads=2` de Qwen2.5-Coder-1.5B: con arquitecturas MHA (`kv_heads=heads`) la asimetría desaparece (kv_mul=1) y H-X3 solo aplicaría por longitud; con más KV heads, se amplifica. No generalizar a MHA sin medir.

## 6. Conexiones con A/B/C/D

- **A (Track A):** su roofline/matriz modela pesos y capas `N×N` Q4 e **ignora KV-cache y atención** (nota 2.1 "se ignoran ... KV"); su H-CACHE/LUT habla de working set de pesos. H-X3 añade el otro working set que crece con `L` (KV int8, 14.2 KiB/token) y muestra que su layout/atención importa para D2. Literatura: el coste de verificación crece con contexto (Leviathan 2211.17192 asume `c` constante por token); aquí la no-constancia viene del kernel.
- **B (Track B):** su `C = n_gen·c_gen + n_ver·c_ver` trata `c_ver` como constante de la política; H-X3 muestra que `c_ver = c_ver(k, L)` y que el presupuesto adaptativo S2 debe condicionar en `L` (y en `kv` heads del modelo). Su S1 con `mean NLL` no captura este término.
- **C (Track C):** S1/S8/S9 y veto D2 exigen costes reales, no simulados, por régimen y con paridad; el diseño experimental de E-D3 nace de sus condiciones (mismos 8 campos, calidad definida, dev/test separado, `p95`, sin tuning sobre test). Su advertencia "no conflactar prefill/decode" se extiende: **tampoco conflactar batch-verify con decode-1** (mismo modelo, distinto layout de atención).
- **D previo / H-X1, H-X2:** D1-B propone row-split/tiling de pesos Q4_4x4; H-X3 añade el tiling de KV en la atención batch (misma filosofía de reutilización de datos en caché, otra estructura). D2-C/verifier-first: a `L` largo el precio de **cada** candidato extra sube (Best-of-K, retry, spec) mientras el verificador determinista (parseo/sandbox) no crece con `L` → la política verifier-first de H-X2 gana relativamente más a contexto largo; el presupuesto de D2 debe decrecer `k_max` con `L`.
- **Rutas exactas `[LEÍDO]`:** `src/model/attn/model_attn_gqa.c:22-114` (decode agrupado), `src/model/prefill/model_prefill_attn.c:47-109` (batch head-outer), `src/model/prefill/model_prefill_batch.c:43-56,152-157,196-204`, `src/model/attn/model_attn.c:128-143`, `src/model/buffers/model_buffers_os.c:99-105`, `src/model/forward/model_forward.c:101-111`, `src/model/speculative/model_speculative.c:98`.

## 7. Estado

**H-X3: NO VERIFICADA** (mecanismo `[LEÍDO]` + cuantificación `[MODELO]`; sin medición). Experimento de 30 min E-D3 definido y ejecutado en su parte de escritorio (`results/Track D-e-d3.txt`); pase a vivo **BLOQUEADO** en este host (sin pesos ni binario servidor). Entregable siguiente relacionado: propuesta de telemetría/presupuesto `agent-d-Track D-budget-telemetry-proposal.md` (incluye `c_ver_ms`, `c_gen_ms`, `rho_k` y `L` como campos para calibrar H-X3 con datos reales).
