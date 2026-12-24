# Qué falta para correr en i5-9400F (D1/H3) — comandos concretos

Estado: **BLOQUEADO en este entorno** (no hay HW objetivo ni compilador C en PATH). Esto es la lista mínima para ejecutar cuando haya acceso al i5-9400F.

## 1) Confirmar hardware real (obligatorio, registrar en ficha)

```powershell
# Windows PowerShell
Get-CimInstance Win32_Processor | Select-Object Name,NumberOfCores,NumberOfLogicalProcessors,MaxClockSpeed
Get-CimInstance Win32_ComputerSystem | Select-Object TotalPhysicalMemory
systeminfo | findstr /B /C:"OS Name" /C:"OS Version"
```

```sh
# Linux
lscpu | egrep 'Model name|Socket|Core|Thread|Flags|MHz'
free -h
uname -a
```

Guardar salida en `results_d1/hw_info.txt`. Confirmar que **no** se asume AVX-512/VNNI (i5-9400F: AVX2/FMA sí; AVX-512 no).

## 2) Compilar D1 (gcc/clang)

```sh
cd relic_lab/Track B
gcc --version
gcc -std=c99 -O2 -Wall -Wextra -pedantic -march=native -o d1_bench d1_tl2_microbench.c -lm
# opcional comparar:
clang -std=c99 -O2 -Wall -Wextra -pedantic -march=native -o d1_bench_clang d1_tl2_microbench.c -lm
```

(Windows MSVC: `cl /O2 /W4 /std:c11 /Tc d1_tl2_microbench.c /Fe:d1_bench.exe`)

## 3) Ejecutar (3 repeticiones, CSV crudo)

```sh
mkdir -p results_d1
./d1_bench --csv results_d1/d1_i5-9400F_run1.csv --iters 200 --max-mb 64
./d1_bench --csv results_d1/d1_i5-9400F_run2.csv --iters 200 --max-mb 64
./d1_bench --csv results_d1/d1_i5-9400F_run3.csv --iters 200 --max-mb 64
```

Opcional control de ruido (Linux): `taskset -c 0 ./d1_bench ...` (registrar si se usó). Cerrar carga pesada; governor performance.

## 4) Qué falta además del microbench (para cerrar H1/H3)

- `M` real (bytes de modelo leídos por token) para el modelo/quant objetivo (Q4_0_4x4 u otro) — medir o derivar del formato.
- Corrida de decode real de RELIC/llama.cpp en el mismo host (misma versión, hilos, batch, longitud, prompt) — **no disponible aquí**.
- Contadores de perf (Linux): `perf stat -e cycles,instructions,cache-references,cache-misses,LLC-load-misses ./d1_bench ...` (si `perf` disponible).
- Completar ficha `EXP-20261223-H3-budget-by-regime.yaml` con artefactos y veredicto.

## 5) Criterio de decisión (preregistrado)

- Si memcpy/GB/s y dot caen al mismo techo en tamaños grandes: régimen BW/memoria (apoya H1).
- Si dot escala lejos del techo de memcpy: régimen compute/cache otro (refuta H1 en esa condición).
- Registrar ambas posibilidades; no elegir post-hoc.