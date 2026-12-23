# Inventario de resultados crudos — Manguito (Agente E), 2026-12-23

**Advertencia de alcance:** todo lo de `raw/pilot/` y `raw/d1_*` se midió en un **host piloto** (Intel Core i7-6500U, 2c/4t, VM, L3 4 MiB, 31 GiB Windows / 15.3 GiB WSL, con otros agentes del laboratorio usando la misma máquina). **No** es i5-9400F, **no** es i7-6600U exacto, **no** es ARMv8-A y **no** tiene ~8 GiB: es evidencia de método y línea base externa, **no** veredicto de D1/D2. Todo lo de `raw/simulated/` lo produce un servidor simulado (`mock_server.py`): **no hay inferencia real**; solo valida el mecanismo del arnés.

Nada de esto toca el checkout fuente (`RELIC-project`: `HEAD` en `3f3440e`, sin cambios atribuibles a Manguito) ni Antigravity/Teamwork ni RELIC Zero. Nota: en la verificación de cierre (21:10Z) el working tree del checkout fuente mostraba cambios de otros agentes posteriores al snapshot (ver `ENVIRONMENT_FINGERPRINT.md`); no se tocaron ni revirtieron, y el snapshot/copias de compilación salen de `git archive` del commit, no de ese working tree. Los crudos originales se conservan sin editar; los resúmenes son derivados.

## 1. Inventario y hashes (SHA-256)

| Archivo | Bytes | SHA-256 | Qué es | Veredicto |
|---|---:|---|---|---|
| `raw/d1_microbench_d1_host.jsonl` | 1176 | `70e2f9d8d89fa4f005245599ac1605e47b0574a9b003f553564ebae659315d5f` | Microbench propio M1: barrido de working set 16 KiB–256 MiB + pico FMA AVX2, 31 reps, 1T (JSONL por línea) | PILOTO — host ruidoso |
| `raw/d1_llamabench_qwen15_q4km_pp512_tg64_t2_t4.json` | 5199 | `f7826a23e5e610c91f941a85d825bd827a2e45223a0314507d30cf2c6902c880` | `llama-bench` Qwen2.5-Coder-1.5B-Instruct Q4_K_M, pp512/tg64, 3 reps, t=2,4, `--no-warmup` (UTF-8) | PILOTO exploratorio, alta varianza |
| `raw/pilot/d1_dram_512_t1.json` | 152 | `9e7465bea5350415da3fdb9a3e304de857300cb2895dd9e7afae2743f907c0a7` | `bench_dram_read_bw` 512 MiB, 11 iters, 1 hilo (2ª ejecución) | PILOTO |
| `raw/pilot/d1_dram_512_t2.json` | 154 | `9ee0f4962f6f546e929cb93e6bfe655688bdc22c576ad4e19dbf8ffed4fb302a` | `bench_dram_read_bw` 512 MiB, 11 iters, 2 hilos (2ª ejecución) | PILOTO |
| `raw/pilot/test_test_tl2_veclut.log` | 869 | `4521b3fefde0f667bd875ddf7976d810881e56289695ffd48e366505607956bf` | `test_tl2_veclut`: paridad + latencias/GOPS TL2 Vec-LUT 2048² y 11008×2048, B∈{1,4,8,32}, 1T y 6T | PASS (paridad); 1T piloto; **6T inválido** (4 vCPU) |
| `raw/pilot/test_test_kernels.log` | 370 | `0e8c1946f37863e06808290c302531da9a353ae35f05a73c3ecca6678e79ccc4` | `test_kernels`: paridad ternario 2-bit, Q4_0_FP16, Q4_0_FP16_4X4, FWHT | PASS |
| `raw/pilot/test_test_q4_0_bench.log` | 74 | `75e2a759e28dba0e5d407a162fcf3dd8202cc5c3f9abfb3c8560240e7fe95fb6` | `test_q4_0_bench`: `[FAIL] Q4_0 kernel mismatch at 0: ref=2.924886 avx=-0.000000 bat=2.926551` | **FAIL** (rc=1); preservado sin tocar |
| `raw/pilot/test_test_roofline_and_kv_invariance.log` | 86 | `4f2ebc213365c7c0bde6046a2f3c0b0551c060c6ac5165012ffab956318a26d9` | `test_roofline_and_kv_invariance`: `[SKIP] ... model not available: models/nano_model.relic` | **SKIP** (rc=77); no es PASS |
| `raw/pilot/snapshot_manifest.json` | 526 | `09913482385e0b0cd5a3f2a1479b51b3a9aba93bdcea242c2baa6cfc008e5877` | Copia del `manifest.json` del snapshot WSL | evidencia |
| `raw/pilot/failures.jsonl` | 2221 | `55829276bf1dfd71b201ce039d77d5ab3851c25bffa63427e889bb68c231d87a` | Bitácora de fallos, skips, invalidaciones y simulación | evidencia |
| `raw/pilot/d1_canonical.csv` | 29560 | `7df75047f66d124f31c8016ccfaa5993377127c4458e96318913d79a8fba28bf` | 102 filas normalizadas D1 derivadas de los crudos anteriores (`make_d1_csv.py`) | derivado; filas inválidas etiquetadas |
| `raw/pilot/summary_d1.json` | 60930 | `c2081464e09fd3f45065ab21aa9da41f220906d36a8cd44cc7eb2226dc979705` | Resumen D1 agregado por configuración (`summarize.py d1`) | derivado |
| `raw/pilot/summary_d1.md` | 23725 | `fa53fa9528c99488fb2f157a67eb97175642fe5f60585a7e355fedea393533b1` | Tabla legible del resumen D1 | derivado |
| `raw/simulated/d2_smoke_greedy_k1_s1.jsonl` | 76456 | `2fbde141c24d2f4e06c5d03e55f41e7b54cc6eecf1daccb389ac5e1c9462e5e7` | D2 simulado: greedy, 12 ítems × 5 semillas | **SIMULADO** (mecanismo) |
| `raw/simulated/d2_smoke_fixed_budget_k1_s1.jsonl` | 77170 | `a5fb5ea14a9643d84d81bd4a51b937734b520e1a0242f48e20441a44314873bd` | D2 simulado: fixed_budget | **SIMULADO** |
| `raw/simulated/d2_smoke_best_of_k_k2_s1.jsonl` | 113424 | `1ee76c814bd4a556d4958f29260b4c555c6deaa2bec34a0751aaa72fd7892811` | D2 simulado: best_of_k K=2 | **SIMULADO** |
| `raw/simulated/d2_smoke_adaptive_k2_s1.jsonl` | 89180 | `388405aa523797ab4bcdc90e63687e3fdc886cc0fe563dde911eaaf18e7c4706` | D2 simulado: adaptive K=2 | **SIMULADO** |
| `raw/simulated/d2_smoke_adaptive_k3_s1.jsonl` | 95803 | `7d09a424b61baaf877ea04810116d1e03955662ae2f4ddbcba9f42199872ef73` | D2 simulado: adaptive K=3 | **SIMULADO** |
| `raw/simulated/summary_simulated.json` | 50933 | `b9b0c5aa4e3bd6a93be6d6f19b32af2dd57a361280514ac285b92cb5aaf6da84` | Resumen D2 simulado (JSON) | derivado |
| `raw/simulated/summary_simulated.md` | 5311 | `ed57087899667d1a3941e2e9baa5c8fac96e51a96b63072d1e7bdca339b21fa6` | Resumen D2 simulado (MD) | derivado |

Hashes del snapshot (en `snapshot_manifest/`): `snapshot.tar` `ccac4b41a1f4485a36b7d1df987489ce1f7b5ac8734e75e1d1170c6666a5756f` (11,786,240 B), `manifest.json` `09913482...e5877`. Commit `3f3440e1fc89cafe53acd34ef51c80869e887c03`, árbol `02cbf9208f7f034706d4e7d74c006522b84ee6cc`, 549 archivos, 11,306,585 B extraídos.

Hashes de contrato D2: `protocol/d2/manguito_smoke_v1.json` `a47102da1d7c4024ed3823b80b9419066f5aa4d5def87a252adcf2a9788c4610` (suite humo, **no científica**); `frozen_suite_v1.json` (RELIC-project, solo lectura) `f264289c70ac97934b1f278ea161289aad8057c4c96e7597b5baa0f1b6f2397f`.

## 2. Comandos que produjeron estos crudos

```powershell
# Snapshot + build + tests (WSL); el script de build vive en protocol/scripts/02_build_snapshot.py
wsl -d Ubuntu -- python3 /tmp/manguito_relic/02_build_snapshot.py /tmp/manguito_relic/build_copy /tmp/manguito_relic/build /tmp/manguito_relic/logs
# DRAM 512 MiB (desde el binario compilado en el snapshot aislado)
wsl -d Ubuntu -- /tmp/manguito_relic/build/bench_dram_read_bw 512 11 1
wsl -d Ubuntu -- /tmp/manguito_relic/build/bench_dram_read_bw 512 11 2
# Microbench propio M1 (fuente protocol/d1/microbench_d1.c)
wsl -d Ubuntu -- gcc -O3 -mavx2 -mfma /tmp/manguito_relic/microbench_d1.c -o /tmp/manguito_relic/microbench_d1 -lm
wsl -d Ubuntu -- /tmp/manguito_relic/microbench_d1 31
# llama.cpp comparador externo (Windows; salida capturada y convertida de UTF-16LE a UTF-8)
& 'C:\AI-dev\llama.cpp\build\bin\Release\llama-bench.exe' -m 'C:\AI-dev\models\qwen2.5-coder-1.5b-instruct-q4_k_m.gguf' -ngl 0 -p 512 -n 64 -t 2,4 -r 3 --no-warmup -o json
# Normalización y resumen D1
python protocol/scripts/make_d1_csv.py <workspace>
python protocol/scripts/summarize.py d1 raw/pilot/d1_canonical.csv --out-json raw/pilot/summary_d1.json --out-md raw/pilot/summary_d1.md
# D2 simulado (regenera raw/simulated/*)
python protocol/scripts/run_mock_smoke.py
```

Modelo GGUF del piloto: `C:\AI-dev\models\qwen2.5-coder-1.5b-instruct-q4_k_m.gguf`, 1,117,320,768 B, sha256 `cc324af070c2ecbfd324a30884d2f951a7ff756aba85cb811a6ec436933bb046`. Binario `llama-bench` de `C:\AI-dev\llama.cpp\build\bin\Release\` (`0.6.0-dev`, build 1, commit `cbe28bb`). No es comparable cabeza a cabeza con RELIC `.relic`/TL2/Q4_0.

## 3. Notas de lectura

- **`d1_dram_512_t1/t2.json`** son la *segunda* ejecución guardada (1T p50 4.136 GB/s, 2T 5.530). Una primera ejecución (no guardada como archivo) dio 1T 4.731 y 2T 8.505 GB/s p50: la dispersión entre ejecuciones es en sí un hallazgo de ruido del host.
- **`llama-bench` tg64** tiene muestras muy dispersas (t=2: 0.423–1.672 tok/s; t=4: 0.802–2.858). No usar como línea base publicable; solo como demostración de formato y de que el host no es silencioso.
- **`test_test_tl2_veclut.log`**: columnas 6T ejecutadas con 6 hilos sobre 4 vCPU → sobresuscripción; el CSV las marca `INVALIDO_host_4vCPU_6hilos_sobresuscribe`. Las celdas 1T son piloto sintético (no E2E).
- **`raw/simulated/`** se regeneró tras hacer determinista el mock (cabecera `X-Manguito-Attempt`, sin contadores compartidos entre peticiones) y añadir tiempo de verificador, IC de Wilson y McNemar al resumen. `raw/simulated/summary_simulated.md` es la versión vigente.
- **No hay** en `raw/` ningún peso `.relic`, log de servidor RELIC real ni medición D2 real: no existen en este host (ver `PROTOCOLO §8`).
