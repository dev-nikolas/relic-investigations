# RELIC — Ciclo 0 / Agente C (Track C) — Revisión crítica incremental (v2)

**Fecha:** 2026-12-23 (America/Bogota)  
**Rol:** Agente C — revisor crítico / contraparte (bug & security verifier mindset: evidencia concreta, no suposiciones).  
**Alcance revisado (leído):**
- A (Track A): `C:\Users\Nicolas Pachon\.openmausbot\task-workspaces\452e5ec9-5aaf-4f7b-9da7-593cbb2c8127\6f143024-5487-4fa5-8800-aeee8bd4f7ed\RELIC_ciclo0_agenteA_spark.md` (también en repo `docs/cycle-0/agent-a-Track A-literature.md`).
- B (Track B): `https://github.com/dev-nikolas/relic-investigations/blob/master/docs/cycle-0/agent-b-Track B-formulation.md` (leído vía raw).
- Contexto: `RELIC_RESEARCH_LAB_direccion.md`, `RELIC_lab_tablero.md`.

**No ejecutado:** ningún benchmark, ningún build, ningún código de RELIC. Todo lo de rendimiento es **NO VERIFICADA** salvo metadatos HTTP que indiqué.  
**Verificación propia mínima:** HTTP 200 confirmado por mí para `arxiv:2608.07968` y `arxiv:2504.01005` (2026-12-23). El resto de enlaces/DOIs se toma como reportado por A/B; no re-descargué PDFs.

---

## 1) Veredicto por hipótesis (A + B)

Leyenda: **ACEPTADA CON CONDICIONES** / **INCONCLUSA** / **REFUTADA** / **BLOQUEADA**. Ninguna queda VALIDADA (no hay medición).

### D1 — ¿Qué limita TL2/Q4 en CPU: ancho de banda o acumulación/acceso a caché?

| Hipótesis | Fuente | Veredicto | Condiciones / objeciones |
|---|---|---|---|
| H1-D1 (A): decode Q4_0_4x4 batch=1 limitado por ancho de banda; prefill sensible a acumulación/L1. | Track A | **INCONCLUSA / ACEPTADA COMO HIPÓTESIS DE TRABAJO CON CONDICIONES** | Mecanismo plausible y coherente con roofline, pero no demostrado para TL2 real de RELIC ni para Q4_0_4x4 de RELIC. (a) "Escala casi lineal con bytes efectivos leídos" es una predicción, no una medición. (b) Prefill vs decode mezcla dos regímenes; debe medirse por separado con forma/batch/longitud fijados. (c) TL2 (ternario/lookup) ≠ Q4_0_4x4 (nibbles+escala): no transferir conclusión sin A/B. (d) Falta definir "bytes efectivos" incluyendo LUT/metadata/índices y layout real. |
| H2-D1 (A): en LUT mal colocado domina spill/ubicación de acumuladores más que bytes de tabla; register-blocked mejora ≥10% bit-exact. | Track A | **ACEPTADA CON CONDICIONES** | Bien falsable y alineada con RegLUT (evidencia externa). Condiciones: "bit-exact" debe definirse (mismo output/token ids o mismo acumulador float bit a bit; fp32 no determinista entre layouts paralelos). El umbral 10% es arbitrario: registrar como predicción, no como gate. Debe compararse contra kernel actual de RELIC (no solo contra "LUT ingenua"). Riesgo: presión de registros en AVX2 (16 YMM) puede anular ganancia; medir. |
| H1 (B) / S1-S2: BW domina si `BW_obs >= 0.70*BW_stream` y `t_tl2 <= 1.20*t_mem(B_w)`. | Track B | **ACEPTADA COMO PROTOCOLO BASE CON OBJECIONES** | Buena estructura causal (techo memcpy). Objeciones: (1) `B_w` ignora formato real TL2 (tabla, empaquetado, padding, escala por grupo, alineación) — usar bytes reales leídos por el kernel, no fórmula ideal. (2) Umbrales 0.70/0.40/1.20/1.5 no están calibrados; tratar como pre-registro provisional y reportar sensibilidad. (3) `K_mem` debe leer el mismo buffer/layout que el kernel (mismo W_q), no un array contiguo idealizado. (4) Falta medir con hilos 1 y N (i5-9400F 6c) para ver saturación BW. (5) "Checksum" no prueba corrección numérica; usar max_abs_err/cosine y, para TL2, igualdad de logits/token ids cuando aplique. (6) Gobernador de CPU/frecuencia variable puede falsear; fijar o registrar. |

**Veto C (D1):** no se puede declarar "TL2 está limitado por X" sin: (a) medir en el layout/ISA real de RELIC, (b) separar decode/prefill, (c) reportar bytes reales y corrección. Cualquier claim sin esto queda **NO VERIFICADA**.

### D2 — ¿Cuándo gastar cómputo extra en razonamiento local sin dañar latencia/precisión?

| Hipótesis / propuesta | Fuente | Veredicto | Condiciones / objeciones |
|---|---|---|---|
| H1-D2 (A): ruteo 2 etapas (1 greedy + verificador determinista; escalar a k=4 si incertidumbre alta; parar/abstener si baja y falla determinista) logra no-inferioridad y -25% tokens. | Track A | **INCONCLUSA / PROMETEDORA CON CONDICIONES** | Dirección razonable (verificador determinista barato es la palanca correcta en local). Objeciones: (1) "-25%" y "k=4" son arbitrarios; dependen de mezcla de dificultad. (2) "Incertidumbre alta/baja" no está operacionalizada (umbral de NLL? entropía? margin?). (3) "Parar/abstener si incertidumbre baja y falla determinista" puede perder rescates (un reintento puede arreglar formato/cálculo). (4) Necesita conjunto congelado con ground truth verificable. (5) Confunde dos acciones: escalar generación vs reparar; deben separarse. |
| H2-D2 (A): parar por novedad/verificación, no por conteo ciego. | Track A | **ACEPTADA CON CONDICIONES** | Falsable, pero "muy similar" es ambiguo. Definir métrica de novedad (distancia de edición normalizada sobre respuesta/AST/JSON canónico; no embedding costoso en CPU). Separar tareas con verificador determinista de tareas abiertas: en las primeras, "falla verificada" es señal más fuerte que "baja novedad". |
| S1 (B): uncertainty gate + presupuesto fijo (greedy, NLL+verificador, 1 repair, escalar a k=2). | Track B | **ACEPTADA CON CONDICIONES** | La más simple y la correcta para empezar. Objeciones: (1) `is_repairable`/`budget_left`/`MIN` no definidos. (2) Umbrales `τ_low/τ_high` requieren calibración en dev separado (fuga si se calibran en test). (3) "mean_nll" debe especificarse (sobre respuesta completa, normalizado por tokens, base log). (4) k=2 escalado no especifica si reutiliza y1. (5) Aceptar cuando `v!=fail` e incertidumbre media puede aceptar basura no verificable; marcar como `unverified_accept`. (6) Criterios de aceptación (Δacc>=-1pp, -10% tokens, +2pp FP) sin tamaño de muestra/poder estadístico: pueden ser ruido. |
| S2 (B): presupuesto adaptado k∈{1,2,3} por señal vs Best-of-K fijo. | Track B | **INCONCLUSA** | Interesante, pero añade complejidad antes de validar S1. Depende de calibración de señales y de que el verificador exista. Bloqueada hasta tener conjunto congelado y baseline medido. |

**Veto C (D2):** no se puede afirmar "mejora latencia/precisión" sin: (a) conjunto congelado con ground truth, (b) baseline greedy/Best-of-K fijo medido en el mismo hardware/modelo, (c) costos reales (tokens, ms) no simulados a mano, (d) separación dev/test para umbrales. Sin verificador determinista, la "exactitud" es **BLOQUEADA** para tareas abiertas.

---

## 2) Objeciones cruzadas (A vs B)

1. **Transferencia TL2/Q4 no demostrada.** A trae evidencia mayormente ternaria (RegLUT/BitNet/T-MAC). B formula Q4 genérico. Ninguno aterriza al layout exacto de RELIC (`Q4_0_4x4`, TL2, GQA, AVX2/FMA). *Experimento discriminante:* medir el kernel real/representativo de RELIC, no un Q4 genérico.
2. **Bytes "ideales" vs bytes reales.** B usa `B_w ≈ N*b/8 + ...`; A habla de "bytes efectivos". Ambos deben usar bytes contados del formato real (incl. escalas, LUT, padding, índices). *Discriminante:* instrumentar/contar lecturas del buffer y comparar con fórmula.
3. **Determinismo/corrección subespecificado.** B pide "cosine >= threshold" y checksum; A pide "bit-exact". Para decisión de kernel, definir: (a) igualdad de ids decodificados en greedy decode (fin a fin), (b) o error numérico acotado por capa. Un checksum no detecta transposiciones/cancelaciones.
4. **D2 carece de task set.** Ambos proponen políticas pero no entregan el conjunto congelado. Sin él, H1-D2/H2-D2 no son falsables. (Se resuelve con protocolo D2 abajo).
5. **Umbrales mágicos.** 10%, 25%, 0.70, 1.20, -1pp, 2pp: todos sin calibración previa. Aceptables solo como pre-registro provisional; el reporte debe incluir curvas/sensibilidad.
6. **Riesgo de sesgo de evidencia.** A lo reconoce (Microsoft/Intel/Google). B no lo menciona. Mantener: ninguna referencia es orden de implementación.
7. **"Stop on repeated errors" peligroso.** La dirección lo menciona; B/A lo tocan parcialmente. Debe medirse tasa de rescate: casos donde intento 2..k corrige un fallo de intento 1. Sin eso, la parada por repetición puede subir falsos negativos.

---

## 3) Protocolo ejecutable D1 — microbenchmark discriminante (i5-9400F, 8 GiB, sin GPU)

**Objetivo:** discriminar si el límite práctico es (MB) ancho de banda/movimiento de datos, (AC) cómputo/acumulación, o (CA) acceso a caché/layout/LUT.  
**NO VERIFICADA:** protocolo; no ejecutado.

### D1.0 Precondiciones (obligatorias)
- Hardware: i5-9400F (6c/6t, AVX2+FMA, sin SMT), ~8 GiB RAM. Confirmar con `wmic cpu get Name,NumberOfCores,NumberOfLogicalProcessors` (Windows) o `lscpu` (Linux). Registrar.
- Sin GPU usada. Sin servicios pagos. Sin tocar código de Antigravity/Teamwork.
- Ejecutar en directorio experimental aislado (este workspace o carpeta temporal nueva). No modificar checkout RELIC.
- Fijar plan de energía: alto rendimiento; cerrar cargas pesadas; registrar frecuencia si es posible.

### D1.1 Inputs (congelar antes de correr)
- `SHAPES`: al menos 3 tamaños de vector/matriz representativos de una capa decode: 
  - S1 (cabe en L2): N=256*256 (256 KiB en bytes de pesos Q4 aprox)
  - S2 (cabe en L3): N=1024*1024 (4 MiB aprox en Q4)
  - S3 (>L3, presión DRAM): N=4096*4096 (64 MiB aprox en Q4) — ajustable a RAM disponible.
- `THREADS`: 1 y 6 (y opcional 4). Afinidad fija.
- `REPS`: 200 warmup + 1000 mediciones (o ajustar para >=2 s por caso). Reportar mediana y p95.
- `DTYPE`: fp32 activaciones; pesos en formato Q4_0 (bloque 32, escala fp16/fp32 + 16 bytes nibbles) y una variante "LUT-like" simulada (tabla 16 valores por bloque + índices). Si no hay TL2 real disponible, marcar TL2 como **BLOQUEADA** y usar Q4_0 como proxy.
- `SEED`: 12345 para generar pesos/activaciones reproducibles.
- `OUTDIR`: `deliverables/d1_runs/<timestamp>/`.

### D1.2 Pasos ejecutables
1. **Capturar entorno** (guardar en `OUTDIR/env.txt`): CPU, RAM, OS, compilador (`gcc -v`/`clang -v`), flags, governor/plan energía, commit hash de este protocolo.
2. **Compilar microbench C99** (fuera de RELIC): flags `-O3 -mavx2 -mfma -std=c99 -Wall` (Linux) o equivalente MSVC `/O2 /arch:AVX2`. Un solo binario `d1_bench`.
3. **Caso K_mem (techo de bytes):** `memcpy`/lectura secuencial del buffer W_q del tamaño exacto usado por K_q4. Medir GB/s.
4. **Caso K_q4_scalar:** dot-product Q4_0 dequant+multiply escalar de referencia (simple, correcto). Misma W_q, mismo x.
5. **Caso K_q4_avx2:** mismo Q4_0 con unpack vectorizado AVX2 (implementación mínima propia, no copiar código con licencia incompatible; escribir desde especificación de formato Q4_0). 
6. **Caso K_lut_sim:** LUT simulada (tabla por bloque, índices 4-bit). Misma semántica de salida que Q4_0. (Proxy de patrón TL2; **no es TL2 real**).
7. **Caso K_compute:** FMA denso fp32 sobre datos que caben en L1/L2 (techo de cómputo) para estimar ridge.
8. Para cada caso/shape/threads: registrar `bytes_read`, `ns_per_call`, `gb_s`, `gops` (cuando aplique), checksum/max_abs_err vs K_q4_scalar.
9. **Contadores (si disponibles):** Linux `perf stat -e cycles,instructions,LLC-load-misses,L1-dcache-load-misses` por caso. Windows: registrar solo tiempo si no hay contadores; marcar contadores como BLOQUEADO.
10. **Barrido de hilos:** repetir S3 con threads=1,2,4,6 para ver saturación.
11. Guardar `results.csv` y `summary.md` en `OUTDIR`.

### D1.3 Outputs (formato)
`results.csv` columnas: `case,shape,threads,reps,bytes,median_ns,p95_ns,gb_s,gops,max_abs_err,checksum,notes`.  
`summary.md`: tabla + veredicto por regla abajo + limitaciones.

### D1.4 Criterio de parada / decisión (pre-registrado, provisional)
- **MB (bandwidth-dominado):** en S3 (fuera de L3) `gb_s(K_q4_*) >= 0.70 * gb_s(K_mem)` Y `median_ns(K_q4_*) <= 1.20 * median_ns(K_mem_mismo_bytes)` Y escalar threads no mejora mucho más allá de saturación BW. 
- **AC (cómputo/acumulación):** `gb_s(K_q4_*) < 0.40 * gb_s(K_mem)` y `gops` cercano a techo K_compute o evidencia de dependencia; mejorar acumulación/vectorización cambia tiempo más que reducir bytes.
- **CA (caché/layout/LUT):** caída brusca S2->S3 desproporcionada vs K_mem; K_lut_sim muestra peor `gb_s` por accesos indexados; perf muestra LLC/L1 misses altos (si disponible).
- **INCONCLUSA:** entre umbrales, o varianza alta (p95/median > 1.3), o throttling térmico.
- **INVALIDA:** cualquier caso con `max_abs_err` fuera de tolerancia (`>1e-3` para fp32 acumulación equivalente, o mismatch de checksum) — no usar para claim de velocidad.

### D1.5 Parada por presupuesto
- Máx 2 horas de implementación+ejecución. Si no hay binario funcional en 90 min, entregar solo diseño + código parcial + bloqueo.

---

## 4) Protocolo ejecutable D2 — decisión de cómputo extra (i5-9400F, 8 GiB, sin GPU)

**Objetivo:** medir si una política simple de escalado/parada supera a baselines fijos en exactitud/latencia/tokens, sobre tareas verificables y congeladas.  
**NO VERIFICADA:** protocolo; requiere modelo GGUF pequeño local y runner. Si no hay modelo, ejecutar en modo "replay simulado" con trazas sintéticas etiquetadas (solo valida la lógica de decisión, no el rendimiento real).

### D2.0 Conjunto de tareas congelado (pequeño, verificable, sin fuga)

Total: 60 ítems, congelados en `deliverables/d2_taskset_v1.jsonl` (formato abajo). Split fijo por hash/ID: DEV=24 (calibración de umbrales), TEST=36 (evaluación). **Nunca calibrar en TEST.**

| Tipo | N | Verificador | Fuente/regla |
|---|---|---|---|
| JSON extracción (schema simple) | 15 | determinista: parse JSON + campos requeridos + tipos | Sintético, generado por script con semilla fija; entrada = texto corto con datos embebidos. |
| Aritmética/word-problem entero | 15 | determinista: número exacto | Sintético con semilla fija; operaciones +,-,*,/ entera pequeña. |
| Clasificación de formato (email/teléfono/fecha válida) | 15 | determinista: regex/regla | Sintético con semilla fija; casos positivos/negativos balanceados. |
| Pregunta factual corta cerrada (definición/lookup en texto dado) | 15 | determinista: string normalizada en conjunto de respuestas aceptadas | Sintético: mini-pasajes de 3-5 líneas generados localmente con hechos obvios; respuesta en el pasaje. |

**Formato JSONL (un ítem por línea):**
```json
{"id":"d2-001","split":"dev","type":"json_extract","prompt":"...","gold":{"kind":"json_schema","value":{...}},"verifier":"json_schema","tags":["easy"]}
{"id":"d2-016","split":"test","type":"arith","prompt":"...","gold":{"kind":"exact_int","value":42},"verifier":"exact_int","tags":["medium"]}
```

**Reglas anti-fuga / integridad:**
- Generar el set con script versionado y semilla fija; commitear el JSONL y el script generador.
- El set NO contiene prompts tomados de benchmarks públicos conocidos (GSM8K/MMLU/etc.) para evitar contaminación; es sintético.
- `gold` no se incluye en el prompt. El prompt solo contiene la tarea.
- Separación DEV/TEST por ID fijo antes de la primera corrida; prohibido mover ítems después de ver resultados de TEST.
- Congelar también: modelo, cuantización, plantilla de prompt, temperatura, top_p, max_tokens, seed, hilos.
- Registrar hash SHA256 del JSONL en el reporte.
- Cualquier cambio al set = nueva versión `d2_taskset_v2.jsonl`, no editar v1.

### D2.1 Políticas a comparar (misma máquina, mismo modelo, mismo presupuesto máximo)
- **P0 Greedy:** 1 generación, temp=0, sin escalado.
- **P1 Best-of-K fijo:** k=3 muestreos (temp fija, seeds 1..3), elegir por verificador; si varios pasan, elegir el de menor NLL medio; si ninguno, primera respuesta (o abstención, registrar).
- **P2 Gate (S1 simplificado):** greedy -> verificador determinista. Si pasa: ACCEPT. Si falla y error reparable (JSON inválido/formato): 1 repair con prompt de corrección incluyendo solo el error del verificador. Si falla y no reparable: 1 reintento muestreado (seed=2). Máx 2 generaciones totales. Si no verificable: marcar `unverified`.
- **P3 Stop-on-repeat:** como P1 pero detener si respuesta normalizada igual a anterior (distancia edición normalizada == 0 tras canonicalización).

### D2.2 Métricas
- `accuracy` = correctos / total (solo donde verificador aplica).
- `false_positive` = aceptados como pass pero incorrectos / aceptados.
- `abstention_correct` = abstenciones en ítems sin respuesta correcta disponible / abstenciones (si aplica).
- `avg_generations`, `avg_total_tokens`, `p50_latency_ms`, `p95_latency_ms`.
- `rescue_rate` = ítems fallados en intento 1 pero correctos en intento 2..k / fallados en intento 1.

### D2.3 Pasos ejecutables
1. **Congelar entorno:** HW/OS/modelo GGUF/quant/threads/llama.cpp o runner version/prompt template. Guardar `env.txt`.
2. **Generar task set v1** con script Python local (semilla 12345). Guardar JSONL + SHA256.
3. **Correr P0-P3 en DEV** (24 ítems) para calibrar solo `τ_low/τ_high` si se usa NLL; o fijar P2 sin umbral NLL (solo verificador) para la primera corrida.
4. **Congelar política** (umbrales/parametros) antes de TEST.
5. **Correr P0-P3 en TEST** (36 ítems) una vez. Registrar salida por ítem: prompt hash, respuesta, tokens, tiempo, veredicto verificador, pass/fail.
6. **Calcular métricas** con script. Guardar `results.csv` y `summary.md`.
7. **Ablación mínima:** P2 sin repair (solo reintento) vs P2 completo.

### D2.4 Criterio de aceptación/rechazo (pre-registrado)
- **P2 aceptada para seguir:** accuracy(TEST) >= accuracy(P1) - 1.0 pp Y avg_total_tokens(P2) <= 0.90 * avg_total_tokens(P1) Y false_positive no aumenta >2.0 pp.
- **P2 rechazada:** pierde >1.0 pp accuracy vs P1 al mismo o menor costo, o no reduce tokens/latencia de forma medible.
- **P3 (stop-on-repeat) aceptada solo si:** reduce tokens vs P1 y `rescue_rate` perdida <= 5% de los rescatables. Si rescue_rate perdida >5%, rechazar para tareas con verificador.
- **INCONCLUSA:** diferencia dentro de ruido (cambiar 1-2 ítems cambia el veredicto) o muestra demasiado pequeña. Reportar intervalos bootstrap si se calcula.
- **BLOQUEADA:** sin modelo local ejecutable / sin runner / sin CPU disponible para inferencia; en ese caso solo entregar task set + scripts + lógica de decisión.

### D2.5 Parada por presupuesto
- Máx 2 horas para generar set + harness. Si inferencia es lenta, reducir a 30 ítems manteniendo proporción y marcarlo como `v1-small`.

---

## 5) Estado y siguiente entrega

- **Entregado ahora:** revisión crítica A/B + protocolos ejecutables D1/D2.
- **Siguiente acción (cola C):** (a) generar `d2_taskset_v1.jsonl` + script generador en `deliverables/` (ejecutable, sin datos externos); (b) vigilar salidas D/E en repo y revisarlas cuando aparezcan; (c) si hay tiempo, escribir esqueleto `d1_bench.c` portable (solo medición memcpy/dot escalar, sin copiar código RELIC).
- **Bloqueos actuales:** no hay salida D/E en repo; no hay modelo GGUF ni binario RELIC aislado en este workspace para ejecutar D1/D2 end-to-end. TL2 real de RELIC = BLOQUEADO hasta acceso a formato/código en snapshot aislado.

**Veredicto global ciclo 0 (C):** evidencia útil para orientar, pero **ninguna hipótesis validada**. El paso correcto es ejecutar D1 (proxy Q4_0) y D2 (task set sintético) con baseline congelado antes de cualquier integración.
