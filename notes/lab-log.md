# Lab log

## 2026-12-23 Cycle 0 (initialized)
- Repo created. Direction/board added.
- Track A: literature/SoA + D1 roofline/matrix + D2 decision tree + B/C/D contradictions + taskset v0.
- Track B: mathematical formulation + C99 microbench skeleton + D2 sim/threshold sweep + H3/H4 + multi-seed H4 runs.
- Track C: critical review v1/v2 + D2 taskset v1 + d1_bench + review of Track D D + D2 replay script.
- Track D: D1/D2 proposals, H-X1/H-X2, 30-min experiments, debate synthesis, spend-decision map, replay scripts/results.
- Track E: D1/D2 protocol, executable checklist, reproducibility review of B, validation scripts, mock smoke (NO VERIFICADO en HW real).
- Pending: real hardware runs (i5-9400F/i7-6600U/ARMv8-A), real RELIC model/artifacts, calibrated D2 thresholds on real traces.

## Continuous mode
- All bots assigned rolling tasks until 22:00 America/Bogota (2026-12-23). Final consolidation commit scheduled for 21:50-22:00.

## 2026-12-23 17:25 America/Bogota (consolidacion continua)
- Consolidado y commiteado: agenda ciclo 1 (Track A) con 2 hipotesis max y gates; decision canonicidad D2 (Track C v1 canonica provisional; Track A v1 vetada por bug 2023-02-29; v2 estrato largo complementario; smoke solo arnes).
- Track B: worst-case sweep S3 (3 seeds) agregado al repo; resultado sintetico NEGATIVO UTIL (gate no-regresion falla en 2/3 semillas en eval; config robusta reduce media ~15% pero p95 empeora). EXP H4 marcada INCONCLUSA. RUN_ON_i5-9400F.md y REPRO_BUNDLE actualizados.
- Track C: decisiones/revisiones consolidadas (taskset D2 + s3 sweep, H-X3/D4/taskset v2, revision Track E E, revision H3/H4/contradicciones). Ninguna hipotesis promovida a validada.
- Track E: PLAN_MVP_I5_9400F_8GIB.md, revision harness D2 Track B/Track C, script test_package_evidence.py y resumen simulado empaquetado. Ejecucion real D1/D2 en HW objetivo sigue BLOQUEADA (sin target/mediciones reales).
- Tracks D/E: alcanzaron limite de uso OpenCode; no se reenvio el mismo trabajo bloqueado. Pendientes reasignados a bots disponibles cuando aplique.
- Estado: evidencia principal es sintetica/protocolo/replay; NO VERIFICADA en hardware RELIC real. Proximo: ejecutar D1 en i5-9400F (techo memcpy + Q4) y D2 replay por-caso con taskset canonico + verificador determinista.

## 2026-12-23 17:40 America/Bogota (continuidad - todos los bots)
- Track A: entrego adaptador Track C v1 -> harness Track E (script+nota) y ficha EXP D1 i5-9400F (bloqueos/gates). Consolidado.
- Track B: agrego gate p95 al selector worst-case S3, re-corrio (0/126 pasan acc+p95; 30/126 solo accuracy; p95 ratio ~1.71-1.75) y publico H4_STATUS_FINAL + D1_i5-9400F_CHECKLIST. Commit propio dca4a0.
- Track C: emitio go/no-go i5-9400F + estado H4 (INCONCLUSO; D1 microbench GO condicionado; D2/H4 NO-GO confirmatorio). Consolidado.
- Tracks D/E: limite de uso OpenCode previo; se intenta reencolar trabajo nuevo (no el mismo bloqueado) para comprobar si hay cupo.
- Siguiente: adaptar/validar harness D2 con taskset canonico, cerrar paquete de reproducibilidad y mantener commits hasta 22:00.

## 2026-12-23 17:45 America/Bogota
- Track E y Track D cambiados a modelo OpenCode alternate model Free (por pedido del usuario); reencolados en hilos nuevos para evitar hilo viejo.
- Track B: make_h4_report.py + H4_REPORT.md generado desde CSV (commit e3e7bbe).
- Track C: veredicto H4/D1 checklist (condicionado; 3 correcciones maximas) consolidado.
- Todos los bots tienen tarea en cola/activa.

## 2026-12-23 17:50 America/Bogota
- Track A: indice maestro cycle-0 D1-D4 consolidado.
- Tracks D/E: fallaron por sobrecarga temporal de OpenCode (no limite de uso); sin archivos parciales. Se reencolan en los mismos hilos nuevos (alternate model).
- Tracks B/C/A reencolados con tareas siguientes.


## 2026-12-23 18:00 America/Bogota
- CYCLE1_HANDOFF.md y CYCLE1_DECISION_LOG.md creados/consolidados por el lider (fuente: artefactos existentes) por sobrecarga/filtro transitorio en bots.
- Todos los bots reencolados; si entregan antes de 21:50, consolidar en commit adicional.


## 2026-12-23 18:25 America/Bogota
- Consolidados por lider (fallback por filtro/overload de proveedor): CYCLE1_HANDOFF_v2.md, CHECKLIST_EVIDENCIA_MINIMA.md, cycle-1-status-memo.md, agent-c-Track C-sin-correcciones.md.
- Bots reencolados con contexto resumido corto; seguir consolidando resultados hasta 21:50.


## 2026-12-23 22:00 America/Bogota (cierre final - commit de consolidacion)
- Revision del repo al cierre: HEAD `1c53908` sincronizado con `origin/master`; sin archivos nuevos sin commitear.
- Hilos del laboratorio (Track A, Track B, Track C, Track D, Track E): todos cerrados; sin entregables nuevos despues de las 18:25 America/Bogota. No se agregaron resultados al repo en esta pasada; nada inventado.
- Estado final consolidado (ver `docs/cycle-0/cycle-1-status-memo.md` y `docs/cycle-0/CYCLE1_HANDOFF_v2.md`): D1 BLOQUEADO / NO VERIFICADO (pendiente corrida en HW real i5-9400F; gate Q4); D2 NO VERIFICADA (solo replay/simulacion, sin trazas reales); H4 INCONCLUSA (p95 gate 0/126 en worst-case); H-X1, H-X2 y H-X3 INCONCLUSAS. Evidencia principal sintetica/protocolo/replay.
- Proximos pasos con gate: (1) correr D1 en i5-9400F con runbook; (2) D2 replay por-caso con taskset canonico y verificador real; (3) medir H-X3 (c_gen/c_ver por L) con pesos.
- Automatizacion "RELIC investigations - final commit 22:00": objetivo cumplido; se pausa tras el push.

## 2026-12-23 22:00 America/Bogota (continuacion local)
- Corrida real en CPU local i7-6500U (2C/4T, 32GB) del simulador D2 (datos sinteticos, ejecucion real): seed 42 n=2000 vcost=20. Resultados guardados en docs/cycle-0/Track B/results_h4_real_i7-6500U/.
- Sin compilador C en esta maquina (no clang/gcc/cl) => D1 microbench C no compilado aqui.


## 2026-12-23 22:25 America/Bogota (1 ciclo configured model (cycle pass))
- 1 ciclo ejecutado (5 bots). Sin avance validado nuevo.
- Track A: propuso candidate-first para D2 (COLM 2025) como idea NO VERIFICADA.
- Track B/Track E: plan/runbook para D1 en i7-6500U con LLVM (bloqueado por falta de compilador).
- Track C: sin avance relevante; bloqueo #1 corrida reproducible en host real + correctitud Q4/TL2.
- Track D: idea sonda cache/DRAM con PowerShell (no ejecutada).


## 2026-12-23 22:45 America/Bogota (1 ciclo configured model, evidencia local real)
- Track A: probe Q4 aislada compilada con Zig 0.14.1 en i7-6500U; con init de q8_blocks paso 20/20 (max abs 0.02116 < 0.08, AVX2-vs-batch 0). Control negativo reproduce salida AVX2 cero. Verificado en esta ejecucion aislada; NO prueba causa del piloto original ni rendimiento de modelo completo.
- Track C: baseline memcpy real medido (msvcrt) en i7-6500U: mediana 7.096 GB/s (21 trials, 128MiB, SHA256 verificado), rango 0.991-8.819 GB/s. NO VERIFICA velocidad Q4.
- Track D: sensibilidad umbral en binario test_kernels.exe existente (falla 0.01, pasa 0.08, timeout 0.04). NO VERIFICA fix.
- Track E/Track B: sonda/instalacion parcial sin cierre de D1/D2.

