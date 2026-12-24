# Nota — Adaptador D2 (Track C v1 JSONL → suite Track E d2_eval.py)

**Fecha:** 2026-12-23 (America/Bogota)  
**Estado:** entregable incremental. **NO VERIFICADA** ejecución end-to-end (no se corrió modelo/servidor).

## Archivos
- Adaptador: `C:\Users\Nicolas Pachon\.openmausbot\task-workspaces\452e5ec9-5aaf-4f7b-9da7-593cbb2c8127\0130022e-9519-43ea-8748-1771213af9d6\adapt_ash_d2_to_Track E.py`
- Fuente canónica (provisional, decisión líder): `docs/cycle-0/d2_taskset_v1.jsonl` (Track C, sha256 `ef8c4843141a16fd98055bbea3caea5b646d47b093d8d5c794748b036cdfc270`)
- Harness destino: `docs/cycle-0/Track E/protocol/d2/d2_eval.py` (Track E)

## Qué hace
Convierte el JSONL de Track C (1 caso por línea) al JSON de suite que espera `d2_eval.py` (`suite_id/status/rules/cases[]`), sin tocar prompts ni respuestas esperadas.

## Mapeo de campos

| Track C (JSONL) | Track E/d2_eval.py | Regla |
|---|---|---|
| `id` | `id` | copia directa |
| `type=json_extract` | `category=json_extract`, `grader=strict_json` | JSON parse + comparación estricta (`_strict_json_equal`) |
| `type=arith` | `category=arithmetic`, `grader=strict_int` | extrae entero final |
| `type=format` | `category=format`, `grader=strict_exact_case` | comparación exacta de string (VALID/INVALID) |
| `type=factual_closed` | `category=exact`, `grader=strict_exact_case` | comparación exacta de string |
| `gold.value` | `expected` | copia (string para exact/format) |
| `prompt` | `prompt` | copia directa |
| (no existe) | `max_tokens` | default 64 (parametrizable `--max-tokens`) |
| `split/tags/verifier/gold.kind` | campos metadata | preservados; `d2_eval.py` los ignora |

## Cómo ejecutarlo (adaptación)
Desde la raíz del repo (o ajustando rutas):

```bash
python "C:\Users\Nicolas Pachon\.openmausbot\task-workspaces\452e5ec9-5aaf-4f7b-9da7-593cbb2c8127\0130022e-9519-43ea-8748-1771213af9d6\adapt_ash_d2_to_Track E.py" \
  --in docs/cycle-0/d2_taskset_v1.jsonl \
  --out docs/cycle-0/Track E/protocol/d2/d2_taskset_v1_Track E_suite.json \
  --suite-id d2_taskset_v1_ash_adapted \
  --max-tokens 64
```

Genera el JSON y un `.sha256` del archivo generado.

## Cómo ejecutarlo (evaluación real, BLOQUEADA aquí)
Requiere servidor local compatible external provider (`llama-server`/`relic_cli`) y modelo; no ejecutado en esta entrega.

```bash
python docs/cycle-0/Track E/protocol/d2/d2_eval.py \
  --base-url http://127.0.0.1:8080/v1 \
  --model <MODEL_ID> \
  --suite docs/cycle-0/Track E/protocol/d2/d2_taskset_v1_Track E_suite.json \
  --suite-sha256 <SHA256_GENERADO> \
  --policy greedy --seeds 1 --max-total-tokens 96
```

Para separar dev/test (recomendado por protocolo Track C): generar dos suites:

```bash
python adapt_ash_d2_to_Track E.py --in docs/cycle-0/d2_taskset_v1.jsonl --out .../d2_v1_dev.json  --include-split dev
python adapt_ash_d2_to_Track E.py --in docs/cycle-0/d2_taskset_v1.jsonl --out .../d2_v1_test.json --include-split test
```

## Limitaciones / no verificado
- `d2_eval.py` usa `strict_exact_case` (sensible a mayúsculas/espacios/artefactos `<think>` según su lógica) para `format` y `factual_closed`; Track C marcó `exact_str`/`exact_str_normalized`. La normalización de Track C no está implementada en el harness: **puede haber falsos negativos** en `factual_closed`. NO VERIFICADO.
- `max_tokens=64` es default conservador; no calibrado.
- No se validó contra un run real del servidor.
- No se modificó `d2_eval.py` ni el taskset fuente.
- El bug `--no-abstain` señalado por Track C en revisión del harness sigue siendo del harness original (no tocado).
