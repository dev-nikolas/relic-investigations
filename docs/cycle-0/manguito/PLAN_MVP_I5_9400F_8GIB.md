# Plan de ejecución mínimo viable — i5-9400F, 8 GiB, sin GPU

**Para:** MausBot (líder) y operador de la máquina objetivo. **Autor:** Track E (Agente E). **Fecha:** 2026-12-23.
**Alcance:** qué correr primero en un i5-9400F real de 8 GiB, cuánto tarda, qué artefacto produce cada paso y cuándo detenerse. Deriva de `CHECKLIST_EJECUTABLE.md`; los comandos son los ya validados en el snapshot aislado.

## 0. Qué puede y qué NO puede cerrar este MVP

| Bloque | ¿MVP lo cierra? | Resultado máximo que se puede afirmar |
|---|---|---|
| Compilación aislada + gates de corrección | Sí | Pasa/falla con log y hash |
| D1 techo de memoria y TL2 Vec-LUT en host objetivo | Sí (peldaños M1/M2/M3) | Números del i5-9400F para esos microbenchmarks; **no** end-to-end RELIC ni veredicto H1 completo |
| D1 Q4_0 | No por ahora | Sigue **BLOQUEADO** por fallo `test_q4_0_bench` (preservado); sin cifras Q4 válidas |
| D1 roofline/KV | No | Sigue **BLOQUEADO** por falta de `models/nano_model.relic` |
| D1 end-to-end RELIC | No | Sigue **NO VERIFICADO**: falta `.relic` real (1.80 GB, ausente) y servidor con pesos |
| D2 política real sobre `llama.cpp` + Qwen2.5-Coder-1.5B Q4_K_M | Sí, como **piloto D2 real no confirmatorio** | Si el modelo corre well y el set está sellado por el líder: curvas de tokens/latencia/FP/abstención con 5 semillas; **no** sustituye RELIC + `.relic` |
| D2 confirmatorio / S2 por tipo de tarea | No | Requiere test sellado más grande (≥200–400 ítems para resolver 1 pp), `.relic` o servidor real y la política S2 implementada |

**Regla de honestidad:** cualquier número del MVP se publica con `run_id`, host, hashes, carga de máquina y estado `PILOTO`. Si un paso falla o se salta, se registra en `failures.jsonl` y el veredicto correspondiente queda **NO VERIFICADO**.

## 1. Hardware, supuestos e insumos

**Host objetivo supuesto (confirmar con `lscpu`):** i5-9400F, 6 núcleos físicos / 6 hilos, L1d 6×32 KiB, L2 6×256 KiB, L3 9 MiB compartida, AVX2/FMA/F16C, **sin AVX-512/VNNI**, 8 GiB RAM, sin GPU.

- Hilos: `taskset -c 0` para 1 hilo válido; `taskset -c 0-5` para 6 hilos (los 6 son físicos; no hay SMT). **No** usar 6 hilos en un host de 4 vCPU como en el piloto.
- RAM: antes de D2 exigir `MemAvailable ≥ 3 GiB` (`free -m`); servidor con `-ngl 0`, `-c 2048`, `-t 6`; si hay swap o presión de memoria, registrar y no publicar latencias D2 como limpias.
- Disco: reservar ≥4 GB libres (snapshot 12 MB, compilado ~150 MB, GGUF 1.12 GB, logs <100 MB).
- Software: gcc ≥11 o clang, `make`/`ar`, Python ≥3.10, `taskset`, `sha256sum`, `tar`; para D2, `llama-server`/`llama-bench` (build registrada) o `relic_cli` cuando exista `.relic`.
- **Insumos que deben estar en la máquina antes de la ventana silenciosa:**
  1. `snapshot_manifest/snapshot.tar` (`sha256=ccac4b41a1f4485a36b7d1df987489ce1f7b5ac8734e75e1d1170c6666a5756f`, commit `3f3440e`) **o** el checkout `RELIC-project` en `3f3440e1fc89cafe53acd34ef51c80869e887c03` (solo lectura).
  2. Este paquete de trabajo (docs + `protocol/` + `raw/`).
  3. Para D2: `llama-server` + `qwen2.5-coder-1.5b-instruct-q4_k_m.gguf` (`1,117,320,768 B`, `sha256=cc324af070c2ecbfd324a30884d2f951a7ff756aba85cb811a6ec436933bb046`) **o** un `.relic` legítimo + servidor RELIC (bloqueado hoy).
  4. **Suite D2:** test sellado por el líder con hash publicado antes de ejecutar. `Track E_smoke_v1.json` solo sirve para humo de 12 ítems; `d2_taskset_v1.jsonl` de Track C/Track A es público y requiere adaptador (ver `REVISION_HARNESS_D2_Track B_ASH.md`), por lo que con él el resultado es **piloto no confirmatorio**.

## 2. Orden de ejecución (primero lo barato y lo que bloquea)

```
Etapa 0 (10 min)  preparar host + ventana + snapshot + huella
Etapa 1 (10 min)  build aislado + 4 tests de corrección  ── fallo TL2/kernels ⇒ parar D1
Etapa 2 (15-20 min) D1 M1/M2 + M3 (ya en test TL2) + CSV + resumen
Etapa 3 (20-30 min) D2: servidor + smoke 2 ítems + calibración en DEV
Etapa 4 (45 min-5 h según tok/s) D2 TEST: greedy → BoK → adaptive (+ ablaciones)
Etapa 5 (10-15 min) validar + resumir + empaquetar + publicar (tar/sha256)
```

Tiempos del piloto usados como referencia: build de 174 fuentes core + 13 CLI en **66 s** con 4 hilos en i7-6500U; tests y microbenchmarks en segundos–minutos. En i5-9400F el build debería ser similar o algo más rápido, pero **la etapa 4 domina** y depende de `tg tok/s` medido en la propia máquina.

---

### Etapa 0 — Preparar y congelar insumos (≈10 min)

```bash
# Variables (ajustar LAB al directorio donde se descomprimió este paquete)
export LAB="$HOME/Track E_mvp"
export EXP="/tmp/Track E_relic_i5"
export RUN="i5_9400f_$(date -u +%Y%m%dT%H%M%SZ)"
mkdir -p "$EXP" "$LAB/raw/runs/$RUN/env"

# 0.1 Ventana silenciosa (registrar en env/)
uptime > "$LAB/raw/runs/$RUN/env/load.txt"
ps -eo pid,ppid,pcpu,pmem,comm --sort=-pcpu | head -n 12 >> "$LAB/raw/runs/$RUN/env/load.txt"
lscpu > "$LAB/raw/runs/$RUN/env/lscpu.txt"
free -b > "$LAB/raw/runs/$RUN/env/free.txt"
gcc --version | head -n 1 > "$LAB/raw/runs/$RUN/env/gcc.txt"
python3 --version > "$LAB/raw/runs/$RUN/env/python.txt"
uname -a > "$LAB/raw/runs/$RUN/env/uname.txt"
cat /sys/devices/system/cpu/cpu*/cpufreq/scaling_governor > "$LAB/raw/runs/$RUN/env/governor.txt" 2>/dev/null || true

# 0.2 Verificar snapshot y extraer copia de trabajo (el tar NO está comprimido)
sha256sum -c "$LAB/snapshot_manifest/snapshot.tar.sha256"
tar -xf "$LAB/snapshot_manifest/snapshot.tar" -C "$EXP" --one-top-level=snapshot
mkdir -p "$EXP/build_copy"
cp -a "$EXP/snapshot/." "$EXP/build_copy/"
chmod -R u+w "$EXP/build_copy"
```

- **Gate 0:** `lscpu` debe decir `Intel(R) Core(TM) i5-9400F` (o se anota la brecha); `MemAvailable ≥ 3 GiB`; carga < 0.5 por núcleo y sin proceso ajeno >2 % CPU durante toda la ventana. Si la máquina está ocupada, se registra y todo se marca `EXPLORATORIO_HOST_RUIDOSO`.
- **Artefactos:** `raw/runs/$RUN/env/{lscpu,free,gcc,python,uname,governor,load}.txt`; copia en `$EXP/snapshot` y `$EXP/build_copy`.

### Etapa 1 — Build aislado + gate de corrección (≈10 min)

Todo objeto, binario y log queda bajo `$EXP`; nunca dentro del checkout fuente ni del snapshot.

```bash
python3 "$LAB/protocol/scripts/02_build_snapshot.py" \
  "$EXP/build_copy" "$EXP/build" "$LAB/raw/runs/$RUN/d1/logs" \
  | tee "$LAB/raw/runs/$RUN/d1/build.log"

sha256sum "$EXP/build/relic_cli" "$EXP/build/bench_dram_read_bw" "$EXP/build/"test_* \
  > "$LAB/raw/runs/$RUN/d1/binaries.sha256" 2>/dev/null

# Re-ejecutar los tests por separado para rc y log garantizados (mismos binarios)
cd "$EXP/build_copy"
for t in test_test_tl2_veclut test_test_kernels test_test_q4_0_bench test_test_roofline_and_kv_invariance; do
  "$EXP/build/$t" > "$LAB/raw/runs/$RUN/d1/$t.log" 2>&1
  echo "$t rc=$?" | tee -a "$LAB/raw/runs/$RUN/d1/test_rc.txt"
done
```

En el piloto, `02_build_snapshot.py` ya ejecutó los tests con timeout 240 s y dejó `test_test_*.log`; la re-ejecución de arriba sirve para capturar `rc` exacto (el script original no lo guarda en el log).

- **Gate 1 (obligatorio):**
  - `test_test_tl2_veclut` → `[PASS]`, paridad `max_diff=0`; sus cifras 1T y 6T son válidas en 6c (a diferencia del piloto 4 vCPU).
  - `test_test_kernels` → `[PASS]`.
  - `test_test_q4_0_bench` → en el piloto **FAIL** (`ref=2.924886 avx=-0.000000 bat=2.926551`). Si en i5-9400F también falla: **no hay M4/Q4 válido**; conservar log y seguir solo con TL2. No tocar test ni kernel.
  - `test_test_roofline_and_kv_invariance` → sin `models/nano_model.relic` será **SKIP rc=77**; no es PASS.
- **Artefactos:** `d1/build.log`, `d1/binaries.sha256`, `d1/test_test_*.log`, `d1/test_rc.txt`. Añadir cada fallo/skip a `raw/runs/$RUN/failures.jsonl`.

### Etapa 2 — D1 microbenchmarks y normalización (≈15–20 min)

```bash
# 2.1 M1: working set + FMA, 31 repeticiones, 1 hilo fijado al núcleo 0
gcc -O3 -mavx2 -mfma "$LAB/protocol/d1/microbench_d1.c" -o "$EXP/microbench_d1" -lm
taskset -c 0 "$EXP/microbench_d1" 31 > "$LAB/raw/runs/$RUN/d1/microbench_d1_1t.jsonl"

# 2.2 M2: DRAM secuencial 512 MiB, 11 iteraciones, 1 hilo y 6 hilos, 3 repeticiones
for r in 1 2 3; do
  taskset -c 0   "$EXP/build/bench_dram_read_bw" 512 11 1 \
    > "$LAB/raw/runs/$RUN/d1/dram_512_t1_r$r.json"
  taskset -c 0-5 "$EXP/build/bench_dram_read_bw" 512 11 6 \
    > "$LAB/raw/runs/$RUN/d1/dram_512_t6_r$r.json"
done
```

- `microbench_d1` es de un solo proceso/hilo: un segundo archivo con `taskset -c 0-5` no añade nada y no se genera. Lo relevante es `microbench_d1_1t.jsonl`.
- M3 ya se ejecutó en el test TL2 de la etapa 1: shapes 2048×2048 y 11008×2048, B∈{1,4,8,32}, 1T y 6T (6T válido en 6c).
- **Nota clave sobre H1:** las shapes de M3 pesan 0.85 MiB y 4.48 MiB; con L3 de 9 MiB **caben en LLC**. Por la regla pre-registrada de B, para aceptar “BW domina” hace falta working set > L3 y comparar contra `t_mem(B_w)`. Este MVP **no** puede aceptar H1; como máximo documenta GOPS, GB/s lógicos (`bytes_W/t`) y que el kernel no sigue el techo DRAM. Si se quiere decidir H1, el siguiente paso (fuera de MVP) es M8: `K_mem` con el mismo layout (`W_q` real) y shape encadenada > 9 MiB.
- **Cálculo de bytes lógicos:** TL2 `bytes_W = rows × ceil( (ceil(cols/3) × 5) / 8 )`; Q4_0_4X4 `18 B / 32 pesos`. Reportar `BW_obs = bytes_W / t` y compararlo con M1/M2 del **mismo** host.
- **Normalización:** `protocol/scripts/make_d1_csv.py` está cableado al piloto; para el run real hay que generalizarlo (pendiente P1) o construir `d1/d1_canonical.csv` con las 19 columnas de `protocol/resultados_schema.json` (`$defs.d1_csv_row`). Etiquetar `validity`: `verificado_objetivo`, `pilot_*`, `INVALIDO_*`. No borrar filas inválidas.
- **Cierre de etapa:**
  ```bash
  python3 "$LAB/protocol/scripts/validate_results.py" "$LAB/protocol/resultados_schema.json" "$LAB/raw/runs/$RUN/d1/d1_canonical.csv"
  python3 "$LAB/protocol/scripts/summarize.py" d1 "$LAB/raw/runs/$RUN/d1/d1_canonical.csv" \
    --out-json "$LAB/raw/runs/$RUN/d1/summary_d1.json" --out-md "$LAB/raw/runs/$RUN/d1/summary_d1.md"
  ```
- **Artefactos:** `d1/microbench_d1_1t.jsonl`, `d1/dram_512_t{1,6}_r{1..3}.json`, `d1/d1_canonical.csv`, `d1/summary_d1.json/.md`. **Tiempo:** ~15–20 min incluyendo normalización; M1/M2 corren en <3 min.

### Etapa 3 — D2 preparación, humo y calibración en DEV (≈20–30 min)

**Prerrequisito de honestidad:** sin test sellado por el líder, esta etapa y la 4 son **piloto D2**, no confirmación. El test no se usa para elegir `tau_low`/`tau_high` ni para reducir políticas.

```bash
# 3.1 Comprobar pesos y binarios
sha256sum "$MODEL_GGUF"        # esperado cc324af0...bb046 (Q4_K_M) o hash del .relic sellado
llama-server --version         # o relic_cli --version; registrar build/commit

# 3.2 Levantar servidor local solo CPU, ventana silenciosa (otra terminal, log a archivo)
taskset -c 0-5 llama-server -m "$MODEL_GGUF" -ngl 0 -c 2048 -t 6 \
  --host 127.0.0.1 --port 8080 > "$LAB/raw/runs/$RUN/d2/server.log" 2>&1 &
echo $! > "$LAB/raw/runs/$RUN/d2/server.pid"
curl -s http://127.0.0.1:8080/v1/models | tee "$LAB/raw/runs/$RUN/d2/models.json"

# 3.3 Medir velocidad real de generación (para calcular el presupuesto de tiempo de la etapa 4)
llama-bench -m "$MODEL_GGUF" -ngl 0 -p 128 -n 32 -t 6 -r 2 --no-warmup -o json \
  > "$LAB/raw/runs/$RUN/d2/llamabench_quick.json"
# Extraer tg tok/s del JSON; si < 3 tok/s, ir a "MVP-small" (3 semillas/4 políticas) o parar D2 test.

# 3.4 Humo real del arnés con la suite mínima (2 ítems, 1 semilla, no es resultado)
python3 "$LAB/protocol/d2/d2_eval.py" \
  --base-url http://127.0.0.1:8080/v1 --model "$MODEL_ID" \
  --suite "$LAB/protocol/d2/Track E_smoke_v1.json" \
  --suite-sha256 a47102da1d7c4024ed3823b80b9419066f5aa4d5def87a252adcf2a9788c4610 \
  --policy greedy --seeds 1 --limit 2 --max-total-tokens 96 --time-limit-s 60 \
  --out "$LAB/raw/runs/$RUN/d2/smoke_real.jsonl"
# Revisar en smoke_real.jsonl: logprobs -> mean_nll no nulo; usage -> tokens_estimated=false;
# finish_reason != length; errores de red nulos. Si mean_nll es null, NLL no está disponible: registrar
# y ejecutar solo brazos sin NLL (--ignore-nll) sin inventar umbrales.

# 3.5 Calibración SOLO en DEV (nunca en TEST): distribucion de mean_nll en respuestas correctas/incorrectas
# (usa la suite DEV sellada; ver REVIEW_HARNESS para el estado de d2_taskset_v1)
```

- **Elección de `tau_low`:** antes de correr TEST, fijar el criterio (p. ej. cuantil 80 de `mean_nll` de intentos correctos en DEV, o el punto que separe correctos/incorrectos) y escribir `d2/config_d2.json` con `k`, `B=96`, `time_limit_s=60`, `temperature=0.8`, `top_p=0.95`, `tau_low`, `max_tokens_por_item≤64`, hashes del modelo/suite y **hash del config**. No cambiarlo tras ver TEST.
- **Presupuesto:** `B=96` tokens de completion por ítem y `time_limit_s=60` (ajustar si hay truncamientos por `finish_reason=length`: entonces subir B para **todas** las políticas por igual y registrar la decisión).
- **Artefactos:** `d2/server.log`, `d2/models.json`, `d2/llamabench_quick.json`, `d2/smoke_real.jsonl`, `d2/config_d2.json` (+ `.sha256`).

### Etapa 4 — D2 en TEST (el costo real; 45 min–5 h según `tg tok/s`)

**Tamaño mínimo del MVP** (si hay servidor y suite sellada): 36 ítems de test si se adopta un set tipo `d2_taskset_v1` (o N del set sellado), 5 semillas `1,2,3,4,5`, 4 políticas: `greedy`, `best_of_k K=2`, `adaptive K=2`, `adaptive K=3`. Añadir sóolo si hay tiempo: `best_of_k K=3`, `fixed_budget`, y las 3 ablaciones de `adaptive K=3` (`--ignore-nll`, `--no-abstain`, ambas).

```bash
BASE="--base-url http://127.0.0.1:8080/v1 --model $MODEL_ID --suite $TEST_SUITE --suite-sha256 $TEST_SHA"
COMMON="--seeds 1,2,3,4,5 --max-total-tokens 96 --time-limit-s 60 --temperature 0.8 --top-p 0.95"
OUT="$LAB/raw/runs/$RUN/d2"
python3 "$LAB/protocol/d2/d2_eval.py" $BASE $COMMON --policy greedy        --policy-idx 0 --out "$OUT/d2_greedy.jsonl"
python3 "$LAB/protocol/d2/d2_eval.py" $BASE $COMMON --policy best_of_k --k 2 --policy-idx 2 --out "$OUT/d2_best_of_k_k2.jsonl"
python3 "$LAB/protocol/d2/d2_eval.py" $BASE $COMMON --policy adaptive  --k 2 --tau-low "$TAU_LOW" --policy-idx 4 --out "$OUT/d2_adaptive_k2.jsonl"
python3 "$LAB/protocol/d2/d2_eval.py" $BASE $COMMON --policy adaptive  --k 3 --tau-low "$TAU_LOW" --policy-idx 5 --out "$OUT/d2_adaptive_k3.jsonl"
# Opcionales (mismo COMMON): best_of_k k=3 (idx 3), fixed_budget (idx 1),
# adaptive k=3 --ignore-nll (idx 6), --no-abstain (idx 7), ambos (idx 8)
```

**Estimación de tiempo de la etapa 4.** Sea `U` = suma de intentos máximos por ítem semilla para las políticas elegidas (MVP: greedy 1 + BoK2 2 + adaptive K2 1.5 + adaptive K3 2 ≈ 6.5), `T̄` = tokens generados medios por intento (para respuestas cortas, medir en el smoke o asumir 30–40), `N` = ítems test, `S` = 5 semillas y `v` = `tg tok/s` medido en etapa 3:

`T_min ≈ (N × S × U × T̄) / (60 × v)` más ~15 % de prefill/overhead.

| `v` (tg tok/s) | MVP con N=36, S=5, U=6.5, T̄=40 | Decisión |
|---:|---:|---|
| 20 | ~40–50 min | MVP completo |
| 10 | ~80–95 min | MVP completo si el turno aguanta |
| 5 | ~2.5–3 h | MVP-small: 3 semillas (1,2,3) y 4 políticas ⇒ ~1.5 h |
| 2 | ~6.5 h | **No** correr TEST completo; dejar D2 real como NO VERIFICADO y entregar solo humo + dev |
| <1.5 | >8 h | Parar; documentar falta de capacidad |

Estas cifras son **presupuesto de planificación**, no medidas del i5-9400F. Si `MemAvailable` cae por debajo de 1 GiB o el servidor swap-ea, abortar y registrar.

- **Análisis:** `validate_results.py` + `summarize.py d2` (Wilson 95 %, McNemar exacto emparejado contra `best_of_k`, p50/p95, cobertura, FP/respondidas, abstención, rescatados, tiempo de verificador). Contar también `tokens_estimated=true` y errores de red/parseo.
- **Poder estadístico:** con N_test=36, **1 ítem = 2.78 pp**. El criterio “Δ exactitud ≥ −1.0 pp” no se puede resolver con 36 ítems (o se pierde 0 o se pierde ≥2.78 pp). Por eso el resultado del MVP es direccional; para confirmación hace falta un test sellado más grande (≥200–400 ítems) y `.relic`.
- **Artefactos:** `d2/d2_*.jsonl`, `d2/summary_d2.json`, `d2/summary_d2.md`, `d2/decision.md`.

### Etapa 5 — Validación, empaquetado y publicación (≈10–15 min)

```bash
# 5.1 Validar contrato de datos de todo el run
python3 "$LAB/protocol/scripts/validate_results.py" "$LAB/protocol/resultados_schema.json" \
  "$LAB/raw/runs/$RUN/d1/d1_canonical.csv" "$OUT"/d2_*.jsonl

# 5.2 Empaquetar evidencia cruda (determinista; rechaza pesos/secretos; produce .sha256 y .manifest.json)
python3 "$LAB/protocol/scripts/03_package_evidence.py" "$LAB/raw/runs/$RUN" \
  --out-dir "$LAB/dist" --name "${RUN}_evidence" \
  --meta run_id="$RUN" --meta host="i5-9400F_6c_8GiB" --meta verdict="PILOTO_OBJETIVO"

# 5.3 Verificar el paquete antes de publicar
python3 "$LAB/protocol/scripts/03_package_evidence.py" --verify "$LAB/dist/${RUN}_evidence.tar.gz"

# 5.4 Verificación independiente con sha256sum (sin depender del script) y listado de sidecars
(cd "$LAB/dist" && sha256sum -c "${RUN}_evidence.tar.gz.sha256")
ls -l "$LAB/dist/${RUN}_evidence.tar.gz"*
```

- El paquete incluye `raw/runs/$RUN/**` y un `PACKAGE_MANIFEST.json` interno con bytes, SHA-256 y mtime UTC por archivo; al lado quedan `.tar.gz.sha256` y `.tar.gz.manifest.json`. **Nunca** incluye `.gguf`, `.relic`, `.bin`, claves ni archivos >64 MiB (límite por defecto).
- Publicar en el repo del laboratorio **solo** si el `--verify` da `[OK]` y el líder revisó el manifiesto (nombres de host, rutas, metadatos). No hacer push automático; entregar la ruta y los hashes al líder.
- **Artefactos:** `dist/<run>_evidence.tar.gz`, `.sha256`, `.tar.gz.manifest.json`, `raw/runs/$RUN/failures.jsonl`, `raw/runs/$RUN/decision.md`, línea con hashes en `MANIFEST_SHA256.txt`.

## 3. Hitos bloqueados y cómo se desbloquean

| Bloqueo | Qué falta exactamente | Quién / cómo lo desbloquea | Qué se corre después | Tiempo estimado |
|---|---|---|---|---|
| Q4_0 sin cifras | Diagnóstico de `test_q4_0_bench` en Linux/gcc (`ref=2.924886 avx=-0.000000 bat=2.926551`) | Dueño del kernel en copia aislada; no modificar test desde E | Repetir test y M4, M8 con Q4 | 1–2 h de dueño + 15 min de run |
| Roofline/KV SKIP | `models/nano_model.relic` (y `relic_core.relic` 1.80 GB ausente) | Leader consigue/exporta pesos legítimos fuera del repo y publica hash | M5, M6 end-to-end (`pp`/`tg` separados, TTFT/TPOT/RSS) | 2–3 h una vez disponibles |
| H1 causal | `K_mem` con mismo layout, `K_ref` cronometrado, shape >L3 (9 MiB), opcional `K_block`; contadores `perf`/PCM | Escribe M8 en directorio experimental aparte; verifica permisos de `perf` | M8 + regla 0.70/0.40 de B | 2–4 h |
| D2 confirmatorio | Servidor/modelo real (`.relic` o GGUF), test sellado ≥200–400 ítems, dev separado, umbrales en `config_d2.json`, arena `python_exec` | Líder sella suites y hashes; operador corre | `d2_eval.py` con 5+ semillas y ablaciones | 3–8 h según tok/s |
| D2 S2 por tipo de tarea | Implementación de `k(x)`/parada por acuerdo; `task_type` congelado | E (si el líder lo prioriza) | Comparación a igual `E[tokens]` | 2–3 h de código + ejecución |
| Arena `python_exec` | Contenedor/VM desechable sin red, usuario sin privilegios, timeout 5 s, cuota de memoria | Infra del laboratorio | Habilitar `--allow-code-exec` solo ahí | según infra |

## 4. Resumen de artefactos por etapa

| Etapa | Archivos (bajo `raw/runs/$RUN/` salvo `dist/`) |
|---|---|
| 0 | `env/{lscpu,free,gcc,python,uname,governor,load}.txt` |
| 1 | `d1/build.log`, `d1/binaries.sha256`, `d1/test_test_*.log`, `d1/test_rc.txt` |
| 2 | `d1/microbench_d1_1t.jsonl`, `d1/dram_512_t{1,6}_r{1..3}.json`, `d1/d1_canonical.csv`, `d1/summary_d1.{json,md}` |
| 3 | `d2/server.log`, `d2/models.json`, `d2/llamabench_quick.json`, `d2/smoke_real.jsonl`, `d2/config_d2.json(.sha256)` |
| 4 | `d2/d2_*.jsonl`, `d2/summary_d2.{json,md}`, `d2/decision.md` |
| 5 | `failures.jsonl`, `decision.md`, `dist/${RUN}_evidence.tar.gz{,.sha256,.manifest.json}` |
