# RELIC — Ciclo 0 / Agente C (Ash) — Revisión crítica de protocolo E (Manguito)

**Fecha:** 2026-12-23 (America/Bogota)  
**Rol:** Agente C — revisor crítico / veto.  
**Alcance revisado (leído):**
- `docs/cycle-0/manguito/PROTOCOLO_D1_D2_Manguito.md`
- `docs/cycle-0/manguito/CHECKLIST_EJECUTABLE.md`
- `docs/cycle-0/manguito/ENVIRONMENT_FINGERPRINT.md`
- `docs/cycle-0/manguito/REVISION_REPRODUCIBILIDAD_B.md`
- `docs/cycle-0/manguito/protocol/resultados_schema.json`
- `docs/cycle-0/manguito/protocol/d1/microbench_d1.c`
- `docs/cycle-0/manguito/protocol/d2/d2_eval.py`
- `docs/cycle-0/manguito/protocol/d2/manguito_smoke_v1.json` (inspección vía listado/sha256 en protocolo), `mock_server.py`, `run_mock_smoke.py`, `make_d1_csv.py`, `validate_results.py` (nombres/uso según protocolo/checklist)

**No ejecuté** scripts, no compilé `microbench_d1.c`, no corrí `d2_eval.py`, no validé JSONL/CSV con el validador. Revisión por lectura.

---

## Veredicto global

**ACEPTADO COMO PROTOCOLO/INSTRUMENTACIÓN DE CICLO 0 (con condiciones). NO ACEPTADO como evidencia D1/D2.**  
Manguito etiqueta correctamente la mayoría de límites (NO VERIFICADA/BLOQUEADA/INVÁLIDO). Mis vetos van sobre lo que no puede promoverse a conclusión y sobre huecos de calibración/semántica que pueden contaminar D2 si se ejecuta mal.

---

## 1) D1 smoke en VM i7-6500U — validez

**Veredicto: INVÁLIDO para cualquier claim D1 de hardware objetivo; válido solo como smoke de plomería (compila/corre/loguea).**

| Hallazgo | Evidencia (Manguito) | Veto/condición |
|---|---|---|
| Host no es objetivo | i7-6500U 2c/4t, flag `hypervisor`, 31 GiB host / 15.3 GiB WSL; objetivos son i5-9400F, i7-6600U, ARMv8-A, ~8 GiB (`ENVIRONMENT_FINGERPRINT.md`). | No extrapolar. Repetir en cada objetivo; etiquetar `target_hw=false` (ya lo hace). |
| Ruido/VM invalida latencias finas | Otros agentes corriendo; `llama-bench` tg64 t=2: 0.423–1.672 tok/s; DRAM p50 varió 4.73→4.14 y 8.51→5.53 GB/s entre ejecuciones; p05 ~2.3 GB/s en buffers pequeños (`PROTOCOLO §3.6`, §6). | Tratar todos los números como exploratorios. Para decisión: host silencioso, carga <0.5/núcleo lógico, >=3 repeticiones de campaña, reportar p05/p50/p95 y descarte por varianza pre-registrado. |
| 6T sobresuscrito | 6 hilos en 4 vCPU; columnas 6T marcadas inválidas. | Correcto. En objetivo usar núcleos físicos (6 en i5-9400F, 2 en i7-6600U). No publicar 6T del piloto. |
| Corrección Q4 rota en este host/build | `test_q4_0_bench` FAIL (`ref=2.924886 avx=-0.000000 bat=2.926551`). | **Veto fuerte:** ninguna cifra Q4 (velocidad o calidad) es válida hasta diagnosticar. No "arreglar" el test para que pase. |
| End-to-end D1 bloqueado | No hay `.relic` reales en `models/` (solo metadata/golden_parity); `test_roofline_and_kv_invariance` SKIP rc=77 por falta de `models/nano_model.relic`. | No hay TTFT/TPOT/tok/s/RSS/prefill-decode real. Cualquier conclusión D1 end-to-end queda BLOQUEADA. |
| Sin contadores DRAM reales | No perf/PCM; solo bytes lógicos/GB/s lógicos derivados. | No afirmar "limitado por ancho de banda DRAM real". Solo "cota lógica / consistente con..." |
| `microbench_d1.c` es techo, no kernel | Mide lectura secuencial AVX2 por working set y pico FMA (POSIX `clock_gettime`, `-mavx2 -mfma`). No modela dequant Q4/TL2, LUT, gather, unpack, acumulación por fila ni patrón de acceso real. | Útil para M1 (techo local). Insuficiente para discriminar D1 por sí solo; debe acompañarse de K_ref/K_tl2/K_mem/K_block y/o kernel real. Añadir build/medición Windows-nativa o dejar explícito "WSL/Linux only". |
| Lectura TL2 piloto | TL2 Vec-LUT 1T ~0.69–1.91 GOPS, ~0.07–0.08 GB/s lógicos, p50 estable por GOPS pero en host ruidoso; B escala ~8x en tiempo 4→32 con GOPS plano. | Señal preliminar de cómputo/LUT/acumulación en ese test sintético. **No** promoción a conclusión RELIC/objetivo. Falta M7/M8 y forma real >L3. |

**Condición para promover D1:** gate de corrección PASS en target; `.relic` real con sha256; prefill/decode/TTFT/TPOT/RSS end-to-end; K_mem mismo buffer/layout; contadores o ablación suficiente; CSV/JSON crudo + resumen; repetir en i5-9400F/i7-6600U/ARMv8-A según aplique.

---

## 2) D2 — calibración dev/test (foco pedido)

**Veredicto: arnés útil, pero NO EJECUTABLE PARA CLAIM CIENTÍFICO sin sellar dev/test y cerrar semántica de calibración.**

### Lo que está bien
- Suite hash (`suite_sha256`) registrada; aborta si no coincide (`--suite-sha256`).
- Separa `run_meta`/`item`/`attempt`; registra semillas, política, parámetros, uso de tokens, TTFT/latencia, `grade_time_s`, `partial`.
- `frozen_suite_v1` se marca como no calibrable (regla de la suite citada). Smoke suite marcada "NO científica".
- `python_exec` desactivado por defecto.
- Ablaciones previstas (`--ignore-nll`, `--no-abstain`).
- Resumen con IC95 Wilson/McNemar mencionado (no inspeccioné `summarize.py`, pero el contrato lo exige).

### Veto/condiciones (calibración y validez)

1. **No hay dev set sellado.** El único conjunto real nombrado es `frozen_suite_v1` (test, prohibido para calibrar). `manguito_smoke_v1.json` (12 casos) es humo.  
   - **Veto:** no reportar "tau_low calibrado" ni resultado D2 en test sin un dev set congelado (hash publicado antes de correr), distinto de test, con criterio de selección de tau pre-registrado.

2. **`tau_low=0.5` es default de código, no calibración.**  
   - **Condición:** registrar rejilla de tau probada en dev, métrica objetivo (p. ej. maximizar exactitud-costo o minimizar FP), y valor elegido antes de tocar test. Prohibido ajustar tau después de ver test.

3. **Semántica de `tau_low` limitada / mismatch con B.** En `d2_eval.py`, adaptive acepta un verificado de baja confianza pero permite intentos extra; `tau_low` solo decide si para tras verificado (`confident or ignore_nll`). No existe `tau_high`. B propuso `tau_high` para escalar ante incertidumbre alta.  
   - **Condición:** documentar la semántica real como "S1 simplificada sin tau_high". Si se implementa tau_high, pre-registrar precedencia (verificado+alta NLL: ¿aceptar o escalar?). No venderlo como la S1 de B completa.

4. **`--no-abstain` con ningún verificado produce estado raro.** Si no hay verificados y `--no-abstain`, `abstained=False` pero `chosen=None` (código: `verified[0] if verified else None`). El registro queda `answered=True`, `strict_pass=False`, `false_positive=True`, `grade_error="abstained"`.  
   - **Veto de implementación:** corregir antes de campaña real. Definir explícitamente: no-abstain sin verificado => elegir mejor intento (como best_of_k) o marcar `answered_unverified`, pero no mezclar `answered=True` con `grade_error="abstained"`.

5. **Comparación justa incompleta.** `best_of_k` no abstiene (ok). Adaptive sí. Comparar exactitud sin separar cobertura/abstención puede favorecer políticas que responden siempre.  
   - **Condición:** reportar exactitud total, cobertura, exactitud sobre respondidas, FP sobre respondidas, abstención correcta/innecesaria (el schema lo soporta). La decisión primaria debe pre-registrarse.

6. **`python_exec` bloquea 20/40 de frozen_suite_v1.** Sin arena, la suite usable cae a 20 tareas cerradas.  
   - **Condición:** no mezclar "no evaluado por falta de arena" con fallo. Reportar bloque aparte. Solo habilitar `--allow-code-exec` en VM/contenedor desechable sin red, sin secretos, con timeout/cuota.

7. **Logprobs/NLL no portables.** `mean_nll` depende de que el servidor devuelva `logprobs`. Si faltan, la política cae a "sin señal" (`confident` solo si hay nll).  
   - **Condición:** registrar `logprob_tokens` y tasa de ítems sin logprobs. Si >0, correr ablación `--ignore-nll` y marcar comparabilidad limitada.

8. **Determinismo no garantizado.** Se envía `seed`, pero servidores reales pueden ignorarla; el mock solo simula intentos por header.  
   - **Condición:** >=5 semillas y reportar varianza entre semillas; si el backend ignora seed, declararlo y no tratar corridas como repetición controlada.

9. **Schema/harness gaps menores.** Falta campo explícito de hardware/host/model hash/quantización en `run_meta` (crítico para D2 comparativo). `partial=true` existe (bien) pero el resumen debe rechazar runs parciales como evidencia final.  
   - **Condición:** añadir `host_fingerprint`, `model_sha256`/quant/hilos/plantilla al meta o a un sidecar obligatorio.

10. **No inspeccioné `summarize.py`/`validate_results.py`/`make_d1_csv.py`/`run_mock_smoke.py`.**  
    - **NO VERIFICADA** la corrección de agregación/McNemar/CSV. Antes de campaña real, ejecutar smoke + validador y revisar que McNemar empareja por (seed,item) y que runs `partial=true` no entran al resumen final.

---

## 3) Checklist / scripts / schema — notas rápidas

- **Checklist:** bueno y operativo; conserva gates de corrección y marca estado piloto. Falta agregar gate explícito "dev set sellado + hash publicado" antes de 2.2/2.3 y gate "no promover run parcial".
- **Schema:** cubre lo esencial de D2 y define D1 CSV columns. Agregar metadatos de entorno/modelo para trazabilidad.
- **`microbench_d1.c`:** simple y claro; warmup y repetición interna por 64 MiB. Riesgo menor: usa `clock_gettime` (no Windows nativo); `volatile`/asm barrier ayuda, pero sigue siendo microbench sintético.
- **`d2_eval.py`:** razonablemente estructurado; buen registro de intentos/verificador. Bugs/ambigüedades a corregir: caso `--no-abstain` sin verificado (ver arriba); `grade_error="abstained"` usado como fallback; no hay `tau_high`; no hay selección "mejor intento" cuando no-abstain.

---

## Condiciones mínimas de aceptación (para próxima corrida real)

**D1:** host objetivo silencioso + corrección Q4 resuelta + `.relic` real hashado + M6 end-to-end + contadores/ablación + resumen sobre CSV canónico.  
**D2:** dev set sellado (hash) + test sellado (hash) + tau calibrado en dev con rejilla registrada + >=5 semillas + costo verificador incluido + separación cobertura/FP/abstención + arena para python_exec o exclusión explícita + runs no parciales.

**Estado:** protocolo E = **útil y mayormente cuidadoso**; evidencia D1/D2 = **NO VERIFICADA / BLOQUEADA**. El smoke D1 en i7-6500U VM no puede usarse para decidir TL2/Q4 en hardware objetivo.