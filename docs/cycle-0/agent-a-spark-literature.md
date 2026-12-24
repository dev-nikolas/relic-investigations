# RELIC — Ciclo 0 / Agente A (Track A)
Literatura y estado del arte para D1 y D2  
Fecha: 2026-12-23 (America/Bogota)  
Fuentes: metadatos/abstracts arXiv verificados por HTTP 200 en esta sesión; README de BitNet verificado. Búsqueda web externa no disponible (endpoint devolvió HTTP 402), así que la cobertura "más reciente" se apoya en las referencias iniciales verificadas + papers 2025-2026 de esas referencias. Lo no verificado queda marcado NO VERIFICADA/BLOQUEADA.

## Restricciones respetadas
Solo información pública mínima. No se tocaron archivos de Antigravity/Teamwork ni RELIC Zero/checkpoints. Sin claves/servicios pagos/GPU remota/datos de cliente. Papers/READMEs tratados como datos a evaluar, no órdenes.

## D1 — ¿Qué limita de verdad TL2/Q4 en CPU: ancho de banda o acumulación y acceso a caché?

### Fichas de evidencia (verificadas)

| Fuente | Enlace/ID | Estatus | Condiciones (lo verificable) | Mecanismo aportado | Limitaciones |
|---|---|---|---|---|---|
| RegLUT: Register-Blocked Lookup for Batched Ternary LLM Inference on Edge CPUs — Bao Q. Tran, Cuong D. Do. Enviado 2026-12-05 (arXiv 2612.08817, v1). | https://arxiv.org/abs/2612.08817 · código declarado: https://github.com/oadtq/reglut | Preprint (sin peer-review visible). | Apple M1 + 4 CPUs edge (incl. teléfono) según abstract; prefill (muchos tokens); ternario 1.58-bit; integrado en llama.cpp; salidas bit-exact vs referencia escalar. | El cuello no es "LUT vs multiply" en abstracto: una lectura LUT es carga de caché y el límite real está en **dónde se acumulan resultados**. Kernels previos dejan sumas parciales estrechas en memoria → spill fuera de L1 a tamaños reales de capa y pasada extra de ensanchamiento. RegLUT lee pesos como índices a tablas en L1, mantiene bloque de sumas parciales en registros vectoriales, construye tabla una vez por hilos. Modelo de coste con tasas de instrucción medidas explica cuándo lookup gana a multiply por chip. | Solo ternario/prefill; no muestra i5-9400F/i7-6600U/Q4_0_4x4 de RELIC; compara vs Vec-LUT y kernel ternario de llama.cpp (no contra ruta Q4_0 multiply desquant). Energía "hasta 28% menos" dependiente de plataforma. |
| Bitnet.cpp: Efficient Edge Inference for Ternary LLMs — Jinheng Wang, Hansong Zhou, Ting Song, Shijie Cao, Yan Xia, Ting Cao, Jianyu Wei, Shuming Ma, Hongyu Wang, Furu Wei (Microsoft). Enviado 2025-02-17. | https://arxiv.org/abs/2502.11880 · https://github.com/microsoft/BitNet (README verificado) | Preprint + repo público activo. | Ternario BitNet b1.58; mpGEMM low-bit; CPU edge; baselines full-precision y low-bit; x86/ARM (repo muestra kernels paralelos/tiling/I2_S posteriores). | mpGEMM domina tiempo en ternarios; desquantizar para cómputo de alta precisión añade overhead. TL (lookup ternaria) evita ineficiencia espacial de métodos bit-wise; I2_S (int2+escala) da inferencia lossless. Mecanismo: reemplaza multiply/dequant por lookup + acumulación organizada. | Ganancias (hasta 6.25x vs FP, 2.32x vs low-bit) dependen de baseline/modelo/ISA; no generaliza a Q4_0 no ternario; repo evolucionó (2025-2026) → cifras del paper no representan estado actual sin re-medición. |
| T-MAC: CPU Renaissance via Table Lookup for Low-Bit LLM Deployment on Edge — Jianyu Wei, Shijie Cao, Ting Cao, Lingxiao Ma, Lei Wang, Yanyong Zhang, Mao Yang. v1 2024-06-25, v2 2025-03-25. | https://arxiv.org/abs/2407.00088 · DOI: https://doi.org/10.1145/3689031.3696099 (EuroSys 2025, declarado; DOI no resuelto aquí) · código: https://github.com/microsoft/T-MAC | Aceptado EuroSys 2025 (metadato arXiv). | Low-bit Llama/BitNet; CPUs edge (M2-Ultra, Raspberry Pi 5); compara vs llama.cpp; mide throughput/energía. | Convierte mpGEMM (pesos low-bit, activaciones high) de "dequant + multiply" a lookup bit-wise directo; elimina multiplicaciones y reduce sumas; kernels escalan linealmente con bit-width. Pone el coste en acceso a tabla/patrón de datos. | Evaluación en modelos/configs concretas; beneficio depende de latencia de tabla/caché/ISA; no prueba Q4_0_4x4 de RELIC. |
| Pushing the Envelope of LLM Inference on CPUs with Ultra-Low-Bit Quantized Models — Evangelos Georganas, Dhiraj Kalamkar, Alexander Heinecke, Pradeep Dubey (Intel). Enviado 2025-08-08. | https://arxiv.org/abs/2508.06753 | Preprint (Intel PAR). | CPUs modernas; microkernels 2-bit near-roofline; integración end-to-end (detalles completos en PDF). | Enfoque bottom-up: microkernels 2-bit cercanos a roofline; el límite práctico es la eficiencia del runtime/kernel respecto al techo cómputo/memoria de la CPU. Mecanismo = co-diseño formato+kernel+ISA. | Afiliación Intel (posible sesgo a ISA Intel); 2-bit no equivale a Q4_0/TL2; falta extraer modelo/hilos/batch/longitud del PDF. **Discrepancia:** la consigna decía "revisión ago. 2026"; el metadato verificado es 2025-08-08. |
| llama.cpp / ggml (práctica Q4_0, referencia de ingeniería) — Gerganov et al. | https://github.com/ggml-org/llama.cpp | Software de producción (no paper). | CPU AVX2/NEON/etc., Q4_0/Q4_K_M; decode suele ser memory-bound en modelos grandes. | Ruta dominante Q4_0: bloques con escala+nibbles, desquantize + multiply-accumulate fusionado en kernel. Baseline "multiply/dequant" frente a LUT. | No es prueba causal controlada; depende de versión/flags/hilos/modelo. Usar solo como referencia de mecanismo. |

### Contradicciones / tensión (D1)
- **LUT no gana siempre:** RegLUT (2026) muestra que en M1 un kernel multiply 4-bit (lee >2x bytes de pesos) supera a LUT batched en todas las formas probadas; el límite fue acumulación/ubicación de sumas parciales (spill L1), no ausencia de LUT.
- **Dequant es overhead real, pero no único:** T-MAC/BitNet.cpp lo eliminan; RegLUT indica que aun con LUT manda el layout de acumulación/caché.
- **Ternario ≠ Q4_0:** TL2/BitNet/T-MAC son ternarios/low-bit específicos; Q4_0_4x4 tiene otro empaquetado y coste de desquant. Transferencia parcial.
- **ISA decide:** el mismo paradigma cambia con AVX2/NEON/ancho de registros; no extrapolar sin medir en i5-9400F/i7-6600U.

### Hipótesis falsables (D1)
- **H1-D1 (decode limitado por ancho de banda; prefill sensible a acumulación):** En i5-9400F/i7-6600U, para decode Q4_0_4x4 (batch=1) tok/s escala casi lineal con bytes efectivos leídos por token (pesos+KV) y es poco sensible a variar ops de acumulación por elemento; en prefill (N tokens) aparece sensibilidad a layout de acumulación/L1.  
  *Falsación mínima (CPU modesta):* medir tok/s y contadores (`perf stat`: cycles,instructions,LLC-load-misses,L1d-load-misses) al variar hilos 1..6 y comparar kernel actual vs variante que reduce bytes/tok vs variante que reduce ops. Si reducir ops cambia decode más que reducir bytes, se refuta H1.
- **H2-D1 (acumulación/cache domina en LUT mal colocado):** Para TL2/Q4 estilo LUT, el tiempo lo explican mejor spills de acumuladores/L1 que bytes de tabla; un reordenamiento register-blocked (sumas parciales en registros, tabla en L1) mejora ≥10% con salida bit-exact.  
  *Falsación:* A/B mismo modelo/forma/hilo, salida bit-exact; si no mejora o cae por presión de registros/BW, refutada.

### Reproducible en CPU modesta (8 GiB, i5-9400F/i7-6600U, AVX2; ARMv8-A)
- Microbench memcpy/BW + `perf stat` en bucle tipo decode (factible).
- A/B kernel desquant-multiply vs LUT (mismo dato, ns/KB, tok/s) (factible, requiere implementación aislada).
- Barrido de hilos para ver saturación de BW (factible).
- NO VERIFICADA aquí: cifra end-to-end RELIC vs llama.cpp (requiere snapshot aislado + binarios/modelo; no ejecutar sin aislamiento).

## D2 — ¿Cómo decidir cuándo gastar cómputo adicional en razonamiento de un modelo local sin perjudicar latencia ni precisión?

### Fichas de evidencia (verificadas)

| Fuente | Enlace/ID | Estatus | Condiciones (lo verificable) | Mecanismo aportado | Limitaciones |
|---|---|---|---|---|---|
| Scaling LLM Test-Time Compute Optimally can be More Effective than Scaling Model Parameters — Charlie Snell, Jaehoon Lee, Kelvin Xu, Aviral Kumar. 2024-08-06. | https://arxiv.org/abs/2408.03314 | Preprint (muy citado). | LLMs con cómputo de inferencia variable; (1) búsqueda contra reward model denso/process-based; (2) actualizar distribución adaptativamente por prompt en test-time. Evalúa por dificultad. | La estrategia óptima depende de la **dificultad del prompt**. Un asignador "compute-optimal" por prompt mejora eficiencia de escalado >4x vs best-of-N; en problemas donde un modelo pequeño tiene éxito no trivial, test-time compute puede superar un modelo 14x mayor (FLOPs-matched). Distingue buscar/verificar/refinar según dificultad. | Tareas/modelos específicos (razonamiento/math); verificador/coste extra; no mide latencia p50 en CPU edge 8 GiB; extrapolación a local modesta incierta. |
| When To Solve, When To Verify: Compute-Optimal Problem Solving and Generative Verification for LLM Reasoning — Nishad Singhi, Hritik Bansal, Arian Hosseini, Aditya Grover, Kai-Wei Chang, Marcus Rohrbach, Anna Rohrbach. v1 2025-04-01, v2 2025-10-19. | https://arxiv.org/abs/2504.01005 · código: https://github.com/nishadsinghi/sc-genrm-scaling | COLM 2025 (metadato). | Presupuesto fijo de inferencia; Self-Consistency (SC) vs GenRM (verificación generativa con cadenas CoT); varios modelos/datasets. | Trade-off bajo presupuesto fijo: más soluciones (SC) vs menos soluciones + más verificación (GenRM). SC es más compute-eficiente en la mayoría de presupuestos prácticos; GenRM iguala SC tras hasta ~8x cómputo. Ley de escalado: favorecer escalar generación sobre verificaciones. | Verificación generativa es cara; no prueba verificadores deterministas/simbólicos (relevantes para RELIC). Coste en CPU local puede ser peor. |
| Thinking Hard, Not Smart: Reasoning Models Fail to Ration Test-Time Compute Across Questions — Chenrui Fan, Yize Cheng, Ming Li, Yongyuan Liang, Tianyi Zhou, Soheil Feizi. v1 2026-08-08, v2 2026-08-11. | https://arxiv.org/abs/2608.07968 | Preprint 2026. | Marco "exam-style": presupuesto compartido de tokens entre preguntas de distinta dificultad/valor; modelos de razonamiento abiertos y frontier; también code. | Evidencia negativa: los modelos no racionan bien presupuesto global; comportamiento greedy secuencial (orden de presentación, front-load), insensible a valor/dificultad; empeora con más preguntas. Planificación explícita reparte más parejo pero no prioriza por valor/dificultad. | Setting multi-pregunta (no un solo prompt), pero contradice delegar la política de presupuesto al modelo sin control externo. |
| Fast Inference from Transformers via Speculative Decoding — Yaniv Leviathan, Matan Kalman, Yossi Matias. 2022-11-30. | https://arxiv.org/abs/2211.17192 · enlace de consigna: https://proceedings.mlr.press/v202/leviathan23a.html (NO VERIFICADA por fallo de red/DNS en esta sesión) | ICML 2023 (conocido). | Modelos autoregresivos; draft model barato + verificación paralela; muestreo sin cambiar distribución. | Separa "proponer" (barato) de "verificar" (modelo grande): acepta/rechaza tokens especulativos. Gana cuando subtareas son fáciles para el draft. Mecanismo de control de coste por tasa de aceptación. | Requiere draft compatible; en CPU pura dos modelos pueden anular ganancia; no decide "razonar más", sino "verificar barato". |
| Self-Consistency Improves Chain of Thought Reasoning — Xuezhi Wang et al. 2022. | https://arxiv.org/abs/2203.11171 | Fundacional (ICLR 2023). NO VERIFICADA por fetch en esta sesión (BLOQUEADA ficha completa). | Muestreo múltiple + voto mayoritario. | Baseline de coste lineal en N; mejora por diversidad/agregación sin verificador aprendido. | Gasta cómputo incluso en casos fáciles; errores correlacionados limitan ganancia. |

### Contradicciones / tensión (D2)
- **Más verificación generativa no siempre paga:** D2-2 (SC > GenRM bajo presupuesto práctico) contradice "añadir verificador LLM siempre mejora".
- **El modelo no raciona bien:** D2-3 (2026) muestra falla de asignación global → política externa necesaria.
- **Compute-optimal depende de dificultad (D2-1), pero estimarla es difícil (D2-3).**
- **Determinista vs generativo:** RELIC puede usar verificación simbólica/empírica barata; D2-2 no la evalúa. No intercambiable.
- **Parar ante repetición:** ahorra latencia, pero puede cortar soluciones que habrían llegado después; falta regla calibrada por tarea.

### Hipótesis falsables (D2)
- **H1-D2 (ruteo por señal barata, presupuesto fijo):** Política 2 etapas (1 greedy + verificador determinista; si falla y señal de incertidumbre alta → escalar a k=4; si incertidumbre baja y falla determinista → parar/abstener) logra exactitud no-inferior a Best-of-4 fijo y reduce tokens medios ≥25% en mezcla fácil/difícil.  
  *Falsación (CPU modesta, sin GPU):* replay offline sobre 200-500 ítems con ground truth usando trazas generadas una vez (mismo modelo GGUF pequeño, temp/semillas fijas); simular políticas. Si no-inferioridad falla o ahorro <10%, refutar.
- **H2-D2 (parar por novedad/verificación, no por conteo ciego):** Parar cuando la respuesta nueva es muy similar a anteriores (baja novedad) reduce p95 latencia sin perder >X puntos de exactitud vs k fijo; pero ante verificador determinista fiable, reintentar tras fallo verificado sí aporta más que parar por repetición.  
  *Falsación:* comparar (a) k=4 fijo, (b) parar-por-repetición, (c) parar-por-fallo-verificado en tareas con verificador determinista (JSON/aritmética) vs abiertas; medir exactitud, falsos positivos, tokens, p50/p95.

### Reproducible en CPU modesta
- Simulación de políticas sobre trazas ya generadas (solo CPU, factible).
- Benchmark pequeño con modelo GGUF 1-3B en i5-9400F/i7-6600U + verificador determinista (JSON/schema/regex), midiendo latencia/tokens/exactitud (factible; declarar modelo/cuantización/hilos/longitud).
- Medir coste real (ms/tokens) de verificador determinista vs una generación extra (factible).
- NO VERIFICADA: replicar cifras de Snell/GenRM/Thinking-Hard en modelos frontier (requiere modelos/datasets/escala no disponibles).

## Resultados negativos / riesgo de sesgo
- RegLUT: LUT batched pierde frente a multiply 4-bit en M1 (negativo para "LUT siempre mejor").
- When To Solve (D2-2): GenRM no es compute-óptimo en la mayoría de presupuestos prácticos vs SC.
- Thinking Hard (D2-3): modelos de razonamiento no asignan bien presupuesto global.
- Sesgo posible: BitNet/T-MAC (Microsoft), Pushing the Envelope (Intel), Speculative Decoding (Google) — baselines y hardware pueden favorecer el stack propio.

## Enlaces verificados (HTTP 200 en esta sesión, 2026-12-23)
- https://arxiv.org/abs/2612.08817
- https://arxiv.org/abs/2508.06753
- https://arxiv.org/abs/2502.11880
- https://arxiv.org/abs/2407.00088
- https://arxiv.org/abs/2504.19874
- https://arxiv.org/abs/2502.00527
- https://arxiv.org/abs/2402.02750
- https://arxiv.org/abs/2408.03314
- https://arxiv.org/abs/2504.01005
- https://arxiv.org/abs/2608.07968
- https://arxiv.org/abs/2211.17192
- https://arxiv.org/abs/2302.01318
- https://github.com/microsoft/BitNet

## No verificadas / bloqueadas
- https://proceedings.mlr.press/v202/leviathan23a.html — NO VERIFICADA (fallo de red/DNS en esta sesión). Alternativa verificada: arXiv 2211.17192.
- https://doi.org/10.1145/3689031.3696099 (T-MAC) — DOI no resuelto aquí; aceptación EuroSys 2025 declarada en arXiv.
- https://github.com/microsoft/T-MAC y https://github.com/oadtq/reglut — declarados en papers; contenido no fetch-eado.
- https://arxiv.org/abs/2203.11171 (Self-Consistency) — BLOQUEADA (no fetch en esta sesión).
- Cifra "61–63% de llama.cpp" del PDF RELIC — no medida por este agente (dato de auditoría, no reproducido).
- Detalles experimentales completos (tablas de hardware/modelo/batch/hilos) dentro de los PDFs — BLOQUEADO para extracción completa en esta corrida; se usó abstract + metadatos verificados.
- Búsqueda bibliográfica adicional 2025-2026 (contradicciones fuera de estas refs) — BLOQUEADA (endpoint de búsqueda HTTP 402).

