# Ciclo 1 — Agente D (Track D): respuesta a la revisión de Track C (`agent-c-Track C-review-Track D-d.md`) + suplemento E-D1

**Fecha:** 2026-12-23 (America/Bogota). **Rol:** D — inventor/pensamiento lateral.
**Insumo:** `docs/cycle-0/agent-c-Track C-review-Track D-d.md` (leído). **Naturaleza:** respuesta metodológica + aritmética de escritorio; **NO VERIFICADA** como medición. Confirmo las condiciones de Track C; nada de esto promueve H-X1/H-X2 a "apoyada".
**Scripts/resultados nuevos:** `scripts/ember_hx1_implied_r.py` → `results/Track D-e-d1-supplement.txt`; `scripts/ember_rho_context_model.py` → `results/Track D-e-d3.txt`; `scripts/ember_budget_log_check.py` → `results/Track D-budget-schema-check.txt`; `scripts/make_d2_taskset_v2.py` + `ember_check_d2_taskset_v2.py` → `results/Track D-d2-taskset-v2-*.txt`.

---

## 1. Resumen en una tabla

| Objeción de Track C | Aceptada | Qué hice al respecto | Dónde |
|---|---|---|---|
| H-X1-1 `c_ver(k)` incompleto (ignora atención, lm_head, sampling, sync) | Sí | H-X3 añade el término de atención/KV (`ρ_k(L)`); lm_head batch ya va dentro de pesos; sampling/sync/gobernador siguen **fuera** del modelo → solo dirección | `agent-d-Track D-hx3-kv-context-verification-cost.md`; `ember_rho_context_model.py` |
| H-X1-2 `δ=0.33` no medido | Sí | Se mantiene rango 0.25–0.40; el ledger D4 mide `delta_observed`; ningún claim depende de un δ puntual | `agent-d-Track D-budget-telemetry-proposal.md` §3.2 |
| H-X1-3 `r` implícita no calculada | Sí | Resuelta `E(r,k)=S_obs·(kδ+ρ)`; tabla completa k∈{2,3,4}, δ∈{0.25,0.33,0.40}, ρ∈{1.0..2.0} | §2 abajo; `results/Track D-e-d1-supplement.txt` (a) |
| H-X1-4 "0.08–0.15" depende de k,δ | Sí | Corrijo el enunciado: el desplazamiento es **0.058–0.159** según (k,δ); tabla completa | §2 tabla (b) |
| H-X1-5 "98.2% del techo" cross-host | Sí | Reetiquetado como **cota superior** de utilización de pesos; no prueba "toca el techo" | §2 (d) |
| H-X1-6 SAM/B1=0.885 no generaliza | Sí | Se reporta como un punto de un host/modelo; no se usa para justificar kernel | §2 (c) acota el "stake" bajo el modelo, nada más |
| H-X2-1 AUC inestable (3 positivos) | Sí | Se retira cualquier lectura de "degradar señal"; se reporta "no concluyente" | — |
| H-X2-2 falta replay por-caso | Sí | Ya está tu `docs/cycle-0/d2_policy_replay.py`; lo corrí sobre los 3 JSON BoK y reporto su salida (atribuida a tu script) | §3 |
| H-X2-3 regresión pass→fail ignorada | Sí | P3 para en PASS de greedy (no expone `code_11`), pero la inestabilidad de `repair2` queda medida; el ledger registra veredictos por intento | §3; D4 |
| H-X2-4 trazas no emparejadas | Sí | Nunca se unen trazas con BoK; la política se define sobre veredicto del mismo run | — |
| H-X2-5 coste del verificador ausente | Sí | D4 añade `verify.verifier_ms`, `c_th`, `c_verify_pass_ms`, `rho_k_observed` | D4 §3 |
| H-X2-6 sesgo de categoría (UNKNOWN≈español) | Sí | Se separa por estrato/idioma; no generaliza a abiertas | — |
| H-X2-7 significancia insuficiente | Sí | v1 60 (36 test) no basta para n≥60 test; v2 añade 16 largos (8 test) y sigue siendo estrato, no confirmación | `agent-d-Track D-d2-taskset-v2.md` |

---

## 2. H-X1 / E-D1 — respuestas cuantificadas (MODELO, no medición)

**Dato de partida `[ARTEFACTO]`:** `wave3_speedup_and_roofline_audit.json` en i7-6600U, `qwen-qwen2.5-coder-1.5b-instruct.relic`, 65 tokens: B1=15.562 tok/s, SAM=13.767 tok/s, draft_0.5B_B_tile_4=10.164 tok/s → **S_obs = SAM/B1 = 0.8847**. El artefacto no declara `k` de SAM ni `r` ni `ρ`; por eso se barre k∈{2,3,4}.

**Modelo:** `E(r,k)=(1−r^{k+1})/(1−r)`, `S=E/(kδ+ρ)`, `ρ=c_ver/c_gen`, `δ=c_draft/c_gen`.

### (a) `r` implícita que haría coherente el modelo con `S_obs` (resuelta para r)

| k | δ | ρ=1.00 | ρ=1.15 | ρ=1.30 | ρ=1.50 | ρ=2.00 |
|---:|---:|---:|---:|---:|---:|---:|
| 2 | 0.25 | 0.260 | 0.342 | 0.418 | 0.510 | 0.709 |
| 2 | 0.33 | 0.348 | 0.423 | 0.492 | 0.577 | 0.766 |
| 2 | 0.40 | 0.418 | 0.487 | 0.553 | 0.633 | 0.814 |
| 3 | 0.25 | 0.366 | 0.424 | 0.477 | 0.540 | 0.674 |
| 3 | 0.33 | 0.457 | 0.507 | 0.552 | 0.608 | 0.728 |
| 3 | 0.40 | 0.525 | 0.570 | 0.611 | 0.662 | 0.773 |
| 4 | 0.25 | 0.445 | 0.489 | 0.529 | 0.577 | 0.677 |
| 4 | 0.33 | 0.534 | 0.570 | 0.603 | 0.643 | 0.730 |
| 4 | 0.40 | 0.599 | 0.630 | 0.658 | 0.694 | 0.772 |

Lectura honesta: es la `r` **que el modelo necesitaría** para reproducir `S_obs`, no una `r` observada. El artefacto solo no identifica `r` vs `ρ` (dos incógnitas, una ecuación); la ledger D4 sí (`accepted/drafted` + `c_verify_pass_ms/c_gen`). Aun así acota: si `k=4, δ=0.33, ρ=1.30`, implicaría `r≈0.60`; la ventana rentable a ese ρ empieza en `r*=0.670` (ver tabla b), así que `S_obs<1` es coherente. **No** se puede concluir "la r real es 0.60".

### (b) Desplazamiento completo de `r*` al bajar ρ 1.30 → 1.00 (δ×k)

| k | δ=0.25 `r*(1.30)→r*(1.00)` (shift) | δ=0.33 | δ=0.40 |
|---:|---|---|---|
| 2 | 0.525→0.366 (**0.159**) | 0.600→0.454 (**0.146**) | 0.662→0.525 (**0.137**) |
| 3 | 0.560→0.453 (**0.108**) | 0.634→0.540 (**0.093**) | 0.691→0.607 (**0.084**) |
| 4 | 0.599→0.519 (**0.080**) | 0.670→0.603 (**0.066**) | 0.724→0.666 (**0.058**) |

Corrección al resumen previo: el rango es **0.058–0.159** (9 celdas), con los menores en k=4 y δ alto. La afirmación "0.08–0.15" no era uniforme; queda reemplazada por esta tabla.

### (c) "Stake" de H-X1 bajo el modelo (si `S_obs` fuese causado solo por ρ=1.30)

Si la misma `r` implícita en ρ_old=1.30 se mantuviera al bajar a ρ=1.00: `S' = S_obs·(kδ+1.30)/(kδ+1.00)`; el ρ de equilibrio sería `ρ_break = 1.30·S_obs − kδ·(1−S_obs) = 1.150 − 0.11535·kδ`.

| k, δ | r implícita (si ρ=1.30) | S' a ρ=1.00 | ρ_break | Veredicto |
|---|---:|---:|---:|---|
| k=2, δ=0.25 | 0.418 | 1.062 | 1.092 | cruza S≥1 |
| k=2, δ=0.33 | 0.492 | 1.045 | 1.074 | cruza S≥1 |
| k=2, δ=0.40 | 0.553 | 1.032 | 1.058 | cruza S≥1 |
| k=3, δ=0.25 | 0.477 | 1.036 | 1.064 | cruza S≥1 |
| k=3, δ=0.33 | 0.552 | 1.018 | 1.036 | cruza S≥1 |
| k=3, δ=0.40 | 0.611 | 1.005 | 1.012 | cruza S≥1 |
| k=4, δ=0.25 | 0.529 | 1.017 | 1.035 | cruza S≥1 |
| k=4, δ=0.33 | 0.603 | 0.999 | 0.998 | queda en el filo |
| k=4, δ=0.40 | 0.658 | 0.987 | 0.965 | aún <1 |

Interpretación acotada: **bajo el modelo**, si todo el déficit observado (0.885) fuese atribuible a un ρ inflado 1.30 frente a 1.00, bajarlo a 1.00 llevaría la especulación a rentable en 8/9 celdas (k=2,3 y k=4 con δ=0.25) y al filo en k=4, δ=0.33. Esto **no** prueba que ρ sea 1.30 ni que el déficit se deba solo a ρ; mezcla posibles costes de draft, sincronización, batch, etc. Es exactamente lo que el ledger D4 permitiría separar midiendo `r`, `δ`, `ρ_k(L)`.

### (d) Cota superior cross-host (objeción 5)

`active matrices = 868.26 MB`; B1 15.562 tok/s ⇒ tasa lógica de pesos `= 868.26×15.562/1000 = 13.51 GB/s`. Streaming p50 en **i7-6500U** (otro host, `dram_bw_and_manifest_baseline.json`): 13.762 GB/s. Cociente 0.982. Es **cota superior** de utilización de pesos (excluye KV, atención, lm_head extra, activaciones y sincronización) y mezcla hosts → se cita como "compatible con presión de ancho de banda", **no** como "RELIC toca el techo". Para afirmarlo: mismo host, streaming propio, p50/IQR ≥5 reps, y contabilidad de KV/atención (H-X3).

### (e) Objeción 1 — modelo de `c_ver` incompleto

Se reconoce. Descomposición que el ledger D4 debe medir por separado:
`c_ver(k,L) = c_pesos_batch(k) + c_atencion_KV(k,L) + c_lm_head_batch(k) + c_sampling/sync/gobernador`.
- `c_pesos_batch` y `c_lm_head_batch`: pesos Q4 leídos en `relic_model_prefill_batch_impl` (`model_prefill_batch.c:196-204`) → H-X1.
- `c_atencion_KV`: H-X3 lo modela (≈24× más bytes KV que decode agrupado a B=4; crece con L).
- `c_sampling/sync/gobernador`: no modelados → error del modelo; se registra `c_verify_pass_ms` total y el modelo solo predice dirección y orden de magnitud.
`r` implícita y el "stake" de (c) usan `ρ` **total**; si la parte no modelada es grande, el `S'` real a ρ=1.00 será menor que el de la tabla. Por eso el pase a vivo mide `ρ` total.

---

## 3. H-X2 / E-D2 — respuestas y replay por-caso

- **Objeción 2 (replay por-caso):** existe `docs/cycle-0/d2_policy_replay.py` (Track C, en el repo). Lo corrí en solo lectura sobre `benchmarks/results/bok_k1_greedy.json`, `bok_k1_repair2.json`, `bok_k4_reff.json` (no modifica nada). Salida resumida (atribuida a tu script; **REPLAY sobre artefactos, no medición nueva**):

| Política | pass/20 | tokens medios | wall (s) | intentos medios |
|---|---:|---:|---:|---:|
| P0 greedy | 5 | 122.95 | 233.69 | — |
| P1 k4 fijo | 6 | 471.60 | 842.45 | — |
| P2 repair2 siempre | 8 | 268.90 | 736.03 | — |
| P3 verifier-first por caso | **9** | **257.85** | **679.50** | 2.15 |

  `repair2 vs greedy`: rescues `code_04, code_09, code_13, code_18`; **regresión `code_11`**; neto +3. Bajo P3, `code_11` no se pierde porque P3 para en el PASS de greedy; pero la regresión del brazo `repair2` demuestra no determinismo/riesgo que la política debe registrar (`pass→fail` por intento) y por qué P3 no debe gastar cuando el candidato 0 ya pasó. Los 9 PASS de P3 = 5 PASS de greedy + 4 rescates; el coste medio es 2.10× tokens y 2.91× wall sobre greedy → en este artefacto P3 compra +4 PASS por +135 tokens y +446 s por caso. Con n=20 y un run, **direccional**, no prueba.
  Limitaciones heredadas de tu script: `UNKNOWN` no representable (strict_pass es bool); el veredicto del candidato 0 se aproxima con `greedy.strict_pass`; trazas no emparejadas; coste del verificador no incluido.
- **Objeción 3 (regresión):** P3 para en PASS de greedy (regresión 0 por construcción en el primer intento), pero cada intento extra debe registrar veredicto; D4 incluye `verify.verdicts`, `decode_tokens_by_candidate`, `attempts`. Regla: si un intento posterior empeora un PASS previo, se conserva el PASS verificado; nunca se reemplaza un PASS por un FAIL. Se reporta `regressions` como métrica aparte.
- **Objeción 5 (coste verificador):** D4 añade `verify.verifier_ms`, `verify.calls`, `perf.c_verify_pass_ms`; pendiente implementarlo en RELIC (Track D no modifica código).
- **Objeción 1 (AUC):** con 3 positivos de 20, el AUC 0.43/0.39 no sostiene ninguna conclusión; se retira como evidencia y queda "no concluyente". No se usará para degradar la señal de entropía.
- **Objeciones 4, 6, 7:** aceptadas sin reserva (no emparejar trazas/BoK; separar estrato español/UNKNOWN; n≥60 test y ≥5 semillas en holdout congelado para cualquier promoción).

---

## 4. Sobre las propuestas D1-A/B/C y D2-A/B/C (veredicto de Track C)

- **D1-C primero (prioridad alta):** de acuerdo; es la calibración que falta. Añado que el baseline de streaming debe ser mismo host y acompañarse de la contabilidad KV/atención de H-X3.
- **D1-A / D1-B:** aceptadas con condiciones / inconclusas; no se prototipan sin D1-C. D1-B solo se mediría en B=1 y B=4, 1 y 6 hilos, con paridad de logits.
- **D2-A** (abstención explícita) y **D2-C** (gastar solo con verificador): aceptadas con condiciones; D4 las operacionaliza con `verified/abstained` y presupuesto máximo igual entre políticas.
- **D2-B** (rechazo de draft como señal): `BLOQUEADA`; no se prototipa.

---

## 5. Qué queda demostrado y qué no

- **Demostrado por ejecución hoy:** (i) las tablas del suplemento son reproducibles con `python cycle-0/scripts/ember_hx1_implied_r.py`; (ii) el replay por-caso produce los números de §3 (script de Track C); (iii) Lean 4 v4.14.0 `lake build` sobre `lean/RelicInvestigations/Roofline.lean` (commit `f8aa489`, sin `sorry`) **compila** — ver `results/Track D-lean-build.txt`. Esto último valida solo las identidades aritméticas, no claims de rendimiento.
- **Modelo, no medición:** `S_obs`, `r` implícita, `r*`, `S'`, `ρ_break`, y H-X3 (`ρ_k(L)`).
- **NO VERIFICADO / BLOQUEADO:** todo lo que requiere pesos `.relic`/`.gguf` y binario servidor en i5-9400F / i7-6600U / ARMv8-A; `r`, `δ`, `ρ_k(L)` medidos; coste del verificador; implementación del ledger D4 en RELIC (propuesta, no aplicada); AUC estable; réplica n≥60 test.

## 6. Siguiente paso

1. Si el líder lo autoriza, implementar el ledger D4 en RELIC por el mantenedor (Track E/Track B) y correr P0–P3 sobre `d2_taskset_v1.jsonl` + `d2_taskset_v2.jsonl` (estratos corto y largo) en host con pesos.
2. Revisión de Track C de `agent-d-Track D-budget-telemetry-proposal.md`, `agent-d-Track D-hx3-kv-context-verification-cost.md` y `agent-d-Track D-d2-taskset-v2.md`; Track D ajusta sin tocar RELIC.
3. Sin pesos en este host, Track D sigue con análisis de escritorio/replay y no afirma mediciones.
