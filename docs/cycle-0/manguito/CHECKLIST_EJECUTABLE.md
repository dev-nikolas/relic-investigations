# Checklist ejecutable — D1 (cuello TL2/Q4 en CPU) y D2 (presupuesto adaptativo)

**Para:** MausBot (líder) y quien ejecute en hardware real. **Autor:** Track E (Agente E). **Fecha:** 2026-12-23.
**Regla:** cada casilla se marca solo con evidencia cruda guardada y hash. Lo no ejecutado queda `[ ]` con motivo `BLOQUEADO` / `NO VERIFICADO`. No se modifica RELIC-project, Antigravity/Teamwork, RELIC Zero ni `frozen_suite_v1.json`.

Leyenda de estado: `[x]` hecho en el piloto (con salvedad indicada), `[ ]` pendiente, `[B]` bloqueado por algo faltante.

## 0. Preparación (una vez por host)

Variables (WSL/Linux; en Windows nativo usar rutas equivalentes):
```bash
export WS="/mnt/c/Users/Nicolas Pachon/.openmausbot/task-workspaces/e31efc63-42b8-4a4a-90df-3060fe1e6df0/47d1a719-a804-4d97-8bee-9a4ed7168c4d"
export SRC="/mnt/c/Users/Nicolas Pachon/Desktop/Proyectos/RELIC-project"
export EXP="/tmp/Track E_relic"
export RUN="run_$(date -u +%Y%m%dT%H%M%SZ)"
mkdir -p "$WS/raw/runs/$RUN/env"
```

- [ ] **0.1 Ventana silenciosa.** Reservar la máquina; cerrar navegadores, otros benchmarks y agentes. Verificar:
  ```bash
  uptime; ps -eo pid,pcpu,pmem,comm --sort=-pcpu | head -n 8
  # Windows: Get-CimInstance Win32_Processor | Select Name,LoadPercentage,NumberOfCores,NumberOfLogicalProcessors
  ```
  Criterio: carga < 0.5 por núcleo lógico y sin procesos ajenos > 2 % CPU durante la ventana. Si no se puede, registrar y marcar los números como exploratorios.
- [ ] **0.2 Huella de entorno** en `raw/runs/$RUN/env/`: `lscpu` (modelo, flags, L1d/L2/L3, núcleos, `hypervisor`), `free -b`, gobernador (`cat /sys/devices/system/cpu/cpu*/cpufreq/scaling_governor`), versión de SO/kernel, `gcc --version`, `python3 --version`.
  Confirmar que el host es el **objetivo** (i5-9400F / i7-6600U / ARMv8-A, ~8 GiB) o anotar la brecha. En ARMv8-A, verificar que NO se asume `dotprod/fp16/avx` (backend escalar).
- [ ] **0.3 Snapshot aislado** (no crea ramas, worktrees ni archivos en `$SRC`; solo `git archive` con `GIT_OPTIONAL_LOCKS=0`):
  ```bash
  bash "$WS/protocol/scripts/01_snapshot.sh" "$SRC" 3f3440e1fc89cafe53acd34ef51c80869e887c03 "$EXP/exp" "$WS/snapshot_manifest"
  ```
  Evidencia esperada: `commit`, `tree=02cbf920...`, 549 archivos, `archive_sha256=ccac4b41...`.
- [ ] **0.4 Copia compilable + build aislado** (todo objeto/binario/log fuera del snapshot y del repo):
  ```bash
  rm -rf "$EXP/build_copy" && mkdir -p "$EXP/build_copy"
  cp -a "$EXP/exp/snapshot/." "$EXP/build_copy/" && chmod -R u+w "$EXP/build_copy"
  python3 "$WS/protocol/scripts/02_build_snapshot.py" "$EXP/build_copy" "$EXP/build" "$EXP/logs"
  ```
  Sin `make` en WSL se usa este builder (replica flags de `tools/_build_release_normal.py`; `AVX2` solo en `*_avx2.c`). Con `make` disponible, ejecutar `make all` y las pruebas dentro de `$EXP/build_copy`, nunca en `$SRC`. Guardar `gcc --version` y hashes de binarios (`sha256sum "$EXP/build/"* > raw/runs/$RUN/env/binaries.sha256`).
- [ ] **0.5 Comprobar que el repo fuente no tiene nada atribuible a Track E**:
  ```bash
  GIT_OPTIONAL_LOCKS=0 git -C "$SRC" status --porcelain   # anotar salida; NO revertir cambios ajenos
  GIT_OPTIONAL_LOCKS=0 git -C "$SRC" rev-parse HEAD        # 3f3440e1...
  ```
  **Piloto:** snapshot/build OK; al tomar el snapshot (20:37:48Z) el árbol estaba limpio. En la verificación de cierre (21:10Z) aparecieron 8 archivos modificados y 1 PDF sin seguimiento con mtime 20:38:52Z–21:04:33Z, **ajenos a Track E** (probable trabajo concurrente de Antigravity/Teamwork; lista completa en `ENVIRONMENT_FINGERPRINT.md`); `HEAD` sigue en `3f3440e`, un solo worktree. No se tocaron ni revirtieron. El snapshot es `git archive` del commit, por lo que no incluye cambios de working tree.

---

## 1. D1 — Límite TL2/Q4 en CPU (pilotado; end-to-end BLOQUEADO)

### 1.1 Gate de corrección (obligatorio antes de cualquier timing)
- [x] `test_tl2_veclut` → log `raw/pilot/test_test_tl2_veclut.log`: `[PASS]`, paridad `max_diff=0` (escalar vs AVX2 B=1, VecLUT B=7, batch 1T/6T). *(Host piloto.)*
- [x] `test_kernels` → `raw/pilot/test_test_kernels.log`: `[PASS]`, backend `X86_64_AVX2_FMA_F16C`, ternario 2-bit, Q4_0_FP16 y 4X4, FWHT OK.
- [x] `test_q4_0_bench` → `raw/pilot/test_test_q4_0_bench.log`: **FAIL** `[FAIL] Q4_0 kernel mismatch at 0: ref=2.924886 avx=-0.000000 bat=2.926551`. **No se tocó el test ni el kernel.** Bloquea cualquier cifra de velocidad Q4 en este host hasta diagnóstico del dueño. `[B]`
- [x] `test_roofline_and_kv_invariance` → `raw/pilot/test_test_roofline_and_kv_invariance.log`: **SKIP rc=77**, falta `models/nano_model.relic`. No es PASS. `[B]`
- [ ] En hardware objetivo: repetir los 4 tests y **pegar los logs nuevos** en `raw/runs/$RUN/d1/`. Si algún test de corrección falla → D1 end-to-end de ese kernel queda **NO VERIFICADA** y no se reportan tok/s.

### 1.2 Microbenchmarks de techo local (sin modelo real)
- [x] **M1 barrido de working set + FMA** (`protocol/d1/microbench_d1.c`, 31 reps, 1T):
  ```bash
  gcc -O3 -mavx2 -mfma "$WS/protocol/d1/microbench_d1.c" -o "$EXP/microbench_d1" -lm
  "$EXP/microbench_d1" 31 | tee "$WS/raw/runs/$RUN/d1/microbench_d1_1t.jsonl"
  taskset -c 0,1 "$EXP/microbench_d1" 31 | tee "$WS/raw/runs/$RUN/d1/microbench_d1_2c.jsonl"   # ambos hilos si se quiere
  ```
  Tamaños 16 KiB → 256 MiB; guardar p05/p50/p95. En ARMv8-A usar un binario escalar equivalente o el de RELIC; no compilar AVX2.
  **Piloto (host i7-6500U VM):** 16 KiB 69.6 GB/s; 256 KiB 42.2; 1 MiB 22.4; 4 MiB 4.26; 16 MiB 4.09; 64 MiB 3.91; 256 MiB 3.41. FMA p50 16.7 / máx 32.8 GFLOP/s. Valores exploratorios, host ruidoso.
- [x] **M2 DRAM secuencial de RELC** (`scripts/bench_dram_read_bw.c` del snapshot, sin modificar):
  ```bash
  "$EXP/build/bench_dram_read_bw" 512 11 1 | tee "$WS/raw/runs/$RUN/d1/dram_512_t1.json"
  "$EXP/build/bench_dram_read_bw" 512 11 6 | tee "$WS/raw/runs/$RUN/d1/dram_512_t6.json"   # nº de núcleos físicos del host
  ```
  **Piloto:** 1T p50 4.14 GB/s (p05–p95 2.69–6.24); 2T p50 5.53 (3.50–10.89); primera ejecución no guardada 4.73/8.51 → dispersión alta. Repetir ≥3 veces en objetivo y reportar la más lenta/mediana.
- [x] **M3 kernel TL2 Vec-LUT** (`test_tl2_veclut`, shapes 2048² y 11008×2048, B∈{1,4,8,32}, 1T y nº físico de núcleos). **Piloto:** 1T GOPS ~0.69–1.91; 6T inválido en host de 4 vCPU (marcado en `d1_canonical.csv`). El test unitario imprime latencia media de pocas repeticiones (n=10/4): no es p95 ni E2E.
- [ ] **M4 Q4_0**: bloqueado por §1.1; no hay cifras Q4 válidas en este piloto. `[B]`
- [ ] **M5 roofline/KV**: bloqueado por falta de `models/nano_model.relic`. `[B]`
- [ ] **M6 End-to-end real** (requiere `.relic` real y servidor; ver §1.4). `[B]`
- [ ] **M7 Contadores**: `perf stat -e dram__bytes_read.sum,llc-misses,cache-misses,cpu-cycles,instructions` sobre decode real; si `perf` no da acceso a DRAM/LLC → marcar tráfico real **NO VERIFICADO** y reportar solo cota lógica. `[B]`
- [ ] **M8 Ablación causal**: comparar `K_ref` escalar, `K_tl2`, `K_mem` (lectura+suma trivial), variante `K_block` si se propone; si existe build sin SIMD (`RELIC_NO_SIMD=1`/ruta escalar), incluirla. Mismos shapes, datos deterministas, hilos. Cualquier `K_block` va en directorio experimental aparte, nunca reemplazando el baseline. `[B]`

### 1.3 Cálculos y registro de evidencia
- [ ] Normalizar los crudos del host objetivo a CSV canónico con `protocol/scripts/make_d1_csv.py` (ajustar `RUN/HOST` o pasar parámetros; el script actual refleja el piloto) o escribir filas con el mismo esquema de columnas (`PROTOCOLO §5.1`). Cada fila inválida se conserva etiquetada.
- [ ] Validar el contrato de datos antes de resumir: `python "$WS/protocol/scripts/validate_results.py" "$WS/protocol/resultados_schema.json" "$WS/raw/runs/$RUN/d1/d1_canonical.csv"` debe terminar con `errores=0` (y lo mismo para los JSONL D2).
- [ ] Resumen:
  ```bash
  python "$WS/protocol/scripts/summarize.py" d1 "$WS/raw/runs/$RUN/d1/d1_canonical.csv" \
    --out-json "$WS/raw/runs/$RUN/d1/summary_d1.json" --out-md "$WS/raw/runs/$RUN/d1/summary_d1.md"
  ```
- [ ] Derivar para cada shape/fase: `GB/s lógico = bytes_W / t` (con `bytes_W = rows × ceil((ceil(cols/3)×5)/8)` para TL2; 18 B/32 pesos para Q4_0_4X4), `GB/s_stream` local (M1/M2) y ratios `BW_obs/BW_stream`, `t_kernel/t_mem`.
- [ ] Aplicar la regla pre-registrada de B (sin cambiarla):
  - **BW domina (aceptar H1):** `BW_obs(K_tl2) ≥ 0.70 × BW_stream(W)` en >L3, `t_tl2 ≤ 1.20 × t_mem(B_w)` y escalado ~lineal con bytes fuera de caché.
  - **Cómputo/LUT/acceso domina (rechazar BW-puro):** `BW_obs < 0.40 × BW_stream(W)` y `t_tl2 > 1.5 × t_mem(B_w)` + perfil/ablación con stalls de ejecución/LUT.
  - **INCONCLUSA** en la zona intermedia o si depende de hilos/frecuencia. Reportar por régimen.
  - El gate de corrección manda: si `max_abs_err`/coseno/Top-1 falla, la cifra de velocidad **no es válida**.

### 1.4 End-to-end RELIC (cuando exista `.relic` real) `[B]`
- [ ] Obtener/copiar el `.relic` legítimo fuera del repo; registrar ruta, tamaño y `sha256sum`. *Hoy:* `models/` solo tiene `metadata.json`/`settings.json`, `golden_parity.bin` (0.64 MB) y `manifest.json`/`checksums.sha256` que listan `relic_core.relic` (1.80 GB) y cartuchos **ausentes**.
- [ ] Levantar servidor RELIC (ver `README.md` §4, `--no-cartridges`, `--threads N`; p. ej. `"$EXP/build/relic_cli" <modelo.relic> ...` o el servidor HTTP/SSE según CLI) y comprobar `/health`/`/v1/models`.
- [ ] Medir **prefill y decode por separado** (nunca mezclar): `pp∈{128,512,1024}`, `tg∈{64,128}`, 1 hilo y nº de núcleos físicos, ≥10 repeticiones (mínimo 5), `temperature=0`, `max_tokens` fijo.
- [ ] Cliente streaming propio para **TTFT** (marca del primer `delta.content`) y **TPOT** = `(latencia_total − TTFT)/(completion_tokens − 1)`; guardar por petición (p50/p95 por ítem y global). Alternativa: `llama-bench` solo para el comparador externo.
- [ ] **RSS/pico RSS** del proceso servidor durante prefill y decode (`/usr/bin/time -v`, `psutil`, o `PeakWorkingSet64`).
- [ ] **Bytes/token analíticos** desde el layout y **tráfico real** con `perf`/PCM (§1.2 M7).
- [ ] **Calidad**: perplejidad/divergencia KL o `frozen_suite_v1` con el scorer oficial, en el mismo modelo/cuantización/hilos; si se compara contra otra cuantización, mostrar la diferencia de calidad junto a la de velocidad.
- [ ] **Comparador justo:** mismo modelo/pesos, misma cuantización efectiva, mismo hardware, longitudes e hilos. `llama-bench` con `Q4_K_M` (lo único disponible en este host) **no** es comparable con RELIC TL2/Q4_0_4X4: se reporta como línea base externa separada hasta tener GGUF/RELIC equivalentes. Registrar comandos y JSON crudo (UTF-8, sin BOM; en PowerShell 5 no usar `>` directo porque escribe UTF-16LE).
- [ ] Repetir en i7-6600U, i5-9400F y ARMv8-A si están disponibles; no extrapolar de uno a otro.

### 1.5 Criterio de cierre D1
D1 se declara **VERIFICADA** solo si: gate de corrección PASS; hay número end-to-end (prefill/decode/TTFT/TPOT/RSS) con `.relic` real en al menos un host objetivo; hay contadores o ablación suficiente para la afirmación causal; y los crudos están normalizados y resumidos. En cualquier otro caso: **NO VERIFICADA** con la lista exacta de faltantes (`PROTOCOLO §8`).

---

## 2. D2 — Presupuesto adaptativo de razonamiento (arnés listo; ejecución real BLOQUEADA)

### 2.1 Prerrequisitos
- [ ] Servidor local external provider-compatible con modelo real (RELIC server o `llama-server`), mismo modelo/cuantización/hilos para todas las políticas; registrar URL, versión y `sha256` de pesos. `[B]`
- [ ] **Dev set sellado** por el líder (≥20–40 casos del esquema de la suite, con ground truth) y **test set sellado** distinto. Publicar hashes antes de ejecutar. No calibrar con `frozen_suite_v1` (su regla lo prohíbe) ni reutilizar la suite humo como test científico.
- [ ] **Arena para `python_exec`**: contenedor/VM desechable sin red, usuario sin privilegios, timeout 5 s, cuota de memoria. Sin arena, esas 20 tareas se reportan como **no evaluadas** y no se cuentan como acierto ni fallo. `[B]`
- [ ] Confirmar que `frozen_suite_v1.json` conserva su hash: `sha256 = f264289c70ac97934b1f278ea161289aad8057c4c96e7597b5baa0f1b6f2397f`.

### 2.2 Calibración (solo en dev)
- [ ] Correr `greedy` en dev (T=0) con `--seeds` de calibración y extraer `mean_nll` por ítem. Elegir `tau_low` (y `tau_high` si se usa) con un criterio fijado **antes** de mirar test (p. ej. cuantil de NLL de respuestas incorrectas de dev); registrar rejilla probada y valor elegido.
- [ ] Congelar `K`, `B`, `time_limit_s`, `temperature`, `top_p`, umbrales y prompts en un `config.json` con hash. No cambiarlos tras ver test.

### 2.3 Ejecución en test (mismos límites para todas las políticas)
```bash
BASE="--base-url http://127.0.0.1:8080/v1 --model <id> --suite <test_sellado.json> --suite-sha256 <hash>"
COMMON="--seeds 1,2,3,4,5,7,11 --max-total-tokens 256 --time-limit-s 120 --temperature 0.8 --top-p 0.95"
OUT="$WS/raw/runs/$RUN/d2"
python "$WS/protocol/d2/d2_eval.py" $BASE $COMMON --policy greedy        --policy-idx 0 --out "$OUT/d2_greedy.jsonl"
python "$WS/protocol/d2/d2_eval.py" $BASE $COMMON --policy fixed_budget  --policy-idx 1 --out "$OUT/d2_fixed_budget.jsonl"
python "$WS/protocol/d2/d2_eval.py" $BASE $COMMON --policy best_of_k --k 2 --policy-idx 2 --out "$OUT/d2_best_of_k_k2.jsonl"
python "$WS/protocol/d2/d2_eval.py" $BASE $COMMON --policy best_of_k --k 3 --policy-idx 3 --out "$OUT/d2_best_of_k_k3.jsonl"
python "$WS/protocol/d2/d2_eval.py" $BASE $COMMON --policy adaptive  --k 2 --tau-low <tau> --policy-idx 4 --out "$OUT/d2_adaptive_k2.jsonl"
python "$WS/protocol/d2/d2_eval.py" $BASE $COMMON --policy adaptive  --k 3 --tau-low <tau> --policy-idx 5 --out "$OUT/d2_adaptive_k3.jsonl"
# Ablaciones obligatorias de B:
python "$WS/protocol/d2/d2_eval.py" $BASE $COMMON --policy adaptive --k 3 --tau-low <tau> --ignore-nll --policy-idx 6 --out "$OUT/d2_adaptive_k3_no_nll.jsonl"
python "$WS/protocol/d2/d2_eval.py" $BASE $COMMON --policy adaptive --k 3 --tau-low <tau> --no-abstain --policy-idx 7 --out "$OUT/d2_adaptive_k3_no_abstain.jsonl"
python "$WS/protocol/d2/d2_eval.py" $BASE $COMMON --policy adaptive --k 3 --tau-low <tau> --ignore-nll --no-abstain --policy-idx 8 --out "$OUT/d2_adaptive_k3_verifier_only.jsonl"
# Solo si hay arena aislada:
# python "$WS/protocol/d2/d2_eval.py" ... --allow-code-exec ...
```
Notas:
- `--policy-idx` solo desplaza la semilla base entre políticas (evita colisión de semillas); no cambia la política.
- Si se sospecha truncamiento por presupuesto (p. ej. modelos con `thinking`), subir `max_total_tokens` (B) para todas las políticas por igual y registrar la decisión; no solo para una.
- `--limit N` sirve solo para humo y marca `partial=true`: no usar para el resultado final.

### 2.4 Agregación y decisión
```bash
python "$WS/protocol/scripts/validate_results.py" "$WS/protocol/resultados_schema.json" "$OUT"/d2_*.jsonl
python "$WS/protocol/scripts/summarize.py" d2 "$OUT"/d2_*.jsonl \
  --out-json "$OUT/summary_d2.json" --out-md "$OUT/summary_d2.md"
```
- [ ] Revisar en `summary_d2.md`: por semilla (exactitud + IC95 Wilson, cobertura, FP/respondidas, abstención correcta, rescatados, tokens, latencias p50/p95, TTFT, TPOT, tiempo de verificador), agregado entre semillas y McNemar bilateral exacto contra Best-of-K emparejado por semilla/ítems.
- [ ] Reportar también el % de ítems con `tokens_estimated=true` y errores de red/parseo (`attempts[].error`), y cuántas veces el servidor ignoró `seed` (si se observa no-determinismo entre semillas, documentarlo).
- [ ] Aplicar los criterios de B tal cual:
  - **S1 aceptada como candidata:** vs Best-of-K fijo a igual presupuesto medio: Δexactitud ≥ −1.0 pp **y** ≥10 % menos tokens medios **o** p50 de latencia menor **y** FP no sube > 2.0 pp.
  - **Rechazada:** pierde > 1.0 pp a igual coste, o FP sube > 2.0 pp, o la ventaja desaparece con semillas fijas/hardware.
  - **S2 rechazada:** la asignación adaptativa no supera al presupuesto fijo a igual `E[tokens]` (dentro del ruido de semillas).
  - **Ablaciones mandatorias:** sin verificador, sin NLL, siempre-escalar / nunca-escalar. Si el beneficio depende solo del verificador, la política de razonamiento no es la causa.
  - Reportar p95 de latencia siempre; no ocultar colas.
- [ ] Contar el coste del verificador (`verifier_time_s`, `grade_time_s`) en latencia; si el verificador real es externo (p. ej. ejecución de tests en arena), añadir su tiempo real.

### 2.5 Validación de mecanismo sin modelo (hecha; NO es evidencia científica)
- [x] `python protocol/scripts/run_mock_smoke.py` → `raw/simulated/summary_simulated.md` y 5 JSONL. Resultado: greedy/fixed 0.667; best_of_k K=2 0.833 con 2.00 tokens y 16.7 % FP; adaptive K=2 0.833 con 1.33 tokens, cobertura 0.833, 0 FP; adaptive K=3 1.000 con 1.50 tokens. McNemar adaptive K=3 vs BoK K=2: +16.7 pp, p=0.001953. **Respuestas y latencias simuladas.**
- [ ] Repetir el smoke tras cualquier cambio a `d2_eval.py`/`summarize.py` para detectar regresiones de contabilidad.

---

## 3. Cierre de campaña

- [ ] Comprobar de nuevo que no haya cambios atribuibles a Track E en `$SRC` ni worktrees nuevos (`git status --porcelain`, `git worktree list`). Si hay cambios de otros agentes, **documentarlos sin revertirlos**; registrar también que RELIC Zero no se tocó.
- [ ] Generar hashes de todo lo nuevo: `sha256sum raw/runs/$RUN/**/* protocol/**/* > raw/runs/$RUN/MANIFEST_SHA256.txt` (y anotarlos en `raw/README.md`).
- [ ] Copiar `failures.jsonl` del run y cualquier anomalía (caídas, timeouts, warnings de compilación, throttling térmico).
- [ ] Entregar a MausBot: ruta del resumen, tabla de decisión H1/H2, lista de `NO VERIFICADO` con faltantes exactos, y qué se ejecutó realmente vs qué es piloto/simulado.

## 4. Estado actual de este checklist (2026-12-23, host piloto i7-6500U VM)

| Bloque | Estado | Evidencia |
|---|---|---|
| 0. Snapshot + build aislado | Hecho (host piloto) | `snapshot_manifest/*`, `raw/pilot/snapshot_manifest.json` |
| 1.1 Gate corrección | TL2 y kernels PASS; Q4 **FAIL**; roofline **SKIP** | `raw/pilot/test_test_*.log`, `raw/pilot/failures.jsonl` |
| 1.2 M1/M2/M3 microbenchmarks | Hecho en host piloto (ruidoso) | `raw/d1_microbench_d1_host.jsonl`, `raw/pilot/d1_dram_512_t*.json`, `raw/pilot/test_test_tl2_veclut.log` |
| 1.2 M4–M8 / 1.4 E2E | **BLOQUEADO** | falta `.relic` real, hardware objetivo, contadores, host silencioso |
| 2.1–2.4 D2 real | **BLOQUEADO** | falta servidor/modelo, dev/test sellados, arena `python_exec`, calibración |
| 2.5 Smoke simulado | Hecho (solo mecanismo) | `raw/simulated/*` |
