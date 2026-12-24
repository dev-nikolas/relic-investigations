# RELIC — Ciclo 0/1 / Agente C (Track C) — Veredicto corto: `H4_STATUS_FINAL.md` + `D1_i5-9400F_CHECKLIST.md`

**Fecha:** 2026-12-23 (America/Bogota)  
**Revisado (repo local):** `C:\Users\Nicolas Pachon\AppData\Local\Temp\opencode\relic-investigations\docs\cycle-0\Track B\H4_STATUS_FINAL.md` (2810 B), `docs/cycle-0/Track B\D1_i5-9400F_CHECKLIST.md` (2293 B).  
**Base de contraste:** artefactos Track B s3/worst-case/EXP/RUN_ON y revisión Track E `REVISION_HARNESS_D2_Track B_ASH.md` (ya revisados; P3 Track C mal contabilizado, S2 Track B sin verificador real). No ejecuté nada.

## Veredicto por ítem

### A) `H4_STATUS_FINAL.md`
| Ítem | Veredicto | Nota |
|---|---|---|
| Estado declarado (INCONCLUSA, sintético, no RELIC/HW real) | **Aprobado** | Honesto; no reclama validación real. |
| Cobertura experimental (S1/S2/S3, 3 semillas, cal/eval, vcost 0/20, worst-case across-seeds) | **Aprobado** | Cubre la rejilla y separación cal/eval. |
| Resultado S2 (accuracy ~igual, ahorro modesto, p95 empeora) | **Aprobado** | Consistente con evidencia sintética revisada. |
| Resultado S3 por-seed (ahorro ~-88 tokens; no generaliza 2/3) | **Aprobado** | Coherente con `s3_sweep_summary.md`. |
| Resultado S3 worst-case acc gate (30/126, ~-15%, p95 ratio 1.71-1.75) | **Aprobado** | Coherente con worst-case CSV/summary. |
| Resultado S3 acc+p95 gate (`max_p95_ratio=1.20` => 0/126) | **Aprobado** | Hallazgo clave; bloquea promoción. |
| Conclusión "inconclusa / negativo útil" | **Condicionado** | Correcta en fondo, pero falta cerrar con gate operativo explícito y etiqueta de invalidez de evidencia ajena (ver correcciones 1-2). |
| "Qué falta (HW real / validación)" | **Condicionado** | Dirección correcta; falta preregistro de p95 como gate duro y harness canónico corregido (corrección 3). |

### B) `D1_i5-9400F_CHECKLIST.md`
| Ítem | Veredicto | Nota |
|---|---|---|
| Objetivo y estado BLOQUEADO | **Aprobado** | Alcance claro (régimen BW/memoria vs cómputo), no ejecutado. |
| Pre-check HW/RAM/OS/compilador/governor + comando hw_info | **Condicionado** | Falta registrar hash binario/fuentes/flags, carga/temperatura/frecuencia y warmup/descartes (corrección 3). |
| Build 3 variantes (gcc/clang/portable) | **Aprobado** | Útil para sensibilidad de compilador. |
| Run 3 corridas por binario, CSV crudo | **Condicionado** | Nombrado inconsistente (`d1_clang.exe`/`d1_portable.exe` compilados pero comandos de run usan `d1_gcc`/`d1_clang` sin sufijo; perf usa `d1_gcc`). Riesgo de ejecutar binario equivocado. |
| Criterio BW/memoria (memcpy vs dot_q4_like_stub, tamaños grandes) | **Condicionado** | Válido solo como microbench; no puede probar H1 causal si working set cabe en LLC ni sin M bytes/token reales (corrección 3). |
| Entrega artefactos + "NO VERIFICADA" sin artefactos | **Aprobado** | Control mínimo de trazabilidad. |

## Veredicto global
- **H4_STATUS_FINAL.md:** **Condicionado** (contenido correcto; falta blindaje de promoción/gate y trazabilidad de evidencia).
- **D1_i5-9400F_CHECKLIST.md:** **Condicionado** (ejecutable como borrador; faltan controles de validez/reproducibilidad y alineación de nombres).

## 3 correcciones máximas (prioridad)
1. **H4: fijar regla de promoción explícita (bloqueante).** Agregar: "NO PROMOVER mientras `max_p95_ratio <= 1.20` falle en worst-case across-seeds (actual: 0/126). Gate de cierre = accuracy no-regresión + p95 dentro de gate + costo verificador real, en 3+ semillas preregistradas; si falla cualquiera => INCONCLUSO/NEGATIVO para promoción". 
2. **H4: etiquetar evidencia y anular soportes contaminados.** Marcar S1/S2/S3 como **SIMULADO (confianza gaussiana, no logprobs/verificador/latencia real)** y añadir: "Replay P3 de Track C no cuenta como evidencia de ahorro (subconteo de coste: 353.25 tok/858.93 s/2.90 intentos real vs 257.85/679.5/2.15 reportado; ver `Track E/REVISION_HARNESS_D2_Track B_ASH.md`). S2 no implementa verificador real."
3. **D1 checklist: cerrar validez/repro.** Agregar ítems obligatorios: hash SHA256 de fuente+binarios+flags+compilador; warmup y descarte preregistrado; reportar mediana/p95/CV por tamaño; registrar governor/freq/temperatura/carga; alinear nombres de binarios en build/run; y nota de invalidez: "si Q4 test falla => NO publicar cifras Q4; si working set <= L3 => NO concluir H1 (solo observación de cache), se requiere M bytes/token real + K_mem/perf en host objetivo".

**No verificado/bloqueado:** no hay corrida real i5-9400F, no hay trazas/logprobs reales, no hay `.relic`/modelo real. No se tocó Antigravity/Teamwork/RELIC Zero.