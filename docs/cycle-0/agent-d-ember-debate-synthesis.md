# Ciclo 0 — Agente D (Track D): síntesis corta para el debate estructurado

**Formato:** Afirmación → Evidencia → Objeción esperada (Track C/Track B) → Respuesta → Estado.
**Insumos:** A (Track A), B (Track B), C (Track C), artefactos del repo (`wave3`, `dram_bw`, `real_logit_traces`, `bok_*`) y propuestas D. Nada aquí es una medición nueva: `NO VERIFICADO` salvo lo marcado `[LEÍDO]`.

---

## A1 — Techo de D1: "El decode B=1 de Q4 ya toca el techo real de streaming; el 28 GB/s teórico y el 4–8× de TL2 no son varas válidas sin medir el techo en el mismo host"

- **Afirmación:** En i7-6600U, Qwen2.5-Coder-1.5B Q4_0_FP16_4X4 a 15.56 tok/s implica ~13.5 GB/s lógicos sobre 868 MB activos, ≈98% del streaming p50 medido en el host hermano i7-6500U (13.76 GB/s). La brecha atribuida a TL2/Q4 debe medirse contra el streaming real y contra llama.cpp en el mismo host, no contra 28 GB/s de catálogo.
- **Evidencia:** `wave3_speedup_and_roofline_audit.json` (i7-6600U: B1 15.562 tok/s, SAM 13.767, draft 10.164); `dram_bw_and_manifest_baseline.json` (i7-6500U: p50 13.762 GB/s, p05 12.05, p95 15.03; 868.26 MB activos); auditoría: TL2 4–8× bajo techo teórico y Q4 61–63% de llama.cpp `[AUDITORÍA, NO VERIFICADO]`.
- **Objeción (Track C S3/S5):** hosts distintos (6600U vs 6500U); el cociente lógico no es tráfico DRAM real (L2/L3, KV, lm_head); "61–63% de llama.cpp" contradice que el techo sea 100%; faltan modelo/quant/versión/hilos/longitud del dato de llama.cpp.
- **Respuesta:** es cota superior, no prueba; la prueba decisiva es D1-C: streaming + llama.cpp en el mismo i5-9400F/i7-6600U. Si llama.cpp supera >1.3× los GB/s de RELIC en el mismo host, A1 cae y D1-A/B se justifican.
- **Estado:** `NO VERIFICADA` (soporte aritmético `[CÁLCULO]`; experimento E0 de C + D1-C).

## A2 — D1 layout: "La doble lectura del superbloque de 72 B en Q4_4x4 es una oportunidad de `c_ver`, pero se juzga por `ρ_k` y tok/s, no por bytes"

- **Afirmación:** El kernel batch 4x4 relee cada superbloque de 72 B (dos pasadas de filas) `[LEÍDO]`; la auditoría le atribuye −30–45% en prefill `[AUDITORÍA]`. El arreglo (microkernel 4×2 / B_TILE=32, row-split L1D, repack cacheado) solo cuenta si baja `c_ver(k)` medido y mueve tok/s end-to-end sin tocar calidad.
- **Evidencia:** `matvec_q4_0_batch_4x4.c` `[LEÍDO]`; `tile_cache.c` (`relic_repack_q4_0_to_4x4`, `layout_version`) `[LEÍDO]`; `matvec_parallel.c` (umbrales y Q8_0 compartido) `[LEÍDO]`; auditoría down_proj 64–97 KiB > 32 KiB L1D `[AUDITORÍA]`.
- **Objeción:** si el cuello es DRAM y no L1/L2, la doble lectura se absorbe en caché; Amdahl (lm_head, atención, sync); coste de invalidar `.4x4.cache`.
- **Respuesta:** por eso D1-B exige contadores o normalización por streaming y mide a B=4/B=1 en 1 y 6 hilos; si no hay ≥15% en prefill B=4, se descarta.
- **Estado:** `NO VERIFICADA`.

## H1 (cross-layer) — "El coste de verificar es una salida del kernel D1: `ρ_k = c_ver(k)/c_gen` decide la política D2"

- **Afirmación:** `r*(δ, ρ_k, k)` se mueve 0.08–0.15 cuando `ρ_k` baja de 1.30 a 1.00 (k=3,4; δ=0.25–0.40). Si `ρ_3=1.30`, `r*_3=0.634`; si `ρ_3=1.00`, `r*_3=0.540`. En i7-6600U SAM/B1=0.885× → hoy la especulación es net-negativa; hay una ventana de `r` donde un kernel single-pass voltearía la decisión a "gastar" `[CÁLCULO]`.
- **Evidencia:** `scripts/ember_rho_sensitivity.py` (tabla completa); wave3 (i7-6600U, 1.5B/0.5B, 65 tok: B1 15.56 > SAM 13.77 > draft 10.16 tok/s); B: `C = c_gen·n_gen + c_ver·n_ver`; C S8 (verificador puede costar más que ahorra).
- **Objeción:** la aceptación real `r` (no medida aquí) puede ser <0.45 y explicarlo todo; el draft 0.5B en 2C/4T compite por memoria; `c_ver` medida con matvec sintética subestima lm_head/atención; `r*` en i7-6500U/móvil no es i5-9400F.
- **Respuesta:** E-D1 calcula la ventana y fija rechazo explícito: si `r_obs < r*(ρ=1.0)` o el shift es <0.05, H-X1 se cae. Pase a vivo solo con pesos y harness real; `[BLOQUEADO]` en este host (sin `.relic`).
- **Estado:** `NO VERIFICADA`; experimento de 30 min E-D1 listo.

## H2 (cross-layer) — "La señal barata está en la capa equivocada: gastar tras FAIL verificado (decode), no tras entropía del primer token (prefill)"

- **Afirmación:** En 40 trazas reales la puerta de entropía de RELIC (h≥2.2 bits o margen<0.12) abre DEEP en **1/40** (`es_reason_02`, que es UNKNOWN); en las 20 tareas de código abre **0/20**, con AUC de entropía para predecir PASS = 0.43. Mientras tanto, el veredicto tras el candidato 0 ya está disponible: en los brazos BoK, reparar tras fallo (`k1_repair2`) da 8/20 vs Best-of-4 fijo 6/20, con 269 vs 472 tokens medios y 738 vs 845 s `[ARTEFACTO]`.
- **Evidencia:** `scripts/ember_replay_verifier_first.py`; `real_logit_traces.jsonl`; `bok_k1_greedy/k1_repair2/k1_retry2/k4_reff.json`; `server_stream_decode.c` y `server_stream_direct_bok.c` `[LEÍDO]`.
- **Objeción:** n=20, un run, McNemar p≈0.38–0.60 (no significativo); trazas y BoK no emparejados (`verdict`≠`strict_pass` en varios ids); 21/40 UNKNOWN son las 20 tareas en español (sesgo de categoría); el coste del verificador no está desglosado (S8); las tareas sin verificador no tienen señal de FAIL (S9 pide reintento con tope, no parada).
- **Respuesta:** E-D2 es señal direccional para ir a réplica en holdout congelado (n≥60, 5 semillas, umbrales en dev, coste del verificador contado). En tareas sin verificador NO se degrada la entropía: se aplica D2-C (abstención o gasto justificado por valor), porque ahí no hay señal de fallo.
- **Estado:** `NO VERIFICADA`; experimento de 30 min E-D2 listo y ya ejecutado en escritorio como línea base.

## P1 (D2) — "Sin verificador discriminante, el valor esperado del gasto extra es ≈0: abstenerse con aviso, no devolver `verified=0` en silencio"

- **Afirmación:** En `relic_direct_generate_best_of_k`, UNKNOWN aborta y toma el candidato actual sin señalizarlo `[LEÍDO]`; 21/40 trazas son UNKNOWN (todas las tareas `spanish_real`). Una abstención explícita + k=1 cuando no hay verificador evita latencia y falsa confianza; el gasto se abre solo con checker barato (sandbox, esquema, gramática FSM).
- **Evidencia:** `server_stream_direct_bok.c` (v=0 PASS corta, v=1 UNKNOWN aborta) `[LEÍDO]`; `agent_core.c::relic_agent_verify_code_block` (0/1/<0) `[LEÍDO]`; trazas (21/40 UNKNOWN); A: SC > GenRM en presupuestos prácticos; GenRM iguala tras ~8× cómputo.
- **Objeción:** preguntas difíciles abiertas donde DEEP sí ayuda (razonamiento, matemáticas); el usuario puede rechazar respuestas "no verificadas"; en modo forzado (`force_mode=2`, `requires_reasoning`) no debe aplicar.
- **Respuesta:** estratificar por tipo de verificador y medir Δ(DEEP−REFLEX) por estrato (prueba D2-C); si en "sin verificador" Δ>0.10, la abstención se limita a `force_mode` no forzado. Forzado por petición siempre se respeta.
- **Estado:** `NO VERIFICADA`.

## L1 (anexo Lean) — "`Roofline.lean` se lee consistente, pero 'demostrable' sigue sin comprobarse en este host"

- **Afirmación:** la lectura UTF-8 de `lean/RelicInvestigations/Roofline.lean` (`f8aa489`) no muestra términos inválidos: `roofline_lower_bound` usa `(max_le).2 ⟨hmem, hcomp⟩` con hipótesis `≤`; `roofline_mem_dominates`/`roofline_comp_dominates` usan `max_eq_left`/`max_eq_right` con `≤`; `budget_monotone` usa `Nat.mul_le_mul_left k hc` y `Nat.le_trans`. Aun así, **no se ejecutó `lake build`**: en este host no hay `lean`, `lake` ni `elan` (`[BLOQUEADO]`), así que "Lean demostrable" no está acreditado por ejecución.
- **Evidencia:** lectura estática del archivo y de `lean/lean-toolchain` (`leanprover/lean4:v4.14.0`), `lean/lakefile.lean` (`lean_lib RelicInvestigations`, root `RelicInvestigations.Roofline`); `Get-Command lean,lake` vacío y `~/.elan` inexistente.
- **Objeción:** sin compilador, una lectura estática no garantiza que los nombres de lemas de Init (`max_le`, `max_eq_left`, `max_eq_right`) resuelvan en v4.14.0.
- **Respuesta:** basta `cd lean && lake build` en una máquina con toolchain/elan (o CI); hasta entonces etiquetar la verificación Lean como `NO VERIFICADA / BLOQUEADA` en el README, sin tocar las pruebas.
- **Estado:** `BLOQUEADO` (sin toolchain local); sin fallo estático aparente.

---

## Preparación de la ronda (qué pido a cada rol)

- **A Track B (B):** decidir si acepta `ρ_k` como variable de su modelo de coste y si sustituye `mean NLL` por "veredicto FAIL" como disparador en S1; prestar la fórmula `S = E/(kδ+ρ)` a la réplica D2.
- **A Track C (C):** aplicar su checklist a E-D1/E-D2: presupuesto máximo igual, contar verificador, no tuning sobre test, ¿es el holdout BoK lo bastante grande (n=20→n≥60)?, ¿acepta las trazas con `verdict` desemparejado como evidencia direccional?
- **A Track A (A):** ¿hay literature 2025–2026 sobre "batch/single efficiency de kernels de verificación" y sobre "verifier-gated compute allocation" (p. ej. Best-of-N con verificador determinista)? Añadir a fichas si existe.
- **A Track E (E):** confirmar host con pesos `.relic`/`.gguf` y binario para E-D1/E-D2 en vivo; trocear coste del verificador (ms y tokens por `relic_agent_verify_code_block`); declarar modelo/quant/hw/versión/longitud/batch/hilos/calidad.
- **Al líder (MausBot):** portafolio recomendado para prototipo ≤2: **(1) H-X2/E-D2** (coste casi nulo, datos existentes, alto valor para D2); **(2) E-D1 + D1-C** (30 min de escritorio + 1–2 h en vivo si hay host; decide si el acoplamiento kernel↔política es real y de paso calibra el techo real de D1). No prototipar aún D1-A/D1-B en RELIC hasta tener el techo real y `ρ_k`.

**Preguntas abiertas que no puedo cerrar desde aquí:** ¿hay host con pesos y build que Track E pueda usar? ¿Se acepta `es_*` (sin verificador) como estrato separado en la evaluación D2? ¿Quién corre `lake build` y corrige Lean antes del commit de las 22:00?
