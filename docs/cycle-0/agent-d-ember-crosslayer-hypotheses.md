# Ciclo 0 — Agente D (Track D): revisión de A/B/C y 2 hipótesis cross-layer

**Rol:** Agente D — inventor / pensamiento lateral.
**Fecha:** 2026-12-23 (America/Bogota).
**Base revisada:** repo `dev-nikolas/relic-investigations` @ `f8aa489` (`docs/cycle-0/agent-a-Track A-literature.md`, `agent-b-Track B-formulation.md`, `agent-c-Track C-critical-review.md`, `board.md`). RELIC leído en solo lectura @ `3f3440e`.
**Estado:** hipótesis nuevas, **NO VERIFICADAS**. Cualquier número de artefactos del repo (wave3, dram_bw, trazas, BoK) es dato de terceros reproducido aquí como cálculo de escritorio, no medición propia. Etiquetas: `[LEÍDO]` código de RELIC; `[ARTEFACTO]` JSON/traza del repo, no re-medido; `[CÁLCULO]` aritmética sobre artefactos; `[BLOQUEADO]` sin medio para comprobarlo.

---

## 1. Revisión relámpago de A/B/C (qué aporta cada uno y qué hueco deja)

| Agente | Aporte principal | Hueco que explotamos |
|---|---|---|
| **A (Track A)** | RegLUT: el cuello es *dónde se acumulan* las sumas parciales (spills fuera de L1), no "LUT vs multiply"; T-MAC/BitNet eliminan dequant; Intel 2-bit cerca de roofline; ISA decide. D2: el óptimo de test-time compute depende de la dificultad (Snell 2408.03314); SC es más eficiente que GenRM a presupuestos prácticos (Singhi 2504.01005); los modelos no racionan bien presupuesto global (Fan 2608.07968); spec decoding separa proponer/verificar (Leviathan 2211.17192). | A compara mecanismos dentro de D1 y dentro de D2 por separado; **no conecta** el coste de verificar (D2) con el régimen batch/caché del kernel (D1), ni la calibración de la señal de dificultad (D2) con la cuantización que produce los logits (D1). |
| **B (Track B)** | D1: roofline con `BW_eff(W)` (L1/L2/L3/DRAM), `B_total = B_w+B_x+B_y+B_lut`, S1 microbench de 3 peldaños, S2 ablación 2-kernels + techo memcpy, `K_block`; umbrales 0.70/0.40·BW_stream. D2: política `π(s) → {ACCEPT, GENERATE_MORE, VERIFY, ABSTAIN, STOP}`, coste `C = n_gen·c_gen + n_ver·c_ver + c_fixed`, S1 gate por NLL medio + verificador, S2 presupuesto adaptativo; no-inferioridad Δacc ≥ −1.0 pp y ≥10% tokens/p50; ablación obligatoria sin verificador. | Trata `c_gen` y `c_ver` como constantes de la política, no como **salidas del kernel**; su S1 usa `mean NLL` de la respuesta generada, pero RELIC hoy decide DEEP/REFLEX con **entropía del primer token** (`relic_governor_select_reasoning_mode`), que es otra capa y otra señal. No hay prueba de que la señal barata esté donde se cree. |
| **C (Track C)** | S1–S9: no conflactar formato/layout/fase; el espacio de causas incluye unpack/LUT/TLB/sync/Amdahl; baseline 61–63% no comparable sin condiciones; S8: la señal de parada puede costar más que lo ahorrado; S9: parar por erre res repetido puede cortar casos recuperables; controles: presupuesto medio e igual máximo, ≥5 semillas, contar coste del verificador, reportar p95, abstención, FP y cobertura; VETO-V1..V6 (microbench no representativo, tuning sobre test, etc.). | Exige justo lo que la literatura de A y la formulación de B no garantizan en hardware modesto: que el coste de verificar y la calibración de la señal **se midan en el mismo régimen** donde se decide. Sus objeciones son el criterio de rechazo de las dos hipótesis. |

**Hueco común:** A, B y C analizan D1 y D2 como capas separadas. En RELIC, D2 no es un planificador abstracto: corre sobre los logits y los kernels de D1. Las dos hipótesis siguientes ponen esa interfaz como objeto de estudio.

---

## 2. H-X1 — "El coste de verificar es una salida del kernel D1, no una constante de la política"

### Hipótesis
En las CPUs objetivo, la decisión óptima de gasto extra de D2 (cuántos candidatos permitir, si especular o no, cuándo reintentar) depende de la relación de costes `ρ_k = c_ver(k)/c_gen` y `δ = c_d/c_gen`, que fija el **régimen de memoria/caché de los kernels D1** (single-token vs batch, doble lectura del superbloque Q4_4x4 de 72 B, LUT TL2, encaje en L1D de 32 KiB). Por tanto:
1. el mismo modelo/cuantización con distinto kernel batch o layout cambia el veredicto "gastar o no gastar" aunque la señal de incertidumbre sea idéntica;
2. las mejoras D1 (p. ej. Q4_4x4 de una sola pasada, tiling, row-split) que reduzcan `ρ_k` o `δ` expanden el conjunto de casos donde la política adaptativa (spec, Best-of-K, reintento) paga;
3. evaluar una política D2 sin reportar `ρ_k` (y `δ`) sobrestima o subestima su efecto.

### Mecanismo causal y fórmula
Con la tasa de aceptación del draft `r`, `k` tokens especulados y una pasada de verificación del target:
- `E(r,k) = (1 − r^{k+1})/(1 − r)` tokens esperados por paso (`E(1,k)=k+1`). [Leviathan 2211.17192; estándar.]
- coste por paso: `k·c_d + c_ver(k)`; `S = E(r,k) / (k·δ + ρ_k)` respecto de `c_gen` por token.
- La especulación paga si `E(r,k) > k·δ + ρ_k`. El umbral de aceptación crítica `r*_k` sube con `ρ_k` y `δ`.

`ρ_k` depende de D1: si el kernel batch lee los pesos una vez y el cuello es DRAM, `ρ_k ≈ 1 + ε`; si el kernel batch re-lee superbloques (auditoría: Q4_4x4 lee cada superbloque de 72 B **dos veces**, −30–45% prefill `[AUDITORÍA, NO VERIFICADO]`), o si TL2 usa XMM de 128 bits con `_mm_setr_epi8/_epi16` y ramas por grupo `[LEÍDO: matvec_tl2_avx2.c]`, `ρ_k` se infla y `r*_k` sube. En decode puro (`B=1`) `ρ` no existe; en prefill/verify (`B=k+1`) manda el kernel batch. El mismo layout, por tanto, se comporta distinto según fase (coincide con Track C S1).

### Conexiones
- **A:** RegLUT (el límite está en acumulación/spills, no en LUT vs multiply) → `ρ_k` no es solo "bytes": es dónde se acumulan las sumas al crecer el batch; T-MAC/BitNet → formato más simple y regular reduce trabajo de unpack en la pasada de verificación.
- **B:** su coste `C = n_gen·c_gen + n_ver·c_ver` y su S1/S2 asumen `c_ver` dado; aquí `c_ver(k)` es variable de decisión del kernel.
- **C:** S8 ("verificar puede costar más que ahorra"), coste del verificador debe contarse en el presupuesto, y la prohibición de comparar throughputs de regímenes distintos (prefill vs decode, batch distinto).
- **D (propuestas previas):** D1-B (microkernel single-pass + row-split L1D) reduce `ρ_k`; D2-B (tasa de rechazo del draft como señal) necesita que el pipeline draft+verify sea net-positive para que la señal sea gratis; D2-A (UNKNOWN no gasta).

### Evidencia existente (artefactos, no re-medidos)
- `benchmarks/results/wave3_speedup_and_roofline_audit.json` `[ARTEFACTO]`, host i7-6600U 2C/4T, Qwen2.5-Coder-1.5B `.relic` Q4_0_FP16_4X4, 65 tokens: **B1 15.562 tok/s; SAM especulativo 13.767 tok/s; draft 0.5B B_tile_4 10.164 tok/s**. En ese host la especulación es **0.885× B1**, es decir, hoy es net-negativa.
- `dram_bw_and_manifest_baseline.json` `[ARTEFACTO]`: lectura de streaming en i7-6500U (host de desarrollo, 2C/4T, 32 GB): **13.762 GB/s p50** (p05 12.05, p95 15.03) con buffer de 512 MB; matriz activa Q4 de 1.5B = **868.26 MB**.
- `[CÁLCULO]` 15.562 tok/s × 0.86826 GB = **13.51 GB/s lógicos** = **98.2%** del streaming p50 medido en el otro host. Es cota superior (ignora KV/atención/lm_head), pero alinea con "decode B=1 ya toca el techo real de memoria", no con "61–63% de llama.cpp" ni con "4–8× bajo 28 GB/s".
- `[CÁLCULO]` umbral `r*_k` (ver `scripts/ember_rho_sensitivity.py`), con `δ=0.33`: `ρ=1.30` → `r*=0.634` (k=3), `0.670` (k=4); `ρ=1.00` → `r*=0.540` (k=3), `0.603` (k=4). Bajar `ρ` de 1.30 a 1.00 desplaza el umbral **0.09–0.15** según `k` y `δ`. Si `ρ` pasara a 2.0 (p. ej. por doble lectura/mala localidad), `r*` sube a 0.81–0.88: ninguna política plausible explica el beneficio.

### Predicción falsable (pre-registrada)
En el mismo host, mismo modelo/cuantización/versión: cambiar el régimen batch/layout (single-pass vs doble lectura; row-split L1D) altera `ρ_k` en **≥15%** para `k∈{3,4}` y desplaza `r*_k` en **≥0.08**. Además, el modelo de coste que usa `(ρ_k, δ, r)` predice tok/s de la configuración especulativa mejor que `r` sola (error |pred−obs| ≤5% frente a ≥10%). Con los valores de `r*` actuales, en i7-6600U (SAM/B1=0.885×) la configuración actual está por debajo del umbral: cualquier caso con `r` entre `r*(ρ=1.0)` y `r*(ρ=1.30)` es un caso que **hoy no gasta y debería gastar** tras la mejora D1.

### Qué probaría que está equivocada (y nos ahorraría trabajo)
- `ρ_k` cambia **<5%** entre configuraciones de kernel/layout, o
- incluso con `ρ_k = 1.0` (kernel ideal de una pasada) y `δ` razonable (0.25–0.40), `r*_k` sigue por encima de la tasa de aceptación observada en el modelo/host (p. ej. `r_obs ≤0.45` con `k=3`): entonces el muro es la aceptación del draft (D2 pura) y D1 no está acoplado;
- o la mejora de `c_ver` no se traslada a tok/s porque lm_head (131 MB de 868 MB, 15%), atención, sampling o sincronización dominan ≥50% del paso (Amdahl; auditoría: LM head enmascarado corre 1 hilo y CPUID+GETBV no cacheado ~20.000 ciclos/token `[AUDITORÍA, NO VERIFICADO]`).

### Límites y costes
- Requiere draft compatible (0.5B/1.5B) y modelo real cargado; en este host de desarrollo **no hay pesos `.relic`/`.gguf`** (`models/` solo tiene `metadata.json`/`settings.json`) → cualquier medición aquí es `[BLOQUEADO]`; los artefactos wave3/dram_bw vienen de otros hosts (i7-6600U / i7-6500U), distinto del objetivo i5-9400F y del i7-6600U de 2C/4T.
- `c_ver(k)` real incluye atención a `k+1` posiciones y lm_head para `k+1` filas; un microbench de matvec sola lo subestima.
- En ARMv8-A/NEON (sin dotprod/fp16 asumidos) `ρ` debe re-medirse.
- Coste de la prueba: 30 min de escritorio; 1–2 h si se corre end-to-end en hardware con pesos. **No** requiere cambiar RELIC.

### Estado
`NO VERIFICADA` (con soporte aritmético parcial `[CÁLCULO]` y artefactos de otro host). Diseño de experimento de 30 min en `agent-d-Track D-30min-experiments.md` (E-D1).

---

## 3. H-X2 — "La señal barata está en la capa equivocada: gastar tras fallo verificado (decode), no tras entropía del primer token (prefill)"

### Hipótesis
En tareas de código con verificador determinista, la entropía/margen del **primer token** —calculada en la capa prefill/first-logit— no discrimina si el candidato greedy pasará ni si un fallo es recuperable; el **veredicto FAIL del verificador tras el candidato 0** (capa decode, coste ya pagado) sí es una señal accionable y gratuita. Política propuesta: `PASS → parar`; `FAIL → gastar` (reintento/reparación/escalado con tope y presupuesto declarado); `UNKNOWN → no gastar y abstenerse explícitamente`. La entropía del primer token se degrada a pre-filtro opcional para invocar al verificador, no para decidir el gasto. Y al revés: **no** debe extenderse la política de "gastar solo tras FAIL" a tareas abiertas sin verificador (ahí el fallo no existe y el razonamiento extendido puede ser la única palanca).

### Mecanismo causal
- La entropía del primer token mide la ambigüedad del **primer** paso de un modelo pequeño, antes de ver la respuesta; en código el primer token suele ser casi determinista (medianas de las trazas: entropía 0.0072 bits, margen top2 9.18), mientras el fallo de corrección ocurre en el cuerpo de la respuesta (larga, con estructura y ejecución). Es un problema de **posición y de capa**: la capa prefill no contiene la información que la capa decode sí produce.
- El verificador determinista (`relic_agent_verify_code_block` → PASS/FAIL/UNKNOWN) se ejecuta tras el candidato 0 y su coste ya se paga para saber si parar; usar su fallo como disparador de gasto tiene coste marginal 0. (Coste del verificador en sí debe contarse, Track C S8.)
- En cambio, cuando el verificador es UNKNOWN (p. ej. tareas en español de las trazas: 20/20), no hay señal de fallo y gastar más candidatos no tiene criterio de selección → valor esperado ≈ 0 con coste lineal (coincide con D2-C).

### Conexiones
- **A:** Snell (la asignación óptima depende de dificultad — pero medir la dificultad es el problema); Fan 2026 (los modelos no racionan el presupuesto → política externa); Singhi 2025 (verificación/SC bajo presupuesto → aquí el verificador es simbólico, no generativo, y más barato); Leviathan (señal de aceptación/rechazo ya calculada).
- **B:** S1 usa `mean NLL` de la respuesta **generada** + verificador; su puerta es post-candidato, no pre-candidato. H-X2 comparte espíritu y lo lleva a "el fallo verificado es la única señal que importa cuando existe". S2 presupuesto adaptativo.
- **C:** S8 (coste del verificador), S9 (parar en errores repetidos puede cortar recuperables: por eso FAIL → reintento con tope, no parada inmediata ni repetición ciega), veto de tuning sobre test (calibrar umbrales en dev).
- **D:** D2-A (UNKNOWN ≠ aceptar), D2-C (solo gastar donde el verificador discrimina), D2-B (rechazo del draft como señal gratis en spec), y Track C S1 (el límite cambia por fase prefill/decode → la señal también).
- **RELIC `[LEÍDO]`:** `server_stream_decode.c` llama a `relic_governor_select_reasoning_mode(scratch->logits, V, force_reflex, 2.2f, NULL, NULL)` **al inicio del stream**, con los logits del primer token; regla DEEP si `h ≥ 2.2 bits` o `margin < 0.12`; `server_stream_direct_bok.c` ya recibe el veredicto del verificador tras cada candidato (0=PASS corta, 1=UNKNOWN aborta tomando el actual, otro falla y sigue).

### Evidencia existente (artefactos, no re-medidos)
- `benchmarks/results/real_logit_traces.jsonl` `[ARTEFACTO]` (n=40: 20 `code_python` + 20 `spanish_real`): veredictos **3 PASS / 16 FAIL / 21 UNKNOWN**. La puerta de RELIC (h≥2.2 o margen<0.12) abre DEEP en **1/40** (`es_reason_02`, h=3.27 bits, que además es UNKNOWN); en `code_python` abre **0/20**. AUC de entropía para predecir PASS en código = **0.43**; AUC de −margen = **0.39** (peor que azar). El umbral de margen 0.12 está a >40× de la mediana (9.18) → ese brazo de la puerta es inoperante en estas trazas.
- `benchmarks/results/bok_*.json` `[ARTEFACTO]`, 20 casos paired de código (Qwen2.5-Coder-1.5B; condiciones de host no declaradas en el JSON → `[NO VERIFICADO]`):

| Brazo | passed/20 | wall_s (cabecera) | tokens decode medios | intentos medios |
|---|---|---|---|---|
| `k1_greedy` | 5 | 235.9 | 123.0 | 1.00 |
| `k1_repair2` (reintento tras fallo) | **8** | 737.9 | 268.9 | 2.25 |
| `k1_retry2` | **8** | 1102.8 | 282.6 | 2.30 |
| `k4_reff` (Best-of-4 fijo + resistencia efectiva) | 6 | 844.6 | 471.6 | 3.10 |

  Es decir: en esos artefactos, **reintentar solo tras fallo verificado supera a Best-of-4 fijo en aciertos (8 vs 6) con menos tokens medios (269 vs 472) y menos wall (738 s vs 845 s)**, y `k1_retry2` también (8 vs 6) aunque más lento. Caveat estadístico: n=20, un solo run, McNemar p≈0.38–0.6 en `bok_functional_audit.json` → dirección, no significancia.
- `benchmarks/results/quant_curvature_and_repair_verification.json` `[ARTEFACTO]` es un **dry-run con mock** ("dry_run_mock_harness_validation_ONLY… Real model eval PENDIENTE Fase 4B"); sus wall_s no son mediciones reales y se citan solo como referencia de esquema.

### Predicción falsable (pre-registrada)
Sobre holdout congelado de código con verificador (n≥60, ≥5 semillas o runs, mismo modelo/cuantización/host/versión/longitud/hilos/presupuesto máximo):
1. la política verifier-first (candidato 0 → PASS parar; FAIL → reparación con tope; UNKNOWN → abstención sin gasto) logra **pass@1 ≥ Best-of-4 fijo − 1 caso** con **≥30% menos tokens medios** y p50 de latencia menor;
2. la entropía/margen del primer token **no añade AUC** sobre "FAIL del verificador" para predecir recuperación: `AUC(h) ∈ [0.35, 0.65]` y `ΔAUC ≤ 0.05`.

### Qué probaría que está equivocada
- La política verifier-first pierde **≥2 casos PASS** frente a k=4 fijo (los UNKNOWN/entropía baja precedían a mejores muestras), o no ahorra ≥15% de tokens;
- o `AUC` de h/margen para predecir recuperación es **≥0.65**: entonces la señal de primer token sí aporta y degradarla sería error;
- o en el subconjunto sin verificador (es_* / razonamiento abierto) la puerta de entropía abre ≥5 casos con ganancia real de DEEP sobre REFLEX: ahí la política debe mantenerla (hoy `[BLOQUEADO]`: no hay pares REFLEX vs DEEP en las trazas).

### Límites y costes
- El proxy verifier-first se apoya en brazos BoK (`repair2`, `retry2`) generados en condiciones no documentadas; no permite concluir producto sin re-medición.
- Las trazas y los BoK **no están emparejados por generación**: `verdict` de la traza difiere de `strict_pass` del brazo greedy en varios ids (p. ej. `code_07`: traza FAIL, greedy True; `code_04`: traza PASS, greedy False) → probablemente otro run/candidato o logits de otro paso. Por eso el replay usa `strict_pass` por brazo y las trazas solo para la distribución de h/margen; no asumir que `verdict` = veredicto del candidato 0.
- 21/40 UNKNOWN se concentran en las 20 tareas en español (sesgo de categoría, no tasa universal); en código el UNKNOWN fue 1/20.
- El ahorro depende de la tasa de FAIL recuperable (en BoK: 3–5 flips de 20) y de que el coste del verificador se cuente (Track C S8). Calidad = pass@1 estricto del evaluador congelado, no "longitud de respuesta".
- Coste de la prueba: 30 min de replay Python (script listo: `scripts/ember_replay_verifier_first.py`). Para confirmación: ≥5 semillas y n≥60 → 2–4 h en hardware con modelo; hoy `[BLOQUEADO]` en este host (sin pesos).

### Estado
`NO VERIFICADA` con evidencia direccional `[ARTEFACTO]`/`[CÁLCULO]`. Diseño de 30 min en `agent-d-Track D-30min-experiments.md` (E-D2).

---

## 4. Apéndice: reproducibilidad de los cálculos de escritorio

Todo lo anterior se reproduce con:
- `scripts/ember_rho_sensitivity.py --repo <RELIC-project>` → tabla `r*(δ, ρ, k)` + cruce wave3/dram_bw.
- `scripts/ember_replay_verifier_first.py --repo <RELIC-project>` → estadísticas de trazas y brazos BoK, AUCs.
- `lean/RelicInvestigations/Roofline.lean` → lectura estática UTF-8 sin términos inválidos aparentes; `lake build` no ejecutado (sin toolchain Lean local: `[BLOQUEADO]`).

Ninguno de estos scripts modifica RELIC ni este repo; solo leen JSON/JSONL y calculan.
