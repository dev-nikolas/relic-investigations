# D1 — Checklist ejecutable (i5-9400F)

Objetivo: medir régimen (BW/memoria vs cómputo) para TL2/Q4 en CPU real.  
Estado: **BLOQUEADO** (no ejecutado aquí; falta HW objetivo).

## Pre-check (registrar)
- [ ] Confirmar CPU real es i5-9400F (6C/6T, AVX2/FMA, sin AVX-512). Guardar `hw_info.txt`.
- [ ] RAM/OS/compilador versionados.
- [ ] Governor/perf estable, sin carga pesada.

```powershell
Get-CimInstance Win32_Processor | Select-Object Name,NumberOfCores,NumberOfLogicalProcessors,MaxClockSpeed | Tee-Object -FilePath results_d1\hw_info.txt
Get-CimInstance Win32_ComputerSystem | Select-Object TotalPhysicalMemory | Tee-Object -FilePath results_d1\hw_mem.txt -Append
gcc --version
```

## Build (3 variantes)
```sh
cd relic_lab/Track B
mkdir -p results_d1
gcc   -std=c99 -O2 -Wall -Wextra -pedantic -march=native -o d1_gcc.exe   d1_tl2_microbench.c -lm
clang -std=c99 -O2 -Wall -Wextra -pedantic -march=native -o d1_clang.exe d1_tl2_microbench.c -lm
gcc   -std=c99 -O2 -Wall -Wextra -pedantic               -o d1_portable.exe d1_tl2_microbench.c -lm
```

## Run (3 corridas por binario, CSV crudo)
```sh
./d1_gcc.exe --csv results_d1/d1_i5_gcc_r1.csv --iters 200 --max-mb 64
./d1_gcc.exe --csv results_d1/d1_i5_gcc_r2.csv --iters 200 --max-mb 64
./d1_gcc.exe --csv results_d1/d1_i5_gcc_r3.csv --iters 200 --max-mb 64
./d1_clang.exe --csv results_d1/d1_i5_clang_r1.csv --iters 200 --max-mb 64
./d1_portable.exe --csv results_d1/d1_i5_portable_r1.csv --iters 200 --max-mb 64
```

(Opcional Linux) contadores:
```sh
perf stat -e cycles,instructions,cache-references,cache-misses,LLC-load-misses ./d1_gcc --csv results_d1/d1_i5_gcc_perf.csv --iters 200 --max-mb 64
```

## Criterio (preregistrado)
- [ ] Comparar GB/s memcpy vs dot_q4_like_stub por tamaño (mediana/p95).
- [ ] Si dot_q4 cae al techo de memcpy en tamaños grandes => régimen BW/memoria (apoya H1).
- [ ] Si dot_q4 lejos del techo memcpy => cómputo/cache domina (refuta H1 en esa condición).
- [ ] Registrar `M` (bytes/peso activo por token) del modelo real para conectar con H3.
- [ ] Completar `EXP-20261223-H3-budget-by-regime.yaml` con veredicto y artefactos.

## Entregar
- [ ] Subir `results_d1/*.csv` + `hw_info.txt` + comando/flags exactos.
- [ ] Marcar NO VERIFICADA cualquier conclusión sin estos artefactos.