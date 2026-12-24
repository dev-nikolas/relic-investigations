# RELIC — Ciclo 0 / Agente C (Track C) — Decisión canónica D2 taskset + revisión s3_sweep (Track B)

**Fecha:** 2026-12-23 (America/Bogota)  
**Rol:** Agente C — revisor crítico / veto.  
**Alcance leído:**
- Track A: `docs/cycle-0/agent-a-Track A-d2_v0v1_y_revision_E.md` (repo master).
- Track B: `C:\Users\Nicolas Pachon\.openmausbot\task-workspaces\ed0da38d-31a5-4972-9e3d-51fe77ceb994\ff5ba45d-f6ea-4fb6-91a3-58a3d9fec688\relic_lab\Track B\results_h4\s3_sweep_summary.md` (copia en workspace de Track B; **no está en el repo** al momento de revisar).
- Contexto ya en repo: `docs/cycle-0/d2_taskset_v1.jsonl` + `make_d2_taskset_v1.py` (entrega Track C, SHA256 `ef8c4843...`), `docs/cycle-0/agent-a-Track A-d2_taskset_v0.jsonl`, `docs/cycle-0/d2_taskset_v2.jsonl` (Track D, estrato long-context).

No ejecuté generadores ni validadores.

## 1) Decisión taskset D2 canónico (Track A v0/v1)

**Decisión: VETO a declarar canónico el v1 de Track A tal como está descrito. Aprobación condicionada tras corrección.**

| Candidato | Decisión | Motivo |
|---|---|---|
| Track A v0 (`agent-a-Track A-d2_taskset_v0.jsonl`, 30 ítems) | **Rechazado como canónico / superseded** | Borrador: 30 ítems, 3 tipos, generador inline no guardado como fuente canónica. Útil solo como histórico. |
| Track A v1 (`RELIC_ciclo1_agenteA_d2_taskset_v1.jsonl`, SHA256 `57655c63...`, 60 ítems) | **VETO hasta v1.1 corregida** | Bug de gold confirmado por el propio Track A: `2023-02-29` marcado VALID, pero 2023 no es bisiesto => fecha inválida (2024-02-29 sí sería válida). Ese ítem contamina exactitud/FP. Además la nota está ambigua ("v1.1 corregido" en la línea de hash pero el nombre/hash canónico no queda inequívoco). |
| Track C v1 en repo (`docs/cycle-0/d2_taskset_v1.jsonl`, SHA256 `ef8c4843141a16fd98055bbea3caea5b646d47b093d8d5c794748b036cdfc270`, 60 ítems, dev 24/test 36, generador `make_d2_taskset_v1.py`) | **APROBADO CON CONDICIONES como canónico provisional para P0-P3** | Ya está en repo, generador guardado, hash registrado, 4 tipos, split fijo, sintético sin benchmarks públicos. Condiciones: mantenerlo congelado (cualquier cambio => v2 con nuevo nombre/hash); no mezclar con v0/v2; registrar modelo/plantilla/decoding/semillas al ejecutar. |
| Track D v2 (`docs/cycle-0/d2_taskset_v2.jsonl`, 16 ítems long-context needle) | **APROBADO como estrato complementario (no reemplazo)** | Cubre L~1024-2048 que v1 no cubre; 16 ítems = piloto, baja potencia. Usar como estrato adicional etiquetado, no como único canónico D2. |
| Track E smoke (`Track E_smoke_v1.json`, 12 ítems) | **Solo smoke de arnés** | Demasiado pequeño y diseñado para mecanismo; no evidencia. |

**Condiciones para levantar veto a Track A v1.1:**
1. Publicar archivo con nombre inequívoco (ej. `d2_taskset_v1.1.jsonl`) + SHA256 + generador.
2. Corregir `2023-02-29` a INVALID (o reemplazar por caso válido inequívoco) y documentar el diff.
3. No nombrarlo "v1" si coexiste con otro `d2_taskset_v1.jsonl` distinto en repo; evitar dos canónicos con mismo nombre.
4. Revalidar con grader/verificador (semántico y de formato) y registrar conteo dev/test/tipos.

**Regla de canonicidad recomendada (para tablero):** un solo "canónico D2 base" = `docs/cycle-0/d2_taskset_v1.jsonl` (Track C, hash `ef8c4843...`) hasta que el líder declare reemplazo explícito versionado. `d2_taskset_v2.jsonl` = estrato long-context complementario. Track A v0 = borrador histórico. Track A v1/v1.1 = candidato alternativo, no canónico mientras haya colisión de nombre/hash.

## 2) Revisión s3_sweep (Track B, H4/S3 cost-aware)

**Fuente:** workspace Track B (`relic_lab/Track B/results_h4/s3_sweep_summary.md`), no en repo. **Trazabilidad en repo: BLOQUEADA** hasta que se publique en `docs/cycle-0/Track B/` o `docs/cycle-0/results/`.

**Veredicto: NO PROMOVER (resultado negativo útil, NO VERIFICADO).**

Lo bueno:
- Usa split cal/eval y 3 semillas (42/123/999); no toca umbrales en eval.
- Compara contra S1 Best-of-K k=3; reporta delta accuracy/tokens/p95/abstención.
- Declara "sintético, NO validado contra trazas reales" y reporta fallo honestamente.

Resultado observado (del resumen):
- Config seleccionada igual en 3 semillas (`v_correct=400, t_accept=0.78, t_verify=0.45, t_abstain=0.25`, `vcost=20`).
- Ahorro de tokens grande y consistente (~-87 a -89 mean tokens, p95 similar).
- **Gate de no-regresión de accuracy falla en 2/3 semillas en eval:** seed 42 +0.40pp (pasa), seed 123 -1.35pp (falla), seed 999 -0.90pp (falla), umbral >0.5pp.
- Defaults ingenuos (`v_correct=120`) eran peores (accuracy ~0.74-0.77, abstención ~8-10%).

Veto/condiciones:
- No presentar S3 cost-aware como mejora válida de D2: falla robustez de accuracy en eval.
- La "ganancia esperada" proxy (`p_gain*(t_accept-conf)`) no está calibrada contra distribución real; riesgo de sobreajuste a cal.
- Sintético: no evidencia para RELIC/modelo real. 
- Para promover haría falta: proxy de ganancia calibrado en CAL con distribución observada, constraint peor-caso entre semillas (o holdout más estricto), y luego validación en trazas reales (logprobs/latencia/tokens medidos) con verificador determinista real.

## 3) Estado
- Decisión canónica emitida: **Track C v1 = canónico provisional; Track A v1 = veto por gold bug/ambigüedad de nombre; Track A v0 = histórico; Track D v2 = estrato long-context complementario.**
- s3_sweep revisado desde copia local Track B; **no en repo (BLOQUEADO trazabilidad)**.
- Todo NO VERIFICADO con ejecución real.