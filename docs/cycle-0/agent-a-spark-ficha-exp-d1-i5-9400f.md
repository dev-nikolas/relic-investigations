# Ficha EXP D1 — i5-9400F (8 GiB, sin GPU)

**Fecha:** 2026-12-23 (America/Bogota)  
**Base:** `docs/cycle-0/manguito/PLAN_MVP_I5_9400F_8GIB.md` (Manguito, 2026-12-23) + `CHECKLIST_EJECUTABLE.md`.  
**Estado:** ficha de ejecución. **NO VERIFICADA** (no se ejecutó en i5-9400F en esta entrega; no hay mediciones).

## Objetivo
Medir en host i5-9400F real (6C/6T físicos, AVX2/FMA, 8 GiB, sin GPU) el techo de memoria y el comportamiento TL2 Vec-LUT (peldaños D1 M1/M2/M3 del MVP), con gates de corrección y evidencia empaquetada. Máximo claim permitido: números de esos microbenchmarks en ese host; **no** veredicto H1 completo, **no** end-to-end RELIC, **no** cifras Q4 válidas mientras falle el gate.

## Host objetivo (confirmar antes de correr)
- i5-9400F, 6 núcleos físicos / 6 hilos (sin SMT), L1d 6×32 KiB, L2 6×256 KiB, L3 9 MiB, AVX2/FMA/F16C, sin AVX-512/VNNI.
- 8 GiB RAM; `MemAvailable >= 3 GiB`; carga < 0.5 por núcleo; ventana silenciosa.
- Hilos: 1T `taskset -c 0`; 6T `taskset -c 0-5` (6 físicos). No usar 6T en host de 4 vCPU.

## Comandos (según plan MVP)

### Etapa 0 — huella y snapshot
```bash
export LAB="$HOME/manguito_mvp"
export EXP="/tmp/manguito_relic_i5"
export RUN="i5_9400f_$(date -u +%Y%m%dT%H%M%SZ)"
mkdir -p "$EXP" "$LAB/raw/runs/$RUN/env"
uptime > "$LAB/raw/runs/$RUN/env/load.txt"
ps -eo pid,ppid,pcpu,pmem,comm --sort=-pcpu | head -n 12 >> "$LAB/raw/runs/$RUN/env/load.txt"
lscpu > "$LAB/raw/runs/$RUN/env/lscpu.txt"
free -b > "$LAB/raw/runs/$RUN/env/free.txt"
gcc --version | head -n 1 > "$LAB/raw/runs/$RUN/env/gcc.txt"
python3 --version > "$LAB/raw/runs/$RUN/env/python.txt"
uname -a > "$LAB/raw/runs/$RUN/env/uname.txt"
cat /sys/devices/system/cpu/cpu*/cpufreq/scaling_governor > "$LAB/raw/runs/$RUN/env/governor.txt" 2>/dev/null || true
sha256sum -c "$LAB/snapshot_manifest/snapshot.tar.sha256"
tar -xf "$LAB/snapshot_manifest/snapshot.tar" -C "$EXP" --one-top-level=snapshot
mkdir -p "$EXP/build_copy" && cp -a "$EXP/snapshot/." "$EXP/build_copy/" && chmod -R u+w "$EXP/build_copy"
```

### Etapa 1 — build + gates corrección
```bash
python3 "$LAB/protocol/scripts/02_build_snapshot.py" "$EXP/build_copy" "$EXP/build" "$LAB/raw/runs/$RUN/d1/logs" | tee "$LAB/raw/runs/$RUN/d1/build.log"
sha256sum "$EXP/build/relic_cli" "$EXP/build/bench_dram_read_bw" "$EXP/build/"test_* > "$LAB/raw/runs/$RUN/d1/binaries.sha256" 2>/dev/null
cd "$EXP/build_copy"
for t in test_test_tl2_veclut test_test_kernels test_test_q4_0_bench test_test_roofline_and_kv_invariance; do
  "$EXP/build/$t" > "$LAB/raw/runs/$RUN/d1/$t.log" 2>&1
  echo "$t rc=$?" | tee -a "$LAB/raw/runs/$RUN/d1/test_rc.txt"
done
```

### Etapa 2 — D1 M1/M2 (+ M3 ya cubierto por test TL2)
```bash
gcc -O3 -mavx2 -mfma "$LAB/protocol/d1/microbench_d1.c" -o "$EXP/microbench_d1" -lm
taskset -c 0 "$EXP/microbench_d1" 31 > "$LAB/raw/runs/$RUN/d1/microbench_d1_1t.jsonl"
for r in 1 2 3; do
  taskset -c 0   "$EXP/build/bench_dram_read_bw" 512 11 1 > "$LAB/raw/runs/$RUN/d1/dram_512_t1_r$r.json"
  taskset -c 0-5 "$EXP/build/bench_dram_read_bw" 512 11 6 > "$LAB/raw/runs/$RUN/d1/dram_512_t6_r$r.json"
done
# Normalización (ajustar si make_d1_csv.py requiere generalización para run real)
python3 "$LAB/protocol/scripts/validate_results.py" "$LAB/protocol/resultados_schema.json" "$LAB/raw/runs/$RUN/d1/d1_canonical.csv"
python3 "$LAB/protocol/scripts/summarize.py" d1 "$LAB/raw/runs/$RUN/d1/d1_canonical.csv" --out-json "$LAB/raw/runs/$RUN/d1/summary_d1.json" --out-md "$LAB/raw/runs/$RUN/d1/summary_d1.md"
```

## Métricas a capturar
- Huella: CPU/cores/threads/L1/L2/L3, RAM, governor, gcc/python, uname, carga.
- Corrección: rc/log de 4 tests; paridad TL2 (`max_diff`); estado Q4/roofline.
- M1: GB/s y GOPS FMA por working set (31 reps) — techo sintético.
- M2: GB/s p05/p50/p95 por run (512 MiB, 11 iters, 1T/6T, 3 reps).
- M3 (de test TL2): GOPS y GB/s lógicos (`bytes_W/t`) por shape/B/hilos (1T/6T).
- Trazabilidad: hashes de binarios, SHA256 snapshot, `failures.jsonl`, manifest del paquete.

## Criterios (éxito / rechazo / inconcluso / inválido)

| Resultado | Condición |
|---|---|
| **Éxito (piloto D1 parcial)** | Gates 0-1 pasan en host objetivo confirmado; M1/M2/M3 producen CSV/JSON con p05/p50/p95 y logs; evidencia empaquetada con sha256. |
| **Apoya BW-domina (H1, solo si se completa M8)** | `GB/s_kernel >= 0.70 * GB/s_stream` fuera de L3 **y** `t_kernel <= 1.20 * t_mem(bytes_reales)` **y** escala hasta saturación BW. (MVP actual NO puede aceptarlo: shapes M3 caben en L3 9 MiB; falta K_mem mismo layout/shape >L3). |
| **Rechaza BW-domina** | `GB/s_kernel < 0.40 * GB/s_stream` y `t_kernel > 1.50 * t_mem`, o evidencia clara de stalls/port pressure; mejora al optimizar dequant/accum sin cambiar bytes. |
| **Inconcluso** | Entre umbrales; p95/p50 > 1.3; throttling; datos solo exploratorios. |
| **Inválido** | Host no objetivo/VM ruidosa; gate de corrección falla (p. ej. Q4 FAIL); run parcial; sin hashes/fingerprint; 6T en host sin 6 núcleos físicos. |

## Bloqueos conocidos (del plan, NO resueltos aquí)
- **Q4_0:** `test_q4_0_bench` falló en piloto (`ref=2.924886 avx=-0.000000 bat=2.926551`) → ninguna cifra Q4 válida hasta diagnosticar (no tocar test/kernel desde E). **BLOQUEADO**.
- **Roofline/KV end-to-end:** falta `models/nano_model.relic` / `relic_core.relic` (1.80 GB ausente) → `test_roofline_and_kv_invariance` SKIP rc=77. **BLOQUEADO**.
- **H1 causal:** falta M8 (`K_mem` mismo layout, `K_ref` cronometrado, shape >L3 9 MiB) y contadores perf/PCM. **NO VERIFICADO**.
- **Normalización:** `make_d1_csv.py` estaba cableado al piloto; puede requerir generalización para run real (pendiente P1). **RIESGO**.
- **Este entregable no contiene mediciones.** Solo ficha/protocolo.