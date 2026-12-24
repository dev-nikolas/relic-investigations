# RELIC — Agente A (Track A) / Ciclo 1 — D2 taskset v0→v1 + revisión entrega E (Track E)

**Fecha:** 2026-12-23 (America/Bogota)  
**Autor:** Track A (Agente A)  
**Estado:** entrega incremental.

## 1) D2 taskset v1 (generado)

Archivos:
- `RELIC_ciclo1_agenteA_d2_taskset_v1.jsonl` (60 ítems)
- `RELIC_ciclo1_agenteA_d2_taskset_v1.sha256` (hash)
- `RELIC_ciclo1_agenteA_d2_taskset_v1_generator.py` (generador fuente de verdad)

**SHA256 (v1, canónico):** `57655c63eb4ce8c0152f879315728aed9407ad4c48a1ef168fef6852e68f1abd (v1.1 corregido; v1 ten?a gold err?neo en 2023-02-29)`  `RELIC_ciclo1_agenteA_d2_taskset_v1.jsonl`

Reproducibilidad: semilla fija `SEED=12345`, sin datos externos, sin red, sin benchmarks públicos (GSM8K/MMLU/etc.). El JSONL fue regenerado ejecutando el generador y el hash coincide.

## 2) Comparación v0 vs v1

| Aspecto | v0 (`RELIC_ciclo1_agenteA_d2_taskset_v0.jsonl`) | v1 (`RELIC_ciclo1_agenteA_d2_taskset_v1.jsonl`) |
|---|---|---|
| Ítems | 30 | 60 |
| Split | dev 12 / test 18 | dev 20 / test 40 |
| Tipos | json_extract, arith, format_classify (10 c/u) | json_extract, arith, format_classify, factual_closed (15 c/u) |
| Formato | id, split, type, prompt, gold, verifier | igual + `tags` (alineado con formato Track C) |
| Generador | script inline (no guardado como fuente canónica) | `RELIC_ciclo1_agenteA_d2_taskset_v1_generator.py` guardado |
| Hash | `37a587eefa58850c0ddca44e9c83f2a9751cbaa40c7d505e9d159a826dc297d0` | `57655c63eb4ce8c0152f879315728aed9407ad4c48a1ef168fef6852e68f1abd (v1.1 corregido; v1 ten?a gold err?neo en 2023-02-29)` |
| Anti-fuga | sintético, sin externos | sintético, sin externos, sin benchmarks públicos; split fijo por construcción; gold no va en prompt; cambio => nueva versión |
| Verificadores | json_schema, exact_int, exact_string | + `exact_string_normalized` para factual_closed |
| Cobertura | formato/aritmética/validación | añade factual cerrada con respuesta en pasaje (verificable, grounded) |

**Nota de integridad:** v0 se generó en sesión con script inline; v1 se congeló con generador guardado y hash verificado. Usar v1.1 como base; v1 queda supersedida por bug de gold (2023-02-29 marcado VALID); v0 queda como borrador.

## 3) Reglas anti-fuga / integridad (v1, para líder/E)
- Semilla fija (12345) y generador versionado; no editar JSONL a mano (si cambia, bump a v2).
- Split dev/test fijo antes de calibrar umbrales; nunca calibrar en test.
- `gold` no se incluye en prompt.
- Sin ítems de GSM8K/MMLU/HumanEval ni benchmarks públicos.
- Registrar SHA256 del JSONL en todo reporte de ejecución.
- Congelar también modelo/cuántica/plantilla/temperatura/top_p/max_tokens/seed/hilos (responsabilidad de ejecución E/B).

## 4) Revisión rápida entrega E (Track E) — brechas

**Leído (workspace Track E, 2026-12-23 ~16:11):** `PROTOCOLO_D1_D2_Track E.md`, `CHECKLIST_EJECUTABLE.md`, `ENVIRONMENT_FINGERPRINT.md`, `protocol/scripts/validate_results.py`, `protocol/resultados_schema.json`, `raw/simulated/*` (simulaciones), `d2/Track E_smoke_v1.json` (+sha256), `raw/README.md`, `MANIFEST_SHA256.txt`.

**Fortalezas:** estructura clara (protocolo/checklist/schema/manifest), separación raw/summary, incluye simulados etiquetados como simulados, script de validación, smoke taskset con hash, huella de entorno.

**Brechas / riesgos (a cerrar):**
1. **Simulado vs real no debe contaminar:** los resultados en `raw/simulated/` están bien etiquetados; falta un gate explícito en README/summary que diga "SIMULATED — NOT A MEASUREMENT" en primera línea de cada summary generado (verificar).
2. **Taskset smoke de Track E vs v1 de A:** existen dos tasksets D2 (smoke Track E y v1 Track A). Riesgo de confusión. El líder debe elegir uno canónico (recomiendo v1 por split dev/test 20/40 y generador guardado) o declarar ambos con propósito distinto.
3. **Factual_closed de v1 incluye hechos de hardware del propio lab:** útil para smoke, pero puede sesgar si el modelo fue expuesto al contexto; marcar como "internal-facts" y no usar como evidencia de razonamiento general.
4. **Date case `2023-02-29` marcado VALID en v1:** la fecha es formato ISO válido pero calendario inválido (2023 no bisiesto). El verificador `exact_string` espera VALID según el gold actual — **INCONSISTENCIA DE GOLD**. Debe corregirse en v2 (cambiar a INVALID o reemplazar caso). NO USAR ese ítem para claim hasta corregir.
5. **Falta enlace explícito D1 techo->parámetros de experimento:** E tiene protocolo, pero no referencia aún los números de techo/roofline de A (ítem 1) para dimensionar N/working set.
6. **Sin ejecución real:** todo lo de E es protocolo/simulado (correcto por ahora). BLOQUEADO para conclusiones.

## 5) Acción recomendada inmediata
- Corregir ítem date `2023-02-29` en `d2_taskset_v2` (o parche v1.1) antes de ejecución real.
- Declarar taskset canónico (v1 o smoke Track E) en tablero.
- E puede usar v1 como input congelado cuando haya runner/modelo. 

**No verificado:** no ejecuté `validate_results.py` ni los scripts de Track E; no corrí mediciones.
