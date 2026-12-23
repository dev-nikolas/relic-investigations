# D1 microbench — compilación y ejecución (gcc/clang)

Archivo: `d1_tl2_microbench.c` (C99, sin dependencias externas).  
Estado: **NO compilado/ejecutado en HW objetivo en este entorno** (no había compilador en PATH). Las instrucciones son de referencia; registrar el compilador/flags reales en la ficha EXP.

## Linux / WSL / macOS (gcc o clang)

```sh
# GCC (recomendado para baseline)
gcc -std=c99 -O2 -Wall -Wextra -pedantic -march=native -o d1_bench d1_tl2_microbench.c -lm

# Clang (comparar contra GCC; mismo flags)
clang -std=c99 -O2 -Wall -Wextra -pedantic -march=native -o d1_bench_clang d1_tl2_microbench.c -lm

# Ejecutar (CSV crudo)
./d1_bench --csv d1_results_gcc.csv --iters 200 --max-mb 64
./d1_bench_clang --csv d1_results_clang.csv --iters 200 --max-mb 64
```

Notas:
- `-lm` es necesario en Linux por `ceil()`. En macOS suele no hacer falta, pero no estorba.
- `-march=native` usa la ISA del host: **registrar** la ISA real (AVX2/FMA/NEON) en la ficha; no asumir AVX-512/VNNI.
- Para comparar "portable puro" (sin ISA del host), quitar `-march=native`.
- Para depurar: `-O0 -g` (no usar para medición).

## Windows (MSVC)

```powershell
cl /O2 /W4 /std:c11 /Tc d1_tl2_microbench.c /Fe:d1_bench.exe
.\d1_bench.exe --csv d1_results_msvc.csv --iters 200 --max-mb 64
```

(`_aligned_malloc`/`QueryPerformanceCounter` ya están contemplados en el código.)

## Windows (MinGW-w64 gcc/clang)

```sh
gcc -std=c99 -O2 -Wall -Wextra -pedantic -march=native -o d1_bench.exe d1_tl2_microbench.c -lm
clang -std=c99 -O2 -Wall -Wextra -pedantic -march=native -o d1_bench.exe d1_tl2_microbench.c -lm
```

## Control de ruido (registrar en ficha)

- Fijar plan de energía/performance governor; cerrar carga pesada.
- Repetir 3 veces y conservar los 3 CSV crudos.
- Registrar: CPU exacta, cores/threads, RAM, SO, compilador+versión (`gcc --version` / `clang --version`), flags, governor/temperatura si está disponible.
- Afinidad opcional (Linux): `taskset -c 0 ./d1_bench ...` (documentar si se usó).
- No comparar números entre máquinas/flags distintos sin declararlo.

## Qué mirar (D1/H1)

- `memcpy` GB/s mediana/p95 por tamaño → techo de BW efectivo (L1/L2/L3/DRAM según tamaño).
- `dot_scalar_f32` y `dot_q4_like_stub` ns/elem y GB/s efectivo → si caen cerca de memcpy en tamaños grandes, régimen BW/memoria.
- El stub Q4 **no** es TL2 real: sirve para separar tráfico vs cómputo; validación real requiere kernel TL2 y contadores (perf/VTune/pcm). مارक

## Salida

CSV con: `kind,bytes,elems,iters,median_ns,p95_ns,gb_s_median,gb_s_p95,ns_per_elem_median,checksum`.
Guardar el CSV crudo como artefacto de la ficha EXP (no solo el resumen).
