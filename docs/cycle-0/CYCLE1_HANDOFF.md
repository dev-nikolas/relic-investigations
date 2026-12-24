# CYCLE1_HANDOFF (2026-12-23, America/Bogota)

## Estado real
- Repo público: https://github.com/dev-nikolas/relic-investigations (MIT + Lean 4 proofs en lean/). Lean build verificado por ejecución en ciclo anterior (ver docs/cycle-0/results/Track D-lean-build.txt en workspace de Track D; consolidado como evidencia de ejecución reportada, NO re-ejecutado en este handoff).
- D1 (TL2/Q4/roofline): **NO VERIFICADA en HW objetivo**. Hay protocolos, microbench, sweeps y fichas. Bloqueos: no hay corridas reales en i5-9400F/i7-6600U/RPi4 objetivo; gate Q4 previo falló en piloto (	est_q4_0_bench ref=2.924886 avx=-0.000000 bat=2.926551); falta models/nano_model.relic; falta baseline memcpy/K_mem medido en host objetivo.
- D2 (política de razonamiento): **NO VERIFICADA en trazas/modelo real**. Evidencia sintética/replay solamente. H4 = INCONCLUSA (no promover): worst-case acc+p95 gate max_p95_ratio=1.20 => 0/126 configs pasan acc+p95; 30/126 pasan solo accuracy; p95 empeora (~1.71-1.75x). Ver docs/cycle-0/Track B/H4_STATUS_FINAL.md, docs/cycle-0/Track B/results_h4/.
- H-X1/H-X2/H-X3: **NO VERIFICADAS** (modelo/replay/desk). H-X3 requiere medición en vivo con pesos/host.
- Taskset D2 canónico provisional: docs/cycle-0/d2_taskset_v1.jsonl (Track C v1, SHA256 ef8c4843141a16fd98055bbea3caea5b646d47b093d8d5c794748b036cdfc270, 60 ítems 24 dev / 36 test). Track A v1 vetada por bug 2023-02-29. v2 = estrato largo complementario (16 ítems). Smoke Track E solo arnés.

## Qué queda BLOQUEADO por HW real
- D1: ejecutar microbench Q4/TL2 en i5-9400F (3 corridas, mediana/p95/CV, governor fijo, hash binario/fuentes). Sin esto no se puede cerrar H1-D1.
- D2/H4: correr replay por-caso con verificador real + logprobs/latencia reales sobre taskset canónico; separar dev/test; >=5 semillas o declarar no-determinismo. Sin esto H4 no cierra.
- H-X3: medir c_gen(L) y c_ver(k,L) en host con pesos RELIC/llama.cpp; sin medición no promover.

## Comandos exactos mañana (i5-9400F, piloto D1)
`powershell
# 1) Pre-check
Get-CimInstance Win32_Processor | Select Name,NumberOfCores,NumberOfLogicalProcessors,MaxClockSpeed
Get-CimInstance Win32_PhysicalMemory | Select Capacity,Speed
# 2) Build (ajustar ruta fuente)
cd <repo>\docs\cycle-0\Track B
clang -O3 -march=native -DNDEBUG -o d1_bench_clang.exe ..\d1_bench.c
# 3) 3 corridas
./d1_bench_clang.exe > ..\..\notes\d1_run1.txt
./d1_bench_clang.exe > ..\..\notes\d1_run2.txt
./d1_bench_clang.exe > ..\..\notes\d1_run3.txt
# 4) Registrar hash
Get-FileHash .\d1_bench_clang.exe -Algorithm SHA256
`
Criterio: si Q4 test falla => NO publicar Q4; si working set <= L3 no concluir H1; reportar mediana/p95/CV y condiciones.

## Regla
**No claim sin medición.** Todo lo sintético/replay/modelo se etiqueta NO VERIFICADA. Ningún resultado se promueve a validado sin artefacto crudo + comando + hash + entorno.
