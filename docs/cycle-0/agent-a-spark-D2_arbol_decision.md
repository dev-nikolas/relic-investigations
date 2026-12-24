# RELIC — Agente A (Track A) / Ciclo 1 — D2 árbol de decisión práctico (escalar / verificar / abstenerse)

**Fecha:** 2026-12-23 (America/Bogota)  
**Autor:** Track A (Agente A)  
**Estado:** entrega incremental (ítem 3). Síntesis práctica basada en literatura verificada en ciclo 0 + restricciones RELIC. NO VALIDADA con benchmark local.  
**Objetivo:** decidir cuándo gastar cómputo extra en razonamiento local sin dañar latencia ni precisión, en CPU modesta (i5-9400F / i7-6600U / ARMv8-A).

## 0) Base y límites
- **Literatura de soporte (ciclo 0, metadatos arXiv verificados HTTP 200 el 2026-12-23):** Snell et al., *Scaling LLM Test-Time Compute Optimally can be More Effective than Scaling Model Parameters* (arXiv:2408.03314, 2024) — test-time compute scaling / dificultad; Wang et al., *Self-Consistency Improves Chain of Thought Reasoning in Language Models* (arXiv:2203.11171, 2022) — muestreo+voto; Lightman et al., *Let's Verify Step by Step* (arXiv:2305.20050, 2023) — verificación por pasos (costosa de entrenar; usar aquí solo como principio: verificador > más muestras a ciegas). Cobbe et al., *Training Verifiers to Solve Math Word Problems* (arXiv:2110.14168, 2021) — verificador/selección. (Principios usados; números de papers no se transfieren a RELIC sin medir.)
- **Restricción RELIC:** local-first, sin GPU, CPU modesta, C99. El costo marginal dominante en decode es tiempo lineal en tokens generados (BW-bound, ver ítem D1). Por tanto: **1 token extra ≈ costo extra casi lineal**.
- **No verificado:** ganancias reales en los modelos/tareas de RELIC; umbrales; calibración.

## 1) Señales baratas (disponibles en runtime local)

| Señal | Costo | Cómo se obtiene | Qué indica | Riesgo |
|---|---:|---|---|---|
| S1. Verificador determinista | muy bajo (ms) | parser JSON, compilador/sandbox sintaxis, regex, test unitario, igualdad numérica | corrección objetiva en tareas estructuradas | no existe para tareas abiertas |
| S2. Incertidumbre de salida | bajo | NLL medio por token, entropía top-k, margen top1-top2 (ya en governor RELIC) | ambigüedad del modelo | mal calibrada en modelos pequeños; overconfident errors |
| S3. Novedad/consenso entre intentos | medio | distancia de edición normalizada / igualdad canónica entre k respuestas | si más muestreo aporta diversidad útil | caro si k grande; similitud superficial |
| S4. Tipo de tarea / riesgo | nulo (metadato) | clasificador de ruta (código/JSON/matemática/abierta) | si hay verificador y costo de error | mala clasificación enruta mal |
| S5. Presupuesto restante | nulo | tokens/tiempo ya gastados vs límite | si conviene seguir | incentivo a cortar tarde o temprano |

## 2) Árbol de decisión (práctico, CPU modesta)

**Entrada por consulta:** `tarea`, `presupuesto_tokens_max`, `presupuesto_ms_max`, `verificador V` (o ninguno), `k_max` (<=4 por defecto RELIC).

1. **Clasificar tarea (S4).**
   - Si tiene verificador determinista fuerte (JSON/schema, código compilable/tests, aritmética exacta, formato): `modo = VERIFICABLE`.
   - Si no hay verificador: `modo = ABIERTO`.

2. **Intento base (siempre).** Generar 1 respuesta greedy/decode normal (k=1). Registrar S2 (NLL/margen) y costo.
   - Costo: `C1 = tokens_1 * t_tok + t_prefill`.

3. **Verificar (si VERIFICABLE).** Ejecutar V.
   - **V = PASS:** **ACEPTAR**. (No escalar; ahorro máximo.)
   - **V = FAIL y error reparable** (JSON mal cerrado, typo de formato, firma incorrecta, error de compilación localizable): ir a 4.
   - **V = FAIL y error no reparable/no localizable:** ir a 5.
   - **V = UNKNOWN / sin verificador ejecutable:** ir a 6 (nunca tratar UNKNOWN como PASS).

4. **Reparación acotada (1 intento).** Re-prompt con el error concreto del verificador (no "intenta otra vez" ciego).
   - Si PASS: **ACEPTAR**.
   - Si FAIL: ir a 5.
   - Costo extra: `<= C1` (normalmente menor por contexto corto de reparación).

5. **Escalado acotado (solo si la señal lo justifica).**
   - Condición para escalar: `(S2 ambiguo: margen bajo o NLL alto) AND (presupuesto restante >= 1 intento) AND (intentos < k_max)`.
   - Generar 1 muestra adicional (temperatura moderada; distinta seed). Verificar cada una.
   - Si alguna PASS: **ACEPTAR** la primera PASS (o la de menor NLL entre PASS).
   - Si ninguna PASS pero respuestas convergen (S3 alta similitud) y V falla igual: ir a 7.
   - Si ninguna PASS pero respuestas divergen (S3 baja): permitir 1 intento más solo si presupuesto lo permite; si no, ir a 7.
   - **Límite duro:** no más de `k_max` generaciones totales ni más de `presupuesto_ms_max`.

6. **Modo ABIERTO (sin verificador).**
   - Si S2 confianza alta (margen alto / NLL bajo) y tarea de bajo riesgo: **ACEPTAR con etiqueta `no verificado`**.
   - Si S2 ambiguo y presupuesto permite: generar 2da muestra; si S3 alta convergencia => **ACEPTAR con etiqueta `consenso no verificado`**.
   - Si S3 baja (respuestas distintas) o S2 muy incierto: **ABSTENER / pedir aclaración / mostrar incertidumbre**. No inventar certeza.
   - Nunca escalar >2 intentos sin verificador (costo crece, precisión no garantizada).

7. **Abstención segura.** Devolver mejor intento + estado explícito: `NO VERIFICADO` / `sin solución verificada dentro del presupuesto`. No presentar como correcto.

## 3) Costos en CPU modesta (modelo de orden de magnitud)

Supuesto: decode BW-bound; costo ~ lineal con tokens generados. Sea `t_tok` = ms/token efectivo (depende de modelo, cuant, CPU; ver D1).

| Política | Generaciones | Tokens extra (rel.) | Latencia extra (rel.) | Cuándo vale la pena | Riesgo |
|---|---:|---:|---:|---|---|
| Greedy (P0) | 1 | 1.0× | 1.0× | default; tareas fáciles | falla en tareas ambigüas |
| Greedy + verificador | 1 + V | 1.0× + ε | 1.0× + ε | siempre que V exista | V incompleto => falsos PASS |
| + 1 reparación dirigida | 2 | ~1.3–1.8× | ~1.3–1.8× | error de formato/localizable | bucle si reparación no ataca causa |
| Best-of-k fijo (k=4) | 4 | 4.0× | 4.0× (o menos si paralelizable en prefill; decode no) | tareas con verificador y alta varianza útil | 4× latencia; puede no mejorar |
| Gate + escalado acotado (este árbol) | 1–3 típico | 1.0–2.2× típico | 1.0–2.2× típico | mezcla de dificultades | requiere calibración S2/S3 |

**Nota CPU modesta:** en i7-6600U (2C/4T, 15W) el presupuesto de tiempo p95 importa más que en i5-9400F; `k_max` recomendado 2 (no 4). En i5-9400F puede usarse k_max=3. RPi4: k_max=2 y límites de tokens agresivos. (Valores NO CALIBRADOS; requieren medición.)

## 4) Casos donde "parar ante errores repetidos" FALLA

La heurística "si falló 2 veces, para" es peligrosa en estos casos:

| Caso | Por qué falla parar | Señal de que era rescatable | Mitigación |
|---|---|---|---|
| **Error de formato, no de contenido** (JSON inválido, fences, coma final) | el modelo sabe la respuesta pero falla la serialización; reintento/reparación dirigida lo arregla | V indica error sintáctico localizable; contenido semántico cercano al gold | 1 reparación dirigida con el error del parser (no parar) |
| **No determinismo útil de muestreo** (tarea con varias rutas de solución) | el primer intento tomó ruta mala; una muestra distinta puede acertar | S2 alta incertidumbre + V FAIL pero error distinto al anterior | permitir 1-2 muestras más si error cambia (diversidad real) |
| **Verificador incompleto / falso negativo** | V rechaza respuesta correcta por regla estrecha | respuesta cambia poco y parece satisfacer intención; V falla por criterio accesorio | registrar `near-pass`; revisión humana/segunda regla; no contar como falla de modelo |
| **Error transitorio de herramienta** (sandbox timeout, OOM, path) | la respuesta puede estar bien; falló la ejecución | código de error de infraestructura, no del output | reintentar ejecución 1 vez; separar FAIL de INFRA_ERROR |
| **Problemas multi-paso donde el primer fallo revela restricción** | el fallo trae información útil para la reparación | el error 2 es distinto y más cercano a PASS que el 1 | aceptar reparación si `dist(error_{i+1}, PASS) < dist(error_i, PASS)`; parar solo si mismo error se repite |
| **Búsqueda con espacio grande y pocos intentos** (puzzles, pruebas) | k pequeño no cubre; parar confunde "no encontrado" con "imposible" | diversidad alta entre intentos, ninguno repite exactamente | abstener con "no encontrado en k intentos", no afirmar imposibilidad |

**Regla de parada segura (reemplazo):** parar solo cuando (a) se alcanza presupuesto, o (b) el mismo error verificado se repite tras reparación dirigida (mismo fallo canónico, no solo mismo texto), o (c) S3 converge y V falla sin señal de reparabilidad. **Nunca** parar solo por "contador de fallos >= 2" sin clasificar el fallo.

## 5) Criterios de aceptación (para experimento futuro, D2)
- Medir en conjunto congelado (dev/test separados) con verificador determinista.
- Aceptar política si: `accuracy >= baseline_best_of_k - 1.0 pp` y `tokens_medios <= 0.90 * baseline_best_of_k` y `false_positive <= baseline + 2.0 pp`.
- Rechazar si ahorro de tokens viene con caída de accuracy fuera de ruido o si abstención oculta errores.
- Reportar: accuracy, FP, tokens, p50/p95 ms, rescue_rate, tasa de abstención, por tipo de tarea.

## 6) Fuentes
- Snell et al. 2024, arXiv:2408.03314 (Scaling LLM Test-Time Compute Optimally...) — verificado metadato HTTP 200 en ciclo 0.
- Wang et al. 2022, arXiv:2203.11171 (Self-Consistency...) — verificado metadato HTTP 200 en ciclo 0.
- Lightman et al. 2023, arXiv:2305.20050 (Let's Verify Step by Step) — referencia de principio; NO re-verificado por HTTP en esta sesión.
- Cobbe et al. 2021, arXiv:2110.14168 (Training Verifiers to Solve Math Word Problems) — referencia de principio; NO re-verificado por HTTP en esta sesión.
- RELIC ciclo 0 Agente A: `RELIC_ciclo0_agenteA_spark.md` (este workspace). 
- D1 techo/roofline: `RELIC_ciclo1_agenteA_D1_techo_roofline.md` (ítem 1). 

**No verificado:** transferencia de resultados de papers a Qwen2.5 1.5B/0.5B cuantizado en CPU; umbrales de NLL/margen; tasas de rescue reales en tareas RELIC.
