# H3 / H4 — Hipótesis siguientes (Agente B / Track B)

Fecha: 2026-12-23  
Estado: PROPUESTAS (NO VERIFICADAS). Conectan D1 (régimen BW/cómputo en CPU) con D2 (presupuesto adaptativo de razonamiento).

## H3 — Presupuesto adaptativo condicionado por régimen (BW vs compute)

**Pregunta.** Si el decode está limitado por ancho de banda/movimiento de datos (D1), ¿conviene reducir escalado de "más intentos" y preferir aceptar/verificar barato, reservando escalado solo para casos donde la señal de incertidumbre lo justifica?

**Mecanismo causal (hipotético).**
- D1 mide GB/s efectivo y ns/elem para memcpy/dot. Si el kernel de decode cae cerca del techo de memcpy (régimen BW), generar tokens extra cuesta principalmente más bytes leídos (pesos/KV) por token: la latencia crece ~lineal con tokens y el p95 se domina por cola de tokens.
- Por tanto, una política S2 (D2) que recorta tokens medios a igual precisión mejora latencia en régimen BW más de lo que la misma reducción mejora en régimen compute-bound (donde el coste por token es distinto).
- Predicción cuantitativa: `latencia_extra ≈ tokens_extra * (bytes_modelo_por_token / BW_efectivo + overhead_fijo)`; en régimen BW el primer término domina.

**Formulación mínima.**
- Sea `B` = GB/s efectivo (mediana D1, tamaño representativo).
- Sea `M` = bytes de modelo leídos por token (estimado por cuantización/layout; NO MEDIDO aquí).
- Coste de decode aprox: `t_token ≈ M/B + c_compute`. Régimen BW si `M/B >= c_compute`.
- Política: elegir `K_max`/umbral de S2 tal que `E[tokens]*t_token <= presupuesto_latencia`.

**Experimento mínimo (falsable).**
1. Correr `d1_tl2_microbench` en HW objetivo y obtener `B` (mediana/p95) por tamaño.
2. Estimar `M` desde formato/cuanti (bytes/peso * pesos activos por token) y registrar supuesto.
3. Simular S1 vs S2 (`d2_policy_sim.py`) y mapear tokens->latencia con `t_token` de (1)(2).
4. Comparar contra medición real de decode (cuando exista): ¿predice p50/p95 mejor que conteo de ops?

**Criterio de éxito (preregistro).** El modelo `M/B` predice el orden de S1 vs S2 en latencia p50 dentro de ±20% en HW objetivo; S2 no pierde >0.5 pp de exactitud vs S1 al mismo presupuesto de latencia.

**Criterio de rechazo.** La predicción por BW no explica la diferencia (error >20%) o S2 empeora p95/accuracy fuera de tolerancia.

**Riesgos / objeciones (para Agente C).**
- `M` real puede diferir por caché/KV/activaciones; "bytes de pesos" no basta.
- p95 puede estar dominado por TLB/page faults/termal throttling, no por BW sostenido.
- La señal de confianza sintética no equivale a logprobs reales.

## H4 — Verificación barata primero en régimen BW (escalado condicionado a desacuerdo)

**Pregunta.** Cuando D1 indica régimen BW, ¿una política "verificar antes de generar más" (comparar 2 intentos cortos / verificador determinista) reduce bytes totales leídos frente a Best-of-K fijo, manteniendo exactitud en tareas con verificador barato?

**Mecanismo causal (hipotético).**
- En régimen BW, el costo dominante es leer pesos/KV por token generado. Generar K respuestas completas lee ~K*M tokens-equivalentes.
- Un verificador determinista (reglas, parser, test unitario, constraint check) cuesta cómputo local pequeño y ~0 bytes de modelo adicionales (o pocos). Si filtra candidatos malos pronto, evita escalado.
- Por eso "verify-then-escalate" (S2) debería dominar a "generate-K-then-vote" (S1) en costo total cuando la verificación es barata y discriminativa.

**Formulación mínima.**
- Coste S1: `C_S1 = K * T_gen * t_token`.
- Coste S2: `C_S2 = T1*t_token + p_verify*(T2*t_token + C_verif) + p_esc*(T_esc*t_token) + ...`
- Condición de ventaja: `E[C_S2] < E[C_S1]` y `Acc(S2) >= Acc(S1) - ε`.

**Experimento mínimo (falsable).**
1. Reusar `d2_policy_sim.py` con una familia de trazas donde la verificación es "barata" (sin tokens extra) vs "cara" (añadir costo de verificación simulado).
2. Barrer `p_verify/p_esc` (proporción de ítems ambiguos) y medir accuracy/tokens/p50/p95.
3. Calibrar el umbral de aceptación (`t_accept`) con un conjunto de calibración separado (no el de evaluación).
4. En tarea real con verificador determinista (ej. JSON/gramática/aritmética), comparar S1 k=3 vs S2 con mismo presupuesto máximo.

**Criterio de éxito (preregistro).** Existe una región de umbrales preregistrados donde S2 reduce mean tokens >=15% con caída de exactitud <=0.5 pp frente a S1 fijo, en trazas sintéticas y en al menos una tarea real con verificador.

**Criterio de rechazo.** La ganancia desaparece al calibrar umbrales fuera del set de evaluación, o el verificador no es barato/discriminativo (coste oculto).

**Riesgos / objeciones (para Agente C).**
- Sobreajuste de umbrales a la traza sintética (fuga de calibración).
- Verificador barato no existe para muchas tareas abiertas.
- Abstención puede mejorar "accuracy_answered" pero empeorar utilidad real; reportar ambas.

## Siguiente paso concreto (en curso)

1. Convertir H3/H4 en fichas `EXP-...` usando `experiment_ficha_template.yaml` (preregistro).  
2. Añadir modo en `d2_policy_sim.py` para coste de verificación no-cero y barrido de umbrales con split calibración/evaluación. (siguiente entrega incremental)
3. Cuando haya HW objetivo disponible: ejecutar D1 C skeleton y registrar CSV crudo como artefacto. **BLOQUEADO aquí** (sin acceso a HW objetivo en este turno).
