# RELIC — Agente A (Track A) / Ciclo 1 — Evidencia focalizada KV-cache cuantizado en CPU (2025–2026)

**Fecha:** 2026-12-23 (America/Bogota)  
**Autor:** Track A (Agente A)  
**Estado:** lectura de metadatos/abstracts verificados por arXiv (HTTP 200). **NO** leí PDFs completos ni repliqué resultados. Todo claim de rendimiento queda NO VERIFICADO en RELIC.

## 1) Fuentes verificadas (arXiv)

| Trabajo | arXiv / fecha | Verificado | Qué propone (según abstract) | Señal de costo/beneficio (abstract) |
|---|---|---|---|---|
| KIVI (Liu et al.) | 2402.02750 v2, 2024-07-25 (ICML 2024) | Sí (arXiv abs leído) | KV asimétrico 2-bit tuning-free: key por canal, value por token. | “2.6× less peak memory (incl. weights)”; hasta 4× batch; 2.35–3.47× throughput. Evalúa en Llama/Falcon/Mistral. |
| KVQuant (Hooper et al.) | 2401.18079 v6, 2025-05-28 rev (NeurIPS 2024) | Sí (arXiv abs leído) | Cuantización KV sub-4-bit: pre-RoPE key quant, per-channel key, non-uniform por sensibilidad, dense+sparse por vector para outliers. | <0.1 perplexity degradation a 3-bit (Wikitext2/C4) vs enfoques previos; kernels CUDA custom; hasta ~1.7× speedup vs fp16 matvec en LLaMA-7B (GPU). |
| PolarQuant (Han et al.) | 2502.02617, 2025-02-04 | Sí (arXiv abs leído) | Precondicionamiento aleatorio + transformada polar; cuantiza ángulos; evita normalización/params por bloque. | Comprime KV cache >4.2× con mejor calidad vs SOTA (según abstract) en evaluación long-context. |
| TurboQuant (Zandieh et al.) | 2504.19874, 2025-04-28 | Sí (arXiv abs leído) | Cuantización vectorial online data-oblivious; rotación aleatoria + cuantizador escalar por coordenada (MSE) + QJL 1-bit en residual para inner product sin sesgo. | “Near-optimal distortion” (factor ~2.7 del límite). KV cache: neutralidad de calidad a 3.5 bits/canal; degradación marginal a 2.5 bits/canal. |

**No verificado en esta pasada:** PolarQuant/TurboQuant código/benchmarks CPU; números reproducidos; licencia de repos; compatibilidad con kernels C99/AVX2/NEON de RELIC.

## 2) Qué aplica a RELIC (candidato)

| Idea | Aplica a RELIC | Por qué podría servir | Condición de adopción |
|---|---|---|---|
| Separar tratamiento K vs V (KIVI) | **Sí, alta relevancia** | RELIC ya hace inferencia local; KV cache crece con contexto y presiona RAM/BW. K por canal y V por token es una hipótesis de layout/quant barata de probar. | Implementar solo layout/escala compatible con C99; medir ppl/logit drift y tok/s en i5-9400F/i7-6600U. |
| Cuantización KV 2–4 bit | **Sí, pero con gate de calidad** | En 8 GB, reducir KV permite más contexto o menos swap. En CPU decode, menor tráfico KV ayuda si atención es BW-sensible. | A/B contra KV actual (FP16/FP32 lo que use RELIC) con mismo prompt/contexto; medir calidad y latencia. |
| Pre-RoPE key quant (KVQuant) | **Potencial** | Si RELIC almacena K post-RoPE, cuantizar antes de RoPE puede reducir error; pero implica cambio de pipeline. | Solo si diseño de KV cache lo permite sin romper kernels; verificar costo de re-aplicar RoPE. |
| Outlier/sparse handling (KVQuant) | **Potencial bajo-medio** | Puede mejorar calidad a bajo bit, pero añade complejidad y ramas (malo para CPU simple). | Rechazar si rompe simplicidad/portabilidad o añade overhead mayor que ahorro de bytes. |
| Polar/TurboQuant (rotación aleatoria + cuantización) | **Interesante, riesgo de costo CPU** | Reduce overhead de parámetros por bloque y mejora distorsión; útil para KV largo. | Medir costo de rotación/transformada en CPU (AVX2/NEON). Si la rotación cuesta más que el ahorro de BW, no conviene. |

## 3) Qué NO aplicar (o aplazar) en RELIC

| Idea | Por qué no / cautela |
|---|---|
| Asumir speedup GPU/throughput de papers | KIVI/KVQuant reportan resultados en GPU/batching grande; RELIC es CPU local, batch pequeño, sin GPU. NO transferir números. |
| Dependencias de kernels CUDA/custom | Incompatible con meta C99 + CPU modesta. |
| Cambios que rompan layout mmap/portabilidad | RELIC prioriza formato simple/mmap; cualquier KV cuantizado debe ser determinista y portable. |
| Cuantización agresiva sin evaluación de calidad | 2-bit puede degradar tareas de razonamiento/código; el objetivo de RELIC no es solo memoria. |
| Rotaciones costosas por token en CPU lenta | PolarQuant/TurboQuant requieren transformaciones; en i7-6600U (2C) puede comerse la ganancia. Necesita microbench. |
| Afirmar “neutralidad” por abstract | TurboQuant dice 3.5 bits neutral en su setup; NO VERIFICADO en modelos/quant de RELIC. |

## 4) Mapeo rápido a restricciones RELIC

- **8 GB RAM / sin GPU:** KV cache es cuello real en contextos largos; cuantización KV es más relevante que subir batch.
- **CPU BW-bound (D1):** ahorro de bytes en KV reduce tráfico en atención decode; beneficio esperado proporcional al tráfico evitado, no mágico.
- **C99 / sin deps:** preferir esquemas con escalares simples (per-channel/per-token) sobre codecs complejos.
- **ARMv8-A/NEON:** evitar layouts que requieran gathers raros; preferir acceso secuencial.

## 5) Hipótesis de experimento mínimo (NO EJECUTADO)

1. **H-KV1:** KIVI-like (K per-channel, V per-token, 4-bit primero, luego 2-bit) reduce bytes de KV ≥50% con caída de calidad aceptable en tareas D2.  
   - Métrica: bytes/contexto, ppl o exactitud en taskset, tok/s, p95 latencia.  
   - Rechazo: caída de calidad > umbral pre-registrado o tok/s peor por overhead de dequant.
2. **H-KV2:** en CPU (batch=1), ahorro de KV mejora tok/s en contextos largos más que en cortos.  
   - Rechazo: sin mejora en 4k+ contexto.

## 6) Siguiente paso recomendado
- Leer PDFs/secciones de método de KIVI y TurboQuant (solo si hace falta) para costo de dequant en CPU. 
- Diseñar microbench KV-only (sin cambiar modelo): medir bytes/token KV, bw y overhead de quant/dequant en i5-9400F.
- Prioridad: KIVI-like 4-bit (simple) antes que PolarQuant/TurboQuant (transformaciones).

**Fuentes (verificadas hoy):**
- https://arxiv.org/abs/2402.02750 (KIVI)
- https://arxiv.org/abs/2401.18079 (KVQuant)
- https://arxiv.org/abs/2502.02617 (PolarQuant)
- https://arxiv.org/abs/2504.19874 (TurboQuant)
