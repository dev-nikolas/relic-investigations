# Nota: corrida en CPU local (i7-6500U) vs resultados previos

Fecha: 2026-12-23 (America/Bogota)  
CPU local (real): Intel Core i7-6500U @ 2.50GHz (2C/4T, L3 4MB), 32GB RAM, Windows, Python 3.14.3.

## Qué se corrió (real en esta CPU)
- `d2_policy_sim.py --seed 42 --n 2000 --policy all --verification-cost-tokens 20` (D2/H4, sintético).
- Artefactos: `docs/cycle-0/Track B/results_h4_real_i7-6500U/` (`summary_seed42_v20.csv`, `decisions_seed42_v20.csv`, `run_seed42_v20.txt`, `RUN_ENV.md`).

## Comparación vs resultados previos (seed 42, vcost=20)
Comparado contra `results_h4/h4_all_seed42_v20_summary.csv` (mismo seed/config):

| policy | accuracy (previo) | accuracy (i7-6500U) | mean_tokens (previo) | mean_tokens (i7-6500U) | p95 (previo) | p95 (i7-6500U) |
|---|---:|---:|---:|---:|---:|---:|
| S1_fixed_k=3 | 0.8860 | 0.8860 | 194.54 | 194.54 | 270.00 | 270.00 |
| S2_adaptive | 0.8870 | 0.8870 | 180.49 | 180.49 | 452.25 | 452.25 |
| S3_cost_aware | 0.7675 | 0.7675 | 66.15 | 66.15 | 102.00 | 102.00 |

**Tendencia:** idéntica (mismos números). Esperable: la simulación es determinista (misma semilla/código), así que el CPU no cambia el resultado. Confirma que el harness corre en esta CPU; **no** aporta evidencia nueva sobre H4.

## Estado (honesto)
- **NO VERIFICADA** para promoción H4: trazas sintéticas, no logprobs/modelo real.
- D1 en esta CPU: **BLOQUEADO** (no hay compilador C en PATH).

## Qué falta para D1 real en esta máquina (i7-6500U)
1. Instalar compilador C (recomendado): LLVM/clang (o MSYS2+gcc, o Build Tools MSVC). Verificar:
   ```powershell
   clang --version   # o gcc --version / cl
   ```
2. Compilar y correr 3 corridas (desde `relic_lab/Track B/`):
   ```powershell
   mkdir results_d1_real_i7-6500U -Force | Out-Null
   clang -std=c99 -O2 -Wall -Wextra -pedantic -march=native -o d1_clang.exe d1_tl2_microbench.c -lm
   .\d1_clang.exe --csv results_d1_real_i7-6500U\d1_r1.csv --iters 200 --max-mb 64
   .\d1_clang.exe --csv results_d1_real_i7-6500U\d1_r2.csv --iters 200 --max-mb 64
   .\d1_clang.exe --csv results_d1_real_i7-6500U\d1_r3.csv --iters 200 --max-mb 64
   Get-FileHash results_d1_real_i7-6500U\*.csv -Algorithm SHA256 | Tee-Object -FilePath results_d1_real_i7-6500U\hashes_sha256.txt
   ```
3. Registrar HW/toolchain (`hw_cpu.txt`, versión compilador) y empaquetar CSV+hash.
4. Nota: i7-6500U (2C/4T) no es el i5-9400F objetivo; sirve como evidencia local, no como sustituto del gate objetivo.

No se tocó Antigravity/Teamwork ni RELIC Zero.