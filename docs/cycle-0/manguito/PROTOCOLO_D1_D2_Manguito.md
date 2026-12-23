# Protocolo de baseline y reproducción — D1 y D2

**Autor:** Manguito (Agente E — Verificador experimental y de reproducibilidad, RELIC)  
**Fecha:** 2026-12-23 (America/Bogota)  
**Snapshot de referencia:** RELIC-project `main` @ `3f3440e1fc89cafe53acd34ef51c80869e887c03` (árbol `02cbf9208f7f034706d4e7d74c006522b84ee6cc`, `snapshot.tar` sha256 `ccac4b41a1f4485a36b7d1df987489ce1f7b5ac8734e75e1d1170c6666a5756f`)  
**Regla:** nada de este documento se ejecutó sobre la rama de Antigravity/Teamwork ni sobre RELIC Zero. Todo el código del snapshot se compiló en una copia aislada en WSL; los pesos/modelos y binarios de terceros se leyeron de rutas externas sin escribir en ellas.

---

## 0. Veredicto corto

| Ítem | Estado | Qué hay / qué falta |
|---|---|---|
| **D1 end-to-end RELIC (prefill/decode, TTFT, TPOT, RSS)** | **NO VERIFICADA** | No hay ningún `.relic` real en `RELIC-project/models/` (solo `metadata.json`/`settings.json` y `golden_parity.bin`). El test de roofline/KV se saltó solo (`rc=77`, pide `models/nano_model.relic`). |
| **D1 microbenchmarks aislados** | **Piloto ejecutado; NO es veredicto** | TL2 Vec-LUT 1T y paridad OK; test Q4 falló (ver §6); barrido de working-set y FMA ejecutados; host i7-6500U virtualizado y ruidoso, no es hardware objetivo. |
| **D1 hardware objetivo (i5-9400F / i7-6600U / ARMv8-A, ~8 GiB)** | **NO VERIFICADA / BLOQUEADA** | No hay acceso a esas máquinas ni a ARMv8-A; faltan contadores de memoria (DRAM bytes reales) y un entorno silencioso. |
| **D2 comparación real de políticas** | **NO VERIFICADA** | Arnés `d2_eval.py` implementado y validado solo contra servidor simulado; no se ejecutó inferencia real por tiempo/ruido del host; umbrales `tau_low` sin calibrar en dev; falta suite sellada de test y adaptador/sandbox para `python_exec`. |
| **Reproducibilidad de propuestas de B** | **Revisada** | Ver `REVISION_REPRODUCIBILIDAD_B.md`: S1 (D1) ejecutable con matices; S2 (D1) no implementada; S1/S2 (D2) ejecutables solo tras cerrar huecos de datos, verificador y calibración. |

---

## 1. Aislamiento, snapshot y licencias

### 1.1 Regla de oro
- El checkout fuente se trata como **solo lectura**. No se hace `git checkout`, `build`, `make test`, ni se ejecuta nada que escriba en `RELIC-project/`.
- No se toca la rama/archivos/config/pruebas de Antigravity/Teamwork ni `RELIC Zero` ni sus checkpoints.
- Todo artefacto (objetos, binarios, logs, CSV/JSONL, scripts propios) vive bajo esta carpeta de trabajo de Manguito, nunca dentro del repo fuente ni del repo público clonado.

### 1.2 Crear el snapshot (comando ejecutable)
```bash
# En WSL; SRC apunta al checkout fuente, nunca se escribe alli.
export GIT_OPTIONAL_LOCKS=0
bash protocol/scripts/01_snapshot.sh \
  "/mnt/c/Users/Nicolas Pachon/Desktop/Proyectos/RELIC-project" \
  3f3440e1fc89cafe53acd34ef51c80869e887c03 \
  /tmp/manguito_relic/exp \
  "$PWD/snapshot_manifest"
```
Salida esperada (obtenida): `commit=3f3440e... tree=02cbf920... files=549 bytes=11306585 archive_sha256=ccac4b41...`; el script copia `snapshot.tar`, `.sha256` y `manifest.json` a `snapshot_manifest/` y deja el snapshot extraído en `chmod -R a-w` (solo lectura). Para compilar se copia a `build_copy/` y se hace `chmod -R u+w` allí; el snapshot original no se modifica.

### 1.3 Licencias antes de reutilizar código
- RELIC-project: **MIT License** (`LICENSE`, 1,083 B, "Copyright (c) 2026 RELIC Project Contributors"). El arnés D2 adapta los graders de `benchmarks/run_frozen_eval.py` (commit `3f3440e`) y lo atribuye en su cabecera; si se copia más código de RELIC a otro repo, conservar copyright y licencia MIT.
- llama.cpp: usar solo como comparador externo, no copiar código sin revisar su licencia; registrar commit `cbe28bb` y binario usado.
- Repo público `dev-nikolas/relic-investigations` (commit `f8aa489`): **MIT License** ("Copyright (c) 2026 Nicolas Pachon").

### 1.4 Estructura de carpetas experimental (contrato)
```
47d1a719-.../                       # carpeta de trabajo de Manguito
├── PROTOCOLO_D1_D2_Manguito.md     # este documento
├── CHECKLIST_EJECUTABLE.md         # comandos paso a paso y árbol de logs
├── REVISION_REPRODUCIBILIDAD_B.md  # revisión de S1/S2 de B
├── ENVIRONMENT_FINGERPRINT.md
├── protocol/
│   ├── d1/microbench_d1.c          # barrido working-set + pico FMA (propio)
│   ├── d2/d2_eval.py               # arnés de políticas D2
│   ├── d2/mock_server.py           # servidor simulado (solo prueba de mecanismo)
│   ├── d2/manguito_smoke_v1.json   # suite humo 12 casos (NO científica)
│   ├── scripts/{01_snapshot.sh,02_build_snapshot.py,make_d1_csv.py,summarize.py,run_mock_smoke.py,validate_results.py}
│   └── resultados_schema.json
├── snapshot_manifest/{snapshot.tar,snapshot.tar.sha256,manifest.json}
├── external/relic-investigations/  # clon público solo lectura (f8aa489)
└── raw/
    ├── pilot/                      # crudos D1 del piloto + d1_canonical.csv + summary_d1.*
    ├── simulated/                  # crudos/ resumen D2 contra mock (NO evidencia científica)
    └── runs/<run_id>/...           # (a crear) crudos de campañas reales
```

---

## 2. Entorno y condiciones de una medición válida

1. **Hardware objetivo real** (no asumir): ejecutar `lscpu`/`wmic`/sysfs y registrar CPU exacta, nº físico/lógico, L1/L2/L3, RAM total y disponible, gobernador (`scaling_governor`), frecuencia, temperatura/throttling. Host del piloto: i7-6500U, 2c/4t, L3 4 MiB, 31.41 GiB Windows / 15.3 GiB WSL, VM con flag `hypervisor`; **no** es i5-9400F, **no** es i7-6600U exacto, **no** ARMv8-A, **no** ~8 GiB. Ver `ENVIRONMENT_FINGERPRINT.md`.
2. **Host silencioso**: ningún otro agente, benchmark, navegador ni actualización corriendo. Verificar carga (`uptime`, `Get-CimInstance Win32_Processor | Select LoadPercentage`) y repetir si `load average` > 0.5 o si la dispersión entre repeticiones es alta. En el piloto hubo otros agentes del laboratorio en la misma máquina: `llama-bench` tg64 t=2 dio muestras 0.423–1.672 tok/s; **no usar esos números como línea base**.
3. **Afinidad e hilos**: fijar hilos al número de núcleos **físicos** (2 en i7-6600U, 6 en i5-9400F); no usar 6 hilos en un host de 4 vCPU. Registrar máscara de CPU (`taskset`/`--cpu-mask`). En el piloto las columnas 6T de TL2 se marcaron inválidas por sobresuscripción.
4. **Build reproducible**: registrar compilador, versión, flags, commit y hash del binario. En WSL no hay `make`: se usó `protocol/scripts/02_build_snapshot.py` replicando `tools/_build_release_normal.py` (`-D_GNU_SOURCE -O3 -std=c11 -Wall -Wextra -Iinclude -Isrc`, AVX2 solo en `*_avx2.c`: `-mavx2 -mfma -mf16c`). En máquinas con `make`, usar `make all` / `make test` dentro de la copia writable del snapshot.
5. **Datos sintéticos**: generar en el propio benchmark con semilla fija (los tests de RELIC usan patrones deterministas `((i*73+19)&0xFF)`, `sinf(i*0.013f)`); no descargar datasets para microbenchmarks. Registrar hash del código del test.
6. **Conservar siempre**: comando exacto, salida completa, código de salida, stderr, logs crudos, fecha UTC, hash de binario/snapshot, y **fallos** (no borrarlos ni “arreglarlos” en el benchmark). Si un test falla, se registra y se invalida la métrica dependiente.

---

## 3. D1 — ¿Qué limita TL2/Q4 en CPU: ancho de banda, acumulación/LUT o caché?

### 3.1 Hipótesis y regla de decisión pre-registrada (de B, no modificada)
- **H1 (aceptar bandwidth-domina)** solo si, para working set > L3 y en el hardware objetivo: `BW_obs(kernel) ≥ 0.70 × BW_stream(W)`, `t_kernel ≤ 1.20 × t_mem(B_w)` y el tiempo escala ~linealmente con bytes al salir de caché.
- **H1 (rechazar bandwidth-puro)** si `BW_obs(kernel) < 0.40 × BW_stream(W)`, `t_kernel > 1.5 × t_mem(B_w)` y hay evidencia de stalls de ejecución/LUT/carga (perfil o ablación). 
- **INCONCLUSA** entre umbrales o si depende de hilos/frecuencia. Categorías no exclusivas: reportar por régimen (prefill/decode, forma, hilos, working set).
- **Gate de corrección**: `max_abs_err`, error relativo L2, coseno y Top-1 vs referencia escalar/FP32. Si falla corrección, la cifra de velocidad **no es válida** y no se reporta como mejora.
- **No** se permite cambiar el benchmark, el conjunto de datos ni las tolerancias después de ver resultados para favorecer una propuesta.

### 3.2 Comparadores justos
- **Mismo modelo, misma cuantización, mismo hardware, mismas longitudes, batch e hilos** en cualquier comparación RELIC vs llama.cpp. El piloto solo tenía `Qwen2.5-Coder-1.5B-Instruct Q4_K_M` de llama.cpp: se reporta como **baseline externo separado**, no como cabeza a cabeza con RELIC Q4_0_4x4/TL2.
- Para aislar formato: mismo shape y mismos datos sintéticos; comparar (`K_ref` escalar dequant+dot), (`K_tl2` TL2/LUT actual), (`K_mem` memcpy/suma trivial = techo de bytes), (`K_block` tiling/panel contiguo si se propone), y idealmente Q8/FP16 como control “más bytes pero menos unpack”.
- Reportar siempre: motor+versión, modelo, cuantización, hardware, hilos/afinidad, longitud prompt (`pp`), longitud generación (`tg`), batch, calidad (perplejidad/divergencia o corrección de capa) y estado de validez.

### 3.3 Métricas y cómo medirlas
| Métrica | Definición operativa | Cómo se obtiene |
|---|---|---|
| Prefill y decode separados | prefill = procesar prompt (batch>1); decode = 1 token por paso | `llama-bench -p N` y `-n N` por separado; en RELIC benchmark/profile CLI o instrumentación `RELIC_PROFILE_TIMING`; nunca mezclar |
| TTFT | tiempo desde petición hasta primer token de contenido | cliente HTTP con streaming SSE (marca de tiempo por chunk); en CLI, tiempo hasta primer token emitido |
| TPOT | `(latencia_total − TTFT)/(n_tokens_generados − 1)` | mismo cliente; reportar también tok/s decode = `1/TPOT` |
| tok/s | tokens generados / tiempo de la fase; prefill tok/s = tokens prompt / tiempo prefill | `llama-bench` (`avg_ts`), contadores del motor |
| p50 / p95 | mediana y percentil 95 por ítem o por repetición (definir cuál) | al menos 5 repeticiones (preferir ≥10); guardar muestras crudas, no solo medias |
| RSS / pico RSS | memoria residente máxima del proceso | `/usr/bin/time -v` (Maximum resident set size), `psutil.Process.memory_info().rss`, o `Get-Process PeakWorkingSet64`; muestrear durante carga y decode |
| Bytes por token (analítico) | bytes de pesos activos leídos por token + KV + activaciones | contar del layout (p. ej. Q4_0_4x4 18 B/32 pesos; TL2 `row_stride=((cols+2)/3*5+7)/8` bytes/fila) |
| Tráfico de memoria real | bytes DRAM/LLC movidos por token | **contadores hardware** (Linux `perf stat -e dram__bytes_read.sum,llc-misses`, Intel PCM, `perf mem`); si no hay acceso a contadores, marcar **NO VERIFICADO**. `bytes_pesos_activos × tok/s` es solo cota lógica superior si se lee todo una vez, no tráfico medido |
| Errores numéricos | `max_abs`, `max_rel`, RMSE, coseno, KL de logits, Top-1 match | referencia escalar/FP64 o PyTorch FP32 (si hay modelo real); en tests sintéticos, `relic_matvec_*_scalar` vs AVX2/batch/paralelo |
| Energía (opcional) | julios/token o vatios medios | RAPL `powercap`/`energy_uj` si es legible; si no, NO VERIFICADO; no bloquear por esto |

**Separación obligatoria**: los microbenchmarks de kernel (ms, GOPS, GB/s lógicos) **no** son tok/s end-to-end. Cualquier afirmación de mejora end-to-end requiere medición con pesos reales y calidad preservada.

### 3.4 Microbenchmarks mínimos (orden de ejecución)
1. **M0 — Corrección de kernels** (sin timing): `test_tl2_veclut` (paridad escalar vs AVX2 B=1, VecLUT B=7, batch paralelo, 1T/6T) y `test_q4_0_bench` (Q4_0 vs escalar). Si uno falla, se registra y no se usa su timing.
2. **M1 — Barrido de working set** (`protocol/d1/microbench_d1.c`): lectura secuencial AVX2 sobre buffers de 16 KiB, 64 KiB, 256 KiB, 1 MiB, 4 MiB, 16 MiB, 64 MiB y 256 MiB, 31 repeticiones, p05/p50/p95; más pico FMA AVX2 (8 acumuladores). Distingue L1/L2/L3/DRAM y fija techos locales. Compilar: `gcc -O3 -mavx2 -mfma protocol/d1/microbench_d1.c -o /tmp/.../microbench_d1 -lm`.
3. **M2 — DRAM secuencial de RELIC** (`scripts/bench_dram_read_bw.c` del snapshot, sin modificar): `./bench_dram_read_bw 512 11 1` y `... 512 11 2` (bufers ≥256 MiB, AVX2 + escalar; imprime JSON con p05/p50/p95/pico). Es el techo `BW_stream` para el criterio de B.
4. **M3 — Kernel TL2 Vec-LUT actual** (`tests/unit/ops/test_tl2_veclut.c` del snapshot, sin modificar): shapes 2048×2048 y 11008×2048, B∈{1,4,8,32}, 1T y 6T. En hosts de 4 vCPU, **solo 1T es válido**; 6T se conserva pero marcado inválido. Calcular `bytes_W = rows × ceil((ceil(cols/3)×5)/8)` para derivar GB/s lógico efectivo; GOPS reportado por el test = `2*rows*cols*B/t`.
5. **M4 — Kernel Q4_0** (`tests/integration/test_q4_0_bench.c`): corrección + timing. **En este piloto falló** (§6); no hay número Q4 válido.
6. **M5 — Roofline/KV de RELIC** (`tests/integration/test_roofline_and_kv_invariance.c`): requiere `models/nano_model.relic`; si no existe sale `rc=77` y se marca SKIP. No interpretarlo como PASS.
7. **M6 — End-to-end real** (pendiente de pesos `.relic`): `pp` y `tg` separados para Qwen2.5-Coder-1.5B-Instruct Q4_0_4x4 y TL2 si existe, a longitudes fijas (p. ej. pp128/512/1024, tg64/128), 1 hilo y nº de núcleos físicos, ≥5 repeticiones; usar el servidor HTTP de RELIC con cliente streaming para TTFT/TPOT y RSS; guardar salidas generadas y su corrección (perplejidad/divergencia vs referencia o mismas tareas congeladas).
8. **M7 — Contabilidad de tráfico y perfil**: `perf stat`/PCM sobre decode real si el host lo permite; si no, queda como NO VERIFICADO y solo se reporta bytes analíticos y techo de banda.
9. **M8 — Ablación causal**: dentro del snapshot y sin tocar el benchmark, probar variantes ya existentes (`RELIC_NO_SIMD=1` / `build/release_nosimd`, hilos 1 vs N, `K_mem` vs kernel) y registrar roturas de linealidad al cruzar L2/L3 y escalado con hilos. Cualquier propuesta de layout (B/D) se mide como variante aparte contra estos mismos controles, nunca reemplazando el baseline.

### 3.5 Comandos usados en el piloto (reproducibles)
```powershell
# 0) Snapshot y build aislado (WSL) — ver CHECKLIST_EJECUTABLE.md
wsl -d Ubuntu -- python3 /tmp/02_build_snapshot.py \
  /tmp/manguito_relic/exp/snapshot /tmp/manguito_relic/build /tmp/manguito_relic/logs
# 1) DRAM 512 MiB, 1T y 2T
wsl -d Ubuntu -- /tmp/manguito_relic/build/bench_dram_read_bw 512 11 1
wsl -d Ubuntu -- /tmp/manguito_relic/build/bench_dram_read_bw 512 11 2
# 2) Microbench propio (31 reps)
wsl -d Ubuntu -- gcc -O3 -mavx2 -mfma /tmp/manguito_relic/microbench_d1.c -o /tmp/manguito_relic/microbench_d1 -lm
wsl -d Ubuntu -- /tmp/manguito_relic/microbench_d1 31
# 3) llama.cpp baseline externo (Windows; salida UTF-8, evitar redireccion UTF-16 de PS5)
& 'C:\AI-dev\llama.cpp\build\bin\Release\llama-bench.exe' `
  -m 'C:\AI-dev\models\qwen2.5-coder-1.5b-instruct-q4_k_m.gguf' `
  -ngl 0 -p 512 -n 64 -t 2,4 -r 3 --no-warmup -o json
```
Los binarios de tests (`test_tl2_veclut`, `test_kernels`, `test_q4_0_bench`, `test_roofline_and_kv_invariance`) los compila y ejecuta `02_build_snapshot.py`; sus logs están en `raw/pilot/test_test_*.log`.

### 3.6 Evidencia cruda del piloto (host i7-6500U VM ruidoso; NO veredicto D1)
**M1 working-set + FMA (`raw/d1_microbench_d1_host.jsonl`, 31 reps, 1T):**

| Working set | GB/s p50 | p05–p95 | Expectativa |
|---:|---:|---:|---|
| 16 KiB | 69.6 | 2.4–87.9 | L1d |
| 64 KiB | 42.6 | 2.3–61.5 | L1/L2 |
| 256 KiB | 42.2 | 2.3–47.4 | L2 |
| 1 MiB | 22.4 | 2.3–37.1 | L2/L3 |
| 4 MiB | 4.26 | 1.9–15.9 | borde L3 (4 MiB) |
| 16 MiB | 4.09 | 1.9–12.7 | DRAM/LLC |
| 64 MiB | 3.91 | 1.65–13.7 | DRAM |
| 256 MiB | 3.41 | 2.05–5.73 | DRAM |

FMA AVX2 1T: p50 16.7 GFLOP/s, máx 32.8 GFLOP/s. La caída L2→L3 es nítida (~42 → ~4 GB/s) y el p05 ~2.3 GB/s en tamaños pequeños delata interrupciones/robo de CPU de la VM: **host no apto para conclusiones finas**.

**M2 DRAM 512 MiB (segunda ejecución guardada):** 1T p50 4.14 GB/s (p05–p95 2.69–6.24); 2T p50 5.53 GB/s (3.50–10.89). En una ejecución previa no guardada dio 4.73 y 8.51 GB/s p50: dispersión grande entre ejecuciones.

**M3 TL2 Vec-LUT (1T, `raw/pilot/test_test_tl2_veclut.log`):**

| Shape | B | ms | GOPS reportado | GB/s lógico de W (si se lee W una vez/call) |
|---|---:|---:|---:|---:|
| 2048×2048 (W≈854 KiB) | 1 | 10.977 | 0.76 | 0.080 |
| 2048×2048 | 4 | 17.705 | 1.90 | 0.049 |
| 2048×2048 | 8 | 35.239 | 1.90 | 0.025 |
| 2048×2048 | 32 | 143.629 | 1.87 | 0.006 |
| 11008×2048 (~4.48 MiB) | 1 | 65.376 | 0.69 | 0.072 |
| 11008×2048 | 4 | 99.000 | 1.82 | 0.048 |
| 11008×2048 | 8 | 202.938 | 1.78 | 0.023 |
| 11008×2048 | 32 | 754.715 | 1.91 | 0.006 |

Paridad TL2: `max_diff=0` en todos los contrastes (escalar vs AVX2 B=1, VecLUT B=7, batch paralelo, 1T/6T). Columnas 6T en el crudo están marcadas `INVALIDO_host_4vCPU_6hilos_sobresuscribe`.

**Lectura limitada:** en este microbenchmark sintético y este host, el kernel TL2 Vec-LUT 1T mueve como máximo ~0.07–0.08 GB/s lógicos de W, dos órdenes de magnitud por debajo del stream DRAM (~3.4–4.1 GB/s 1T) y tres por debajo de L2 (~42 GB/s); al aumentar B de 4 a 32 el tiempo crece ~8× y GOPS se estanca en ~1.9. Eso es consistente con un límite de **cómputo/LUT/acumulación por fila**, no con ancho de banda secuencial puro, **para esta ruta Vec-LUT tal como la ejercita el test**. No permite concluir sobre el motor RELIC completo (otra ruta de kernel, capas reales, KV, atención, sampling) ni sobre i5-9400F/i7-6600U/ARMv8-A. Para afirmar un mecanismo causal faltan contadores (M7), ablación K_mem/K_ref/K_block (M8) y decode real (M6).

**M0/M4/M5:** `test_kernels` PASS (paridad ternaria 2-bit, Q4_0_FP16 y Q4_0_FP16_4X4 escalar/AVX2/batch, FWHT); `test_q4_0_bench` **FAIL** (`ref=2.924886 avx=-0.000000 bat=2.926551`); `test_roofline_and_kv_invariance` **SKIP rc=77** (falta `models/nano_model.relic`). Ver `failures.jsonl`.

**llama.cpp externo (exploratorio, `raw/d1_llamabench_qwen15_q4km_pp512_tg64_t2_t4.json`, 3 reps, `--no-warmup`):**

| Fase | Hilos | Media tok/s | sd | Muestras |
|---|---:|---:|---:|---|
| pp512 | 2 | 10.13 | 1.13 | 8.94, 10.27, 11.19 |
| pp512 | 4 | 12.03 | 0.96 | 12.78, 12.36, 10.96 |
| tg64 | 2 | 1.22 | 0.70 | 1.67, 1.58, 0.42 |
| tg64 | 4 | 1.99 | 1.06 | 0.80, 2.86, 2.30 |

Con tg64 t=2 = 1.22 tok/s y ~1.11 GB de modelo, el tráfico lógico sería ~1.36 GB/s, lejos de 4–5.5 GB/s de stream; pero la varianza (0.42–1.67) y el ruido del host hacen que **no** se pueda atribuir a límite de cómputo vs memoria. Solo sirve para mostrar el formato y que el host no es publicable.

### 3.7 Cuándo marcar D1 como NO VERIFICADA
- No hay `.relic` real del modelo/cuantización a evaluar → end-to-end NO VERIFICADO.
- El test de corrección del kernel falla → cualquier tok/s de ese kernel es inválido.
- El host no es el objetivo o está cargado (varianza > 10–15% o carga de otros procesos) → solo exploratorio.
- No hay contadores de memoria y la afirmación es “ancho de banda” → máximo se puede hablar de cota lógica; tráfico real NO VERIFICADO.
- Falta ARMv8-A/i5-9400F/i7-6600U → no extrapolar.

---

## 4. D2 — ¿Cuándo gastar cómputo adicional en razonamiento sin dañar latencia ni precisión?

### 4.1 Políticas comparadas (implementadas en `protocol/d2/d2_eval.py`)
Todas usan el mismo modelo, cuantización, hardware, plantilla de prompt, `max_total_tokens` (tokens de completion por ítem, suma de intentos), `time_limit_s` por ítem y semillas registradas. `seed` por intento = `seed_base + 1000*policy_idx + attempt_idx`; la temperatura es 0.0 para greedy/primer intento adaptativo y configurable (defecto 0.8, top_p 0.95) para muestreo.

1. **greedy**: 1 intento, T=0, `max_tokens = min(max_tokens_del_item, B)`.
2. **fixed_budget**: 1 intento, T=0, `max_tokens = B` (mismo tope total; en modelos no-razonadores suele colapsar a greedy porque paran en EOS; sirve para modelos con thinking).
3. **best_of_k**: K intentos con muestreo, cada uno con `cap = min(max_tokens_item, floor(B/K))`; elige el primer intento verificado; si ninguno verifica, el de menor NLL medio; si no hay logprobs, el último. No abstiene (cobertura 100%).
4. **adaptive** (S1 de B): intento 0 greedy; en cada intento evalúa verificador determinista estricto (`semantic_ok and format_ok`) y señal `mean_nll` (de logprobs del servidor). Si verificado y (`mean_nll ≤ tau_low` o sin señal): acepta y para. Si no, reintenta con muestreo mientras queden tokens/tiempo/intentos (máx K). Un verificado de baja confianza nunca se descarta. Si tras K intentos ninguno verifica y `abstain_on_fail=true`: **ABSTIENE**. `--ignore-nll` es la ablación sin señal de incertidumbre; `--no-abstain` elimina la abstención.

### 4.2 Tareas congeladas y separación dev/test
- **Test primario del lab**: `RELIC-project/benchmarks/frozen_suite_v1.json` (40 casos: 20 `python_exec`, 8 `strict_int`, 7 `strict_json`, 5 `strict_exact_case`), `suite_id=relic_frozen_suite_v1`, `frozen_date=2026-11-19`, `sha256=f264289c70ac97934b1f278ea161289aad8057c4c96e7597b5baa0f1b6f2397f`. Sus reglas prohíben ajustar prompts/equivalencias/hiperparámetros mirando fallos de esta suite: **no usarla para calibrar `tau_low`** ni para iterar prompting.
- **Dev/calibración**: el líder debe sellar un conjunto separado (p. ej. 20–40 casos del mismo esquema, hash publicado antes de medir) para calibrar `tau_low`/`tau_high` y decidir K. Se debe reportar el hash del dev set y cuántos puntos se probaron.
- **Suite humo de ingeniería**: `protocol/d2/manguito_smoke_v1.json`, 12 casos cerrados (4 aritméticos, 4 JSON, 4 exactos), `sha256=a47102da1d7c...` (hash completo en `protocol/d2/manguito_smoke_v1.json.sha256`). Sirve **solo** para probar el arnés; no es evidencia científica ni test final. El test final debe ser una suite sellada por el líder (idealmente holdout no visto por A/B/C/D/E).
- `python_exec` ejecuta código del modelo: `d2_eval.py` lo bloquea por defecto (`code_exec_disabled`). Solo habilitar con `--allow-code-exec` dentro de contenedor/VM desechable, sin red, usuario sin privilegios, timeout 5 s y cuota de memoria; si no hay sandbox, esas 20 tareas van a un bloque separado y se reportan como no evaluadas, no se eliminan en silencio.

### 4.3 Verificador, ground truth y falsos positivos
- El **verificador** online de la política es el grader estricto de la suite (tareas cerradas con respuesta determinista). El **grader oculto** es el mismo cálculo offline; cuando coinciden, los FP son 0 por construcción en tareas cerradas. Eso es válido para medir política de reintentos sobre tareas con verificador exacto, pero **no** se generaliza a tareas abiertas.
- Para tareas abiertas o sin verificador exacto se debe añadir un adaptador con verificación estructural/parcial y medir FP contra ground truth oculto; hasta entonces se reportan como **NO VERIFICADAS**.
- Abstención correcta (offline): ítem donde la política abstiene y ningún intento produjo respuesta verificada. Abstención innecesaria: abstiene aunque algún intento sí verificaba. FP: respondió (no abstuvo) y su respuesta final falla el grader estricto.

### 4.4 Métricas obligatorias
- Exactitud estricta (`strict_pass / n`), cobertura (`respondidas / n`), exactitud sobre respondidas, tasa de FP sobre respondidas, tasa de abstención correcta e innecesaria.
- Tokens de completion por ítem (media, p50, p95), tokens de prompt, intentos medios, llamadas al verificador y **tiempo del verificador**: cada `attempt` registra `grade_time_s` (tiempo de pared del grader) y `budget.verifier_time_s` lo suma por ítem; `latency_total_s` incluye el tiempo del verificador. En `python_exec` el coste real de ejecutar/aislar el código puede ser mayor que el del grader en proceso y debe validarse en la arena.
- Latencia total por ítem (p50, p95, media), TTFT del primer intento (p50, p95), TPOT.
- Tasa de rescate: casos donde el intento 1 falla y un intento posterior acierta (mide el daño de “parar ante errores repetidos”).
- Agregación entre ≥5 semillas: media ± desviación entre semillas para cada métrica; para exactitud reportar también IC 95% (Wilson o bootstrap por ítems). Reportar regresiones por ítem/categoría, no solo promedio.

### 4.5 Comandos (cuando exista servidor real)
```bash
# Servidor local de ejemplo (llama.cpp o RELIC, mismo modelo/pesos/hilos):
# llama-server -m <modelo.gguf> -t <hilos> --port 8080 --jinja (u otra via soportada)
# RELIC server segun su CLI/README (solo tras tener .relic real)
WS=...; SUITE=$WS/protocol/d2/manguito_smoke_v1.json   # o frozen_suite_v1.json para test final
python protocol/d2/d2_eval.py --base-url http://127.0.0.1:8080/v1 --model <id> \
  --suite "$SUITE" --suite-sha256 <hash> --policy greedy --seeds 1,2,3,4,5 --policy-idx 0 \
  --max-total-tokens 256 --time-limit-s 120 --out raw/runs/run01/d2_greedy.jsonl
python protocol/d2/d2_eval.py ... --policy fixed_budget --policy-idx 1 ...
python protocol/d2/d2_eval.py ... --policy best_of_k --k 2 --policy-idx 2 ...
python protocol/d2/d2_eval.py ... --policy adaptive --k 2 --tau-low 0.5 --policy-idx 3 ...
python protocol/d2/d2_eval.py ... --policy adaptive --k 2 --ignore-nll --policy-idx 4 ...  # ablacion
python protocol/scripts/summarize.py d2 raw/runs/run01/d2_*.jsonl \
  --out-json raw/runs/run01/summary_d2.json --out-md raw/runs/run01/summary_d2.md
```
`tau_low` es un parámetro de calibración en dev; el valor 0.5 es solo un default de ingeniería, **no calibrado**. Igualdad de presupuesto: Best-of-K y adaptive reciben el mismo `B` total, mismo `K`, mismo `time_limit_s`; además se compara a igual presupuesto medio (si adaptive gasta menos, reportar ambos: igual máximo y tokens medios emparejados).

### 4.6 Validación de mecanismo del arnés (simulada; NO evidencia científica)
`protocol/scripts/run_mock_smoke.py` levanta `mock_server.py` y ejecuta la suite humo (12 casos) con 5 semillas, `B_tok=72`, `K∈{2,3}`. El mock es determinista y sin estado entre peticiones: con T=0 falla los 4 ítems “difíciles” (2×hard_a, 2×hard_b); con muestreo, hard_a acierta desde el intento 1 y hard_b desde el intento 2 (el mock lee la cabecera `X-Manguito-Attempt`, que los servidores reales ignoran). Resultado regenerado en `raw/simulated/summary_simulated.md`:

| Política | n runs | Exactitud (media±sd) | Cobertura | FP/respondidas | Tokens medios | Latencia p50 (s) | Latencia p95 (s) |
|---|---:|---:|---:|---:|---:|---:|---:|
| greedy | 5 | 0.667 ± 0 | 1.000 | 0.333 | 1.00 | 0.016 | 0.126 |
| fixed_budget | 5 | 0.667 ± 0 | 1.000 | 0.333 | 1.00 | 0.013 | 0.093 |
| best_of_k K=2 | 5 | 0.833 ± 0 | 1.000 | 0.167 | 2.00 | 0.026 | 0.261 |
| adaptive K=2 | 5 | 0.833 ± 0 | 0.833 | 0.000 | 1.33 | 0.013 | 0.108 |
| adaptive K=3 | 5 | 1.000 ± 0 | 1.000 | 0.000 | 1.50 | 0.012 | 0.095 |

Pares contra Best-of-K K=2 (mismos ítems y semilla, McNemar bilateral exacto): adaptive K=2 empata en exactitud (Δ=0), gasta 1.33 vs 2.00 tokens medias (−33%) y abstiene correctamente en los 2 ítems hard_b que Best-of-K responde mal; adaptive K=3 gana +16.7 pp (`b=10, c=0, p=0.001953`) con 1.50 tokens medios. Las latencias son simuladas (~8 ms de delay) y **no** miden inferencia; TPOT queda `None` porque cada respuesta mock tiene 1 token. Esto demuestra que el arnés contabiliza tokens, intentos, abstención, FP, TTFT/latencia, tiempo de verificador, IC de Wilson y McNemar; **no** dice nada de Qwen, llama.cpp ni RELIC. Cualquier tabla de esta sección debe etiquetarse “SIMULADO — validación de arnés”.

### 4.7 Cuándo marcar D2 como NO VERIFICADA
- No hay modelo/servidor local ejecutando la suite sellada, o el host está tan ruidoso que la latencia no es estable.
- `tau_low` se calibró en el mismo conjunto que se reporta como test.
- Verificador ausente o “gratis” no contabilizado; tareas abiertas sin ground truth oculto.
- Menos de 5 semillas o una sola ejecución; no se reportan p95 ni abstención/FP.
- Se cambió el modelo/cuantización/hardware/prompt entre políticas.

---

## 5. Formato de resultados crudos y resumen

### 5.1 D1 — CSV canónico (`raw/pilot/d1_canonical.csv`, 102 filas en el piloto)
Columnas: `run_id, engine, engine_version, model, quant, host_tag, target_hw, workload, phase, shape, threads, metric, unit, stat, value, n, source_file, validity, notes`.
- Una fila = una estadística (`mean`, `stddev`, `sample_i`, `p50`, `p95`, `p05`, `peak`, `reported`, `derived`) de una métrica bajo una configuración.
- `target_hw` = `true/false`; `validity` distingue `pilot_*`, `INVALIDO_*`, `exploratorio_*`; nunca se borra una fila inválida, se etiqueta.
- Resumen: `python protocol/scripts/summarize.py d1 raw/pilot/d1_canonical.csv --out-json ... --out-md ...` agrupa por motor/modelo/cuantización/host/workload/fase/shape/hilos/métrica/stat/validez.
- Los crudos originales (JSON de llama-bench, JSONL del microbench, logs de tests) se conservan intactos; el CSV se deriva de ellos con `protocol/scripts/make_d1_csv.py`.

### 5.2 D2 — JSONL crudo (`raw/.../d2_<policy>.jsonl`)
- Línea `type="run_meta"`: `run_id, created_utc, suite_id, suite_file, suite_sha256, suite_n_total, suite_n_run, partial, policy, policy_params{k,tau_low,ignore_nll,abstain_on_fail, temperature, top_p, max_total_tokens, time_limit_s}, model, base_url, seeds, grader_source, allow_code_exec`.
- Línea `type="item"` por (run, semilla, ítem): `policy, seed, item_idx, item_id, category, attempts[...], budget{completion_tokens, prompt_tokens, n_attempts, verifier_calls}, verdict{abstained, strict_pass, answered, semantic_ok, format_ok, final_answer, grade_error, any_attempt_verified, false_positive}, latency_total_s, ttft_first_s, final_attempt_idx`.
- Cada `attempt`: `response_text, finish_reason, error, latency_s, ttft_s, tpot_s, completion_tokens, prompt_tokens, tokens_estimated, usage_raw, timings_raw, mean_nll, mean_margin, logprob_tokens, seed, temperature, max_tokens, attempt_idx, semantic_ok, format_ok, final_answer, grade_error, grade_time_s`.
- Resumen: `python protocol/scripts/summarize.py d2 <archivos.jsonl> --out-json ... --out-md ...` separa por (run, semilla), calcula exactitud con IC 95% de Wilson, cobertura, FP/respondidas, abstención correcta/innecesaria, tasa de rescate, tokens (media/p50/p95), intentos, tiempo de verificador, latencias y TTFT/TPOT (p50/p95), agrega media ± sd entre semillas y prueba McNemar bilateral exacto contra Best-of-K con ítems y semilla emparejados; no re-puntúa.

### 5.3 Contrato machine-readable y validador
- `protocol/resultados_schema.json` describe con JSON Schema los registros D2 (`run_meta`, `item`, `attempt`) y las columnas del CSV D1.
- `python protocol/scripts/validate_results.py protocol/resultados_schema.json "raw/runs/<run>/d2/*.jsonl" raw/runs/<run>/d1/d1_canonical.csv` valida sin dependencias externas (stdlib). En el piloto: 5 JSONL simulados (61 registros cada uno) y `d1_canonical.csv` (102 filas) → `errores=0`.

---

## 6. Fallos y observaciones preservados (ver `raw/pilot/failures.jsonl`)
1. `tests/integration/test_q4_0_bench.c` → `rc=1`, `[FAIL] Q4_0 kernel mismatch at 0: ref=2.924886 avx=-0.000000 bat=2.926551`. No se tocó el test ni el kernel. Bloquea usar ese test como prueba de corrección Q4 en este host/compilador; investigar si es expectativa del test, ruta AVX2 no soportada en VM o bug real, en una copia aislada y con revisión de quien mantiene el kernel.
2. `tests/integration/test_roofline_and_kv_invariance.c` → `rc=77`, falta `models/nano_model.relic`. No es PASS.
3. Sin `.relic` reales en `models/`: no se pudo ejecutar RELIC CLI end-to-end ni medir prefill/decode/TTFT/TPOT/RSS reales.
4. Columnas 6T de `test_tl2_veclut` inválidas en host de 4 vCPU (sobresuscripción); se conservan marcadas.
5. Ruido de host: otros agentes en la misma máquina; `llama-bench` tg64 con muestras 0.423–1.672 tok/s (t=2); DRAM 2T p50 varió 5.53–8.51 GB/s entre ejecuciones. Solo exploratorio.
6. `make` no está instalado en WSL; se sustituyó por un builder Python que replica flags y deja todo fuera del snapshot.
7. **Cambios de otros en el checkout fuente, posteriores al snapshot:** al cierre (21:10Z) `git status` de `RELIC-project` mostró 8 archivos modificados y 1 PDF sin seguimiento con mtime 20:38:52Z–21:04:33Z (después del snapshot de 20:37:48Z), ajenos a Manguito; `HEAD` sigue en `3f3440e` y hay un solo worktree. No se tocaron ni revirtieron. El snapshot y todo lo compilado salen de `git archive` del commit, no del working tree; si esos cambios se comprometen, corresponderán a otro commit y deben evaluarse por separado.

---

## 7. Revisión de reproducibilidad de las propuestas de B (resumen)
Detalle en `REVISION_REPRODUCIBILIDAD_B.md`. En breve:
- **D1-S1 (microbenchmark de 3 peldaños)**: reproducible con M1–M3 y regla 0.70/0.40; faltan contadores, `K_mem`/`K_ref` y repetir en hardware objetivo. Ojo: la regla de B compara `t_tl2` contra `t_mem(B_w)`; el piloto ya muestra que el Vec-LUT está lejísimos de `BW_stream`, así que S1 es informativo pero no suficiente para causalidad fina.
- **D1-S2 (ablación dos kernels + K_block)**: no hay implementación de `K_block` ni benchmark de `K_ref`/`K_mem` en el snapshot; hay que escribirla en directorio experimental, con tests de corrección y mismas condiciones. `K_mem` trivial no captura el patrón de acceso LUT; conviene añadir lectura con índices/gather o perfilado.
- **D2-S1/S2**: el arnés ya soporta greedy, fixed_budget, best_of_k y adaptive con la lógica de S1 y logging necesario; faltan (a) servidor/modelo real y host silencioso, (b) dev set sellado para calibrar `tau_low`/`tau_high` y K, (c) adaptador/sandbox para `python_exec` y tareas abiertas, (d) coste del verificador cronometrado, (e) definir “repairable” y el prompt de reparación (hoy no implementado), (f) S2 (asignación por tipo de tarea) no implementada.

---

## 8. Qué falta exactamente para ejecutar (lista de bloqueos)

| Falta | Tipo | Impacto | Cómo cerrarlo |
|---|---|---|---|
| Pesos `.relic` reales Qwen2.5-Coder-1.5B-Instruct Q4_0_4x4 (y TL2 si aplica) | datos | bloquea M6 (prefill/decode/TTFT/TPOT/RSS E2E) | obtener/copiar el `.relic` legítimo fuera del repo, registrar sha256 y procedencia; no entrenar ni tocar RELIC Zero |
| i5-9400F / i7-6600U / ARMv8-A reales, ~8 GiB | hardware | bloquea conclusiones objetivo | ejecutar checklist en esas máquinas; en ARM usar build baseline sin `dotprod/fp16` |
| Host silencioso (sin otros agentes) | entorno | invalida latencias finas | reservar ventana exclusiva, matar cargas, verificar carga y varianza |
| Contadores de DRAM/LLC (`perf`/PCM) | herramienta/permisos | tráfico real no medido | habilitar `perf` en Linux nativo o usar herramienta de Intel; si no, reportar solo cota lógica |
| Arena de ejecución para `python_exec` | seguridad | 20/40 tareas del test sin evaluar | contenedor/VM desechable sin red y sin secretos, límites de CPU/memoria/tiempo |
| Dev set sellado y test final sellado | datos | sin calibración honesta de D2 | líder congela y publica hashes antes de ejecutar; Manguito no los usa para ajustar |
| Corrección del fallo `test_q4_0_bench` | código/tests (dueño) | invalida cifras Q4 en este host | diagnosticar en copia aislada; no modificar el test para forzar PASS |

---

## 9. Entregables de este turno
- `PROTOCOLO_D1_D2_Manguito.md` (este archivo)
- `CHECKLIST_EJECUTABLE.md` (comandos paso a paso, gates y estado actual)
- `REVISION_REPRODUCIBILIDAD_B.md` (matriz S1/S2 de B: necesidad → soporte → evidencia → faltante → veredicto)
- `ENVIRONMENT_FINGERPRINT.md`, `raw/README.md` (inventario de crudos, hashes, comandos y veredictos), `MANIFEST_SHA256.txt` (hashes de todos los entregables)
- `protocol/scripts/{01_snapshot.sh,02_build_snapshot.py,make_d1_csv.py,summarize.py,run_mock_smoke.py,validate_results.py}`
- `protocol/d1/microbench_d1.c`
- `protocol/d2/{d2_eval.py,mock_server.py,manguito_smoke_v1.json,manguito_smoke_v1.json.sha256}`
- `protocol/resultados_schema.json`
- `raw/pilot/*` (crudos D1, `d1_canonical.csv`, `summary_d1.md/json`, `failures.jsonl`)
- `raw/simulated/*` (crudos D2 simulados + resumen; solo mecanismo)
- `snapshot_manifest/*` (`snapshot.tar`, `.sha256`, `manifest.json`)

**Nada de esto modifica Antigravity/Teamwork, RELIC Zero ni el benchmark.** Las conclusiones sobre D1/D2 en hardware objetivo siguen **NO VERIFICADAS** hasta ejecutar el protocolo en condiciones válidas.
