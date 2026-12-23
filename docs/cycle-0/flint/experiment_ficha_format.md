# Formato de ficha de experimento (RELIC lab)

Propósito: registrar cada experimento de forma preregistrable y auditable. La ficha se completa **antes** de medir (criterio de éxito/rechazo) y se cierra **después** con resultados crudos y veredicto.

Plantilla canónica: `experiment_ficha_template.yaml` (este directorio).

## Campos obligatorios (no ejecutar sin ellos)

| Campo | Por qué es obligatorio |
|---|---|
| `id`, `titulo`, `fecha`, `responsable` | trazabilidad |
| `problema` + `relacion_relic.hipotesis_ids` | conecta el experimento con D1/D2/Hn |
| `formulacion` + `alternativas_comparadas` | obliga a comparar (incluye baseline simple) |
| `prediccion` | hace la hipótesis falsable |
| `criterio_exito` / `criterio_rechazo` / `criterio_inconcluso` | preregistro; evita mover la portería |
| `baseline` (modelo, cuantización, hardware real, versión, hilos/batch/longitud) | comparación justa |
| `semillas` (lista explícita) | reproducibilidad |
| `protocolo` (warmup, repeticiones, comandos, variable independiente) | reproducción independiente |
| `metricas` (rendimiento, recursos, calidad, numérica) | evita microbenchmark como victoria total |
| `resultados_crudos.artefactos` | evidencia, no narrativa |
| `objeciones_criticas` (Agente C) | revisión independiente |
| `veredicto` + `justificacion_veredicto` | cierre honesto |

## Valores de veredicto (cerrados)

- `VALIDADA_EN_CONDICIONES_LIMITADAS` — pasa criterio de éxito en las condiciones declaradas; no generalizar fuera de ellas.
- `REFUTADA` — falla criterio de rechazo o la predicción no se cumple.
- `INCONCLUSA` — señal insuficiente / dentro del ruido / falta control.
- `BLOQUEADA` — no se pudo ejecutar (HW, aislamiento, dependencia).
- `PENDIENTE` — aún no ejecutada.

## Reglas de higiene

- No ajustar sobre la colección final de prueba.
- Si no se ejecutó: marcar `BLOQUEADA` o `NO VERIFICADA`, nunca "funciona".
- Registrar regresiones aunque el promedio mejore.
- Una propuesta pasa a candidata de integración solo si: mecanismo explicado, prueba reproducible, mejora real bajo presupuesto, corrección preservada, revisión independiente.
- No tocar rama/config de Antigravity/Teamwork; aislar en directorio experimental.

## Ejemplo mínimo (MD, para notas rápidas)

```md
# EXP-20261223-D1-memcpy-vs-dot
- Estado: PENDIENTE
- Hipótesis: H1 (D1)
- Baseline: memcpy + dot FP32 escalar, mismo host, -O2, 1 hilo, warmup 3, 200 reps
- Semillas: [42,123,999] (N/A para microbench determinista; fijar afinidad/CPU governor)
- Métricas: GB/s mediana/p95, ns/elem, bytes/token modelo
- Criterio éxito: el modelo BW (bytes/token / GB/s) predice tok/s decode dentro de ±15%
- Criterio rechazo: predicción BW falla y contadores muestran cómputo-bound
- Veredicto: PENDIENTE (NO VERIFICADO en HW objetivo)
```
