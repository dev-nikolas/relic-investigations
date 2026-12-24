# Agente D (Track D) — 6 propuestas para D1 y D2

**Estado:** hipótesis de trabajo, no implementadas ni medidas. Lectura read-only de RELIC en `3f3440e`.
**Etiquetas:** `[LEÍDO]` = verificado en código de este commit; `[AUDITORÍA]`/`[README]` = dato del informe o README del repo, **NO VERIFICADO** por mí en hardware; `[BLOQUEADO]` = no comprobable con lo disponible.

## Matriz común para todas las pruebas

| Parámetro | Valor |
|---|---|
| Modelo | Qwen2.5-Coder-1.5B-Instruct `.relic` (código) / Qwen2.5-1.5B-Instruct `.relic` (texto); draft Qwen2.5-Coder-0.5B-Instruct solo en D2-B |
| Cuantización | Pesos Q4_0_FP16_4X4 (dtype 6, 4.5 bpw) o TL2 (dtype 7, 1.67 bpw); activaciones Q8_0 donde aplique |
| Hardware A | i5-9400F 6C/6T, 32 KiB L1D, AVX2/FMA/F16C; Win11, MSVC `/O2 /arch:AVX2` |
| Hardware B | i7-6600U 2C/4T, 32 KiB L1D `[BLOQUEADO: confirmar AVX2/FMA/F16C por CPUID antes de medir]` |
| ARMv8-A NEON | fuera de estas pruebas mientras no haya máquina; no asumir dotprod/fp16 |
| Versión | RELIC `3f3440e` (A/B contra sí misma; referencia externa solo si llama.cpp está instalada — `[BLOQUEADO]`) |
| Longitud | prefill 512 tokens; decode 128 tokens |
| Batch | B=1 y B=4 |
| Hilos | 1 y 6 en A; 1 y 2 en B |
| Calidad | pass@1 en `benchmarks/frozen_v2_qwen2.5_1.5b.json` / HumanEval 164; diff máx. de logits vs referencia FP32 (solo si se cambia de layout/kernel, esperado 0) |

Ningún número de tok/s o GB/s de abajo es propio: todos son afirmaciones de `README.md`, `benchmarks/*.json` o de la auditoría extraída a `relic_audit.txt` → **NO VERIFICADOS**. Toda comparación de rendimiento debe registrar modelo, cuantización, hardware, versión, longitud, batch, hilos y calidad.

---

## D1 — ¿Qué limita de verdad a TL2/Q4 en CPU: ancho de banda o acumulación/acceso a caché?

Punto de partida documentado: el kernel TL2 AVX2 arma índices/signos con `_mm_setr_epi8/_epi16` y ramas por grupo y trabaja con XMM de 128 bits `[LEÍDO: matvec_tl2_avx2.c]`; el kernel Q4 batch 4x4 relee cada superbloque de 72 B dos veces (pasada filas 0–1 y pasada filas 2–3) para no derramar registros `[LEÍDO: matvec_q4_0_batch_4x4.c]`; la auditoría lo cuantifica en 4–8× bajo el techo teórico de DRAM para TL2 y −30% a −45% en prefill por la doble lectura `[AUDITORÍA, NO VERIFICADO]`.

### D1-A (conservadora) — TL2: microkernel limpio sin cambiar el formato

- **Reutiliza:** `src/ops/ternary/matvec_tl2_avx2.c` (`tl2_unpack8_aligned`, LUT partido lo/hi, `tl2_effective_tile_groups`), ruta dtype 7 de `src/ops/dispatch/matvec_dispatch.c`.
- **Mecanismo causal:** sacar la construcción de máscaras (`_mm_setr_epi8/_epi16`) y las ramas por grupo fuera del bucle interno (tabla estática precalculada) y procesar dos grupos por registro con `_mm256_shuffle_epi8` (256 bits reales en vez de 128). Hipótesis: si TL2 rinde 4–8× bajo el techo y pierde contra Q4_0 pese a mover ~2.7× menos bytes, lo que limita es la decodificación/emisión de instrucciones por byte, no el ancho de banda.
- **Costes:** un archivo de kernel más una tabla constante de pocos KiB; sin cambio de formato, sin tocar `.cache` en disco. Riesgo bajo y reversible.
- **Límites:** no toca Q4; el techo real de streaming de la máquina acota la ganancia; en ARMv8-A/NEON (sin dotprod asumido) el mecanismo sería otro.
- **Contraejemplo:** el kernel limpio sube IPC y baja ciclos pero tok/s y GB/s de DRAM no se mueven → el limitante era memoria, no issue.
- **Prueba mínima:** capa FFN 11008×2048 de 1.5B en TL2 y Q4_0_FP16_4X4, A/B actual vs limpio, B=1 y B=4, 1 hilo y 6, 10 warm-up + 50 repeticiones; medir ms, GB/s contando bytes del formato y tok/s end-to-end (prefill 512 + decode 128) en i5-9400F. **Éxito:** +≥20% tok/s con bytes idénticos. **Evidencia de que está mal:** mismo tok/s (±3%) con GB/s estancado en el techo de streaming medido, o ganancia que desaparece a 6 hilos (cuello compartido, no del kernel).

### D1-B (combinación de dominios) — Q4_4x4 de una sola pasada: microkernel K-tiled + filas por hilo que quepan en L1D + repack cacheado

- **Reutiliza:** `matvec_q4_0_batch_4x4.c`, `src/model/buffers/tile_cache.c` (`relic_repack_q4_0_to_4x4`, `relic_tile_cache_key` con `layout_version` para invalidar), `src/ops/dispatch/matvec_parallel.c` (umbrales rows≥512 y rows*cols≥262144; Q8_0 compartido), prefetch de `matvec_q4_0_avx2.c`.
- **Mecanismo causal (combina 4 técnicas):** (a) microkernel 4×2 o `B_TILE=32` (~6.9 KiB según auditoría) para que los 8 acumuladores no obliguen a dos pasadas del superbloque de 72 B; (b) troceado de filas por hilo alineado a 32 KiB de L1D (down_proj de FFN mide 64–97 KiB según auditoría, no cabe); (c) distancia de prefetch elegida según huella (L2 vs DRAM), tomada de barridos secuenciales de memoria; (d) repack 4x4 existente con bump de `layout_version`. Esperado: menos tráfico L1↔L2 y menos presión de puertos/registros; el efecto debe ser grande con B∈[2,6] (prefill y verificación especulativa).
- **Costes:** repack nuevo (tiempo de arranque, invalidación de `.4x4.cache` en disco) y más complejidad de kernel; los bytes leídos de DRAM no bajan (o bajan apenas).
- **Límites:** B=1 decode no gana (kernel single-token); solo AVX2 (ARM/NEON necesitaría otra versión); el techo real de DRAM decide la ganancia final.
- **Contraejemplo:** si el kernel tiled sube tok/s ~30% en prefill pero los GB/s de DRAM no cambian y bajan los fallos de L1D → la mejora vino de la caché; "bandwidth de DRAM" no era el limitante a ese nivel.
- **Prueba mínima:** Qwen2.5-Coder-1.5B Q4_0_FP16_4X4, i5-9400F, prefill 512 con B=4 y B=1, 1 y 6 hilos, A/B layout actual vs tiled+row-split; medir ms, tok/s, GB/s DRAM (contadores del sistema — `[BLOQUEADO]` si el entorno no los expone; alternativa: normalizar por el techo de streaming medido en D1-C) y pass@1 en `frozen_v2` (mismos pesos: diff de logits esperado 0). **Éxito:** ≥15% en prefill B=4 1T sin perder calidad. **Evidencia de que está mal:** mejora <5% con B=4, o regresión a 6 hilos por partición/falsa compartición.

### D1-C (cuestiona la suposición central) — ¿La brecha "4–8× bajo el techo" es del kernel o de la referencia? Medir el techo real primero

- **Suposición que cuestiona:** que los 28 GB/s teóricos de DDR4-2666 son el techo alcanzable y que la brecha de TL2/Q4 mide ineficiencia del kernel. Alternativa: el techo relevante es el streaming sostenido real (1T y 6T) y una implementación de referencia en la misma máquina; si el streaming real es ~1/2–1/3 del teórico, la brecha se encoge y la agenda "microkernel TL2" pierde prioridad frente a "elegir formato por bytes efectivos y calidad".
- **Reutiliza:** `benchmarks/baseline_2026_pre_upgrade.json` (`roofline_q4_11008x2048_1t`, `tl2_baseline_2048x2048_1t`), `benchmarks/frozen_v2_*`; ningún código del kernel.
- **Mecanismo (medición):** (1) barrido de lectura pura/reducción sobre buffer a 1T y 6T con huellas 16 MiB, 64 MiB y 1 GiB; (2) GB/s efectivo de RELIC Q4 y TL2 en las mismas huellas; (3) GB/s de llama.cpp con misma cuantización/CPU si está disponible `[BLOQUEADO]`. Techo real = (1); fracción alcanzada = (2)/(1).
- **Costes:** ~1 día de medición; cero cambios en código de RELIC (scripts nuevos si acaso).
- **Límites:** no mejora nada por sí sola; puede cancelar el trabajo de D1-A/B; hay que repetirla en i7-6600U y ARM.
- **Contraejemplo / evidencia de que está mal:** si llama.cpp en el mismo i5-9400F, mismo modelo Q4_0, mismo pp512 y mismos hilos supera >1.3× los GB/s de RELIC, el techo real está cerca del teórico y la brecha sí es del kernel → D1-A/B se justifican y D1-C queda refutada para Q4. Para TL2 no hay referencia externa comparable → esa mitad queda `[BLOQUEADO]` hasta existir un kernel de referencia.
- **Prueba mínima:** tabla 3 huellas × (streaming, RELIC Q4, RELIC TL2, llama.cpp) × 2 hilos (1, 6), 20 repeticiones, mediana e IQR; **éxito:** el GB/s real correlaciona con tok/s (Spearman) mejor que el nº de operaciones. **Evidencia de que está mal:** la del contraejemplo.

---

## D2 — ¿Cuándo gastar cómputo extra en el razonamiento de un modelo local sin dañar latencia ni precisión?

Punto de partida documentado: `relic_governor_select_reasoning_mode` decide DEEP/REFLEX solo con logits del primer token (h ≥ 2.2 bits o margen top2 < 0.12; gate ABC-DISCO opcional con escalares calibrados) `[LEÍDO]`; `relic_direct_generate_best_of_k` (k≤4, candidato 0 greedy, resto temperatura 0.35+0.15(k−1)): veredicto 0=PASS corta y gana, 1=UNKNOWN aborta y toma el actual sin marcarlo, otro falla y sigue; si nada verifica y tried>1 elige por `relic_governor_select_effective_resistance` `[LEÍDO]` (auditoría: solve float `L+1e-6I` con cancelación catastrófica `[AUDITORÍA]`); `relic_speculative_dynamic_k` gatea k por entropía (0.5 / 1.5 bits) `[LEÍDO]`; ruta estocástica con defectos documentados (acepta con p=0 si u=0, fallback top-k=40 no es full-vocab, malloc de ~2.4 MiB por paso a V=152k) `[AUDITORÍA]`; probe de early-exit apagado por defecto y suprimido en JSON/razonamiento/strict `[LEÍDO]`.

### D2-A (conservadora) — Veredicto explícito + presupuesto: UNKNOWN no es "aceptar", es "no gastar"

- **Reutiliza:** `server_stream_direct_bok.c` (`relic_direct_generate_best_of_k`, `RelicCandidateVerifyFn`), `agent_core.c::relic_agent_verify_code_block` (0 / 1 / negativo), `relic_governor_select_reasoning_mode` (h, margen), telemetría (`out_verified`, `out_candidates_tried`, `out_first_ttft_ms`, `out_total_decode_tokens`, `out_prefill_reused`).
- **Mecanismo causal:** tabla de decisión por `(vrc, h, margin, tried, k)`: (a) verificador ausente o `UNKNOWN` → k efectivo = 1, sin reintentos, y se marca `abstain/confidence=low` en la respuesta (hoy se devuelve igual con `verified=0` sin señalizarlo); (b) `FAIL` → seguir solo si h/margen son ambiguos y tried<k; (c) `PASS` → cortar. Si nadie verifica, no usar el solve de resistencia efectiva (o arreglarlo primero).
- **Costes:** casi nulo en runtime; un campo de telemetría; cambia el comportamiento en UNKNOWN → revisar `tests/unit/cognitive/test_cram_step1_coupling.c::test_best_of_k_short_circuit_and_radix_reuse`.
- **Límites:** solo tareas con verificador de código; sin verificador no mejora precisión, solo evita gasto; k≤4 sigue siendo el techo.
- **Contraejemplo:** si en el holdout los UNKNOWN son <5% o el PASS ocurre casi siempre en el candidato 0, la política no ahorra tokens y solo añade un flag.
- **Prueba mínima:** replay offline sobre holdout de `benchmarks/frozen_v2_qwen2.5_1.5b.json` + HumanEval propio, con `verify_fn` instrumentado que registre `(vrc, h, margin, intento)`; Qwen2.5-Coder-1.5B Q4_0_FP16_4X4, i5-9400F, prefill 512/decode 128, 1 y 6 hilos, B=1. **Metas pre-registradas:** pass@k no inferior a k=4 fijo en más de 1 caso; tokens de decode y p50 de TTFT bajan ≥25% en casos UNKNOWN. Calidad = veredicto PASS del sandbox. **Evidencia de que está mal:** pierde ≥2 casos PASS frente a k=4 (los UNKNOWN precedían a muestras mejores) o el ahorro de tokens/p50 es <10%.

### D2-B (combinación de dominios) — La tasa de rechazo del draft como sonda gratis de incertidumbre

- **Reutiliza:** `model_speculative.c::relic_speculative_dynamic_k`, verificación batcheada de `relic_speculative_step_greedy` (target+draft ≤2.0 GiB), `server_stream_direct_bok.c` (candidatos extra solo si se decide escalar), `relic_governor_select_reasoning_mode` como arranque en frío. `model_speculative_stochastic.c` **no** se usa como sonda hasta corregir los defectos de auditoría (RP-4).
- **Mecanismo causal (control adaptativo + especulación + Best-of-K):** la pasada de verificación del target ya dice qué tokens del draft acepta y cuáles rechaza; la fracción de rechazo r en la ventana y el margen del primer token aceptado miden directamente la dificultad de la continuación para el modelo, a coste cero (el cálculo ya se hizo). Política: r bajo → seguir REFLEX con k=1; r alto → subir k del draft o escalar a DEEP/Best-of-K para el siguiente tramo. La entropía del primer token solo decide el arranque.
- **Costes:** modelo draft extra (p. ej. Qwen2.5-Coder-0.5B junto a 1.5B, dentro de ≤2.0 GiB), su prefill y memoria; el gate es O(1) sobre contadores existentes.
- **Límites:** exige draft compatible y target ≥2× draft; en i7-6600U 2C/4T el draft puede saturar memoria y no ahorrar latencia; sin historia de rechazos (primer tramo) no hay señal; ruta estocástica bloqueada por bugs.
- **Contraejemplo:** tareas creativas o de formato abierto donde el draft rechaza mucho aunque el razonamiento extra no aporte nada: r alto correlaciona con "draft malo", no con "target necesita pensar", y el gate gasta de más.
- **Prueba mínima:** target Qwen2.5-Coder-1.5B Q4_0_FP16_4X4 + draft Qwen2.5-Coder-0.5B Q4_0; i5-9400F 1T/6T (y i7-6600U si confirma AVX2 `[BLOQUEADO]`); casos `frozen_v2`, prefill 512, decode 128, B=1. Medir AUC de r para predecir Δcalidad (DEEP−REFLEX) con validación cruzada por caso; y coste total (tokens + ms) vs "siempre DEEP" y "entropía sola". **Éxito:** AUC ≥ 0.75 y −≥20% tokens frente a "siempre DEEP" con pass@1 no inferior en más de 1 caso. **Evidencia de que está mal:** AUC ≤ 0.55; o el coste del draft supera el ahorro de p50 en i5-9400F; o el gate elige DEEP en >60% de los casos.

### D2-C (cuestiona la suposición central) — Gastar solo donde el verificador puede distinguir: manda el valor de la información, no la dificultad

- **Suposición que cuestiona:** que "más difícil ⇒ más cómputo" y que la señal barata (entropía/margen del primer token) debe predecir cuándo el razonamiento extra ayuda. Alternativa: la ganancia esperada de gastar es P(el verificador discrimine) × ganancia si acierta − coste. Si el verificador no puede dar veredicto (UNKNOWN / syntax-only / sin sandbox) o la tarea es abierta, no hay señal para seleccionar entre muestras y el gasto extra solo añade latencia; luego la política correcta es gasto 0 con abstención explícita, y abrir el grifo solo cuando existe checker barato (sandbox, esquema JSON, FSM de gramática, test unitario) o auto-consistencia exacta bajo muestreo acordado.
- **Reutiliza:** `RELIC_VERDICT_UNKNOWN` y `relic_agent_verify_code_block`, modos `RELIC_VERIFY_MODE_DISABLED/SYNTAX_ONLY/SANDBOX_EXEC`, `RelicGrammarFsm`, `relic_governor_select_reasoning_mode` como fallback de contexto, hook de verificación de BoK.
- **Mecanismo causal:** (1) el verificador es lo único que convierte cómputo extra en precisión seleccionable; sin él el valor esperado del gasto extra es ~0 y el coste es lineal; (2) se usa la "decisividad del verificador" (tasa PASS/FAIL frente a UNKNOWN en la sesión) como señal del gate en lugar de la entropía.
- **Costes:** instrumentación de telemetría y un flag de abstención en la respuesta; riesgo de devolver "no verificado" en preguntas difíciles donde el usuario esperaba esfuerzo.
- **Límites:** no cubre razonamiento abierto/matemáticas sin checker ejecutable; presupone que el usuario acepta la abstención; en `deterministic_strict`/CRAM la señal puede estar suprimida.
- **Contraejemplo:** preguntas de razonamiento (matemáticas, depuración conceptual) sin test ejecutable donde DEEP sube pass@1 claramente frente a REFLEX; la política se negaría a gastar justo donde más importa.
- **Prueba mínima:** estratificar `benchmarks/frozen_v2_qwen2.5_1.5b.json` + 20 preguntas de razonamiento abierto por tipo de verificador (PASS/FAIL/UNKNOWN/ninguno); Qwen2.5-1.5B-Instruct Q4_0_FP16_4X4 (texto) y Qwen2.5-Coder-1.5B (código), i5-9400F, prefill 512/decode 128, 1 y 6 hilos; medir Δcalidad(REFLEX→DEEP) por estrato y tokens/consulta. **Éxito:** en estratos sin verificador Δ ≤ 1 caso con >30% tokens ahorrados; en estratos con sandbox Δ > 0. **Evidencia de que está mal:** Δ(DEEP−REFLEX) > 0.10 en el estrato "sin verificador" y el usuario acepta el coste, o la tasa de UNKNOWN es tan baja que el gate apenas cambia la política.

---

## Qué queda verificado y qué no

- **Verificado por lectura** en `3f3440e`: rutas, umbrales y símbolos citados de `matvec_tl2_avx2.c`, `matvec_q4_0_batch_4x4.c`, `matvec_parallel.c`, `tile_cache.c`, `governor_select.c`, `model_speculative*.c`, `server_stream_direct_bok.c`, `server_stream_decode*.c`, `model_forward_early_exit.c`, `model_lm_head_shortlist.c`, `agent_core.c::relic_agent_verify_code_block`.
- **NO VERIFICADO:** todas las cifras de rendimiento, brechas, tamaños de down_proj y defectos atribuidos a la auditoría/README.
- **BLOQUEADO:** experimentos en hardware real (no se ejecutaron); capacidades AVX2/FMA/F16C del i7-6600U; disponibilidad de llama.cpp; cualquier medición en ARMv8-A; contadores de rendimiento del sistema de pruebas.
