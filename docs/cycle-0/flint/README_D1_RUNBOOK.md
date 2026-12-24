# D1 Runbook (i5-9400F) — BLOQUEADO sin HW real

Estado: **NO VERIFICADO / BLOQUEADO** (no ejecutado aquí). Este runbook es solo para ejecutar cuando haya acceso físico al i5-9400F.

## 0) Precondiciones (gate)
- HW confirmado: i5-9400F (6C/6T, AVX2/FMA; sin AVX-512). No extrapolar a otros CPUs.
- Gate previo reportado (handoff): `ref=2.924886 avx=-0.000000` en Q4. **No correr D1 de rendimiento** hasta resolver/registrar este gate de correctitud.
- No tocar Antigravity/Teamwork ni RELIC Zero. Ejecutar en directorio aislado.

## 1) Recolectar info de HW/SW (guardar evidencia)
```powershell
mkdir results_d1 -Force | Out-Null
Get-CimInstance Win32_Processor | Select-Object Name,NumberOfCores,NumberOfLogicalProcessors,MaxClockSpeed | Tee-Object -FilePath results_d1\hw_cpu.txt
Get-CimInstance Win32_ComputerSystem | Select-Object TotalPhysicalMemory | Tee-Object -FilePath results_d1\hw_mem.txt
systeminfo | Out-File -Encoding utf8 results_d1\systeminfo.txt
gcc --version | Tee-Object -FilePath results_d1\toolchain.txt
clang --version | Tee-Object -FilePath results_d1\toolchain_clang.txt
```

## 2) Build (gcc/clang, copia/paste)
```powershell
cd relic_lab\Track B
mkdir results_d1 -Force | Out-Null
gcc -std=c99 -O2 -Wall -Wextra -pedantic -march=native -o d1_gcc.exe d1_tl2_microbench.c -lm
clang -std=c99 -O2 -Wall -Wextra -pedantic -march=native -o d1_clang.exe d1_tl2_microbench.c -lm
# opcional baseline portable (sin -march=native)
gcc -std=c99 -O2 -Wall -Wextra -pedantic -o d1_portable.exe d1_tl2_microbench.c -lm
```
(Linux: reemplazar `.exe` y usar `./d1_gcc`.)

## 3) 3 corridas por binario (CSV crudo)
```powershell
.\d1_gcc.exe --csv results_d1\d1_i5_gcc_r1.csv --iters 200 --max-mb 64
.\d1_gcc.exe --csv results_d1\d1_i5_gcc_r2.csv --iters 200 --max-mb 64
.\d1_gcc.exe --csv results_d1\d1_i5_gcc_r3.csv --iters 200 --max-mb 64

.\d1_clang.exe --csv results_d1\d1_i5_clang_r1.csv --iters 200 --max-mb 64
.\d1_clang.exe --csv results_d1\d1_i5_clang_r2.csv --iters 200 --max-mb 64
.\d1_clang.exe --csv results_d1\d1_i5_clang_r3.csv --iters 200 --max-mb 64

.\d1_portable.exe --csv results_d1\d1_i5_portable_r1.csv --iters 200 --max-mb 64
.\d1_portable.exe --csv results_d1\d1_i5_portable_r2.csv --iters 200 --max-mb 64
.\d1_portable.exe --csv results_d1\d1_i5_portable_r3.csv --iters 200 --max-mb 64
```

## 4) Hash / integridad (recolección)
```powershell
Get-FileHash results_d1\*.csv -Algorithm SHA256 | Tee-Object -FilePath results_d1\hashes_sha256.txt
Get-ChildItem results_d1\*.csv | Select-Object Name,Length,LastWriteTime | Tee-Object -FilePath results_d1\manifest.txt
```

## 5) Empaquetar recolección
```powershell
Compress-Archive -Path results_d1\* -DestinationPath results_d1\D1_i5-9400F_bundle.zip -Force
Get-FileHash results_d1\D1_i5-9400F_bundle.zip -Algorithm SHA256 | Tee-Object -FilePath results_d1\bundle_sha256.txt
```

## Criterios de invalidez (marcar corrida como INVÁLIDA)
- HW no es i5-9400F / CPU o RAM no registrada.
- Flags/compilador no registrados, o se mezclan resultados de distintos binarios sin etiquetar.
- Menos de 3 corridas por binario, o CSV faltante/corrupto (hash/manifest inconsistente).
- Carga pesada/thermal throttling evidente (p95 dispara sin explicación) sin anotarlo.
- Se cambió `--iters`/`--max-mb` entre corridas comparadas.
- Gate Q4 de correctitud sigue fallando (`ref != avx` reportado): **bloquea interpretación de rendimiento**.
- Cualquier resultado sin artefacto crudo (CSV) => NO VERIFICADO.

## Salida esperada
- `results_d1/hw_*.txt`, `results_d1/toolchain*.txt`
- `results_d1/d1_i5_*_r{1,2,3}.csv` (9 archivos)
- `results_d1/hashes_sha256.txt`, `results_d1/manifest.txt`, `results_d1/D1_i5-9400F_bundle.zip` + hash.