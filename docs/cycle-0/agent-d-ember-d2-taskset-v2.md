# Ciclo 1 — Agente D (Track D): `d2_taskset_v2.jsonl` — estrato de contexto largo para H-X2 / H-X3

**Fecha:** 2026-12-23 (America/Bogota). **Rol:** D — inventor. **Naturaleza:** artefacto de evaluación **congelado**; no se corrió ningún modelo. `[ARTEFACTO]` + validación ejecutada.
**Por qué existe:** `d2_taskset_v1.jsonl` (Track C, congelado, 60 ítems) tiene prompts de **55–192 caracteres** (mediana 144) ≈ **16–55 tokens**. A esas longitudes `H-X3` predice `ρ_k(L)` plano (ver `agent-d-Track D-hx3-kv-context-verification-cost.md` §2.3), así que v1 **no puede discriminar** la política dependiente de `L` ni el coste de verificación a contexto largo. v2 añade el estrato que falta, sin tocar v1.

## 1. Qué contiene

| Propiedad | Valor |
|---|---|
| Archivo | `d2_taskset_v2.jsonl` (16 líneas, ASCII) |
| SHA-256 | `fc2e45ffa09dc0369f046196145e689ce59e764414b9c61a0c03848b3fd85dc8` |
| Ítems | 16 = 4 tipos × 4 longitudes objetivo |
| Tipos | `json_extract`, `arith`, `format`, `factual_closed` (mismos de v1) |
| Longitudes objetivo | 1024 / 1280 / 1536 / 2048 tokens estimados; medido: **3,631–7,231 caracteres** ≈ **1,037–2,066 tokens** a 3.5 chars/token (min/mediana/máx: 1037 / 1537 / 2066) |
| Splits | 8 `dev` (buckets 1024 y 2048) / 8 `test` (1280 y 1536); por tipo 2 dev + 2 test |
| Posición de la aguja | `start`, `quarter`, `middle`, `end`; 2 por split cada una (balanceado) |
| Verificadores | `json_schema`→`strict_json` (4), `exact_int`→`strict_int` (4), `exact_str`→`strict_exact_case` (4), `exact_str_normalized`→`strict_exact_case` (4) |
| Semilla | derivada por ítem: `20261223 + 101·n`; independiente del orden |

**Diseño de cada ítem:** relleno determinista de oraciones de logística/actas (nombres, ciudades, lotes, guías, fechas y pesos que **no** coinciden con la aguja) + **una** oración objetivo con el dato recuperable + pregunta al final. Ejemplos:
- `json_extract`: “Registro: Miriam tiene 34 anos, vive en Puebla, estado activo=true, codigo=K7-4821.” → JSON con `name, age (int), city, active (bool), code`.
- `arith`: “El lote L-7741 tiene 173 unidades y el lote L-8832 tiene 241 unidades; cada caja empaca exactamente 18 unidades.” → nº de cajas completas = `(173+241)//18 = 23`.
- `format`: valor de un campo identificado (`F-4917`) y regla explícita (email/teléfono/fecha ISO) → `VALID`/`INVALID`.
- `factual_closed`: “El codigo de acceso del muelle Brisa es TX-4821.” → código exacto en mayúsculas.

**Campos por línea** (compatibilidad doble):
- Esquema v1 de Track C: `id, type, prompt, gold{kind,value}, verifier, tags, split` (+ `max_tokens`).
- Añadidos para el harness de Track E (`d2_eval.py`): `grader`, `expected`; también se emite `d2_suite_long_v2_Track E.json` con `{"suite_id":"d2_taskset_v2_long","cases":[...]}` listo para `--suite`.
- Trazabilidad: `meta{length_bucket, placement, seed, target_sentence, ...}`, `prompt_chars`, `approx_tokens`.

## 2. Validación ejecutada (sin modelo)

`python cycle-0/scripts/ember_check_d2_taskset_v2.py --taskset cycle-0/d2_taskset_v2.jsonl` → ver `results/Track D-d2-taskset-v2-validation.txt`:
- `valid=16 invalid=0`; 16 ids únicos; 4 tipos × 4; 8 dev / 8 test; 2 dev/2 test por tipo; 2 por split para cada posición.
- ASCII; `prompt_chars`/`approx_tokens` consistentes; bucket/split consistentes; `gold.value == expected`; mapeo verifier→grader correcto.
- 1 sola oración objetivo por prompt; **sin fugas**: nombre/código (json), código (factual), lotes (arith) y campo (format) no aparecen en el relleno; aparecen solo en objetivo (+ pregunta cuando aplica).
- **Grader real de Track E** importado en solo lectura desde `docs/cycle-0/Track E/protocol/d2/d2_eval.py`: **16/16 respuestas perfectas pasan semántica+formato; 16/16 respuestas incorrectas son rechazadas semánticamente**.
- El generador re-ejecutado reproduce el mismo SHA-256: `fc2e45ff…85dc8`.

## 3. Para qué sirve cada experimento

| Experimento | Uso de v2 |
|---|---|
| **H-X3 / E-D3** | Medir `c_ver(k,L)`, `c_gen(L)` y `ρ_k(L)` en `L≈1k/1.3k/1.5k/2k` con el mismo taskset y verificar/refutar `Δρ≥0.05` entre `L=128` y `L=2048` (añadir un estrato corto de control si se corre solo v2). |
| **H-X2 / P0–P3** | Holdout congelado con contexto largo: P0 greedy vs P1 Best-of-K vs P2 gate por entropía vs P3 verifier-first; medir pass@1, tokens, p50/p95, abstención, `rescue_rate`, coste del verificador. v2 = 8 test; **no alcanza n≥60 test** por sí solo → se reporta como estrato, no como confirmación (Track C). |
| **Calibración D4** | `ctx_tokens_est`, `rho_k_observed` por banda de `L`; `verify.verdicts` FAIL→PASS en `arith/format/json`; abstención en UNKNOWN (requiere harness que la registre; v2 es determinista y no produce UNKNOWN per se). |

**Cómo correrlo con el harness de Track E (cuando exista host con pesos):**
```
python docs/cycle-0/Track E/protocol/d2/d2_eval.py \
  --base-url http://127.0.0.1:8080/v1 --model <modelo> \
  --suite docs/cycle-0/d2_suite_long_v2_Track E.json \
  --policy greedy --out raw/d2v2_greedy.jsonl --max-total-tokens 256 \
  --seeds 1,2,3,4,5
```
(No ejecutado: sin servidor ni pesos en este host → `BLOQUEADO`.)

## 4. Límites y amenazas a la validez

- **Tokens estimados, no tokenizer real:** `≈ chars/3.5` (convención v1); el tokenizador real puede variar ±20–30%. El campo `prompt_chars` es el medido; `meta.target_tokens_requested` es el bucket.
- **Diseño de aguja en pajar:** mide recuperación de un dato + cómputo simple, no razonamiento multi-paso. Un modelo pequeño puede fallar por recuperación/atención, no solo por coste; por eso v2 sirve para **coste/ρ(L)** y como estrato de precisión con la etiqueta “long-context”, no como benchmark de razonamiento general.
- **Confusión longitud ↔ posición:** el balanceo de posiciones es por split (2 de cada una), pero cada `(tipo, bucket)` tiene una posición asignada por diseño rotado; no permite separar efecto de posición dentro de un mismo bucket. Para H-X3 el contraste relevante es `L` total entre buckets.
- **Sin modelo ni medición:** no hay precisión ni tiempo observados. Cualquier número de tokens/tiempo es `[BLOQUEADO]` hasta correr en host con pesos.
- **v1 intacto:** no se modificó ni se re-derivó `d2_taskset_v1.jsonl`; v2 es un archivo nuevo, separado, con ids `d2v2-###`.
- **No validado por Track C/B:** queda a revisión crítica; si Track C pide cambios, se versiona como v2.1 y se registra nuevo SHA-256.

## 5. Reproducibilidad

```
python cycle-0/scripts/make_d2_taskset_v2.py --out cycle-0/d2_taskset_v2.jsonl
python cycle-0/scripts/ember_check_d2_taskset_v2.py --taskset cycle-0/d2_taskset_v2.jsonl
```
Salidas esperadas: `results/Track D-d2-taskset-v2-summary.txt` (sha `fc2e45…85dc8`) y `results/Track D-d2-taskset-v2-validation.txt` (`OK: valid=16 invalid=0…`).
